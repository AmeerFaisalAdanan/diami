# Multi-stage build to minimize final image size
FROM python:3.12-alpine AS builder

WORKDIR /app

# Install build dependencies
RUN apk add --no-cache gcc musl-dev

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Final stage: minimal runtime image
FROM python:3.12-alpine

WORKDIR /app

# Create data directory
RUN mkdir -p /app/data

# Copy Python dependencies from builder
COPY --from=builder /root/.local /root/.local

# Copy application files
COPY app.py .
COPY templates/ ./templates/

# Create SSL certs directory
RUN mkdir -p /app/certs

# Set environment variables
ENV PATH=/root/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    DB_PATH=/app/data/diami.db \
    FLASK_ENV=production

# Health check (HTTPS on internal port 443)
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python3 -c "import urllib.request, ssl; ssl._create_default_https_context = ssl._create_unverified_context; urllib.request.urlopen('https://localhost:443/health', timeout=2)" 2>/dev/null || exit 1

# Expose port (443 inside container, mapped to 5000 on host)
EXPOSE 443

# Run application with HTTPS (always)
# Container listens on port 443, docker-compose maps to host port 5000
CMD ["gunicorn", "--bind", "0.0.0.0:443", "--certfile=/app/certs/cert.pem", "--keyfile=/app/certs/key.pem", "--workers", "2", "--timeout", "30", "app:app"]
