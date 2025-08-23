# Fraud Detection Agent Dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies including ML libraries
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    libgomp1 \
    libatlas-base-dev \
    liblapack-dev \
    gfortran \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY ../requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared models and utilities
COPY shared/ ./shared/

# Copy fraud agent source code
COPY fraud-agent/src/ ./src/

# Create non-root user for security
RUN groupadd -r fraudagent && useradd -r -g fraudagent fraudagent
RUN chown -R fraudagent:fraudagent /app
USER fraudagent

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8002/health || exit 1

# Expose ports
EXPOSE 8002 9090

# Set environment variables
ENV PYTHONPATH=/app
ENV PORT=8002
ENV METRICS_PORT=9090

# Run the application
CMD ["python", "-m", "src.main"]