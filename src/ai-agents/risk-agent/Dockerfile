# Risk Assessment Agent Dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY ../requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared models and utilities
COPY shared/ ./shared/

# Copy risk agent source code
COPY risk-agent/src/ ./src/

# Create non-root user for security
RUN groupadd -r riskagent && useradd -r -g riskagent riskagent
RUN chown -R riskagent:riskagent /app
USER riskagent

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8001/health || exit 1

# Expose ports
EXPOSE 8001 9090

# Set environment variables
ENV PYTHONPATH=/app
ENV PORT=8001
ENV METRICS_PORT=9090

# Run the application
CMD ["python", "-m", "src.main"]