"""
Transaction and risk models for AI agents
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class TransactionType(str, Enum):
    PAYMENT = "payment"
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    TRANSFER = "transfer"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Transaction(BaseModel):
    """Transaction data model compatible with Bank of Anthos"""
    transaction_id: str = Field(..., description="Unique transaction identifier")
    from_account_id: str = Field(..., description="Source account ID")
    to_account_id: str = Field(..., description="Destination account ID")
    amount: Decimal = Field(..., description="Transaction amount")
    transaction_type: TransactionType = Field(..., description="Type of transaction")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Transaction timestamp")
    description: Optional[str] = Field(None, description="Transaction description")
    merchant: Optional[str] = Field(None, description="Merchant name if applicable")
    location: Optional[str] = Field(None, description="Transaction location")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional transaction metadata")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: str(v)
        }


class TransactionRisk(BaseModel):
    """Risk assessment result for a transaction"""
    transaction_id: str = Field(..., description="Associated transaction ID")
    risk_score: float = Field(..., ge=0, le=100, description="Risk score from 0-100")
    risk_level: RiskLevel = Field(..., description="Categorical risk level")
    risk_factors: List[str] = Field(default_factory=list, description="List of identified risk factors")
    explanation: str = Field(..., description="Natural language explanation of the risk assessment")
    confidence: float = Field(..., ge=0, le=1, description="Confidence in the assessment")
    recommended_action: str = Field(..., description="Recommended action based on risk")
    processed_at: datetime = Field(default_factory=datetime.utcnow, description="Risk assessment timestamp")
    agent_version: str = Field(..., description="Version of the risk assessment agent")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }