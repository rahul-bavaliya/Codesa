from functools import lru_cache
import os
from pathlib import Path


def _load_dotenv_if_present() -> None:
    env_path = Path(".env")
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'\"")
        os.environ.setdefault(key, value)


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self) -> None:
        _load_dotenv_if_present()
        self.app_name: str = os.getenv("APP_NAME", "codesa-service")
        self.app_env: str = os.getenv("APP_ENV", "dev").lower()
        self.app_version: str = os.getenv("APP_VERSION", "0.1.0")
        self.api_v1_prefix: str = os.getenv("API_V1_PREFIX", "/api/v1")

        self.log_dir: str = os.getenv("LOG_DIR", "logs")
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
        self.log_retention_days: int = int(os.getenv("LOG_RETENTION_DAYS", "30"))
        self.log_sql_statements: bool = (
            os.getenv("LOG_SQL_STATEMENTS", "false").lower() == "true"
        )

        self.database_url: str = os.getenv("DATABASE_URL", "")
        self.db_pool_size: int = int(os.getenv("DB_POOL_SIZE", "10"))
        self.db_max_overflow: int = int(os.getenv("DB_MAX_OVERFLOW", "20"))
        self.db_pool_timeout: int = int(os.getenv("DB_POOL_TIMEOUT", "30"))


        self.photon_base_url: str = os.getenv("PHOTON_BASE_URL", "https://photon.komoot.io").rstrip("/")
        self.photon_timeout_seconds: float = float(os.getenv("PHOTON_TIMEOUT_SECONDS", "5.0"))
        self.photon_default_lat: float | None = float(os.getenv("PHOTON_DEFAULT_LAT", "50.4452"))
        self.photon_default_lon: float | None = float(os.getenv("PHOTON_DEFAULT_LON", "-104.6189"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()