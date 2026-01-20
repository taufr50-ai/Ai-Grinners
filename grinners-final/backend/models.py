"""
============================================
GRINNERS AI FOR MARKETERS - Database Models
============================================
Complete SQLAlchemy models for all features
"""

from sqlalchemy import (
    create_engine, Column, Integer, String, Text, Boolean, 
    DateTime, ForeignKey, JSON, Float, Enum, Index
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import enum
import os

# Database URL from environment
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./grinners.db")

# Create engine
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ============================================
# ENUMS
# ============================================

class UserRole(str, enum.Enum):
    USER = "user"
    ADMIN = "admin"
    SUPERADMIN = "superadmin"


class ProjectStatus(str, enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    ARCHIVED = "archived"


class AnalysisStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ContentType(str, enum.Enum):
    BLOG_POST = "blog_post"
    SOCIAL_POST = "social_post"
    EMAIL_SEQUENCE = "email_sequence"
    AD_COPY = "ad_copy"
    LANDING_PAGE = "landing_page"
    META_DESCRIPTION = "meta_description"


class VisualType(str, enum.Enum):
    SOCIAL_GRAPHIC = "social_graphic"
    INFOGRAPHIC = "infographic"
    AD_CREATIVE = "ad_creative"
    THUMBNAIL = "thumbnail"


class BusinessTemplate(str, enum.Enum):
    SAAS = "saas"
    ECOMMERCE = "ecommerce"
    LOCAL = "local"
    AGENCY = "agency"
    COURSE = "course"
    GENERAL = "general"


class RecommendationCategory(str, enum.Enum):
    SEO = "seo"
    PERFORMANCE = "performance"
    CONTENT = "content"
    TECHNICAL = "technical"
    SOCIAL = "social"
    CONVERSION = "conversion"


class RecommendationPriority(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RecommendationStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    DISMISSED = "dismissed"


# ============================================
# USER & AUTHENTICATION
# ============================================

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(320), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    name = Column(String(255))
    role = Column(Enum(UserRole), default=UserRole.USER)
    is_active = Column(Boolean, default=True)
    locale = Column(String(10), default="en")
    
    # Quota management
    quota_used = Column(Integer, default=0)
    quota_limit = Column(Integer, default=100)
    quota_reset_at = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login_at = Column(DateTime)
    
    # Relationships
    projects = relationship("Project", back_populates="user", cascade="all, delete-orphan")
    analyses = relationship("Analysis", back_populates="user", cascade="all, delete-orphan")
    generated_content = relationship("GeneratedContent", back_populates="user", cascade="all, delete-orphan")
    generated_visuals = relationship("GeneratedVisual", back_populates="user", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    activity_logs = relationship("ActivityLog", back_populates="user", cascade="all, delete-orphan")
    settings = relationship("UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan")


class UserSettings(Base):
    __tablename__ = "user_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    
    # Preferences
    language = Column(String(10), default="en")
    theme = Column(String(20), default="dark")
    notifications_email = Column(Boolean, default=True)
    notifications_push = Column(Boolean, default=True)
    email_digest = Column(String(20), default="weekly")  # daily, weekly, monthly, never
    
    # Report preferences
    default_template = Column(Enum(BusinessTemplate), default=BusinessTemplate.GENERAL)
    default_report_language = Column(String(10), default="en")
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="settings")


class UserInvitation(Base):
    __tablename__ = "user_invitations"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(320), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.USER)
    token = Column(String(64), unique=True, nullable=False)
    quota_limit = Column(Integer, default=100)
    invited_by = Column(Integer, ForeignKey("users.id"))
    
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)


# ============================================
# PROJECTS
# ============================================

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    name = Column(String(255), nullable=False)
    website_url = Column(String(500), nullable=False)
    industry = Column(String(100))
    region = Column(String(50), default="global")
    template = Column(Enum(BusinessTemplate), default=BusinessTemplate.GENERAL)
    status = Column(Enum(ProjectStatus), default=ProjectStatus.ACTIVE)
    
    # Business profile (cached from analysis)
    business_profile = Column(JSON)
    
    # Last analysis timestamps
    last_analyzed_at = Column(DateTime)
    last_crawled_at = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="projects")
    analyses = relationship("Analysis", back_populates="project", cascade="all, delete-orphan")
    competitors = relationship("Competitor", back_populates="project", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="project", cascade="all, delete-orphan")
    content_calendar = relationship("ContentCalendarItem", back_populates="project", cascade="all, delete-orphan")
    roadmap_items = relationship("RoadmapItem", back_populates="project", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_projects_user_status', 'user_id', 'status'),
    )


# ============================================
# ANALYSIS & REPORTS
# ============================================

