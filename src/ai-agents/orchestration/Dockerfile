# AI Agent Orchestration Service Dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY ../requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared models and utilities
COPY shared/ ./shared/

# Copy orchestration service source code
COPY orchestration/src/ ./src/

# Create non-root user for security
RUN groupadd -r orchestrator && useradd -r -g orchestrator orchestrator
RUN chown -R orchestrator:orchestrator /app
USER orchestrator

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8004/health || exit 1

# Expose ports
EXPOSE 8004 9090

# Set environment variables
ENV PYTHONPATH=/app
ENV PORT=8004
ENV METRICS_PORT=9090

# Run the application
CMD ["python", "-m", "src.main"]