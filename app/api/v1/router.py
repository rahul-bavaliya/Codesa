# app/api/v1/router.py
from fastapi import APIRouter

from app.api.v1.endpoints import health
from app.api.v1.endpoints import province
from app.api.v1.endpoints import country
from app.api.v1.endpoints import customer

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(province.router)
api_router.include_router(country.router)
api_router.include_router(customer.router)