from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, studies, audit, worklist, reports, sharing, integrations, dashboard



app = FastAPI(title="PACS Backend API", version="1.0.0", root_path="/api")

from app.middleware.rate_limiting import setup_rate_limiting
from app.middleware.audit import AuditMiddleware

setup_rate_limiting(app)
app.add_middleware(AuditMiddleware)

@app.on_event("startup")
async def startup_event():
    # Ensure MinIO buckets exist
    try:
        from minio import Minio
        from app.config import settings
        client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_USER,
            secret_key=settings.MINIO_PASSWORD,
            secure=False
        )
        for bucket in ["thumbnails", "exports", "reports"]:
            if not client.bucket_exists(bucket):
                client.make_bucket(bucket)
                print(f"Created MinIO bucket: {bucket}")
    except Exception as e:
        print(f"Failed to initialize MinIO buckets: {e}")

# Setup CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://localhost"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Welcome to the PACS Backend API"}

app.include_router(auth.router)
app.include_router(studies.router)
app.include_router(audit.router)
app.include_router(worklist.router)
app.include_router(reports.router)
app.include_router(sharing.router)
app.include_router(integrations.router)
app.include_router(dashboard.router)




    
@app.get("/health")
async def health_check():
    return {"status": "ok"}
