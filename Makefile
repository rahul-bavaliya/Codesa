# ==============================================================================
# Codesa FastAPI + PostgreSQL Makefile
# Manages environment loading (.env), PostgreSQL Docker Compose lifecycle,
# database session/transaction control, and FastAPI server startup across
# dev, uat, and prod environments.
#
# Note: Recipe lines under every target MUST start with a real TAB character.
# ==============================================================================

# Mark targets that do not produce output files as .PHONY so Make always runs them
.PHONY: help db-up db-down db-pause db-unpause db-stop-tx db-logs db-psql _ensure-db stop dev uat prod _run-dev _run-server

# Default environment file; can be overridden on the CLI (e.g., ENV_FILE=.env.dev)
ENV_FILE ?= .env

# FastAPI application entrypoint (<module>:<FastAPI_instance>)
APP_MODULE ?= main:app

# Default bind host and port for FastAPI (overridden if set in ENV_FILE or CLI)
HOST ?= 0.0.0.0
PORT ?= 8000

# Display available Make targets and a brief summary of what each one does
help:
	@echo "Available targets:"
	@echo "  make db-up       - Start PostgreSQL container and wait until healthy"
	@echo "  make db-down     - Stop and remove PostgreSQL container (keeps volume)"
	@echo "  make db-pause    - Pause PostgreSQL container (freezes DB execution)"
	@echo "  make db-unpause  - Unpause PostgreSQL container"
	@echo "  make db-stop-tx  - Cancel/terminate active DB sessions & transactions"
	@echo "  make db-logs     - Stream PostgreSQL container logs"
	@echo "  make db-psql     - Open psql shell inside PostgreSQL container"
	@echo "  make stop        - Stop running FastAPI server processes"
	@echo "  make dev         - Ensure DB is running/healthy, then start FastAPI (dev)"
	@echo "  make uat         - Ensure DB is running/healthy, then start FastAPI (uat)"
	@echo "  make prod        - Ensure DB is running/healthy, then start FastAPI (prod)"

# ------------------------------------------------------------------------------
# PostgreSQL & Transaction Control Targets
# Each recipe sources $(ENV_FILE) in a subshell so Docker Compose and psql
# receive variables such as POSTGRES_USER, POSTGRES_DB, and POSTGRES_PORT.
# ------------------------------------------------------------------------------

# Start the postgres service in detached mode and block until its healthcheck passes
db-up:
	@set -a && [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)" && set +a && \
	docker compose --env-file "$(ENV_FILE)" up -d --wait

# Stop and remove containers/network while preserving named volumes (e.g., codesa_pgdata)
db-down:
	@set -a && [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)" && set +a && \
	docker compose --env-file "$(ENV_FILE)" down

# Freeze/pause the PostgreSQL container cgroups without stopping or removing it
db-pause:
	@set -a && [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)" && set +a && \
	docker compose --env-file "$(ENV_FILE)" pause postgres

# Resume a paused PostgreSQL container
db-unpause:
	@set -a && [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)" && set +a && \
	docker compose --env-file "$(ENV_FILE)" unpause postgres

# Terminate active client backends/transactions on POSTGRES_DB (skips own session & system backends)
db-stop-tx:
	@set -a && [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)" && set +a && \
	echo "Terminating active database transactions on $${POSTGRES_DB:-postgres}..." && \
	docker compose --env-file "$(ENV_FILE)" exec -T postgres psql -U "$${POSTGRES_USER:-postgres}" -d postgres -c \
		"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$${POSTGRES_DB:-postgres}' AND pid <> pg_backend_pid() AND backend_type = 'client backend';"

# Follow live logs from the PostgreSQL container
db-logs:
	@set -a && [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)" && set +a && \
	docker compose --env-file "$(ENV_FILE)" logs -f postgres

# Open an interactive psql session inside the PostgreSQL container using .env credentials
db-psql:
	@set -a && [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)" && set +a && \
	docker compose --env-file "$(ENV_FILE)" exec postgres psql -U "$${POSTGRES_USER:-postgres}" -d "$${POSTGRES_DB:-postgres}"

