"""
User and profile models for AI agents
"""

from datetime import datetime, date
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, EmailStr


class AccountStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CLOSED = "closed"
    UNDER_REVIEW = "under_review"


class RiskTolerance(str, Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"


class User(BaseModel):
    """User data model compatible with Bank of Anthos"""
    user_id: str = Field(..., description="Unique user identifier")
    username: str = Field(..., description="User's username")
    first_name: str = Field(..., description="User's first name")
    last_name: str = Field(..., description="User's last name")
    email: EmailStr = Field(..., description="User's email address")
    date_of_birth: date = Field(..., description="User's date of birth")
    account_status: AccountStatus = Field(default=AccountStatus.ACTIVE, description="Account status")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Account creation timestamp")
    last_login: Optional[datetime] = Field(None, description="Last login timestamp")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional user metadata")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat()
        }


class UserProfile(BaseModel):
    """Extended user profile for AI analysis"""
    user_id: str = Field(..., description="Associated user ID")
    phone_number: Optional[str] = Field(None, description="User's phone number")
    address: Optional[str] = Field(None, description="User's address")
    occupation: Optional[str] = Field(None, description="User's occupation")
    annual_income: Optional[Decimal] = Field(None, description="User's annual income")
    credit_score: Optional[int] = Field(None, ge=300, le=850, description="User's credit score")
    preferred_language: str = Field(default="en", description="User's preferred language")
    timezone: str = Field(default="UTC", description="User's timezone")
    notification_preferences: Dict[str, bool] = Field(
        default_factory=lambda: {"email": True, "sms": False, "push": True},
        description="User's notification preferences"
    )
    kyc_verified: bool = Field(default=False, description="KYC verification status")
    aml_risk_rating: Optional[str] = Field(None, description="AML risk rating")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Profile update timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: str(v)
        }


class RiskProfile(BaseModel):
    """User's risk profile for AI-driven assessments"""
    user_id: str = Field(..., description="Associated user ID")
    overall_risk_score: float = Field(..., ge=0, le=100, description="Overall risk score")
    risk_tolerance: RiskTolerance = Field(..., description="User's risk tolerance")
    transaction_patterns: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Historical transaction patterns"
    )
    behavioral_indicators: List[str] = Field(
        default_factory=list, 
        description="Behavioral risk indicators"
    )
    fraud_history: List[Dict[str, Any]] = Field(
        default_factory=list, 
        description="Historical fraud incidents"
    )
    spending_categories: Dict[str, Decimal] = Field(
        default_factory=dict, 
        description="Spending breakdown by category"
    )
    average_monthly_volume: Decimal = Field(
        default=Decimal("0"), 
        description="Average monthly transaction volume"
    )
    typical_transaction_hours: List[int] = Field(
        default_factory=list, 
        description="Typical hours for transactions"
    )
    geographical_patterns: List[str] = Field(
        default_factory=list, 
        description="Typical geographical transaction patterns"
    )
    last_assessment: datetime = Field(
        default_factory=datetime.utcnow, 
        description="Last risk assessment timestamp"
    )
    assessment_version: str = Field(..., description="Version of the risk assessment model")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: str(v)
        }