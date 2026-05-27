"""
FastAPI Application - AI Prescription Error Detection System
Ứng dụng AI real-time phát hiện sai sót trong kê đơn.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base, SessionLocal
from .routers import auth, drugs, patients, prescriptions
from .seed_data import seed_database

# Tạo tất cả tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Prescription Error Detection",
    description="Hệ thống AI phát hiện sai sót trong kê đơn thuốc real-time",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS cho frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router)
app.include_router(drugs.router)
app.include_router(patients.router)
app.include_router(prescriptions.router)


@app.on_event("startup")
def on_startup():
    """Khởi tạo dữ liệu mẫu khi ứng dụng chạy lần đầu."""
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


@app.get("/")
def root():
    return {
        "message": "🏥 AI Prescription Error Detection System",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "running"
    }


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "prescription-ai-backend"}