class Analysis(Base):
    __tablename__ = "analyses"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    # Analysis info
    domain = Column(String(500), nullable=False)
    template = Column(Enum(BusinessTemplate), default=BusinessTemplate.GENERAL)
    report_language = Column(String(10), default="en")
    
    # Status
    status = Column(Enum(AnalysisStatus), default=AnalysisStatus.PENDING)
    stage = Column(String(100))  # Current processing stage
    progress = Column(Integer, default=0)  # 0-100
    error_message = Column(Text)
    
    # Results (stored as JSON)
    seo_data = Column(JSON)
    business_profile = Column(JSON)
    brand_archetype = Column(JSON)
    buyer_personas = Column(JSON)
    swot_analysis = Column(JSON)
    competitive_analysis = Column(JSON)
    blue_ocean_strategy = Column(JSON)
    content_strategy = Column(JSON)
    growth_strategy = Column(JSON)
    executive_summary = Column(JSON)
    action_items = Column(JSON)
    
    # Scores
    seo_score = Column(Integer)
    performance_score = Column(Integer)
    accessibility_score = Column(Integer)
    
    # Share settings
    share_token = Column(String(64), unique=True)
    share_expires_at = Column(DateTime)
    share_require_email = Column(Boolean, default=False)
    
    # Timestamps
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="analyses")
    project = relationship("Project", back_populates="analyses")
    crawl_results = relationship("CrawlResult", back_populates="analysis", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('ix_analyses_project_status', 'project_id', 'status'),
    )


class CrawlResult(Base):
    __tablename__ = "crawl_results"
    
    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"), nullable=False)
    
    url = Column(String(500), nullable=False)
    status_code = Column(Integer)
    
    # SEO data
    title = Column(Text)
    meta_description = Column(Text)
    meta_keywords = Column(Text)
    h1_tags = Column(JSON)
    h2_tags = Column(JSON)
    
    # Page metrics
    word_count = Column(Integer)
    image_count = Column(Integer)
    images_without_alt = Column(Integer)
    internal_links = Column(Integer)
    external_links = Column(Integer)
    
    # Core Web Vitals
    lcp = Column(Float)  # Largest Contentful Paint
    fid = Column(Float)  # First Input Delay
    cls = Column(Float)  # Cumulative Layout Shift
    ttfb = Column(Float)  # Time to First Byte
    load_time = Column(Float)
    
    # Scores
    seo_score = Column(Integer)
    performance_score = Column(Integer)
    accessibility_score = Column(Integer)
    
    # Raw data
    raw_html = Column(Text)
    screenshot_url = Column(Text)
    
    crawled_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    analysis = relationship("Analysis", back_populates="crawl_results")


# ============================================
# COMPETITORS
# ============================================

class Competitor(Base):
    __tablename__ = "competitors"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    name = Column(String(255), nullable=False)
    website_url = Column(String(500), nullable=False)
    is_active = Column(Boolean, default=True)
    competitor_type = Column(String(50))  # direct, indirect, market_leader
    
    # Analysis
    competitive_threat = Column(String(20))  # high, medium, low
    strengths = Column(JSON)
    weaknesses = Column(JSON)
    what_to_steal = Column(JSON)
    how_to_beat = Column(Text)
    
    # Metrics
    estimated_traffic = Column(String(50))
    estimated_market_share = Column(String(50))
    domain_authority = Column(Integer)
    
    last_scanned_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    project = relationship("Project", back_populates="competitors")
    snapshots = relationship("CompetitorSnapshot", back_populates="competitor", cascade="all, delete-orphan")


class CompetitorSnapshot(Base):
    __tablename__ = "competitor_snapshots"
    
    id = Column(Integer, primary_key=True, index=True)
    competitor_id = Column(Integer, ForeignKey("competitors.id"), nullable=False)
    
    seo_score = Column(Integer)
    performance_score = Column(Integer)
    domain_authority = Column(Integer)
    backlinks = Column(Integer)
    organic_keywords = Column(Integer)
    traffic_estimate = Column(Integer)
    
    social_followers = Column(JSON)
    top_keywords = Column(JSON)
    content_count = Column(Integer)
    
    snapshot_data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    competitor = relationship("Competitor", back_populates="snapshots")


# ============================================
# CONTENT GENERATION
# ============================================

class GeneratedContent(Base):
    __tablename__ = "generated_content"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"))
    
    content_type = Column(Enum(ContentType), nullable=False)
    title = Column(String(255))
    content = Column(Text)
    
    # Generation settings
    prompt = Column(Text)
    tone = Column(String(50))
    language = Column(String(10), default="en")
    parameters = Column(JSON)
    
    # AI info
    model_used = Column(String(100))
    tokens_used = Column(Integer)
    
    status = Column(String(20), default="draft")  # draft, published, archived
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="generated_content")


