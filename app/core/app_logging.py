from datetime import datetime, timedelta
import logging
import os
from pathlib import Path
import re
from typing import Any

import structlog

SENSITIVE_KEYS = {
    "password",
    "passwd",
    "secret",
    "secret_key",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
    "cookie",
    "set-cookie",
    "api_key",
    "apikey",
    "x-api-key",
    "ssn",
    "social_security_number",
    "credit_card",
    "card_number",
    "cvv",
    "pin",
    "database_url",
    "async_database_url",
}

BEARER_PATTERN = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9\-._~+/]+=*")
DB_URL_CREDS_PATTERN = re.compile(
    r"(postgres(?:ql)?(?:\+[a-zA-Z0-9_]+)?://[^:\s/]+:)([^@\s/]+)(@)"
)


def _redact_value(value: Any, key_hint: str = "") -> Any:
    """Recursively mask sensitive fields, tokens, and credentials."""
    if key_hint.lower() in SENSITIVE_KEYS:
        return "[REDACTED]"

    if isinstance(value, dict):
        return {k: _redact_value(v, str(k)) for k, v in value.items()}

    if isinstance(value, list):
        return [_redact_value(item, key_hint) for item in value]

    if isinstance(value, tuple):
        return tuple(_redact_value(item, key_hint) for item in value)

    if isinstance(value, str):
        redacted = BEARER_PATTERN.sub(r"\1[REDACTED]", value)
        redacted = DB_URL_CREDS_PATTERN.sub(r"\1[REDACTED]\3", redacted)
        return redacted

    return value


def redact_sensitive_data(
    logger: Any, method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    """Structlog processor that redacts sensitive values across every log event."""
    return _redact_value(event_dict)


class DailyFileHandler(logging.FileHandler):
    """Writes to a date-stamped file per day and switches automatically on date change."""

    def __init__(
        self,
        log_dir: Path,
        app_name: str,
        app_env: str,
        retention_days: int = 30,
        encoding: str = "utf-8",
    ) -> None:
        self.log_dir = log_dir
        self.app_name = app_name
        self.app_env = app_env
        self.retention_days = retention_days
        self.current_date = datetime.now().astimezone().strftime("%Y-%m-%d")

        self.log_dir.mkdir(parents=True, exist_ok=True)
        initial_path = self._build_log_path(self.current_date)
        super().__init__(filename=initial_path, mode="a", encoding=encoding, delay=False)
        self._cleanup_old_logs()

    def _build_log_path(self, date_str: str) -> str:
        return str(self.log_dir / f"{self.app_name}-{self.app_env}-{date_str}.log")

    def _cleanup_old_logs(self) -> None:
        if self.retention_days <= 0:
            return
        cutoff = datetime.now().astimezone() - timedelta(days=self.retention_days)
        for path in self.log_dir.glob(f"{self.app_name}-{self.app_env}-*.log"):
            # Extract YYYY-MM-DD before trailing .log
            stem = path.stem  # e.g. codesa-service-dev-2026-12-03
            date_candidate = stem[-10:]
            try:
                file_date = datetime.strptime(date_candidate, "%Y-%m-%d").replace(
                    tzinfo=datetime.now().astimezone().tzinfo
                )
                if file_date < cutoff:
                    path.unlink(missing_ok=True)
            except ValueError:
                continue

    def _rollover_if_new_day(self) -> None:
        today_str = datetime.now().astimezone().strftime("%Y-%m-%d")
        if today_str != self.current_date:
            self.current_date = today_str
            if self.stream:
                self.stream.close()
                self.stream = None
            self.baseFilename = self._build_log_path(today_str)
            self.stream = self._open()
            self._cleanup_old_logs()

    def emit(self, record: logging.LogRecord) -> None:
        self._rollover_if_new_day()
        super().emit(record)


def setup_logging() -> structlog.stdlib.BoundLogger:
    """Configure universal logging across dev, uat, and prod with daily files and redaction."""
    app_name = os.getenv("APP_NAME", "codesa-service")
    app_env = os.getenv("APP_ENV", "dev").lower()
    log_dir = Path(os.getenv("LOG_DIR", "logs"))
    log_level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    retention_days = int(os.getenv("LOG_RETENTION_DAYS", "30"))

    log_level = getattr(logging, log_level_name, logging.INFO)

    file_handler = DailyFileHandler(
        log_dir=log_dir,
        app_name=app_name,
        app_env=app_env,
        retention_days=retention_days,
    )
    file_handler.setLevel(log_level)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)

    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        redact_sensitive_data,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    renderer: Any
    if app_env == "dev":
        renderer = structlog.dev.ConsoleRenderer()
    else:
        renderer = structlog.processors.JSONRenderer()

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(log_level)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uv_logger = logging.getLogger(logger_name)
        uv_logger.handlers.clear()
        uv_logger.propagate = True

    structlog.configure(
        processors=shared_processors
        + [structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    logger: structlog.stdlib.BoundLogger = structlog.get_logger("codesa")
    logger.bind(app_env=app_env, log_dir=str(log_dir)).info("logging_initialized")
    return logger