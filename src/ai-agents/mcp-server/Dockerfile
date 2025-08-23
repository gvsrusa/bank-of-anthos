# IntelliBank MCP Server Dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY ../requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared models and utilities
COPY shared/ ./shared/

# Copy MCP server source code
COPY mcp-server/src/ ./src/

# Create non-root user for security
RUN groupadd -r mcpuser && useradd -r -g mcpuser mcpuser
RUN chown -R mcpuser:mcpuser /app
USER mcpuser

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8005/health || exit 1

# Expose ports
EXPOSE 8005 9091

# Set environment variables
ENV PYTHONPATH=/app
ENV MCP_PORT=8005
ENV METRICS_PORT=9091

# Run the MCP server
CMD ["python", "-m", "src.mcp_server"]