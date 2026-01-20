"""
============================================
GRINNERS AI FOR MARKETERS - Main API
============================================
FastAPI backend with Gemini AI integration
"""

from fastapi import FastAPI, Depends, HTTPException, Request, status, BackgroundTasks
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, validator
from typing import List, Optional, Dict, Any
import os
import logging
import time
import re
import secrets
import json
from collections import defaultdict

from models import (
    get_db, init_db, User, UserSettings, Project, Analysis, 
    Competitor, GeneratedContent, GeneratedVisual, Conversation, 
    ChatMessage, Recommendation, ContentCalendarItem, RoadmapItem,
    ActivityLog, UserRole, ProjectStatus, AnalysisStatus, 
    BusinessTemplate, ContentType, VisualType
)

# Import services
from services.gemini_service import GeminiService
from services.scraper_service import ScraperService
from services.analysis_service import AnalysisService
from services.content_service import ContentService
from services.visual_service import VisualService

# ==================== LOGGING ====================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("grinners-ai")

# ==================== CONFIGURATION ====================
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production-" + secrets.token_hex(16))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS", 
    "http://localhost:3000,https://grinners-ai.web.app"
).split(",")

# ==================== SECURITY ====================
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")

# ==================== DEFAULT ADMIN ====================
DEFAULT_ADMIN = {
    "email": "3ayoty@grinners.ai",
    "password": "AliTia20",
    "name": "Abu Ali",
    "role": UserRole.SUPERADMIN
}

# ==================== RATE LIMITING ====================
class RateLimiter:
    def __init__(self):
        self.requests: Dict[str, List[float]] = defaultdict(list)
        self.limits = {
            "default": (100, 60),
            "analyze": (10, 60),
            "generate": (20, 60),
            "login": (5, 60),
        }

    def is_allowed(self, key: str, limit_type: str = "default") -> bool:
        now = time.time()
        max_requests, window = self.limits.get(limit_type, self.limits["default"])
        self.requests[key] = [t for t in self.requests[key] if now - t < window]
        if len(self.requests[key]) >= max_requests:
            return False
        self.requests[key].append(now)
        return True

    def get_retry_after(self, key: str, limit_type: str = "default") -> int:
        if not self.requests[key]:
            return 0
        max_requests, window = self.limits.get(limit_type, self.limits["default"])
        oldest = min(self.requests[key])
        return int(window - (time.time() - oldest))

rate_limiter = RateLimiter()

# ==================== CACHING ====================
class SimpleCache:
    def __init__(self, max_size: int = 500):
        self.cache: Dict[str, tuple] = {}
        self.max_size = max_size

    def get(self, key: str) -> Optional[Any]:
        if key in self.cache:
            value, expiry = self.cache[key]
            if time.time() < expiry:
                return value
            del self.cache[key]
        return None

    def set(self, key: str, value: Any, ttl: int = 300):
        if len(self.cache) >= self.max_size:
            oldest_key = min(self.cache, key=lambda k: self.cache[k][1])
            del self.cache[oldest_key]
        self.cache[key] = (value, time.time() + ttl)

    def clear(self):
        self.cache.clear()

cache = SimpleCache()

# ==================== APP SETUP ====================
app = FastAPI(
    title="Grinners AI for Marketers",
    description="AI-Powered Marketing Intelligence Platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)

# ==================== HELPER FUNCTIONS ====================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"

def log_activity(db: Session, user_id: int, action: str, entity_type: str = None, 
                 entity_id: int = None, details: dict = None, ip: str = None):
    log = ActivityLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=ip
    )
    db.add(log)
    db.commit()

def validate_domain(domain: str) -> str:
    domain = domain.strip().lower()
    domain = re.sub(r'^https?://', '', domain)
    domain = re.sub(r'^www\.', '', domain)
    domain = domain.split('/')[0]
    if not re.match(r'^[a-z0-9]+([\-\.]{1}[a-z0-9]+)*\.[a-z]{2,}$', domain):
        raise ValueError(f"Invalid domain: {domain}")
    return domain

# ==================== DEPENDENCIES ====================

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User is disabled")
    return user

async def get_admin_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role not in [UserRole.ADMIN, UserRole.SUPERADMIN]:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

async def get_superadmin_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.SUPERADMIN:
        raise HTTPException(status_code=403, detail="Superadmin access required")
    return current_user

# ==================== PYDANTIC MODELS ====================

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: Optional[str] = None

