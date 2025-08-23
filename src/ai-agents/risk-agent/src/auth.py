"""
Authentication and authorization for Risk Assessment Agent
"""

import jwt
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from fastapi import HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .config import get_config


security = HTTPBearer()
logger = logging.getLogger(__name__)


class JWTVerifier:
    """JWT token verification for agent authentication"""
    
    def __init__(self, secret_key: str):
        self.secret_key = secret_key
        self.algorithm = "HS256"
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(
                token, 
                self.secret_key, 
                algorithms=[self.algorithm],
                options={"verify_exp": True, "verify_aud": False}
            )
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
    
    def create_token(self, payload: Dict[str, Any], expires_in: int = 3600) -> str:
        """Create a new JWT token"""
        expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
        payload.update({
            "exp": expires_at,
            "iat": datetime.utcnow(),
            "iss": "intellibank-risk-agent"
        })
        
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)


# Global JWT verifier instance
_jwt_verifier: Optional[JWTVerifier] = None


def get_jwt_verifier() -> JWTVerifier:
    """Get or create JWT verifier instance"""
    global _jwt_verifier
    if _jwt_verifier is None:
        config = get_config()
        _jwt_verifier = JWTVerifier(config["jwt_secret"])
    return _jwt_verifier


async def verify_jwt_token(credentials: HTTPAuthorizationCredentials = security) -> Dict[str, Any]:
    """
    Dependency function to verify JWT tokens in FastAPI endpoints
    """
    try:
        verifier = get_jwt_verifier()
        token_data = verifier.verify_token(credentials.credentials)
        
        # Log successful authentication
        logger.debug(f"Token verified for user: {token_data.get('user_id', 'unknown')}")
        
        return token_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token verification failed"
        )


async def verify_agent_token(request: Request) -> Dict[str, Any]:
    """
    Verify agent-to-agent communication tokens
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authorization header"
        )
    
    token = auth_header[7:]  # Remove "Bearer " prefix
    
    try:
        verifier = get_jwt_verifier()
        token_data = verifier.verify_token(token)
        
        # Verify this is an agent token
        if token_data.get("token_type") != "agent":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid token type for agent communication"
            )
        
        return token_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Agent token verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Agent token verification failed"
        )


def create_agent_token(agent_id: str, agent_type: str, expires_in: int = 3600) -> str:
    """Create a JWT token for agent-to-agent communication"""
    verifier = get_jwt_verifier()
    payload = {
        "agent_id": agent_id,
        "agent_type": agent_type,
        "token_type": "agent",
        "permissions": ["assess_risk", "update_profile", "get_stats"]
    }
    return verifier.create_token(payload, expires_in)


def create_user_token(user_id: str, permissions: list = None, expires_in: int = 3600) -> str:
    """Create a JWT token for user authentication"""
    verifier = get_jwt_verifier()
    payload = {
        "user_id": user_id,
        "token_type": "user",
        "permissions": permissions or ["view_risk", "assess_transaction"]
    }
    return verifier.create_token(payload, expires_in)