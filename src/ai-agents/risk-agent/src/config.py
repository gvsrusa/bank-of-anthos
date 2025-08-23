"""
Configuration management for Risk Assessment Agent
"""

import os
from typing import Dict, Any


def get_config() -> Dict[str, Any]:
    """Load configuration from environment variables"""
    return {
        # Gemini AI configuration
        "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
        "model_name": os.getenv("GEMINI_MODEL", "gemini-1.5-pro"),
        "temperature": float(os.getenv("GEMINI_TEMPERATURE", "0.1")),
        "max_tokens": int(os.getenv("GEMINI_MAX_TOKENS", "1000")),
        
        # Database configuration
        "database_url": os.getenv("DATABASE_URL", "postgresql://user:pass@localhost/intellibank"),
        "redis_url": os.getenv("REDIS_URL", "redis://localhost:6379"),
        
        # Agent configuration
        "agent_id": os.getenv("AGENT_ID", "risk-agent-001"),
        "agent_type": os.getenv("AGENT_TYPE", "risk_assessment"),
        "version": "1.0.0",
        
        # Security configuration
        "jwt_secret": os.getenv("JWT_SECRET", ""),
        "cors_origins": os.getenv("CORS_ORIGINS", "*").split(","),
        
        # Performance configuration
        "max_concurrent_requests": int(os.getenv("MAX_CONCURRENT_REQUESTS", "10")),
        "request_timeout": int(os.getenv("REQUEST_TIMEOUT", "30")),
        "retry_attempts": int(os.getenv("RETRY_ATTEMPTS", "3")),
        
        # Risk thresholds
        "risk_threshold_low": float(os.getenv("RISK_THRESHOLD_LOW", "25")),
        "risk_threshold_medium": float(os.getenv("RISK_THRESHOLD_MEDIUM", "50")),
        "risk_threshold_high": float(os.getenv("RISK_THRESHOLD_HIGH", "75")),
        
        # Monitoring configuration
        "enable_metrics": os.getenv("ENABLE_METRICS", "true").lower() == "true",
        "enable_tracing": os.getenv("ENABLE_TRACING", "true").lower() == "true",
        "log_level": os.getenv("LOG_LEVEL", "INFO"),
        
        # Cache configuration
        "cache_ttl_seconds": int(os.getenv("CACHE_TTL_SECONDS", "3600")),
        "cache_max_entries": int(os.getenv("CACHE_MAX_ENTRIES", "10000"))
    }


def validate_config(config: Dict[str, Any]) -> bool:
    """Validate configuration parameters"""
    required_fields = [
        "gemini_api_key",
        "database_url", 
        "redis_url",
        "jwt_secret"
    ]
    
    for field in required_fields:
        if not config.get(field):
            raise ValueError(f"Required configuration field missing: {field}")
    
    # Validate numeric ranges
    if not 0 <= config["temperature"] <= 2:
        raise ValueError("Temperature must be between 0 and 2")
    
    if config["max_tokens"] < 1:
        raise ValueError("Max tokens must be positive")
    
    return True