class UserResponse(BaseModel):
    id: int
    email: str
    name: Optional[str]
    role: str
    is_active: bool
    quota_used: int
    quota_limit: int
    locale: str
    created_at: datetime

    class Config:
        from_attributes = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class ProjectCreate(BaseModel):
    name: str
    website_url: str
    industry: Optional[str] = None
    region: Optional[str] = "global"
    template: Optional[BusinessTemplate] = BusinessTemplate.GENERAL

class ProjectResponse(BaseModel):
    id: int
    name: str
    website_url: str
    industry: Optional[str]
    region: str
    template: str
    status: str
    last_analyzed_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True

class AnalysisRequest(BaseModel):
    project_id: int
    template: Optional[BusinessTemplate] = BusinessTemplate.GENERAL
    report_language: Optional[str] = "en"
    max_pages: Optional[int] = 20
    include_competitors: Optional[bool] = True

class ContentGenerateRequest(BaseModel):
    project_id: Optional[int] = None
    content_type: ContentType
    prompt: str
    tone: Optional[str] = "professional"
    language: Optional[str] = "en"

class VisualGenerateRequest(BaseModel):
    project_id: Optional[int] = None
    visual_type: VisualType
    prompt: str
    style: Optional[str] = "modern"
    aspect_ratio: Optional[str] = "1:1"

class ChatMessageRequest(BaseModel):
    conversation_id: Optional[int] = None
    analysis_id: Optional[int] = None
    message: str

# ==================== STARTUP ====================

@app.on_event("startup")
async def startup_event():
    """Initialize database and create default admin"""
    init_db()
    
    db = next(get_db())
    try:
        # Check if admin exists
        admin = db.query(User).filter(User.email == DEFAULT_ADMIN["email"]).first()
        if not admin:
            admin = User(
                email=DEFAULT_ADMIN["email"],
                hashed_password=get_password_hash(DEFAULT_ADMIN["password"]),
                name=DEFAULT_ADMIN["name"],
                role=DEFAULT_ADMIN["role"],
                quota_limit=999999,
                is_active=True
            )
            db.add(admin)
            
            # Create settings
            settings = UserSettings(user_id=admin.id)
            db.add(settings)
            
            db.commit()
            logger.info(f"✅ Default admin created: {DEFAULT_ADMIN['email']}")
        else:
            logger.info(f"✅ Admin exists: {DEFAULT_ADMIN['email']}")
    finally:
        db.close()
    
    logger.info("🚀 Grinners AI for Marketers started!")

# ==================== HEALTH CHECK ====================

@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    try:
        db.execute("SELECT 1")
        db_status = "connected"
    except:
        db_status = "disconnected"
    
    return {
        "status": "healthy",
        "database": db_status,
        "version": "1.0.0",
        "environment": ENVIRONMENT
    }

# ==================== AUTH ENDPOINTS ====================

@app.post("/api/token", response_model=TokenResponse)
async def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(request)
    
    # Rate limiting
    if not rate_limiter.is_allowed(f"login:{ip}", "login"):
        retry_after = rate_limiter.get_retry_after(f"login:{ip}", "login")
        raise HTTPException(
            status_code=429,
            detail=f"Too many login attempts. Try again in {retry_after} seconds",
            headers={"Retry-After": str(retry_after)}
        )
    
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        log_activity(db, None, "login_failed", details={"email": form_data.username}, ip=ip)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")
    
    # Update last login
    user.last_login_at = datetime.utcnow()
    db.commit()
    
    access_token = create_access_token(data={"sub": user.email})
    log_activity(db, user.id, "login", ip=ip)
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

