from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config.config import get_settings
from app.core.logging.api_logging_middleware import UniversalAPILoggingMiddleware
from app.core.logging.app_logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger = setup_logging()
    logger.bind(
        app_name=settings.app_name,
        app_env=settings.app_env,
        app_version=settings.app_version,
    ).info("application_startup")
    yield
    logger.info("application_shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
        redirect_slashes=True
    )
    app.add_middleware(UniversalAPILoggingMiddleware)
    app.include_router(api_router, prefix=settings.api_v1_prefix)
    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app

app = create_app()