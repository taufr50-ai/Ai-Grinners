# 🚀 Google Cloud Console Setup Prompt

## Copy and paste this in Google Cloud Shell:

```bash
# ============================================
# GRINNERS AI FOR MARKETERS - GCP SETUP
# Run this in Google Cloud Shell
# ============================================

# Set your project ID
export PROJECT_ID="your-project-id"
gcloud config set project $PROJECT_ID

# Enable all required APIs
echo "🔧 Enabling APIs..."
gcloud services enable \
    aiplatform.googleapis.com \
    generativelanguage.googleapis.com \
    run.googleapis.com \
    cloudbuild.googleapis.com \
    secretmanager.googleapis.com \
    sqladmin.googleapis.com \
    compute.googleapis.com \
    storage.googleapis.com \
    cloudresourcemanager.googleapis.com \
    iam.googleapis.com \
    artifactregistry.googleapis.com

echo "✅ APIs enabled!"

# Create Cloud SQL PostgreSQL instance
echo "🗄️ Creating Cloud SQL instance..."
gcloud sql instances create grinners-db \
    --database-version=POSTGRES_15 \
    --tier=db-f1-micro \
    --region=europe-west1 \
    --storage-type=SSD \
    --storage-size=10GB \
    --availability-type=zonal

# Create database
gcloud sql databases create grinnersai --instance=grinners-db

# Set database password
gcloud sql users set-password postgres \
    --instance=grinners-db \
    --password="GrinnersAI2025!"

echo "✅ Database created!"

# Create secrets
echo "🔐 Creating secrets..."
openssl rand -hex 32 | gcloud secrets create grinners-secret-key --data-file=-
echo -n "postgresql://postgres:GrinnersAI2025!@/grinnersai?host=/cloudsql/$PROJECT_ID:europe-west1:grinners-db" | gcloud secrets create grinners-db-url --data-file=-

echo "✅ Secrets created!"

# Create Artifact Registry repository
echo "📦 Creating Artifact Registry..."
gcloud artifacts repositories create grinners-repo \
    --repository-format=docker \
    --location=europe-west1 \
    --description="Grinners AI Docker images"

echo "✅ Artifact Registry created!"

# Grant permissions
echo "🔑 Setting up permissions..."
PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format='value(projectNumber)')

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
    --role="roles/aiplatform.user"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
    --role="roles/cloudsql.client"

echo "✅ Permissions set!"

# Create storage bucket for uploads
echo "📁 Creating storage bucket..."
gsutil mb -l europe-west1 gs://$PROJECT_ID-grinners-uploads

echo "
============================================
🎉 SETUP COMPLETE!
============================================

Your resources:
- Project: $PROJECT_ID
- Database: grinners-db (PostgreSQL 15)
- Region: europe-west1
- Artifact Registry: grinners-repo

Next steps:
1. Get your Gemini API key from Vertex AI
2. Deploy the backend and frontend
3. Access your dashboard!

============================================
"
```

## Manual Steps in Console:

### 1. Enable Vertex AI
1. Go to: https://console.cloud.google.com/vertex-ai
2. Click "Enable Vertex AI API"
3. Enable "Generative AI on Vertex AI"

### 2. Get API Key (Optional - for direct API calls)
1. Go to: https://console.cloud.google.com/apis/credentials
2. Create API Key
3. Restrict to Vertex AI APIs

### 3. Check Quotas
1. Go to: https://console.cloud.google.com/iam-admin/quotas
2. Search for "Generative Language API"
3. Request increase if needed (for high volume)

## Estimated Monthly Cost with $1000 Credits:

| Service | Usage | Cost |
|---------|-------|------|
| Gemini 3 Flash | ~500K requests | ~$150 |
| Imagen 4 | ~2000 images | ~$80 |
| Cloud Run | 2 services | ~$50 |
| Cloud SQL | 1 instance | ~$30 |
| Storage | 10GB | ~$5 |
| **Total** | | **~$315/month** |

You have ~3 months of runway with $1000 credits! 🎉
