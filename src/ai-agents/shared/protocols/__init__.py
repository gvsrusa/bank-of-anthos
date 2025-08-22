"""
Agent communication protocols for IntelliBank
"""

from .a2a import A2AProtocol, A2AMessage
from .mcp import MCPConnector, MCPQuery
from .crew_integration import CrewAIIntegration

__all__ = [
    "A2AProtocol",
    "A2AMessage", 
    "MCPConnector",
    "MCPQuery",
    "CrewAIIntegration"
]