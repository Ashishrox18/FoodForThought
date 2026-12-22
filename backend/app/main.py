"""FastAPI entry point for Swiggy Campus Circles."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any, cast

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app import models as _models  # noqa: F401
from app.api.routes.campus import router as campus_router
from app.core.config import get_settings
from app.core.errors import (
    AppError,
    app_error_handler,
    generic_error_handler,
    validation_error_handler,
)
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.services.seed_data import seed_initial_catalog

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")


def bootstrap_campus_db() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_initial_catalog(db)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    bootstrap_campus_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Swiggy Campus Circles: Demand Coordination, Swiggy MCP, Groq AI & Custom ML",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[o.rstrip("/") for o in settings.cors_origin_list],
        allow_origin_regex=r"^https://food-for-thought[a-z0-9-]*\.vercel\.app$",
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )
    application.add_exception_handler(AppError, cast(Any, app_error_handler))
    application.add_exception_handler(RequestValidationError, cast(Any, validation_error_handler))
    application.add_exception_handler(Exception, generic_error_handler)
    application.include_router(campus_router, prefix="/api")

    @application.get("/", tags=["health"])
    @application.get("/api", tags=["health"])
    def root_status() -> dict[str, str]:
        return {
            "status": "ok",
            "service": settings.app_name,
            "version": settings.app_version,
            "health": "/api/health",
            "docs": "/docs",
        }

    return application


app = create_app()
