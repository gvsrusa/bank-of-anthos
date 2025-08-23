"""
Configuration management for Financial Advisory Agent
"""

import os
from typing import Dict, Any


def get_config() -> Dict[str, Any]:
    """Load configuration from environment variables"""
    return {
        # Gemini AI configuration
        "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
        "model_name": os.getenv("GEMINI_MODEL", "gemini-1.5-pro"),
        "temperature": float(os.getenv("GEMINI_TEMPERATURE", "0.3")),
        "max_tokens": int(os.getenv("GEMINI_MAX_TOKENS", "2000")),
        "context_window": int(os.getenv("GEMINI_CONTEXT_WINDOW", "2000000")),
        
        # Database configuration
        "database_url": os.getenv("DATABASE_URL", "postgresql://user:pass@localhost/intellibank"),
        "redis_url": os.getenv("REDIS_URL", "redis://localhost:6379"),
        
        # Agent configuration
        "agent_id": os.getenv("AGENT_ID", "advisory-agent-001"),
        "agent_type": os.getenv("AGENT_TYPE", "financial_advisory"),
        "version": "1.0.0",
        
        # Security configuration
        "jwt_secret": os.getenv("JWT_SECRET", ""),
        
        # Financial analysis configuration
        "default_analysis_period_days": int(os.getenv("DEFAULT_ANALYSIS_PERIOD", "90")),
        "min_transactions_for_analysis": int(os.getenv("MIN_TRANSACTIONS", "5")),
        "confidence_threshold": float(os.getenv("CONFIDENCE_THRESHOLD", "0.7")),
        
        # Recommendation thresholds
        "high_priority_threshold": float(os.getenv("HIGH_PRIORITY_THRESHOLD", "8.0")),
        "medium_priority_threshold": float(os.getenv("MEDIUM_PRIORITY_THRESHOLD", "5.0")),
        "min_recommendation_confidence": float(os.getenv("MIN_REC_CONFIDENCE", "0.6")),
        
        # Investment configuration
        "conservative_allocation": {
            "bonds": 0.6,
            "stocks": 0.3,
            "cash": 0.1
        },
        "moderate_allocation": {
            "bonds": 0.4,
            "stocks": 0.5,
            "alternatives": 0.1
        },
        "aggressive_allocation": {
            "stocks": 0.7,
            "alternatives": 0.2,
            "bonds": 0.1
        },
        
        # Budget optimization
        "target_savings_rate": float(os.getenv("TARGET_SAVINGS_RATE", "20.0")),
        "emergency_fund_months": int(os.getenv("EMERGENCY_FUND_MONTHS", "6")),
        "max_housing_ratio": float(os.getenv("MAX_HOUSING_RATIO", "30.0")),
        "max_debt_ratio": float(os.getenv("MAX_DEBT_RATIO", "36.0")),
        
        # Cash flow forecasting
        "forecast_confidence_window": int(os.getenv("FORECAST_CONFIDENCE_WINDOW", "90")),
        "seasonal_adjustment": os.getenv("SEASONAL_ADJUSTMENT", "true").lower() == "true",
        "income_growth_assumption": float(os.getenv("INCOME_GROWTH_ASSUMPTION", "3.0")),
        "inflation_assumption": float(os.getenv("INFLATION_ASSUMPTION", "2.5")),
        
        # Market data configuration
        "market_data_refresh_hours": int(os.getenv("MARKET_DATA_REFRESH_HOURS", "4")),
        "use_real_market_data": os.getenv("USE_REAL_MARKET_DATA", "false").lower() == "true",
        "market_data_sources": os.getenv("MARKET_DATA_SOURCES", "yahoo,alpha_vantage").split(","),
        
        # Performance configuration
        "max_concurrent_analyses": int(os.getenv("MAX_CONCURRENT_ANALYSES", "20")),
        "analysis_timeout": int(os.getenv("ANALYSIS_TIMEOUT", "60")),
        "cache_analysis_hours": int(os.getenv("CACHE_ANALYSIS_HOURS", "24")),
        
        # Insight delivery configuration
        "max_insights_per_analysis": int(os.getenv("MAX_INSIGHTS_PER_ANALYSIS", "10")),
        "insight_expiry_days": int(os.getenv("INSIGHT_EXPIRY_DAYS", "30")),
        "personalization_level": os.getenv("PERSONALIZATION_LEVEL", "high"),
        
        # External integrations
        "enable_market_integration": os.getenv("ENABLE_MARKET_INTEGRATION", "false").lower() == "true",
        "enable_tax_optimization": os.getenv("ENABLE_TAX_OPTIMIZATION", "true").lower() == "true",
        "enable_goal_tracking": os.getenv("ENABLE_GOAL_TRACKING", "true").lower() == "true",
        
        # Monitoring configuration
        "enable_metrics": os.getenv("ENABLE_METRICS", "true").lower() == "true",
        "enable_tracing": os.getenv("ENABLE_TRACING", "true").lower() == "true",
        "log_level": os.getenv("LOG_LEVEL", "INFO"),
        
        # Feedback and learning
        "enable_feedback_learning": os.getenv("ENABLE_FEEDBACK_LEARNING", "true").lower() == "true",
        "feedback_weight": float(os.getenv("FEEDBACK_WEIGHT", "0.3")),
        "min_feedback_for_adjustment": int(os.getenv("MIN_FEEDBACK_FOR_ADJUSTMENT", "5"))
    }


def validate_config(config: Dict[str, Any]) -> bool:
    """Validate advisory agent configuration"""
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
    if not 0 <= config["temperature"] <= 2:
        raise ValueError("Temperature must be between 0 and 2")
    
    if not 0 <= config["confidence_threshold"] <= 1:
        raise ValueError("Confidence threshold must be between 0 and 1")
    
    if config["target_savings_rate"] < 0 or config["target_savings_rate"] > 100:
        raise ValueError("Target savings rate must be between 0 and 100")
    
    # Validate allocation percentages
    for allocation_type in ["conservative_allocation", "moderate_allocation", "aggressive_allocation"]:
        allocation = config[allocation_type]
        total = sum(allocation.values())
        if abs(total - 1.0) > 0.01:  # Allow small floating point errors
            raise ValueError(f"{allocation_type} must sum to 1.0, got {total}")
    
    return True