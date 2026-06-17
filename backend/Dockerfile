# ---- Stage 1: Builder ----
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install Python dependencies into a custom location
RUN pip install --upgrade pip && \
    pip install --prefix=/install --no-cache-dir -r requirements.txt

# Make packages installed in /install visible to Python
ENV PYTHONPATH=/install/lib/python3.11/site-packages

# Force FastEmbed to use a known cache location
ENV FASTEMBED_CACHE_PATH=/opt/fastembed-cache

# Verify installation
RUN python -c "import fastembed; print('fastembed installed successfully')"

# Download model during build
RUN python -c "from fastembed import TextEmbedding; TextEmbedding(model_name='BAAI/bge-small-en-v1.5')"

# Verify cache contents (optional)
RUN ls -la /opt/fastembed-cache || true


# ---- Stage 2: Runtime ----
FROM python:3.11-slim AS runtime

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages
COPY --from=builder /install /usr/local

# Copy FastEmbed model cache
COPY --from=builder /opt/fastembed-cache /opt/fastembed-cache

# Make cache location available at runtime
ENV FASTEMBED_CACHE_PATH=/opt/fastembed-cache

# Create non-root user
RUN useradd -m -u 1001 appuser

# Create app directories
RUN mkdir -p /app/uploads && \
    chown -R appuser:appuser /app && \
    chown -R appuser:appuser /opt/fastembed-cache

COPY --chown=appuser:appuser app/ ./app/

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health/live || exit 1

CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "2", \
     "--log-level", "info"]
