"""
Pydantic models for Fraud Detection Agent API
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

from ...shared.models import Transaction, FraudAlert, FraudType, AlertSeverity


class FraudDetectionRequest(BaseModel):
    """Request model for fraud detection"""
    transaction: Transaction = Field(..., description="Transaction to analyze")
    user_context: Dict[str, Any] = Field(..., description="User behavioral context")
    risk_context: Dict[str, Any] = Field(..., description="Risk assessment context")
    real_time_data: Dict[str, Any] = Field(default_factory=dict, description="Real-time contextual data")


class AnomalyScore(BaseModel):
    """ML-based anomaly detection score"""
    anomaly_score: float = Field(..., ge=0, le=1, description="Anomaly score from ML model")
    anomaly_threshold: float = Field(..., description="Threshold used for anomaly detection")
    is_anomaly: bool = Field(..., description="Whether transaction is classified as anomaly")
    confidence: float = Field(..., ge=0, le=1, description="Model confidence in prediction")
    feature_contributions: Dict[str, float] = Field(..., description="Feature importance scores")
    model_version: str = Field(..., description="ML model version used")


class FraudIndicators(BaseModel):
    """Fraud pattern indicators detected"""
    velocity_anomaly: bool = Field(default=False, description="Unusual transaction velocity")
    amount_anomaly: bool = Field(default=False, description="Unusual transaction amount")
    location_anomaly: bool = Field(default=False, description="Unusual location pattern")
    time_anomaly: bool = Field(default=False, description="Unusual timing pattern")
    merchant_risk: bool = Field(default=False, description="High-risk merchant category")
    device_anomaly: bool = Field(default=False, description="Unknown or suspicious device")
    behavioral_anomaly: bool = Field(default=False, description="Behavioral pattern deviation")
    network_fraud: bool = Field(default=False, description="Part of fraud network")
    
    def get_indicator_count(self) -> int:
        """Count total fraud indicators"""
        return sum([
            self.velocity_anomaly, self.amount_anomaly, self.location_anomaly,
            self.time_anomaly, self.merchant_risk, self.device_anomaly,
            self.behavioral_anomaly, self.network_fraud
        ])


class FraudDetectionResponse(BaseModel):
    """Response model for fraud detection"""
    request_id: str = Field(..., description="Request identifier")
    transaction_id: str = Field(..., description="Transaction identifier")
    user_id: str = Field(..., description="User identifier")
    
    # Fraud detection results
    is_fraud: bool = Field(..., description="Whether transaction is classified as fraud")
    fraud_score: float = Field(..., ge=0, le=100, description="Fraud probability score (0-100)")
    confidence: float = Field(..., ge=0, le=1, description="Overall confidence in detection")
    
    # Detailed analysis
    anomaly_score: AnomalyScore = Field(..., description="ML anomaly detection results")
    fraud_indicators: FraudIndicators = Field(..., description="Specific fraud indicators detected")
    pattern_analysis: Dict[str, Any] = Field(..., description="Pattern analysis results")
    
    # AI analysis
    ai_explanation: str = Field(..., description="Gemini AI explanation of fraud assessment")
    risk_factors: List[str] = Field(..., description="Primary risk factors identified")
    
    # Response actions
    recommended_actions: List[str] = Field(..., description="Recommended immediate actions")
    auto_actions_taken: List[str] = Field(..., description="Automated actions already executed")
    
    # Alert information
    fraud_alert: Optional[FraudAlert] = Field(None, description="Generated fraud alert if applicable")
    investigation_priority: str = Field(..., description="Investigation priority level")
    
    # Metadata
    model_versions: Dict[str, str] = Field(..., description="Model versions used")
    processing_time_ms: float = Field(..., description="Total processing time")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Detection timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: str(v)
        }


class FraudAlertRequest(BaseModel):
    """Request model for creating fraud alerts"""
    user_id: str = Field(..., description="User identifier")
    transaction_id: Optional[str] = Field(None, description="Associated transaction ID")
    fraud_type: FraudType = Field(..., description="Type of fraud detected")
    severity: AlertSeverity = Field(..., description="Alert severity")
    description: str = Field(..., description="Description of the fraud")
    evidence: Dict[str, Any] = Field(..., description="Evidence supporting fraud claim")
    source: str = Field(..., description="Source of the fraud report")


class ModelTrainingRequest(BaseModel):
    """Request model for fraud model training"""
    training_data_source: str = Field(..., description="Source of training data")
    model_type: str = Field(default="isolation_forest", description="Type of ML model to train")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Training parameters")
    validation_split: float = Field(default=0.2, ge=0.1, le=0.5, description="Validation data split")
    
    
class FraudPatternAnalysis(BaseModel):
    """Analysis of fraud patterns"""
    pattern_type: str = Field(..., description="Type of fraud pattern")
    similarity_score: float = Field(..., ge=0, le=1, description="Similarity to known patterns")
    historical_matches: List[str] = Field(..., description="IDs of similar historical cases")
    pattern_description: str = Field(..., description="Description of the fraud pattern")
    first_seen: datetime = Field(..., description="When this pattern was first observed")
    frequency: int = Field(..., description="How often this pattern occurs")
    success_rate: float = Field(..., description="Historical success rate of this pattern")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class FraudNetworkAnalysis(BaseModel):
    """Analysis of fraud networks and connections"""
    network_id: Optional[str] = Field(None, description="Fraud network identifier")
    connected_accounts: List[str] = Field(..., description="Accounts connected in fraud network")
    connection_strength: float = Field(..., ge=0, le=1, description="Strength of network connections")
    network_risk_score: float = Field(..., ge=0, le=100, description="Risk score for the entire network")
    propagation_risk: float = Field(..., ge=0, le=1, description="Risk of fraud spreading through network")
    recommended_network_actions: List[str] = Field(..., description="Actions for the entire network")


class InvestigationCase(BaseModel):
    """Fraud investigation case"""
    case_id: str = Field(..., description="Investigation case identifier")
    user_id: str = Field(..., description="Primary user under investigation")
    fraud_type: FraudType = Field(..., description="Type of fraud being investigated")
    severity: AlertSeverity = Field(..., description="Case severity")
    status: str = Field(..., description="Investigation status")
    evidence: List[Dict[str, Any]] = Field(..., description="Collected evidence")
    timeline: List[Dict[str, Any]] = Field(..., description="Investigation timeline")
    assigned_investigator: Optional[str] = Field(None, description="Assigned human investigator")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Case creation time")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update time")
    estimated_loss: Optional[Decimal] = Field(None, description="Estimated financial loss")
    recovery_amount: Optional[Decimal] = Field(None, description="Amount recovered")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: str(v)
        }