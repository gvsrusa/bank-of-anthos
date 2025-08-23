"""
Pydantic models for Risk Assessment Agent API
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

from ...shared.models import Transaction, TransactionRisk, User, RiskScore


class UserContext(BaseModel):
    """User context for risk assessment"""
    user_id: str = Field(..., description="User identifier")
    account_age_days: int = Field(..., description="Account age in days")
    transaction_history_count: int = Field(..., description="Number of historical transactions")
    average_transaction_amount: Decimal = Field(..., description="Average transaction amount")
    typical_transaction_times: List[int] = Field(..., description="Typical transaction hours (0-23)")
    geographical_patterns: List[str] = Field(..., description="Typical transaction locations")
    recent_login_locations: List[str] = Field(..., description="Recent login locations")
    device_fingerprints: List[str] = Field(..., description="Known device fingerprints")
    kyc_status: str = Field(..., description="KYC verification status")
    credit_score: Optional[int] = Field(None, description="Credit score if available")


class TransactionContext(BaseModel):
    """Transaction context for enhanced risk assessment"""
    ip_address: Optional[str] = Field(None, description="Client IP address")
    device_fingerprint: Optional[str] = Field(None, description="Device fingerprint")
    location: Optional[str] = Field(None, description="Transaction location")
    merchant_category: Optional[str] = Field(None, description="Merchant category code")
    is_international: bool = Field(default=False, description="Whether transaction is international")
    time_since_last_transaction: Optional[int] = Field(None, description="Minutes since last transaction")
    velocity_indicators: Dict[str, Any] = Field(default_factory=dict, description="Transaction velocity data")


class RiskAssessmentRequest(BaseModel):
    """Request model for risk assessment"""
    transaction: Transaction = Field(..., description="Transaction to assess")
    user_context: UserContext = Field(..., description="User behavioral context")
    transaction_context: TransactionContext = Field(..., description="Transaction context data")
    assessment_options: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Optional assessment parameters"
    )


class RiskFactorAnalysis(BaseModel):
    """Detailed analysis of risk factors"""
    factor_name: str = Field(..., description="Name of the risk factor")
    impact_score: float = Field(..., ge=0, le=100, description="Impact on overall risk (0-100)")
    confidence: float = Field(..., ge=0, le=1, description="Confidence in this factor")
    description: str = Field(..., description="Human-readable description")
    mitigation_suggestions: List[str] = Field(default_factory=list, description="Suggested mitigations")


class RiskAssessmentResponse(BaseModel):
    """Response model for risk assessment"""
    request_id: str = Field(..., description="Request identifier")
    transaction_id: str = Field(..., description="Transaction identifier")
    user_id: str = Field(..., description="User identifier")
    
    # Core risk assessment
    risk_score: RiskScore = Field(..., description="Overall risk score and details")
    
    # Detailed analysis
    risk_factors: List[RiskFactorAnalysis] = Field(..., description="Detailed risk factor analysis")
    behavioral_indicators: List[str] = Field(..., description="Behavioral risk indicators found")
    contextual_flags: List[str] = Field(..., description="Contextual risk flags")
    
    # Recommendations
    recommended_actions: List[str] = Field(..., description="Recommended actions based on risk level")
    monitoring_recommendations: List[str] = Field(..., description="Ongoing monitoring recommendations")
    
    # Metadata
    model_version: str = Field(..., description="Risk assessment model version")
    assessment_timestamp: datetime = Field(default_factory=datetime.utcnow, description="When assessment was performed")
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")
    gemini_model_used: str = Field(..., description="Gemini model used for assessment")
    confidence_score: float = Field(..., ge=0, le=1, description="Overall confidence in assessment")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: str(v)
        }


class RiskProfileUpdate(BaseModel):
    """Model for updating user risk profiles"""
    user_id: str = Field(..., description="User identifier")
    new_patterns: Dict[str, Any] = Field(..., description="New behavioral patterns observed")
    risk_adjustments: Dict[str, float] = Field(..., description="Risk score adjustments")
    update_reason: str = Field(..., description="Reason for the update")
    effective_date: datetime = Field(default_factory=datetime.utcnow, description="When update takes effect")


class AgentStats(BaseModel):
    """Agent performance statistics"""
    total_assessments: int = Field(..., description="Total assessments performed")
    average_processing_time_ms: float = Field(..., description="Average processing time")
    high_risk_detections: int = Field(..., description="Number of high-risk transactions detected")
    false_positive_rate: float = Field(..., description="Estimated false positive rate")
    model_accuracy: float = Field(..., description="Model accuracy metrics")
    uptime_percentage: float = Field(..., description="Agent uptime percentage")
    last_model_update: datetime = Field(..., description="Last model update timestamp")
    cache_hit_rate: float = Field(..., description="Risk profile cache hit rate")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }