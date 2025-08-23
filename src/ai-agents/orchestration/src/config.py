"""
Configuration management for AI Agent Orchestration Service
"""

import os
from typing import Dict, Any


def get_config() -> Dict[str, Any]:
    """Load configuration from environment variables"""
    return {
        # Gemini AI configuration
        "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
        "model_name": os.getenv("GEMINI_MODEL", "gemini-1.5-pro"),
        "temperature": float(os.getenv("GEMINI_TEMPERATURE", "0.2")),
        "max_tokens": int(os.getenv("GEMINI_MAX_TOKENS", "4000")),
        "context_window": int(os.getenv("GEMINI_CONTEXT_WINDOW", "2000000")),
        
        # Database configuration
        "database_url": os.getenv("DATABASE_URL", "postgresql://user:pass@localhost/intellibank"),
        "redis_url": os.getenv("REDIS_URL", "redis://localhost:6379"),
        
        # Agent configuration
        "agent_id": os.getenv("AGENT_ID", "orchestration-service-001"),
        "agent_type": os.getenv("AGENT_TYPE", "orchestration"),
        "version": "1.0.0",
        
        # Security configuration
        "jwt_secret": os.getenv("JWT_SECRET", ""),
        
        # CrewAI configuration
        "crew_memory_enabled": os.getenv("CREW_MEMORY_ENABLED", "true").lower() == "true",
        "crew_verbose": os.getenv("CREW_VERBOSE", "true").lower() == "true",
        "crew_max_agents": int(os.getenv("CREW_MAX_AGENTS", "10")),
        "crew_execution_timeout": int(os.getenv("CREW_EXECUTION_TIMEOUT", "300")),
        
        # Agent registry configuration
        "agent_discovery_interval": int(os.getenv("AGENT_DISCOVERY_INTERVAL", "30")),
        "agent_health_check_interval": int(os.getenv("AGENT_HEALTH_CHECK_INTERVAL", "60")),
        "max_agent_retries": int(os.getenv("MAX_AGENT_RETRIES", "3")),
        
        # Agent endpoints
        "risk_agent_url": os.getenv("RISK_AGENT_URL", "http://risk-agent:8001"),
        "fraud_agent_url": os.getenv("FRAUD_AGENT_URL", "http://fraud-agent:8002"),
        "advisory_agent_url": os.getenv("ADVISORY_AGENT_URL", "http://advisory-agent:8003"),
        
        # Task management
        "max_concurrent_orchestrations": int(os.getenv("MAX_CONCURRENT_ORCHESTRATIONS", "5")),
        "task_timeout_seconds": int(os.getenv("TASK_TIMEOUT_SECONDS", "600")),
        "result_cache_ttl": int(os.getenv("RESULT_CACHE_TTL", "3600")),
        
        # Collaboration configuration
        "enable_agent_to_agent": os.getenv("ENABLE_AGENT_TO_AGENT", "true").lower() == "true",
        "collaboration_timeout": int(os.getenv("COLLABORATION_TIMEOUT", "120")),
        "max_collaboration_depth": int(os.getenv("MAX_COLLABORATION_DEPTH", "3")),
        
        # Performance configuration
        "async_task_workers": int(os.getenv("ASYNC_TASK_WORKERS", "4")),
        "result_streaming": os.getenv("RESULT_STREAMING", "false").lower() == "true",
        "enable_caching": os.getenv("ENABLE_CACHING", "true").lower() == "true",
        
        # Monitoring configuration
        "enable_metrics": os.getenv("ENABLE_METRICS", "true").lower() == "true",
        "enable_tracing": os.getenv("ENABLE_TRACING", "true").lower() == "true",
        "log_level": os.getenv("LOG_LEVEL", "INFO"),
        
        # Server configuration
        "port": int(os.getenv("PORT", "8004")),
        "metrics_port": int(os.getenv("METRICS_PORT", "9090")),
        "host": os.getenv("HOST", "0.0.0.0")
    }


def validate_config(config: Dict[str, Any]) -> bool:
    """Validate orchestration service configuration"""
    required_fields = [
        "gemini_api_key",
        "database_url",
        "redis_url",
        "jwt_secret"
    ]
    
    for field in required_fields:
        if not config.get(field):
            raise ValueError(f"Required configuration field missing: {field}")
    
    # Validate temperature
    if not 0 <= config["temperature"] <= 2:
        raise ValueError("Temperature must be between 0 and 2")
    
    # Validate concurrency limits
    if config["max_concurrent_orchestrations"] < 1:
        raise ValueError("max_concurrent_orchestrations must be at least 1")
    
    if config["crew_max_agents"] < 1:
        raise ValueError("crew_max_agents must be at least 1")
    
    # Validate timeouts
    if config["task_timeout_seconds"] < 30:
        raise ValueError("task_timeout_seconds must be at least 30")
    
    if config["crew_execution_timeout"] < 60:
        raise ValueError("crew_execution_timeout must be at least 60")
    
    return True