#!/bin/bash

# ============================================
# GRINNERS AI - Full Deploy Script
# ============================================
# Run this script to deploy both backend and frontend to GCP

set -e

echo "🚀 Grinners AI Deployment Script"
echo "=================================="

# Check if PROJECT_ID is set
if [ -z "$PROJECT_ID" ]; then
    echo "❌ PROJECT_ID is not set. Please run:"
    echo "   export PROJECT_ID=your-project-id"
    exit 1
fi

echo "📦 Project: $PROJECT_ID"
echo ""

# Set region
REGION="europe-west1"
BACKEND_IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/grinners-repo/backend:latest"
FRONTEND_IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/grinners-repo/frontend:latest"

# ==================== ENABLE APIS ====================
echo "🔧 Step 1: Enabling APIs..."
gcloud services enable \
    aiplatform.googleapis.com \
    generativelanguage.googleapis.com \
    run.googleapis.com \
    cloudbuild.googleapis.com \
    secretmanager.googleapis.com \
    sqladmin.googleapis.com \
    compute.googleapis.com \
    storage.googleapis.com \
    artifactregistry.googleapis.com \
    --project=$PROJECT_ID

echo "✅ APIs enabled!"

# ==================== CREATE ARTIFACT REGISTRY ====================
echo "📦 Step 2: Creating Artifact Registry..."
gcloud artifacts repositories create grinners-repo \
    --repository-format=docker \
    --location=$REGION \
    --description="Grinners AI Docker images" \
    --project=$PROJECT_ID 2>/dev/null || echo "Repository already exists"

# Configure Docker auth
gcloud auth configure-docker $REGION-docker.pkg.dev --quiet

echo "✅ Artifact Registry ready!"

# ==================== CREATE CLOUD SQL ====================
echo "🗄️ Step 3: Creating Cloud SQL instance..."
gcloud sql instances describe grinners-db --project=$PROJECT_ID 2>/dev/null || \
gcloud sql instances create grinners-db \
    --database-version=POSTGRES_15 \
    --tier=db-f1-micro \
    --region=$REGION \
    --storage-type=SSD \
    --storage-size=10GB \
    --availability-type=zonal \
    --project=$PROJECT_ID

# Create database
gcloud sql databases create grinnersai --instance=grinners-db --project=$PROJECT_ID 2>/dev/null || echo "Database exists"

# Set password
gcloud sql users set-password postgres \
    --instance=grinners-db \
    --password="GrinnersAI2025!" \
    --project=$PROJECT_ID

echo "✅ Cloud SQL ready!"

# ==================== CREATE SECRETS ====================
echo "🔐 Step 4: Creating secrets..."

# Generate secret key
SECRET_KEY=$(openssl rand -hex 32)

# Create secrets (ignore if exists)
echo -n "$SECRET_KEY" | gcloud secrets create grinners-secret-key --data-file=- --project=$PROJECT_ID 2>/dev/null || \
echo -n "$SECRET_KEY" | gcloud secrets versions add grinners-secret-key --data-file=- --project=$PROJECT_ID

# Database URL
DB_URL="postgresql://postgres:GrinnersAI2025!@/grinnersai?host=/cloudsql/$PROJECT_ID:$REGION:grinners-db"
echo -n "$DB_URL" | gcloud secrets create grinners-db-url --data-file=- --project=$PROJECT_ID 2>/dev/null || \
echo -n "$DB_URL" | gcloud secrets versions add grinners-db-url --data-file=- --project=$PROJECT_ID

echo "✅ Secrets created!"

# ==================== BUILD BACKEND ====================
echo "🔨 Step 5: Building Backend..."
cd backend
docker build -t $BACKEND_IMAGE .
docker push $BACKEND_IMAGE
cd ..

echo "✅ Backend image pushed!"

# ==================== BUILD FRONTEND ====================
echo "🔨 Step 6: Building Frontend..."
cd frontend
docker build -t $FRONTEND_IMAGE .
docker push $FRONTEND_IMAGE
cd ..

echo "✅ Frontend image pushed!"

# ==================== DEPLOY BACKEND ====================
echo "🚀 Step 7: Deploying Backend to Cloud Run..."
gcloud run deploy grinners-backend \
    --image=$BACKEND_IMAGE \
    --platform=managed \
    --region=$REGION \
    --allow-unauthenticated \
    --set-env-vars="ENVIRONMENT=production,GCP_PROJECT=$PROJECT_ID,GCP_LOCATION=$REGION,GEMINI_MODEL=gemini-2.5-flash" \
    --set-secrets="SECRET_KEY=grinners-secret-key:latest,DATABASE_URL=grinners-db-url:latest" \
    --add-cloudsql-instances=$PROJECT_ID:$REGION:grinners-db \
    --memory=1Gi \
    --cpu=1 \
    --min-instances=0 \
    --max-instances=10 \
    --project=$PROJECT_ID

BACKEND_URL=$(gcloud run services describe grinners-backend --region=$REGION --project=$PROJECT_ID --format='value(status.url)')
echo "✅ Backend deployed: $BACKEND_URL"

# ==================== DEPLOY FRONTEND ====================
echo "🚀 Step 8: Deploying Frontend to Cloud Run..."
gcloud run deploy grinners-frontend \
    --image=$FRONTEND_IMAGE \
    --platform=managed \
    --region=$REGION \
    --allow-unauthenticated \
    --set-env-vars="NEXT_PUBLIC_API_URL=$BACKEND_URL" \
    --memory=512Mi \
    --cpu=1 \
    --min-instances=0 \
    --max-instances=10 \
    --project=$PROJECT_ID

FRONTEND_URL=$(gcloud run services describe grinners-frontend --region=$REGION --project=$PROJECT_ID --format='value(status.url)')
echo "✅ Frontend deployed: $FRONTEND_URL"

# ==================== UPDATE CORS ====================
echo "🔧 Step 9: Updating CORS settings..."
gcloud run services update grinners-backend \
    --region=$REGION \
    --update-env-vars="ALLOWED_ORIGINS=$FRONTEND_URL,http://localhost:3000" \
    --project=$PROJECT_ID

echo ""
echo "============================================"
echo "🎉 DEPLOYMENT COMPLETE!"
echo "============================================"
echo ""
echo "📱 Frontend URL: $FRONTEND_URL"
echo "🔧 Backend URL: $BACKEND_URL"
echo ""
echo "🔑 Admin Login:"
echo "   Email: 3ayoty@grinners.ai"
echo "   Password: AliTia20"
echo ""
echo "💡 Next steps:"
echo "   1. Get your Gemini API key from Google AI Studio"
echo "   2. Update the backend with the API key:"
echo "      gcloud run services update grinners-backend --region=$REGION --set-env-vars='GEMINI_API_KEY=your-key'"
echo ""
echo "============================================"
