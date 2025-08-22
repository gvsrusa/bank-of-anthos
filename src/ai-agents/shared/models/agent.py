"""
Agent communication and configuration models
"""

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List, Union
from pydantic import BaseModel, Field


class AgentType(str, Enum):
    RISK_ASSESSMENT = "risk_assessment"
    FRAUD_DETECTION = "fraud_detection"
    FINANCIAL_ADVISORY = "financial_advisory"
    ORCHESTRATOR = "orchestrator"


class MessageType(str, Enum):
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    ERROR = "error"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AgentMessage(BaseModel):
    """Message structure for Agent2Agent (A2A) protocol communication"""
    message_id: str = Field(..., description="Unique message identifier")
    sender_agent: AgentType = Field(..., description="Sending agent type")
    recipient_agent: AgentType = Field(..., description="Recipient agent type")
    message_type: MessageType = Field(..., description="Type of message")
    priority: Priority = Field(default=Priority.MEDIUM, description="Message priority")
    correlation_id: Optional[str] = Field(None, description="Correlation ID for request/response tracking")
    payload: Dict[str, Any] = Field(..., description="Message payload")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional message metadata")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")
    expires_at: Optional[datetime] = Field(None, description="Message expiration timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AgentResponse(BaseModel):
    """Standard response structure for agent operations"""
    request_id: str = Field(..., description="Original request identifier")
    agent_type: AgentType = Field(..., description="Responding agent type")
    status: str = Field(..., description="Response status")
    result: Optional[Dict[str, Any]] = Field(None, description="Response result data")
    error: Optional[str] = Field(None, description="Error message if applicable")
    confidence: Optional[float] = Field(None, ge=0, le=1, description="Confidence in the result")
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")
    model_version: str = Field(..., description="Model version used for processing")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AgentConfig(BaseModel):
    """Configuration for AI agents"""
    agent_type: AgentType = Field(..., description="Type of agent")
    agent_id: str = Field(..., description="Unique agent instance identifier")
    version: str = Field(..., description="Agent version")
    
    # Model configuration
    model_name: str = Field(..., description="Primary AI model name")
    model_version: str = Field(..., description="AI model version")
    temperature: float = Field(default=0.1, ge=0, le=2, description="Model temperature")
    max_tokens: int = Field(default=1000, ge=1, le=8192, description="Maximum tokens per request")
    
    # Processing configuration
    timeout_seconds: int = Field(default=30, ge=1, le=300, description="Request timeout in seconds")
    max_concurrent_requests: int = Field(default=10, ge=1, le=100, description="Maximum concurrent requests")
    retry_attempts: int = Field(default=3, ge=0, le=10, description="Number of retry attempts")
    
    # Integration configuration
    database_url: str = Field(..., description="Database connection URL")
    redis_url: str = Field(..., description="Redis connection URL")
    kafka_brokers: List[str] = Field(default_factory=list, description="Kafka broker addresses")
    
    # Monitoring configuration
    enable_metrics: bool = Field(default=True, description="Enable metrics collection")
    enable_tracing: bool = Field(default=True, description="Enable distributed tracing")
    log_level: str = Field(default="INFO", description="Logging level")
    
    # Security configuration
    api_key_secret_name: str = Field(..., description="Secret name for API keys")
    jwt_secret_key: str = Field(..., description="JWT secret key")
    
    # Custom configuration
    custom_settings: Dict[str, Any] = Field(default_factory=dict, description="Agent-specific settings")
    
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Configuration creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Configuration update timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }