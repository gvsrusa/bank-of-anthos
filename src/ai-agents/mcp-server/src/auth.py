"""
Authentication and Authorization for IntelliBank MCP Server
"""

import jwt
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from .config import get_mcp_config


logger = logging.getLogger(__name__)


class MCPAuthHandler:
    """Handles authentication and authorization for MCP server"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.require_auth = config.get("require_auth", True)
        
    async def validate_resource_access(self, uri: str, token: Optional[str] = None) -> bool:
        """Validate access to specific resource"""
        if not self.require_auth:
            return True
        
        try:
            # Parse resource URI to determine access level required
            access_level = self._determine_resource_access_level(uri)
            
            # Validate token if provided
            if token:
                token_data = self._verify_token(token)
                user_permissions = token_data.get("permissions", [])
                
                return self._check_permissions(access_level, user_permissions)
            
            # For public resources, allow access without token
            return access_level == "public"
            
        except Exception as e:
            logger.error(f"Resource access validation error: {e}")
            return False
    
    async def validate_tool_access(self, tool_name: str, arguments: Dict[str, Any], token: Optional[str] = None) -> bool:
        """Validate access to specific tool"""
        if not self.require_auth:
            return True
        
        try:
            # Determine required permissions for tool
            required_permissions = self._get_tool_permissions(tool_name)
            
            if token:
                token_data = self._verify_token(token)
                user_permissions = token_data.get("permissions", [])
                
                return any(perm in user_permissions for perm in required_permissions)
            
            # No public tools - all require authentication
            return False
            
        except Exception as e:
            logger.error(f"Tool access validation error: {e}")
            return False
    
    def _determine_resource_access_level(self, uri: str) -> str:
        """Determine required access level for resource URI"""
        if uri.startswith("intellibank://system/"):
            return "admin"
        elif uri.startswith("intellibank://k8s/"):
            return "admin"
        elif uri.startswith("intellibank://risk-scores"):
            return "advisor"
        elif uri.startswith("intellibank://fraud-alerts"):
            return "advisor"
        elif uri.startswith("intellibank://financial-insights"):
            return "user"
        elif uri.startswith("intellibank://accounts"):
            return "user"
        elif uri.startswith("intellibank://transactions"):
            return "user"
        elif uri.startswith("intellibank://balances"):
            return "user"
        else:
            return "admin"  # Default to highest restriction
    
    def _get_tool_permissions(self, tool_name: str) -> List[str]:
        """Get required permissions for tool"""
        tool_permissions = {
            "analyze_account_risk": ["risk_assessment", "advisor", "admin"],
            "detect_fraud_patterns": ["fraud_detection", "advisor", "admin"],
            "generate_financial_advice": ["financial_advisory", "advisor", "admin"],
            "orchestrate_comprehensive_analysis": ["orchestration", "admin"],
            "agent_collaboration": ["orchestration", "admin"],
            "scale_ai_agents": ["admin", "k8s_admin"],
            "get_agent_logs": ["admin", "k8s_admin"]
        }
        
        return tool_permissions.get(tool_name, ["admin"])
    
    def _check_permissions(self, required_level: str, user_permissions: List[str]) -> bool:
        """Check if user permissions meet required access level"""
        if "admin" in user_permissions:
            return True
        
        level_permissions = self.config["access_levels"].get(required_level, ["admin"])
        return any(perm in user_permissions for perm in level_permissions)
    
    def _verify_token(self, token: str) -> Dict[str, Any]:
        """Verify JWT token"""
        try:
            # Remove Bearer prefix if present
            if token.startswith("Bearer "):
                token = token[7:]
            
            payload = jwt.decode(
                token,
                self.config["jwt_secret"],
                algorithms=["HS256"],
                options={"verify_exp": True}
            )
            
            return payload
            
        except jwt.ExpiredSignatureError:
            raise ValueError("Token has expired")
        except jwt.InvalidTokenError:
            raise ValueError("Invalid token")
        except Exception as e:
            raise ValueError(f"Token verification failed: {str(e)}")
    
    def create_mcp_token(self, user_id: str, permissions: List[str], expires_in: int = 3600) -> str:
        """Create MCP access token"""
        payload = {
            "user_id": user_id,
            "permissions": permissions,
            "token_type": "mcp_access",
            "iat": datetime.utcnow(),
            "exp": datetime.utcnow() + timedelta(seconds=expires_in),
            "iss": "intellibank-mcp-server"
        }
        
        return jwt.encode(payload, self.config["jwt_secret"], algorithm="HS256")