# Internal guard target: inspects container status & health, unpauses if paused,
# or brings the DB up and waits for health before starting FastAPI
_ensure-db:
	@set -a && [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)" && set +a && \
	CID=$$(docker compose --env-file "$(ENV_FILE)" ps -q postgres 2>/dev/null || true) && \
	STATUS="missing" && \
	HEALTH="none" && \
	if [ -n "$$CID" ]; then \
		STATUS=$$(docker inspect -f '{{.State.Status}}' "$$CID" 2>/dev/null || echo "missing"); \
		HEALTH=$$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$$CID" 2>/dev/null || echo "none"); \
	fi && \
	if [ "$$STATUS" = "paused" ]; then \
		echo "PostgreSQL container is paused. Unpausing..." && \
		docker compose --env-file "$(ENV_FILE)" unpause postgres && \
		docker compose --env-file "$(ENV_FILE)" up -d --wait; \
	elif [ "$$STATUS" = "running" ] && { [ "$$HEALTH" = "healthy" ] || [ "$$HEALTH" = "none" ]; }; then \
		echo "PostgreSQL is already running and healthy (container: $$CID)."; \
	else \
		echo "PostgreSQL not ready (status=$$STATUS, health=$$HEALTH). Starting via Docker Compose..." && \
		docker compose --env-file "$(ENV_FILE)" up -d --wait; \
	fi

# Stop running FastAPI / uvicorn server processes listening on the target port
stop:
	@set -a && [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)" && set +a && \
	echo "Stopping FastAPI server on port $${PORT:-$(PORT)}..." && \
	pkill -f "fastapi (dev|run).*--port $${PORT:-$(PORT)}" 2>/dev/null || \
	pkill -f "uvicorn.*--port $${PORT:-$(PORT)}" 2>/dev/null || \
	echo "No running FastAPI server found on port $${PORT:-$(PORT)}."

# ------------------------------------------------------------------------------
# FastAPI Environment Targets (dev | uat | prod)
# Each target ensures the database is ready via _ensure-db first, then runs
# FastAPI with environment-appropriate flags and worker counts.
# ------------------------------------------------------------------------------

# Development mode: ensures DB is healthy, then launches FastAPI dev server with reload
dev:
	@$(MAKE) _ensure-db ENV_FILE="$(ENV_FILE)" APP_ENV="$${APP_ENV:-dev}"
	@$(MAKE) _run-dev ENV_FILE="$(ENV_FILE)" APP_ENV="$${APP_ENV:-dev}"

# Internal helper for dev mode using `uv run fastapi dev`
_run-dev:
	@set -a && [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)" && set +a && \
	APP_ENV="$${APP_ENV:-dev}" uv run fastapi dev --host "$${HOST:-$(HOST)}" --port "$${PORT:-$(PORT)}"

# UAT mode: ensures DB is healthy, then launches FastAPI production runner (default 2 workers)
uat:
	@$(MAKE) _ensure-db ENV_FILE="$(ENV_FILE)" APP_ENV="$${APP_ENV:-uat}"
	@$(MAKE) _run-server ENV_FILE="$(ENV_FILE)" APP_ENV="$${APP_ENV:-uat}" WORKERS="$${WORKERS:-2}"

# Production mode: ensures DB is healthy, then launches FastAPI production runner (default 4 workers)
prod:
	@$(MAKE) _ensure-db ENV_FILE="$(ENV_FILE)" APP_ENV="$${APP_ENV:-prod}"
	@$(MAKE) _run-server ENV_FILE="$(ENV_FILE)" APP_ENV="$${APP_ENV:-prod}" WORKERS="$${WORKERS:-4}"

# Internal shared runner for uat and prod using `uv run fastapi run`
_run-server:
	@set -a && [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)" && set +a && \
	APP_ENV="$${APP_ENV:-prod}" uv run fastapi run "$${APP_MODULE:-$(APP_MODULE)}" --host "$${HOST:-$(HOST)}" --port "$${PORT:-$(PORT)}" --workers "$${WORKERS:-2}"