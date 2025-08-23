"""
Model Context Protocol (MCP) Server for IntelliBank AI Agents
Provides secure access to financial data and banking operations through MCP protocol
"""

import asyncio
import json
import logging
import os
from datetime import datetime
from typing import Dict, List, Any, Optional

import structlog
from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.types import (
    Resource, Tool, TextContent, ImageContent, EmbeddedResource,
    CallToolResult, ListResourcesResult, ListToolsResult, ReadResourceResult
)
import httpx
from kubernetes import client, config
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from .config import get_mcp_config
from .auth import MCPAuthHandler
from .resources import FinancialResourceManager
from .tools import IntelliBank​ToolManager


structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.dev.ConsoleRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


class IntelliBank​MCPServer:
    """MCP Server for IntelliBank AI Agent Integration"""
    
    def __init__(self):
        self.config = get_mcp_config()
        self.server = Server("intellibank-mcp")
        self.auth_handler = MCPAuthHandler(self.config)
        self.resource_manager = None
        self.tool_manager = None
        self.k8s_client = None
        self.db_engine = None
        self.session_maker = None
        
    async def initialize(self):
        """Initialize MCP server components"""
        try:
            logger.info("Initializing IntelliBank MCP Server")
            
            # Initialize database connection
            database_url = self.config["database_url"].replace("postgresql://", "postgresql+asyncpg://")
            self.db_engine = create_async_engine(database_url, echo=False)
            self.session_maker = sessionmaker(
                self.db_engine, 
                class_=AsyncSession, 
                expire_on_commit=False
            )
            
            # Initialize Kubernetes client
            try:
                config.load_incluster_config()  # For in-cluster usage
            except:
                config.load_kube_config()  # For local development
            self.k8s_client = client.ApiClient()
            
            # Initialize resource and tool managers
            self.resource_manager = FinancialResourceManager(
                self.config, 
                self.session_maker,
                self.k8s_client
            )
            await self.resource_manager.initialize()
            
            self.tool_manager = IntelliBank​ToolManager(
                self.config,
                self.session_maker,
                self.k8s_client,
                self.auth_handler
            )
            await self.tool_manager.initialize()
            
            # Register MCP handlers
            self._register_handlers()
            
            logger.info("IntelliBank MCP Server initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize MCP server: {e}")
            raise
    
    def _register_handlers(self):
        """Register MCP protocol handlers"""
        
        @self.server.list_resources()
        async def list_resources() -> ListResourcesResult:
            """List available financial resources"""
            try:
                resources = await self.resource_manager.list_resources()
                return ListResourcesResult(resources=resources)
            except Exception as e:
                logger.error(f"Failed to list resources: {e}")
                return ListResourcesResult(resources=[])
        
        @self.server.read_resource()
        async def read_resource(uri: str) -> ReadResourceResult:
            """Read specific financial resource"""
            try:
                # Validate resource access
                if not await self.auth_handler.validate_resource_access(uri):
                    raise PermissionError(f"Access denied to resource: {uri}")
                
                content = await self.resource_manager.read_resource(uri)
                return ReadResourceResult(contents=[content])
                
            except Exception as e:
                logger.error(f"Failed to read resource {uri}: {e}")
                error_content = TextContent(
                    type="text",
                    text=f"Error reading resource: {str(e)}"
                )
                return ReadResourceResult(contents=[error_content])
        
        @self.server.list_tools()
        async def list_tools() -> ListToolsResult:
            """List available IntelliBank tools"""
            try:
                tools = await self.tool_manager.list_tools()
                return ListToolsResult(tools=tools)
            except Exception as e:
                logger.error(f"Failed to list tools: {e}")
                return ListToolsResult(tools=[])
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Dict[str, Any]) -> CallToolResult:
            """Execute IntelliBank tool"""
            try:
                # Validate tool access
                if not await self.auth_handler.validate_tool_access(name, arguments):
                    raise PermissionError(f"Access denied to tool: {name}")
                
                result = await self.tool_manager.execute_tool(name, arguments)
                
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text=json.dumps(result, indent=2)
                        )
                    ]
                )
                
            except Exception as e:
                logger.error(f"Failed to execute tool {name}: {e}")
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text=f"Error executing tool: {str(e)}"
                        )
                    ],
                    isError=True
                )
    
    async def cleanup(self):
        """Cleanup server resources"""
        if self.resource_manager:
            await self.resource_manager.cleanup()
        if self.tool_manager:
            await self.tool_manager.cleanup()
        if self.db_engine:
            await self.db_engine.dispose()
    
    async def run(self):
        """Run the MCP server"""
        try:
            await self.initialize()
            
            # Run server
            logger.info("Starting IntelliBank MCP Server")
            await self.server.run()
            
        except KeyboardInterrupt:
            logger.info("Shutting down MCP server")
        except Exception as e:
            logger.error(f"MCP server error: {e}")
        finally:
            await self.cleanup()


async def main():
    """Main entry point"""
    mcp_server = IntelliBank​MCPServer()
    await mcp_server.run()


if __name__ == "__main__":
    asyncio.run(main())