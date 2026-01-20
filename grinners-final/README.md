# 🚀 Grinners AI for Marketers

AI-Powered Marketing Intelligence Platform built with FastAPI, Next.js 14, and Google Gemini 2.5 Flash.

![Grinners AI](https://via.placeholder.com/800x400/8b5cf6/ffffff?text=Grinners+AI+for+Marketers)

## ✨ Features

### 📊 Analysis & Intelligence
- **Deep SEO Analysis** - Technical audit, Core Web Vitals, keyword extraction
- **Business Profile** - AI-generated company intelligence
- **SWOT Analysis** - Strengths, weaknesses, opportunities, threats
- **Blue Ocean Strategy** - Discover uncontested market space
- **Competitor Analysis** - Track and analyze competitors

### 📝 Content Generation
- **Blog Posts** - AI-generated articles optimized for SEO
- **Social Media** - Posts for LinkedIn, Twitter, Instagram
- **Email Sequences** - Nurture campaign content
- **Ad Copy** - Google Ads, Meta Ads creatives
- **Landing Pages** - Conversion-optimized copy

### 🎨 Visual Generation
- **Social Graphics** - Branded social media images
- **Infographics** - Data visualization
- **Ad Creatives** - Banner ads and visuals
- **Thumbnails** - YouTube/video thumbnails

### 🤖 AI Chat Assistant
- **RAG-powered** - Grounded in your analysis data
- **No hallucinations** - Only answers from your reports
- **Citations** - References specific data points

### 📅 Planning Tools
- **Content Calendar** - 30/90 day content plans
- **90-Day Roadmap** - Weekly tasks and OKRs
- **Growth Experiments** - ICE-scored tests

## 🛠 Tech Stack

| Component | Technology |
|-----------|------------|
| **Backend** | FastAPI, Python 3.11, SQLAlchemy |
| **Frontend** | Next.js 14, React 18, TypeScript |
| **AI** | Google Gemini 2.5 Flash, Imagen 4 |
| **Database** | PostgreSQL (Cloud SQL) |
| **Hosting** | Google Cloud Run |
| **Styling** | Tailwind CSS, shadcn/ui |

## 📦 Required APIs

```
✅ Vertex AI API
✅ Generative Language API (Gemini)
✅ Cloud Run API
✅ Cloud Build API
✅ Secret Manager API
✅ Cloud SQL Admin API
✅ Compute Engine API
✅ Cloud Storage API
✅ Artifact Registry API
```

## 🚀 Quick Start

### 1. Clone & Setup

```bash
# Clone the project
cd grinners-ai

# Setup backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Setup frontend
cd ../frontend
npm install
```

### 2. Environment Variables

```bash
# Backend (.env)
cp .env.example .env
# Edit with your values

# Frontend (.env.local)
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 3. Run Locally

```bash
# Terminal 1 - Backend
cd backend
uvicorn main:app --reload --port 8000

# Terminal 2 - Frontend
cd frontend
npm run dev
```

### 4. Access
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## ☁️ Deploy to GCP

### Option 1: Automated Script

```bash
export PROJECT_ID=your-project-id
chmod +x scripts/deploy.sh
./scripts/deploy.sh
```

### Option 2: Manual Deployment

See `GCP_SETUP_PROMPT.md` for step-by-step instructions.

## 🔑 Admin Access

```
Email: 3ayoty@grinners.ai
Password: AliTia20
Role: Superadmin
```

## 💰 Cost Estimation (with $1000 credits)

| Service | Monthly Cost |
|---------|-------------|
| Gemini 2.5 Flash (~500K requests) | ~$150 |
| Cloud Run (2 services) | ~$50 |
| Cloud SQL (micro) | ~$30 |
| Storage (10GB) | ~$5 |
| **Total** | **~$235/month** |

**Runtime with $1000 credits: ~4 months** 🎉

## 📊 Gemini Models (January 2025)

| Model | Use Case | Pricing |
|-------|----------|---------|
| **gemini-2.5-flash** ⭐ | Main AI (recommended) | $0.30/$2.50 per M tokens |
| gemini-2.0-flash-lite | Simple tasks | $0.075/$0.30 per M tokens |
| gemini-2.5-pro | Complex reasoning | Higher pricing |
| imagen-4.0-generate-001 | Image generation | ~$0.04/image |

## 🌍 Language Support

- 🇺🇸 English
- 🇸🇦 العربية (Arabic with RTL)
- 🇫🇷 Français
- 🇪🇸 Español

## 📁 Project Structure

```
grinners-ai/
├── backend/
│   ├── main.py              # FastAPI app
│   ├── models.py            # SQLAlchemy models
│   ├── services/
│   │   ├── gemini_service.py    # Gemini AI integration
│   │   ├── scraper_service.py   # Web scraping
│   │   ├── analysis_service.py  # Analysis orchestration
│   │   └── visual_service.py    # Image generation
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── app/
│   │   ├── page.tsx         # Home page
│   │   ├── login/page.tsx   # Login
│   │   └── dashboard/page.tsx # Dashboard
│   ├── lib/
│   │   ├── api.ts           # API client
│   │   └── store.ts         # Zustand store
│   ├── package.json
│   └── Dockerfile
├── scripts/
│   └── deploy.sh            # Deployment script
├── GCP_SETUP_PROMPT.md      # GCP setup instructions
├── .env.example
└── README.md
```

## 📄 API Endpoints

### Authentication
- `POST /api/token` - Login
- `POST /api/register` - Register
- `GET /api/me` - Get current user

### Projects
- `GET /api/projects` - List projects
- `POST /api/projects` - Create project
- `GET /api/projects/{id}` - Get project
- `DELETE /api/projects/{id}` - Delete project

### Analysis
- `POST /api/analyze` - Start analysis
- `GET /api/analyses/{id}` - Get analysis result
- `POST /api/analyses/{id}/share` - Create share link

### Content
- `POST /api/content/generate` - Generate content
- `GET /api/content/{id}` - Get generated content

### Chat
- `POST /api/chat` - Chat with AI assistant

### Admin
- `GET /api/admin/stats` - Dashboard stats
- `GET /api/admin/users` - List users
- `PUT /api/admin/users/{id}` - Update user

## 🙏 Credits

- **AI**: Google Gemini & Imagen
- **Icons**: Lucide React
- **UI**: shadcn/ui, Tailwind CSS
- **Charts**: Recharts

## 📞 Support

For questions or issues, contact the development team.

---

Made with 💜 by Grinners Team
