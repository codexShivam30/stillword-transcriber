$ErrorActionPreference = 'Stop'

if (-not (Get-Command gcloud -ErrorAction SilentlyContinue)) {
  throw 'Google Cloud CLI is not installed. Install it, sign in, and run this script again.'
}

$projectId = Read-Host 'Google Cloud project ID (with billing enabled)'
if ([string]::IsNullOrWhiteSpace($projectId)) { throw 'A project ID is required.' }

$region = Read-Host 'Region [asia-south1 for Mumbai]'
if ([string]::IsNullOrWhiteSpace($region)) { $region = 'asia-south1' }

gcloud config set project $projectId
if ($LASTEXITCODE -ne 0) { throw 'Could not select the Google Cloud project.' }

gcloud run deploy stillword `
  --source . `
  --region $region `
  --platform managed `
  --allow-unauthenticated `
  --cpu 2 `
  --memory 4Gi `
  --concurrency 1 `
  --max 1 `
  --timeout 3600 `
  --set-env-vars STILLWORD_MAX_UPLOAD_MB=25

if ($LASTEXITCODE -ne 0) { throw 'Cloud Run deployment failed. Read the gcloud output above.' }
