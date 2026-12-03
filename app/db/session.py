# app/db/session.py
import time
import uuid

import structlog
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config.config import get_settings

db_logger = structlog.get_logger("codesa.db")
settings = get_settings()


def _attach_db_listeners(engine, session_factory: sessionmaker) -> None:
    """Log every transaction start, commit, rollback, and query safely."""

    @event.listens_for(session_factory, "after_begin")
    def on_after_begin(session: Session, transaction, connection) -> None:
        tx_id = session.info.get("tx_id") or str(uuid.uuid4())
        session.info["tx_id"] = tx_id
        db_logger.info("db_transaction_started", tx_id=tx_id)

    @event.listens_for(session_factory, "after_commit")
    def on_after_commit(session: Session) -> None:
        tx_id = session.info.pop("tx_id", None)
        db_logger.info("db_transaction_committed", tx_id=tx_id)

    @event.listens_for(session_factory, "after_rollback")
    def on_after_rollback(session: Session) -> None:
        tx_id = session.info.pop("tx_id", None)
        db_logger.warning("db_transaction_rolled_back", tx_id=tx_id)

    @event.listens_for(engine, "before_cursor_execute")
    def on_before_cursor_execute(
        conn, cursor, statement, parameters, context, executemany
    ) -> None:
        conn.info["query_start"] = time.perf_counter()
        if settings.log_sql_statements:
            param_count = (
                len(parameters) if isinstance(parameters, (list, tuple, dict)) else 0
            )
            db_logger.debug(
                "db_query_started",
                statement=" ".join(statement.split()),
                param_count=param_count,
                executemany=executemany,
            )

    @event.listens_for(engine, "after_cursor_execute")
    def on_after_cursor_execute(
        conn, cursor, statement, parameters, context, executemany
    ) -> None:
        start = conn.info.pop("query_start", None)
        duration_ms = round((time.perf_counter() - start) * 1000, 2) if start else None
        if settings.log_sql_statements or (
            duration_ms is not None and duration_ms >= 500
        ):
            db_logger.info(
                "db_query_completed",
                duration_ms=duration_ms,
                rowcount=cursor.rowcount,
                slow_query=bool(duration_ms is not None and duration_ms >= 500),
            )


engine = create_engine(
    settings.database_url or "postgresql+psycopg://localhost:5432/postgres",
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_timeout=settings.db_pool_timeout,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
_attach_db_listeners(engine, SessionLocal)