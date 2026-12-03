from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.api_logging_middleware import UniversalAPILoggingMiddleware
from app.core.app_logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger = setup_logging()
    logger.info("Application_startup")
    yield
    logger.info("Application_shutdown")


app = FastAPI(title="Codesa API", lifespan=lifespan)
app.add_middleware(UniversalAPILoggingMiddleware)


@app.get("/health")
def health_check():
    return {"status": "ok"}