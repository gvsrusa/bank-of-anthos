"""
Shared data models for IntelliBank AI Agents
"""

from .transaction import Transaction, TransactionRisk
from .user import User, UserProfile, RiskProfile
from .agent import AgentMessage, AgentResponse, AgentConfig
from .financial import FinancialInsight, RiskScore, FraudAlert

__all__ = [
    "Transaction",
    "TransactionRisk", 
    "User",
    "UserProfile",
    "RiskProfile",
    "AgentMessage",
    "AgentResponse", 
    "AgentConfig",
    "FinancialInsight",
    "RiskScore",
    "FraudAlert"
]