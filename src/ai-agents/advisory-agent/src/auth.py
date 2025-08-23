"""
Authentication for Financial Advisory Agent
"""

import jwt
import logging
from datetime import datetime, timedelta
from typing import Dict, Any
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .config import get_config


security = HTTPBearer()
logger = logging.getLogger(__name__)


async def verify_jwt_token(credentials: HTTPAuthorizationCredentials = security) -> Dict[str, Any]:
    """
    Verify JWT tokens for financial advisory endpoints
    """
    try:
        config = get_config()
        
        payload = jwt.decode(
            credentials.credentials,
            config["jwt_secret"],
            algorithms=["HS256"],
            options={"verify_exp": True}
        )
        
        # Verify token has advisory permissions
        permissions = payload.get("permissions", [])
        required_permissions = ["financial_advisory", "view_finances"]
        
        if not any(perm in permissions for perm in required_permissions) and "admin" not in permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for financial advisory"
            )
        
        logger.debug(f"Token verified for financial advisory: {payload.get('user_id', 'unknown')}")
        return payload
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    except Exception as e:
        logger.error(f"Token verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token verification failed"
        )


def create_advisory_agent_token(agent_id: str, expires_in: int = 3600) -> str:
    """Create JWT token for advisory agent communication"""
    config = get_config()
    
    payload = {
        "agent_id": agent_id,
        "agent_type": "financial_advisory",
        "token_type": "agent",
        "permissions": [
            "financial_advisory",
            "investment_advice",
            "budget_optimization", 
            "cash_flow_forecast",
            "market_analysis",
            "goal_tracking"
        ],
        "exp": datetime.utcnow() + timedelta(seconds=expires_in),
        "iat": datetime.utcnow(),
        "iss": "intellibank-advisory-agent"
    }
    
    return jwt.encode(payload, config["jwt_secret"], algorithm="HS256")


def verify_financial_advisor_permissions(token_data: Dict[str, Any]) -> bool:
    """Verify user has financial advisor permissions"""
    permissions = token_data.get("permissions", [])
    return any(perm in permissions for perm in ["financial_advisor", "admin", "certified_planner"])


def verify_investment_permissions(token_data: Dict[str, Any]) -> bool:
    """Verify user has investment advisory permissions"""
    permissions = token_data.get("permissions", [])
    return any(perm in permissions for perm in ["investment_advice", "admin", "investment_advisor"])