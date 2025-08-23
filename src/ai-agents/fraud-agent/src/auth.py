"""
Authentication for Fraud Detection Agent
Shares JWT verification with Risk Assessment Agent
"""

import jwt
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .config import get_config


security = HTTPBearer()
logger = logging.getLogger(__name__)


async def verify_jwt_token(credentials: HTTPAuthorizationCredentials = security) -> Dict[str, Any]:
    """
    Verify JWT tokens for fraud detection endpoints
    """
    try:
        config = get_config()
        
        payload = jwt.decode(
            credentials.credentials,
            config["jwt_secret"],
            algorithms=["HS256"],
            options={"verify_exp": True}
        )
        
        # Verify token has fraud detection permissions
        permissions = payload.get("permissions", [])
        if "detect_fraud" not in permissions and "admin" not in permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for fraud detection"
            )
        
        logger.debug(f"Token verified for fraud detection: {payload.get('user_id', 'unknown')}")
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


def create_fraud_agent_token(agent_id: str, expires_in: int = 3600) -> str:
    """Create JWT token for fraud agent communication"""
    config = get_config()
    
    payload = {
        "agent_id": agent_id,
        "agent_type": "fraud_detection",
        "token_type": "agent",
        "permissions": [
            "detect_fraud", 
            "create_alert", 
            "update_model", 
            "get_stats",
            "investigate_fraud"
        ],
        "exp": datetime.utcnow() + timedelta(seconds=expires_in),
        "iat": datetime.utcnow(),
        "iss": "intellibank-fraud-agent"
    }
    
    return jwt.encode(payload, config["jwt_secret"], algorithm="HS256")


def verify_admin_permissions(token_data: Dict[str, Any]) -> bool:
    """Verify user has admin permissions for sensitive operations"""
    return "admin" in token_data.get("permissions", [])


def verify_investigation_permissions(token_data: Dict[str, Any]) -> bool:
    """Verify user has fraud investigation permissions"""
    permissions = token_data.get("permissions", [])
    return any(perm in permissions for perm in ["investigate_fraud", "admin", "fraud_analyst"])