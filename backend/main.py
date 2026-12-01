from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import Base, SessionLocal, engine
from modules.analytics.routes import router as analytics_router
from modules.assessment_management.routes import router as assessment_router
from modules.auth.routes import router as auth_router
from modules.auth.service import ensure_roles
from modules.document_processing.routes import router as document_router
from modules.learning_engine.routes import router as learning_router
from modules.question_generation.routes import router as question_router
from shared.models import models  # noqa: F401  (register tables)
from shared.utilities.errors import register_error_handlers


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_roles(db)
    yield


app = FastAPI(
    title="EduAdapt API",
    description="AI-Powered Adaptive Learning & Assessment System - Team RuntimeTerror",
    version="1.0.0", lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)
register_error_handlers(app)

for r in (auth_router, document_router, question_router, assessment_router, learning_router, analytics_router):
    app.include_router(r)


@app.get("/api/health", tags=["Health"])
def health():
    return {"status": "ok", "ai_mode": "mock" if settings.GRANITE_MOCK else "ibm-granite"}
