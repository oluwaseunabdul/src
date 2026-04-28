"""
FastAPI main application entry point.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.db.session import init_db, close_db
from app.api.v1 import api_router

# Configure logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Application lifespan manager for startup/shutdown events."""
    # Startup
    logger.info("Starting Publish or Perish API...")
    await init_db()
    logger.info("Database initialized")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Publish or Perish API...")
    await close_db()
    logger.info("Database connections closed")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## Publish or Perish - Academic Discovery & Trend-Scoping Platform

A modern, cloud-native web application for systematic review topic identification and evidence gap mapping.

### Features

- **Multi-source academic search**: OpenAlex, CrossRef, PubMed, Semantic Scholar, arXiv
- **Trend analysis**: Publication velocity, citation impact, concept evolution
- **PICO/PECO Builder**: Cochrane-aligned question formulation
- **Evidence Gap Matrix**: Visual identification of underexplored research areas
- **Protocol exports**: PROSPERO, PRISMA-S, search strategies

### Cochrane Methodology Alignment

This platform implements recommendations from the Cochrane Handbook v2+:
- Topic prioritization (Chapter 2)
- PICO framework (Chapter 3)
- Search strategy (Chapter 4)
- Living systematic reviews (Chapter IV)
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include API router
app.include_router(api_router, prefix="/api/v1")


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "Academic Discovery & Trend-Scoping Platform",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
    }


@app.get("/metrics", tags=["Monitoring"])
async def metrics():
    """
    Prometheus-style metrics endpoint.
    
    In production, integrate with actual Prometheus client.
    """
    return {
        "app_requests_total": 0,
        "app_errors_total": 0,
        "app_latency_seconds": 0.0,
    }


# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "type": type(exc).__name__,
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
