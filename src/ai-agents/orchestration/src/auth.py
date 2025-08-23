"""
Authentication for AI Agent Orchestration Service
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
    Verify JWT tokens for orchestration endpoints
    """
    try:
        config = get_config()
        
        payload = jwt.decode(
            credentials.credentials,
            config["jwt_secret"],
            algorithms=["HS256"],
            options={"verify_exp": True}
        )
        
        # Verify token has orchestration permissions
        permissions = payload.get("permissions", [])
        required_permissions = ["orchestration", "agent_management"]
        
        if not any(perm in permissions for perm in required_permissions) and "admin" not in permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for agent orchestration"
            )
        
        logger.debug(f"Token verified for orchestration: {payload.get('user_id', 'unknown')}")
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


def create_orchestration_token(service_id: str, expires_in: int = 3600) -> str:
    """Create JWT token for orchestration service communication"""
    config = get_config()
    
    payload = {
        "service_id": service_id,
        "service_type": "orchestration",
        "token_type": "service",
        "permissions": [
            "orchestration",
            "agent_management",
            "task_coordination",
            "resource_allocation",
            "performance_monitoring"
        ],
        "exp": datetime.utcnow() + timedelta(seconds=expires_in),
        "iat": datetime.utcnow(),
        "iss": "intellibank-orchestration-service"
    }
    
    return jwt.encode(payload, config["jwt_secret"], algorithm="HS256")


def verify_orchestration_permissions(token_data: Dict[str, Any]) -> bool:
    """Verify user has orchestration permissions"""
    permissions = token_data.get("permissions", [])
    return any(perm in permissions for perm in ["orchestration", "admin", "agent_manager"])


def verify_agent_management_permissions(token_data: Dict[str, Any]) -> bool:
    """Verify user has agent management permissions"""
    permissions = token_data.get("permissions", [])
    return any(perm in permissions for perm in ["agent_management", "admin", "orchestration"])