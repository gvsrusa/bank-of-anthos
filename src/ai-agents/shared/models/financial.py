"""
Financial analysis and insight models
"""

from datetime import datetime, date
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class InsightType(str, Enum):
    SPENDING_ANALYSIS = "spending_analysis"
    INVESTMENT_RECOMMENDATION = "investment_recommendation"
    BUDGET_OPTIMIZATION = "budget_optimization"
    CASH_FLOW_FORECAST = "cash_flow_forecast"
    SAVINGS_OPPORTUNITY = "savings_opportunity"
    FINANCIAL_GOAL = "financial_goal"


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class FraudType(str, Enum):
    ACCOUNT_TAKEOVER = "account_takeover"
    CARD_FRAUD = "card_fraud"
    IDENTITY_THEFT = "identity_theft"
    TRANSACTION_ANOMALY = "transaction_anomaly"
    BEHAVIORAL_ANOMALY = "behavioral_anomaly"
    MERCHANT_FRAUD = "merchant_fraud"


class RiskScore(BaseModel):
    """Risk scoring result"""
    score: float = Field(..., ge=0, le=100, description="Risk score from 0-100")
    confidence: float = Field(..., ge=0, le=1, description="Confidence in the score")
    factors: List[str] = Field(default_factory=list, description="Contributing risk factors")
    explanation: str = Field(..., description="Natural language explanation")
    threshold_exceeded: bool = Field(default=False, description="Whether risk threshold was exceeded")
    recommended_actions: List[str] = Field(default_factory=list, description="Recommended actions")
    model_version: str = Field(..., description="Model version used for scoring")
    computed_at: datetime = Field(default_factory=datetime.utcnow, description="Computation timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class FraudAlert(BaseModel):
    """Fraud detection alert"""
    alert_id: str = Field(..., description="Unique alert identifier")
    user_id: str = Field(..., description="Associated user ID")
    transaction_id: Optional[str] = Field(None, description="Associated transaction ID if applicable")
    fraud_type: FraudType = Field(..., description="Type of fraud detected")
    severity: AlertSeverity = Field(..., description="Alert severity level")
    confidence: float = Field(..., ge=0, le=1, description="Confidence in fraud detection")
    description: str = Field(..., description="Detailed description of the fraud alert")
    indicators: List[str] = Field(default_factory=list, description="Fraud indicators detected")
    recommended_actions: List[str] = Field(default_factory=list, description="Recommended response actions")
    auto_actions_taken: List[str] = Field(default_factory=list, description="Automated actions already taken")
    investigation_required: bool = Field(default=False, description="Whether manual investigation is required")
    false_positive_likelihood: float = Field(..., ge=0, le=1, description="Likelihood this is a false positive")
    related_alerts: List[str] = Field(default_factory=list, description="Related alert IDs")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Alert creation timestamp")
    resolved_at: Optional[datetime] = Field(None, description="Alert resolution timestamp")
    resolved_by: Optional[str] = Field(None, description="Who/what resolved the alert")
    resolution_notes: Optional[str] = Field(None, description="Resolution notes")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class FinancialInsight(BaseModel):
    """Financial advisory insight"""
    insight_id: str = Field(..., description="Unique insight identifier")
    user_id: str = Field(..., description="Associated user ID")
    insight_type: InsightType = Field(..., description="Type of financial insight")
    title: str = Field(..., description="Insight title")
    description: str = Field(..., description="Detailed insight description")
    actionable_recommendations: List[str] = Field(
        default_factory=list, 
        description="Specific actionable recommendations"
    )
    potential_impact: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Potential financial impact of following recommendations"
    )
    priority: int = Field(..., ge=1, le=10, description="Insight priority (1-10)")
    confidence: float = Field(..., ge=0, le=1, description="Confidence in the insight")
    data_sources: List[str] = Field(default_factory=list, description="Data sources used for the insight")
    timeframe: Optional[str] = Field(None, description="Timeframe for the insight/recommendation")
    category: Optional[str] = Field(None, description="Financial category (e.g., savings, investments)")
    tags: List[str] = Field(default_factory=list, description="Insight tags for categorization")
    expires_at: Optional[datetime] = Field(None, description="When this insight expires")
    user_feedback: Optional[Dict[str, Any]] = Field(None, description="User feedback on the insight")
    implementation_status: str = Field(default="pending", description="Implementation status")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Insight creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class CashFlowForecast(BaseModel):
    """Cash flow forecasting model"""
    user_id: str = Field(..., description="Associated user ID")
    forecast_date: date = Field(..., description="Date of the forecast")
    predicted_balance: Decimal = Field(..., description="Predicted account balance")
    confidence_interval: Dict[str, Decimal] = Field(
        ..., 
        description="Confidence interval (e.g., {'lower': 1000, 'upper': 1500})"
    )
    predicted_income: Decimal = Field(default=Decimal("0"), description="Predicted income")
    predicted_expenses: Decimal = Field(default=Decimal("0"), description="Predicted expenses")
    expense_breakdown: Dict[str, Decimal] = Field(
        default_factory=dict, 
        description="Expense breakdown by category"
    )
    risk_factors: List[str] = Field(default_factory=list, description="Risk factors affecting forecast")
    recommendations: List[str] = Field(default_factory=list, description="Recommendations based on forecast")
    model_accuracy: float = Field(..., ge=0, le=1, description="Historical model accuracy")
    generated_at: datetime = Field(default_factory=datetime.utcnow, description="Forecast generation timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat(),
            Decimal: lambda v: str(v)
        }