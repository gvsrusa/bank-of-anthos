"""
Configuration management for Fraud Detection Agent
"""

import os
from typing import Dict, Any


def get_config() -> Dict[str, Any]:
    """Load configuration from environment variables"""
    return {
        # Gemini AI configuration
        "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
        "model_name": os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
        "temperature": float(os.getenv("GEMINI_TEMPERATURE", "0.0")),
        "max_tokens": int(os.getenv("GEMINI_MAX_TOKENS", "800")),
        
        # Database configuration
        "database_url": os.getenv("DATABASE_URL", "postgresql://user:pass@localhost/intellibank"),
        "redis_url": os.getenv("REDIS_URL", "redis://localhost:6379"),
        
        # Agent configuration
        "agent_id": os.getenv("AGENT_ID", "fraud-agent-001"),
        "agent_type": os.getenv("AGENT_TYPE", "fraud_detection"),
        "version": "1.0.0",
        
        # Security configuration
        "jwt_secret": os.getenv("JWT_SECRET", ""),
        
        # ML model configuration
        "anomaly_threshold": float(os.getenv("ANOMALY_THRESHOLD", "0.1")),
        "fraud_score_threshold": float(os.getenv("FRAUD_SCORE_THRESHOLD", "70")),
        "model_retrain_interval_hours": int(os.getenv("MODEL_RETRAIN_INTERVAL", "24")),
        "contamination_rate": float(os.getenv("CONTAMINATION_RATE", "0.1")),
        
        # Detection thresholds
        "critical_fraud_threshold": float(os.getenv("CRITICAL_FRAUD_THRESHOLD", "90")),
        "high_fraud_threshold": float(os.getenv("HIGH_FRAUD_THRESHOLD", "75")),
        "medium_fraud_threshold": float(os.getenv("MEDIUM_FRAUD_THRESHOLD", "50")),
        
        # Performance configuration
        "max_concurrent_detections": int(os.getenv("MAX_CONCURRENT_DETECTIONS", "50")),
        "detection_timeout": int(os.getenv("DETECTION_TIMEOUT", "10")),
        "batch_size": int(os.getenv("BATCH_SIZE", "100")),
        
        # Alert configuration
        "auto_block_threshold": float(os.getenv("AUTO_BLOCK_THRESHOLD", "90")),
        "alert_cooldown_minutes": int(os.getenv("ALERT_COOLDOWN_MINUTES", "15")),
        "max_alerts_per_user_hour": int(os.getenv("MAX_ALERTS_PER_USER_HOUR", "5")),
        
        # Pattern matching configuration
        "pattern_similarity_threshold": float(os.getenv("PATTERN_SIMILARITY_THRESHOLD", "0.7")),
        "pattern_cache_ttl": int(os.getenv("PATTERN_CACHE_TTL", "7200")),
        
        # Network analysis configuration
        "network_analysis_enabled": os.getenv("NETWORK_ANALYSIS_ENABLED", "true").lower() == "true",
        "network_risk_threshold": float(os.getenv("NETWORK_RISK_THRESHOLD", "0.5")),
        
        # Monitoring configuration
        "enable_metrics": os.getenv("ENABLE_METRICS", "true").lower() == "true",
        "enable_tracing": os.getenv("ENABLE_TRACING", "true").lower() == "true",
        "log_level": os.getenv("LOG_LEVEL", "INFO"),
        
        # Feature engineering
        "feature_window_days": int(os.getenv("FEATURE_WINDOW_DAYS", "30")),
        "velocity_window_minutes": int(os.getenv("VELOCITY_WINDOW_MINUTES", "60")),
        
        # External integrations
        "fraud_database_enabled": os.getenv("FRAUD_DATABASE_ENABLED", "false").lower() == "true",
        "fraud_database_url": os.getenv("FRAUD_DATABASE_URL", ""),
        "merchant_risk_api_enabled": os.getenv("MERCHANT_RISK_API_ENABLED", "false").lower() == "true"
    }


def validate_config(config: Dict[str, Any]) -> bool:
    """Validate fraud detection configuration"""
    required_fields = [
        "gemini_api_key",
        "database_url",
        "redis_url", 
        "jwt_secret"
    ]
    
    for field in required_fields:
        if not config.get(field):
            raise ValueError(f"Required configuration field missing: {field}")
    
    # Validate thresholds
    if not 0 <= config["anomaly_threshold"] <= 1:
        raise ValueError("Anomaly threshold must be between 0 and 1")
    
    if not 0 <= config["fraud_score_threshold"] <= 100:
        raise ValueError("Fraud score threshold must be between 0 and 100")
    
    if not 0 <= config["contamination_rate"] <= 0.5:
        raise ValueError("Contamination rate must be between 0 and 0.5")
    
    return True