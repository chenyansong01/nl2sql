# =============================================================================
# M13: NL2SQL Multi-stage Dockerfile
# Supports: base, development, production, init stages
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1: Base - Common dependencies and environment setup
# -----------------------------------------------------------------------------
FROM python:3.11-slim AS base

LABEL maintainer="NL2SQL Team"
LABEL version="1.0.0"
LABEL description="NL2SQL Base Image"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    sqlite3 \
    libsqlite3-dev \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# -----------------------------------------------------------------------------
# Stage 2: Development - Development environment with debugging tools
# -----------------------------------------------------------------------------
FROM base AS development

LABEL stage="development"

ENV ENVIRONMENT=development \
    LOG_LEVEL=DEBUG \
    ENABLE_DEBUG=true

RUN pip install --no-cache-dir \
    debugpy \
    pytest \
    pytest-asyncio \
    pytest-cov \
    httpx \
    watchfiles

RUN apt-get update && apt-get install -y --no-install-recommends \
    vim \
    htop \
    net-tools \
    && rm -rf /var/lib/apt/lists/*

COPY . .

RUN mkdir -p /app/data /app/logs /app/logs/observability \
    && chmod -R 755 /app/data /app/logs

EXPOSE 8000 8501 5678

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["python", "-m", "debugpy", "--listen", "0.0.0.0:5678", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# -----------------------------------------------------------------------------
# Stage 3: Production - Optimized production environment
# -----------------------------------------------------------------------------
FROM base AS production

LABEL stage="production"

ENV ENVIRONMENT=production \
    LOG_LEVEL=INFO \
    ENABLE_DEBUG=false \
    PYTHONOPTIMIZE=2

RUN groupadd -r nl2sql && useradd -r -g nl2sql nl2sql

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

COPY --chown=nl2sql:nl2sql . .

RUN mkdir -p /app/data /app/logs /app/logs/observability \
    && chown -R nl2sql:nl2sql /app/data /app/logs \
    && chmod -R 755 /app/data /app/logs

USER nl2sql

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

# -----------------------------------------------------------------------------
# Stage 4: Init - Data initialization environment
# -----------------------------------------------------------------------------
FROM base AS init

LABEL stage="init"

ENV ENVIRONMENT=init \
    LOG_LEVEL=INFO

COPY . .

RUN mkdir -p /app/data /app/logs /app/logs/observability \
    && chmod -R 755 /app/data /app/logs

RUN python -c "import sys; print(f'Python {sys.version}')" \
    && python -c "import langchain; print(f'LangChain {langchain.__version__}')"

CMD ["python", "scripts/init_data.py"]

# -----------------------------------------------------------------------------
# Stage 5: Frontend - Streamlit frontend service
# -----------------------------------------------------------------------------
FROM base AS frontend

LABEL stage="frontend"

ENV ENVIRONMENT=production \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_HEADLESS=true

COPY . .

RUN mkdir -p /app/logs \
    && chmod -R 755 /app/logs

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

CMD ["python", "-m", "streamlit", "run", "frontend/app.py", "--server.port", "8501", "--server.address", "0.0.0.0"]
