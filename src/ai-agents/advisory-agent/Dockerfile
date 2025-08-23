# Financial Advisory Agent Dockerfile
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

# Copy advisory agent source code
COPY advisory-agent/src/ ./src/

# Create non-root user for security
RUN groupadd -r advisorygent && useradd -r -g advisorygent advisorygent
RUN chown -R advisorygent:advisorygent /app
USER advisorygent

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8003/health || exit 1

# Expose ports
EXPOSE 8003 9090

# Set environment variables
ENV PYTHONPATH=/app
ENV PORT=8003
ENV METRICS_PORT=9090

# Run the application
CMD ["python", "-m", "src.main"]