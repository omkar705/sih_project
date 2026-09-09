# ==============================================================================
# Offline-First Bitcoin Investigative Intelligence Platform
# Backend Dockerfile - Authoritative Runtime: Python 3.12
# ==============================================================================

FROM python:3.12-slim

# Security & environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PORT=8001

WORKDIR /app

# Install minimal OS dependencies for psycopg2 and health checks
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY requirements/base.txt requirements/base.txt
COPY requirements/test.txt requirements/test.txt
RUN pip install --no-cache-dir -r requirements/test.txt

# Create non-privileged user for sensitive investigative runtime
RUN groupadd -r appuser && useradd -r -g appuser -d /app -s /sbin/nologin appuser

# Copy application source code, migrations, and tests
COPY app/ /app/app/
COPY tests/ /app/tests/
COPY alembic.ini /app/
COPY alembic/ /app/alembic/
COPY pyproject.toml /app/

# Ensure directories for data and permissions
RUN mkdir -p /app/data/raw /app/data/processed /app/data/generated /app/data/reference \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8001

# Healthcheck to verify FastAPI liveness
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8001/api/v1/health/liveness || exit 1

# Execute backend application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
