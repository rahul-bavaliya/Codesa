# app/db/models/__init__.py
from app.db.models.country import Country
from app.db.models.province import Province
from app.db.models.customer import Customer

__all__ = ["Country", "Province", "Customer"]