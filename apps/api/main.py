"""
ForgeMind AI — FastAPI application entry point.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.routers import core, snapshots, builder, bench
from app.core.dispatch import recover
from app.routers import auth, projects, engineering, agents

app = FastAPI(
    title=settings.PRODUCT_NAME,
    description=settings.PRODUCT_TAGLINE,
    version="0.1.0-alpha",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(bench.router, prefix="/api")
app.include_router(builder.router, prefix="/api")
app.include_router(snapshots.router, prefix="/api")
app.include_router(core.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(projects.router, prefix="/api")
app.include_router(engineering.router, prefix="/api")
app.include_router(agents.router, prefix="/api")


@app.on_event("startup")
def startup():
    init_db()
    recover()


@app.get("/api/health")
def health():
    from app.domain_registry import get_working_domains
    return {
        "status": "ok",
        "product": settings.PRODUCT_NAME,
        "version": "0.1.0-alpha",
        "working_domains": get_working_domains(),
    }


@app.get("/api/version")
def version():
    return {"version": "0.1.0-alpha", "product": settings.PRODUCT_NAME}
