"""
FastAPI application factory.

Creates the main app and includes all route modules.
"""

from __future__ import annotations

from fastapi import FastAPI

from .maintenance_routes import maintenance_router
from .routes import router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Warframe Build Optimiser API",
        description="API for optimising weapon mod loadouts in Warframe.",
        version="0.1.0",
    )

    app.include_router(router, prefix="/api")
    app.include_router(maintenance_router, prefix="/api")

    @app.get("/health")
    def health_check() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