@app.post("/api/register", response_model=UserResponse)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    # Check if user exists
    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user = User(
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        name=user_data.name,
        role=UserRole.USER,
        quota_limit=100
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Create settings
    settings = UserSettings(user_id=user.id)
    db.add(settings)
    db.commit()
    
    log_activity(db, user.id, "register")
    
    return user

@app.get("/api/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

# ==================== PROJECT ENDPOINTS ====================

@app.get("/api/projects", response_model=List[ProjectResponse])
async def list_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    projects = db.query(Project).filter(
        Project.user_id == current_user.id,
        Project.status != ProjectStatus.ARCHIVED
    ).order_by(Project.updated_at.desc()).all()
    return projects

@app.post("/api/projects", response_model=ProjectResponse)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        domain = validate_domain(project_data.website_url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    project = Project(
        user_id=current_user.id,
        name=project_data.name,
        website_url=f"https://{domain}",
        industry=project_data.industry,
        region=project_data.region,
        template=project_data.template
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    
    log_activity(db, current_user.id, "create_project", "project", project.id)
    
    return project

@app.get("/api/projects/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return project

@app.delete("/api/projects/{project_id}")
async def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project.status = ProjectStatus.ARCHIVED
    db.commit()
    
    log_activity(db, current_user.id, "delete_project", "project", project_id)
    
    return {"success": True}

# ==================== ANALYSIS ENDPOINTS ====================

@app.post("/api/analyze")
async def start_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks,
    req: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ip = get_client_ip(req)
    
    # Rate limiting
    if not rate_limiter.is_allowed(f"analyze:{current_user.id}", "analyze"):
        raise HTTPException(status_code=429, detail="Too many analysis requests")
    
    # Check quota
    if current_user.quota_used >= current_user.quota_limit:
        raise HTTPException(status_code=403, detail="Analysis quota exceeded")
    
    # Get project
    project = db.query(Project).filter(
        Project.id == request.project_id,
        Project.user_id == current_user.id
    ).first()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Create analysis record
    analysis = Analysis(
        user_id=current_user.id,
        project_id=project.id,
        domain=project.website_url.replace("https://", "").replace("http://", ""),
        template=request.template,
        report_language=request.report_language,
        status=AnalysisStatus.PENDING
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    
    # Increment quota
    current_user.quota_used += 1
    db.commit()
    
    # Run analysis in background
    background_tasks.add_task(
        run_full_analysis,
        analysis.id,
        request.max_pages,
        request.include_competitors
    )
    
    log_activity(db, current_user.id, "start_analysis", "analysis", analysis.id, ip=ip)
    
    return {
        "success": True,
        "analysis_id": analysis.id,
        "status": "pending",
        "message": "Analysis started. Check status with GET /api/analyses/{id}"
    }

async def run_full_analysis(analysis_id: int, max_pages: int, include_competitors: bool):
    """Background task to run full analysis"""
    db = next(get_db())
    try:
        analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
        if not analysis:
            return
        
        analysis.status = AnalysisStatus.RUNNING
        analysis.started_at = datetime.utcnow()
        db.commit()
        
        # Initialize services
        gemini = GeminiService()
        scraper = ScraperService()
        analyzer = AnalysisService(gemini, scraper)
        
        # Run analysis
        result = await analyzer.analyze_full(
            domain=analysis.domain,
            template=analysis.template.value,
            language=analysis.report_language,
            max_pages=max_pages,
            include_competitors=include_competitors,
            progress_callback=lambda stage, progress: update_analysis_progress(db, analysis_id, stage, progress)
        )
        
        # Update analysis with results
        analysis.seo_data = result.get("seo")
        analysis.business_profile = result.get("business_profile")
        analysis.brand_archetype = result.get("brand_archetype")
        analysis.buyer_personas = result.get("buyer_personas")
        analysis.swot_analysis = result.get("swot")
        analysis.competitive_analysis = result.get("competitors")
        analysis.blue_ocean_strategy = result.get("blue_ocean")
        analysis.content_strategy = result.get("content_strategy")
        analysis.growth_strategy = result.get("growth_strategy")
        analysis.executive_summary = result.get("executive_summary")
        analysis.action_items = result.get("action_items")
        analysis.seo_score = result.get("seo_score")
        
        analysis.status = AnalysisStatus.COMPLETED
        analysis.completed_at = datetime.utcnow()
        analysis.progress = 100
        
        # Update project
        project = analysis.project
        project.last_analyzed_at = datetime.utcnow()
        project.business_profile = result.get("business_profile")
        
        db.commit()
        
        logger.info(f"✅ Analysis {analysis_id} completed")
        
    except Exception as e:
        logger.error(f"❌ Analysis {analysis_id} failed: {str(e)}")
        analysis.status = AnalysisStatus.FAILED
        analysis.error_message = str(e)
        db.commit()
    finally:
        db.close()

def update_analysis_progress(db: Session, analysis_id: int, stage: str, progress: int):
    """Update analysis progress"""
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if analysis:
        analysis.stage = stage
        analysis.progress = progress
        db.commit()

@app.get("/api/analyses/{analysis_id}")
async def get_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.user_id == current_user.id
    ).first()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    return {
        "id": analysis.id,
        "domain": analysis.domain,
        "template": analysis.template.value,
        "status": analysis.status.value,
        "stage": analysis.stage,
        "progress": analysis.progress,
        "seo_score": analysis.seo_score,
        "data": {
            "seo": analysis.seo_data,
            "business_profile": analysis.business_profile,
            "brand_archetype": analysis.brand_archetype,
            "buyer_personas": analysis.buyer_personas,
            "swot": analysis.swot_analysis,
            "competitors": analysis.competitive_analysis,
            "blue_ocean": analysis.blue_ocean_strategy,
            "content_strategy": analysis.content_strategy,
            "growth_strategy": analysis.growth_strategy,
            "executive_summary": analysis.executive_summary,
            "action_items": analysis.action_items
        } if analysis.status == AnalysisStatus.COMPLETED else None,
        "error": analysis.error_message if analysis.status == AnalysisStatus.FAILED else None,
        "created_at": analysis.created_at,
        "completed_at": analysis.completed_at
    }

@app.get("/api/projects/{project_id}/analyses")
async def list_project_analyses(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    analyses = db.query(Analysis).filter(
        Analysis.project_id == project_id
    ).order_by(Analysis.created_at.desc()).limit(20).all()
    
    return [
        {
            "id": a.id,
            "status": a.status.value,
            "seo_score": a.seo_score,
            "created_at": a.created_at,
            "completed_at": a.completed_at
        }
        for a in analyses
    ]

# ==================== CONTENT GENERATION ====================

@app.post("/api/content/generate")
async def generate_content(
    request: ContentGenerateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Rate limiting
    if not rate_limiter.is_allowed(f"generate:{current_user.id}", "generate"):
        raise HTTPException(status_code=429, detail="Too many generation requests")
    
    # Check quota
    if current_user.quota_used >= current_user.quota_limit:
        raise HTTPException(status_code=403, detail="Generation quota exceeded")
    
    # Create content record
    content = GeneratedContent(
        user_id=current_user.id,
        project_id=request.project_id,
        content_type=request.content_type,
        prompt=request.prompt,
        tone=request.tone,
        language=request.language,
        status="generating"
    )
    db.add(content)
    db.commit()
    db.refresh(content)
    
    # Increment quota
    current_user.quota_used += 1
    db.commit()
    
    # Generate in background
    background_tasks.add_task(
        generate_content_task,
        content.id,
        request.prompt,
        request.content_type.value,
        request.tone,
        request.language,
        request.project_id
    )
    
    return {
        "success": True,
        "content_id": content.id,
        "status": "generating"
    }

async def generate_content_task(
    content_id: int,
    prompt: str,
    content_type: str,
    tone: str,
    language: str,
    project_id: Optional[int]
):
    """Background task to generate content"""
    db = next(get_db())
    try:
        content = db.query(GeneratedContent).filter(GeneratedContent.id == content_id).first()
        if not content:
            return
        
        # Get project context if available
        context = None
        if project_id:
            project = db.query(Project).filter(Project.id == project_id).first()
            if project and project.business_profile:
                context = project.business_profile
        
        # Generate content
        gemini = GeminiService()
        content_service = ContentService(gemini)
        
        result = await content_service.generate(
            content_type=content_type,
            prompt=prompt,
            tone=tone,
            language=language,
            context=context
        )
        
        content.title = result.get("title")
        content.content = result.get("content")
        content.model_used = result.get("model")
        content.tokens_used = result.get("tokens")
        content.status = "completed"
        
        db.commit()
        
        logger.info(f"✅ Content {content_id} generated")
        
    except Exception as e:
        logger.error(f"❌ Content {content_id} failed: {str(e)}")
        content.status = "failed"
        db.commit()
    finally:
        db.close()

@app.get("/api/content/{content_id}")
async def get_content(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    content = db.query(GeneratedContent).filter(
        GeneratedContent.id == content_id,
        GeneratedContent.user_id == current_user.id
    ).first()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    return {
        "id": content.id,
        "content_type": content.content_type.value,
        "title": content.title,
        "content": content.content,
        "status": content.status,
        "created_at": content.created_at
    }

# ==================== VISUAL GENERATION ====================

@app.post("/api/visuals/generate")
async def generate_visual(
    request: VisualGenerateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Rate limiting
    if not rate_limiter.is_allowed(f"generate:{current_user.id}", "generate"):
        raise HTTPException(status_code=429, detail="Too many generation requests")
    
    # Check quota
    if current_user.quota_used >= current_user.quota_limit:
        raise HTTPException(status_code=403, detail="Generation quota exceeded")
    
    # Create visual record
    visual = GeneratedVisual(
        user_id=current_user.id,
        project_id=request.project_id,
        visual_type=request.visual_type,
        prompt=request.prompt,
        style=request.style,
        aspect_ratio=request.aspect_ratio
    )
    db.add(visual)
    db.commit()
    db.refresh(visual)
    
    # Increment quota
    current_user.quota_used += 1
    db.commit()
    
    # Generate in background
    background_tasks.add_task(
        generate_visual_task,
        visual.id,
        request.prompt,
        request.visual_type.value,
        request.style,
        request.aspect_ratio
    )
    
    return {
        "success": True,
        "visual_id": visual.id,
        "status": "generating"
    }

async def generate_visual_task(
    visual_id: int,
    prompt: str,
    visual_type: str,
    style: str,
    aspect_ratio: str
):
    """Background task to generate visual"""
    db = next(get_db())
    try:
        visual = db.query(GeneratedVisual).filter(GeneratedVisual.id == visual_id).first()
        if not visual:
            return
        
        # Generate visual
        visual_service = VisualService()
        
        result = await visual_service.generate(
            visual_type=visual_type,
            prompt=prompt,
            style=style,
            aspect_ratio=aspect_ratio
        )
        
        visual.image_url = result.get("image_url")
        visual.thumbnail_url = result.get("thumbnail_url")
        visual.model_used = result.get("model")
        
        db.commit()
        
        logger.info(f"✅ Visual {visual_id} generated")
        
    except Exception as e:
        logger.error(f"❌ Visual {visual_id} failed: {str(e)}")
    finally:
        db.close()

# ==================== AI CHAT ====================

@app.post("/api/chat")
async def chat_with_ai(
    request: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Get or create conversation
    if request.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == request.conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        # Create new conversation
        conversation = Conversation(
            user_id=current_user.id,
            analysis_id=request.analysis_id,
            title=request.message[:50] + "..." if len(request.message) > 50 else request.message
        )
        
        # Load context from analysis if provided
        if request.analysis_id:
            analysis = db.query(Analysis).filter(
                Analysis.id == request.analysis_id,
                Analysis.user_id == current_user.id
            ).first()
            if analysis:
                conversation.context = {
                    "domain": analysis.domain,
                    "seo": analysis.seo_data,
                    "business_profile": analysis.business_profile,
                    "swot": analysis.swot_analysis
                }
        
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    
    # Save user message
    user_msg = ChatMessage(
        conversation_id=conversation.id,
        role="user",
        content=request.message
    )
    db.add(user_msg)
    db.commit()
    
    # Generate AI response
    gemini = GeminiService()
    
    # Get conversation history
    messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation.id
    ).order_by(ChatMessage.created_at).all()
    
    history = [{"role": m.role, "content": m.content} for m in messages]
    
    response = await gemini.chat(
        message=request.message,
        history=history,
        context=conversation.context
    )
    
    # Save AI response
    ai_msg = ChatMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=response.get("content"),
        citations=response.get("citations"),
        confidence=response.get("confidence"),
        model_used=response.get("model"),
        tokens_used=response.get("tokens")
    )
    db.add(ai_msg)
    db.commit()
    
    return {
        "conversation_id": conversation.id,
        "response": {
            "content": ai_msg.content,
            "citations": ai_msg.citations,
            "confidence": ai_msg.confidence
        }
    }

# ==================== ADMIN ENDPOINTS ====================

@app.get("/api/admin/stats")
async def admin_stats(
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active == True).count()
    total_analyses = db.query(Analysis).count()
    completed_analyses = db.query(Analysis).filter(Analysis.status == AnalysisStatus.COMPLETED).count()
    total_content = db.query(GeneratedContent).count()
    
    # Recent activity
    recent = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(10).all()
    
    return {
        "users": {
            "total": total_users,
            "active": active_users
        },
        "analyses": {
            "total": total_analyses,
            "completed": completed_analyses
        },
        "content_generated": total_content,
        "recent_activity": [
            {
                "action": a.action,
                "user_id": a.user_id,
                "created_at": a.created_at
            }
            for a in recent
        ]
    }

@app.get("/api/admin/users")
async def admin_list_users(
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "name": u.name,
            "role": u.role.value,
            "is_active": u.is_active,
            "quota_used": u.quota_used,
            "quota_limit": u.quota_limit,
            "created_at": u.created_at,
            "last_login_at": u.last_login_at
        }
        for u in users
    ]

@app.put("/api/admin/users/{user_id}")
async def admin_update_user(
    user_id: int,
    updates: dict,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update allowed fields
    if "is_active" in updates:
        user.is_active = updates["is_active"]
    if "quota_limit" in updates:
        user.quota_limit = updates["quota_limit"]
    if "role" in updates and current_user.role == UserRole.SUPERADMIN:
        user.role = UserRole(updates["role"])
    
    db.commit()
    
    log_activity(db, current_user.id, "admin_update_user", "user", user_id, details=updates)
    
    return {"success": True}

@app.get("/api/admin/activity")
async def admin_activity_log(
    limit: int = 50,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit).all()
    
    return [
        {
            "id": l.id,
            "user_id": l.user_id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details,
            "ip_address": l.ip_address,
            "created_at": l.created_at
        }
        for l in logs
    ]

# ==================== DASHBOARD ====================

@app.get("/api/dashboard")
async def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Get user stats
    projects_count = db.query(Project).filter(
        Project.user_id == current_user.id,
        Project.status == ProjectStatus.ACTIVE
    ).count()
    
    analyses_count = db.query(Analysis).filter(
        Analysis.user_id == current_user.id
    ).count()
    
    content_count = db.query(GeneratedContent).filter(
        GeneratedContent.user_id == current_user.id
    ).count()
    
    # Get recent analyses
    recent_analyses = db.query(Analysis).filter(
        Analysis.user_id == current_user.id
    ).order_by(Analysis.created_at.desc()).limit(5).all()
    
    # Get pending recommendations
    recommendations = db.query(Recommendation).join(Project).filter(
        Project.user_id == current_user.id,
        Recommendation.status == "pending"
    ).limit(5).all()
    
    return {
        "stats": {
            "projects": projects_count,
            "analyses": analyses_count,
            "content_generated": content_count,
            "quota_used": current_user.quota_used,
            "quota_limit": current_user.quota_limit
        },
        "recent_analyses": [
            {
                "id": a.id,
                "domain": a.domain,
                "status": a.status.value,
                "seo_score": a.seo_score,
                "created_at": a.created_at
            }
            for a in recent_analyses
        ],
        "recommendations": [
            {
                "id": r.id,
                "title": r.title,
                "category": r.category.value,
                "priority": r.priority.value
            }
            for r in recommendations
        ]
    }

# ==================== EXPORT ====================

@app.get("/api/analyses/{analysis_id}/export/pdf")
async def export_analysis_pdf(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.user_id == current_user.id,
        Analysis.status == AnalysisStatus.COMPLETED
    ).first()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    # TODO: Generate PDF
    # For now, return JSON
    return {"message": "PDF export coming soon", "analysis_id": analysis_id}

# ==================== SHARE ====================

@app.post("/api/analyses/{analysis_id}/share")
async def create_share_link(
    analysis_id: int,
    expires_days: int = 7,
    require_email: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.user_id == current_user.id
    ).first()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    # Generate share token
    share_token = secrets.token_urlsafe(32)
    analysis.share_token = share_token
    analysis.share_expires_at = datetime.utcnow() + timedelta(days=expires_days)
    analysis.share_require_email = require_email
    
    db.commit()
    
    return {
        "share_url": f"/r/{share_token}",
        "expires_at": analysis.share_expires_at
    }

@app.get("/api/shared/{token}")
async def get_shared_analysis(token: str, db: Session = Depends(get_db)):
    analysis = db.query(Analysis).filter(
        Analysis.share_token == token
    ).first()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Shared report not found")
    
    if analysis.share_expires_at and analysis.share_expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="Share link has expired")
    
    return {
        "domain": analysis.domain,
        "template": analysis.template.value,
        "seo_score": analysis.seo_score,
        "data": {
            "executive_summary": analysis.executive_summary,
            "seo": analysis.seo_data,
            "business_profile": analysis.business_profile,
            "swot": analysis.swot_analysis,
            "action_items": analysis.action_items
        },
        "created_at": analysis.created_at
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