class GeneratedVisual(Base):
    __tablename__ = "generated_visuals"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"))
    
    visual_type = Column(Enum(VisualType), nullable=False)
    title = Column(String(255))
    
    # Image data
    image_url = Column(Text)
    thumbnail_url = Column(Text)
    
    # Generation settings
    prompt = Column(Text)
    style = Column(String(50))
    aspect_ratio = Column(String(20))
    parameters = Column(JSON)
    
    # AI info
    model_used = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="generated_visuals")


# ============================================
# AI CHAT & CONVERSATIONS
# ============================================

class Conversation(Base):
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"))
    analysis_id = Column(Integer, ForeignKey("analyses.id"))
    
    title = Column(String(255))
    context = Column(JSON)  # Stores relevant data for RAG
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="conversations")
    messages = relationship("ChatMessage", back_populates="conversation", cascade="all, delete-orphan")


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    
    # RAG metadata
    citations = Column(JSON)
    confidence = Column(Float)
    
    # AI info
    model_used = Column(String(100))
    tokens_used = Column(Integer)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")


# ============================================
# RECOMMENDATIONS & TASKS
# ============================================

class Recommendation(Base):
    __tablename__ = "recommendations"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    category = Column(Enum(RecommendationCategory), nullable=False)
    priority = Column(Enum(RecommendationPriority), default=RecommendationPriority.MEDIUM)
    status = Column(Enum(RecommendationStatus), default=RecommendationStatus.PENDING)
    
    title = Column(String(255), nullable=False)
    description = Column(Text)
    implementation_guide = Column(Text)
    
    # Impact & effort
    estimated_impact = Column(String(100))
    estimated_effort = Column(String(100))
    ice_score = Column(Float)  # Impact * Confidence * Ease
    
    # ROI tracking
    roi_before = Column(JSON)
    roi_after = Column(JSON)
    roi_value = Column(Float)
    
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    project = relationship("Project", back_populates="recommendations")


# ============================================
# CONTENT CALENDAR & ROADMAP
# ============================================

class ContentCalendarItem(Base):
    __tablename__ = "content_calendar_items"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    scheduled_date = Column(DateTime, nullable=False)
    content_type = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    platform = Column(String(50))
    
    # Content details
    hook = Column(Text)
    cta = Column(Text)
    hashtags = Column(JSON)
    
    # Status
    status = Column(String(20), default="planned")  # planned, draft, scheduled, published
    published_url = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    project = relationship("Project", back_populates="content_calendar")


class RoadmapItem(Base):
    __tablename__ = "roadmap_items"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    month = Column(Integer, nullable=False)  # 1, 2, 3 for 90-day roadmap
    week = Column(Integer)  # 1-4
    theme = Column(String(255))
    
    task = Column(String(255), nullable=False)
    category = Column(String(50))
    
    # Details
    description = Column(Text)
    steps = Column(JSON)
    tools = Column(JSON)
    deliverables = Column(JSON)
    
    # Effort & impact
    impact = Column(String(20))
    effort = Column(String(20))
    
    # Status
    status = Column(String(20), default="pending")  # pending, in_progress, completed
    completed_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    project = relationship("Project", back_populates="roadmap_items")


# ============================================
# INDUSTRY BENCHMARKS
# ============================================

class IndustryBenchmark(Base):
    __tablename__ = "industry_benchmarks"
    
    id = Column(Integer, primary_key=True, index=True)
    
    industry = Column(String(100), nullable=False)
    region = Column(String(50), default="global")
    metric_name = Column(String(100), nullable=False)
    
    avg_value = Column(Float)
    median_value = Column(Float)
    p25_value = Column(Float)  # 25th percentile
    p75_value = Column(Float)  # 75th percentile
    p90_value = Column(Float)  # 90th percentile
    
    sample_size = Column(Integer)
    data_source = Column(String(255))
    
    recorded_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('ix_benchmarks_industry_metric', 'industry', 'metric_name'),
    )


# ============================================
# ACTIVITY LOG
# ============================================

class ActivityLog(Base):
    __tablename__ = "activity_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    action = Column(String(100), nullable=False)
    entity_type = Column(String(50))  # project, analysis, content, etc.
    entity_id = Column(Integer)
    
    details = Column(JSON)
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="activity_logs")
    
    __table_args__ = (
        Index('ix_activity_user_created', 'user_id', 'created_at'),
    )


# ============================================
# DATABASE INITIALIZATION
# ============================================

def init_db():
    """Create all tables"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Create tables on import (for development)
if __name__ == "__main__":
    init_db()
    print("✅ Database tables created!")
