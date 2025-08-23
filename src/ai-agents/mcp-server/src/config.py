"""
Configuration for IntelliBank MCP Server
"""

import os
from typing import Dict, Any


def get_mcp_config() -> Dict[str, Any]:
    """Load MCP server configuration from environment variables"""
    return {
        # MCP server configuration
        "server_name": "intellibank-mcp",
        "server_version": "1.0.0",
        "description": "IntelliBank Model Context Protocol Server for AI Agent Integration",
        
        # Database configuration
        "database_url": os.getenv("DATABASE_URL", "postgresql://user:pass@localhost/intellibank"),
        "redis_url": os.getenv("REDIS_URL", "redis://localhost:6379"),
        
        # Authentication configuration
        "jwt_secret": os.getenv("JWT_SECRET", ""),
        "mcp_api_key": os.getenv("MCP_API_KEY", ""),
        "require_auth": os.getenv("MCP_REQUIRE_AUTH", "true").lower() == "true",
        
        # AI agent endpoints
        "risk_agent_url": os.getenv("RISK_AGENT_URL", "http://risk-agent:8001"),
        "fraud_agent_url": os.getenv("FRAUD_AGENT_URL", "http://fraud-agent:8002"),
        "advisory_agent_url": os.getenv("ADVISORY_AGENT_URL", "http://advisory-agent:8003"),
        "orchestration_url": os.getenv("ORCHESTRATION_SERVICE_URL", "http://orchestration-service:8004"),
        
        # Resource configuration
        "max_resource_size": int(os.getenv("MAX_RESOURCE_SIZE", "10485760")),  # 10MB
        "resource_cache_ttl": int(os.getenv("RESOURCE_CACHE_TTL", "3600")),    # 1 hour
        "enable_resource_caching": os.getenv("ENABLE_RESOURCE_CACHING", "true").lower() == "true",
        
        # Tool configuration
        "tool_timeout_seconds": int(os.getenv("TOOL_TIMEOUT_SECONDS", "60")),
        "max_concurrent_tools": int(os.getenv("MAX_CONCURRENT_TOOLS", "10")),
        "enable_dangerous_tools": os.getenv("ENABLE_DANGEROUS_TOOLS", "false").lower() == "true",
        
        # Security configuration
        "allowed_origins": os.getenv("MCP_ALLOWED_ORIGINS", "*").split(","),
        "rate_limit_requests": int(os.getenv("MCP_RATE_LIMIT", "100")),
        "rate_limit_window": int(os.getenv("MCP_RATE_LIMIT_WINDOW", "60")),
        
        # Kubernetes configuration
        "k8s_namespace": os.getenv("KUBERNETES_NAMESPACE", "intellibank"),
        "enable_k8s_tools": os.getenv("ENABLE_K8S_TOOLS", "true").lower() == "true",
        
        # Financial data access levels
        "access_levels": {
            "public": ["account_summary", "transaction_categories"],
            "user": ["account_details", "transaction_history", "balance_info"],
            "advisor": ["financial_analysis", "investment_data", "risk_scores"],
            "admin": ["all_accounts", "system_metrics", "compliance_data"]
        },
        
        # Logging and monitoring
        "log_level": os.getenv("LOG_LEVEL", "INFO"),
        "enable_metrics": os.getenv("ENABLE_METRICS", "true").lower() == "true",
        "metrics_port": int(os.getenv("METRICS_PORT", "9091")),
        
        # Performance configuration
        "connection_pool_size": int(os.getenv("CONNECTION_POOL_SIZE", "20")),
        "query_timeout": int(os.getenv("QUERY_TIMEOUT", "30")),
        "background_task_workers": int(os.getenv("BACKGROUND_TASK_WORKERS", "4"))
    }


def validate_mcp_config(config: Dict[str, Any]) -> bool:
    """Validate MCP server configuration"""
    required_fields = [
        "database_url",
        "redis_url"
    ]
    
    # Only require auth fields if auth is enabled
    if config.get("require_auth", True):
        required_fields.extend(["jwt_secret", "mcp_api_key"])
    
    for field in required_fields:
        if not config.get(field):
            raise ValueError(f"Required MCP configuration field missing: {field}")
    
    # Validate numeric values
    if config["max_resource_size"] < 1024:  # Minimum 1KB
        raise ValueError("max_resource_size must be at least 1024 bytes")
    
    if config["tool_timeout_seconds"] < 5:
        raise ValueError("tool_timeout_seconds must be at least 5")
    
    if config["max_concurrent_tools"] < 1:
        raise ValueError("max_concurrent_tools must be at least 1")
    
    return True