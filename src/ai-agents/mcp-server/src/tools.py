"""
IntelliBank Tool Manager for MCP Server
Provides banking and AI operations through MCP Tool protocol
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

from mcp.types import Tool
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from kubernetes import client
import httpx

from .config import get_mcp_config
from .auth import MCPAuthHandler


logger = logging.getLogger(__name__)


class IntelliBank​ToolManager:
    """Manages IntelliBank tools for MCP access"""
    
    def __init__(self, config: Dict[str, Any], session_maker, k8s_client, auth_handler: MCPAuthHandler):
        self.config = config
        self.session_maker = session_maker
        self.k8s_client = k8s_client
        self.auth_handler = auth_handler
        
    async def initialize(self):
        """Initialize tool manager"""
        logger.info("IntelliBank Tool Manager initialized")
    
    async def list_tools(self) -> List[Tool]:
        """List all available IntelliBank tools"""
        tools = []
        
        # Financial Analysis Tools
        tools.extend([
            Tool(
                name="analyze_account_risk",
                description="Analyze risk profile for a specific account using AI",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "account_id": {
                            "type": "string",
                            "description": "Account ID to analyze"
                        },
                        "analysis_depth": {
                            "type": "string",
                            "enum": ["basic", "comprehensive"],
                            "default": "comprehensive"
                        }
                    },
                    "required": ["account_id"]
                }
            ),
            Tool(
                name="detect_fraud_patterns",
                description="Detect fraudulent patterns in transaction history",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "account_id": {
                            "type": "string",
                            "description": "Account ID to analyze"
                        },
                        "time_period_days": {
                            "type": "integer",
                            "default": 30,
                            "description": "Number of days to analyze"
                        }
                    },
                    "required": ["account_id"]
                }
            ),
            Tool(
                name="generate_financial_advice",
                description="Generate personalized financial advice using AI",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "string",
                            "description": "User ID for personalized advice"
                        },
                        "advice_type": {
                            "type": "string",
                            "enum": ["investment", "budgeting", "savings", "comprehensive"],
                            "default": "comprehensive"
                        }
                    },
                    "required": ["user_id"]
                }
            )
        ])
        
        # Multi-Agent Orchestration Tools
        tools.extend([
            Tool(
                name="orchestrate_comprehensive_analysis",
                description="Orchestrate multiple AI agents for comprehensive financial analysis",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "user_id": {
                            "type": "string",
                            "description": "User ID to analyze"
                        },
                        "agents": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": ["risk_assessment", "fraud_detection", "financial_advisory"]
                            },
                            "default": ["risk_assessment", "fraud_detection", "financial_advisory"]
                        },
                        "collaboration_type": {
                            "type": "string",
                            "enum": ["sequential", "parallel", "hierarchical"],
                            "default": "sequential"
                        }
                    },
                    "required": ["user_id"]
                }
            ),
            Tool(
                name="agent_collaboration",
                description="Facilitate direct collaboration between AI agents",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "initiating_agent": {
                            "type": "string",
                            "enum": ["risk_assessment", "fraud_detection", "financial_advisory"]
                        },
                        "target_agents": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": ["risk_assessment", "fraud_detection", "financial_advisory"]
                            }
                        },
                        "task_objective": {
                            "type": "string",
                            "description": "Objective of the collaboration"
                        },
                        "shared_context": {
                            "type": "object",
                            "description": "Shared context for collaboration"
                        }
                    },
                    "required": ["initiating_agent", "target_agents", "task_objective"]
                }
            )
        ])
        
        # System Management Tools (Admin only)
        if self.config["enable_k8s_tools"]:
            tools.extend([
                Tool(
                    name="scale_ai_agents",
                    description="Scale AI agent deployments in Kubernetes",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "agent_type": {
                                "type": "string",
                                "enum": ["risk-agent", "fraud-agent", "advisory-agent", "orchestration-service"]
                            },
                            "replicas": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 10
                            }
                        },
                        "required": ["agent_type", "replicas"]
                    }
                ),
                Tool(
                    name="get_agent_logs",
                    description="Retrieve logs from AI agent pods",
                    inputSchema={
                        "type": "object", 
                        "properties": {
                            "agent_type": {
                                "type": "string",
                                "enum": ["risk-agent", "fraud-agent", "advisory-agent", "orchestration-service"]
                            },
                            "lines": {
                                "type": "integer",
                                "default": 100,
                                "maximum": 1000
                            }
                        },
                        "required": ["agent_type"]
                    }
                )
            ])
        
        return tools
    
    async def execute_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute specific IntelliBank tool"""
        logger.info(f"Executing tool: {name} with args: {arguments}")
        
        try:
            if name == "analyze_account_risk":
                return await self._analyze_account_risk(arguments)
            elif name == "detect_fraud_patterns":
                return await self._detect_fraud_patterns(arguments)
            elif name == "generate_financial_advice":
                return await self._generate_financial_advice(arguments)
            elif name == "orchestrate_comprehensive_analysis":
                return await self._orchestrate_comprehensive_analysis(arguments)
            elif name == "agent_collaboration":
                return await self._agent_collaboration(arguments)
            elif name == "scale_ai_agents":
                return await self._scale_ai_agents(arguments)
            elif name == "get_agent_logs":
                return await self._get_agent_logs(arguments)
            else:
                raise ValueError(f"Unknown tool: {name}")
                
        except Exception as e:
            logger.error(f"Tool execution error for {name}: {e}")
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def _analyze_account_risk(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute risk analysis for account"""
        account_id = args["account_id"]
        analysis_depth = args.get("analysis_depth", "comprehensive")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.config['risk_agent_url']}/assess-risk",
                    json={
                        "account_id": account_id,
                        "assessment_type": "account_risk",
                        "analysis_depth": analysis_depth
                    },
                    timeout=self.config["tool_timeout_seconds"]
                )
                
                if response.status_code == 200:
                    return {
                        "risk_analysis": response.json(),
                        "account_id": account_id,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "error": f"Risk agent returned status {response.status_code}",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
        except Exception as e:
            return {
                "error": f"Risk analysis failed: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _detect_fraud_patterns(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute fraud detection analysis"""
        account_id = args["account_id"]
        time_period_days = args.get("time_period_days", 30)
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.config['fraud_agent_url']}/detect-fraud",
                    json={
                        "user_id": account_id,
                        "analysis_type": "pattern_analysis",
                        "time_period_days": time_period_days
                    },
                    timeout=self.config["tool_timeout_seconds"]
                )
                
                if response.status_code == 200:
                    return {
                        "fraud_analysis": response.json(),
                        "account_id": account_id,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "error": f"Fraud agent returned status {response.status_code}",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
        except Exception as e:
            return {
                "error": f"Fraud detection failed: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _generate_financial_advice(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate financial advice"""
        user_id = args["user_id"]
        advice_type = args.get("advice_type", "comprehensive")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.config['advisory_agent_url']}/analyze",
                    json={
                        "user_id": user_id,
                        "analysis_type": advice_type,
                        "include_projections": True
                    },
                    timeout=self.config["tool_timeout_seconds"]
                )
                
                if response.status_code == 200:
                    return {
                        "financial_advice": response.json(),
                        "user_id": user_id,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "error": f"Advisory agent returned status {response.status_code}",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
        except Exception as e:
            return {
                "error": f"Financial advice generation failed: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _orchestrate_comprehensive_analysis(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Orchestrate multi-agent analysis"""
        user_id = args["user_id"]
        agents = args.get("agents", ["risk_assessment", "fraud_detection", "financial_advisory"])
        collaboration_type = args.get("collaboration_type", "sequential")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.config['orchestration_url']}/orchestrate",
                    json={
                        "user_id": user_id,
                        "task_type": "comprehensive_analysis",
                        "agents": agents,
                        "collaboration_type": collaboration_type,
                        "task_description": "MCP-initiated comprehensive financial analysis",
                        "context_data": {"source": "mcp_server"},
                        "priority": 7
                    },
                    timeout=self.config["tool_timeout_seconds"] * 2  # Longer timeout for orchestration
                )
                
                if response.status_code == 200:
                    return {
                        "orchestration_result": response.json(),
                        "user_id": user_id,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "error": f"Orchestration service returned status {response.status_code}",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
        except Exception as e:
            return {
                "error": f"Orchestration failed: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _agent_collaboration(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Facilitate agent collaboration"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.config['orchestration_url']}/collaborate",
                    json=args,
                    timeout=self.config["tool_timeout_seconds"]
                )
                
                if response.status_code == 200:
                    return {
                        "collaboration_result": response.json(),
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "error": f"Collaboration service returned status {response.status_code}",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
        except Exception as e:
            return {
                "error": f"Agent collaboration failed: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _scale_ai_agents(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Scale AI agent deployments"""
        if not self.config["enable_k8s_tools"]:
            return {"error": "Kubernetes tools disabled"}
        
        agent_type = args["agent_type"]
        replicas = args["replicas"]
        
        try:
            apps_v1 = client.AppsV1Api(self.k8s_client)
            namespace = self.config["k8s_namespace"]
            
            # Scale the deployment
            deployment = apps_v1.read_namespaced_deployment(
                name=agent_type,
                namespace=namespace
            )
            
            deployment.spec.replicas = replicas
            
            apps_v1.patch_namespaced_deployment(
                name=agent_type,
                namespace=namespace,
                body=deployment
            )
            
            return {
                "success": True,
                "agent_type": agent_type,
                "new_replicas": replicas,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "error": f"Failed to scale {agent_type}: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _get_agent_logs(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get logs from AI agent pods"""
        if not self.config["enable_k8s_tools"]:
            return {"error": "Kubernetes tools disabled"}
        
        agent_type = args["agent_type"]
        lines = args.get("lines", 100)
        
        try:
            v1 = client.CoreV1Api(self.k8s_client)
            namespace = self.config["k8s_namespace"]
            
            # Find pods for the agent type
            pods = v1.list_namespaced_pod(
                namespace=namespace,
                label_selector=f"app={agent_type}"
            )
            
            if not pods.items:
                return {
                    "error": f"No pods found for agent type: {agent_type}",
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Get logs from first pod
            pod_name = pods.items[0].metadata.name
            logs = v1.read_namespaced_pod_log(
                name=pod_name,
                namespace=namespace,
                tail_lines=lines
            )
            
            return {
                "agent_type": agent_type,
                "pod_name": pod_name,
                "logs": logs,
                "lines_retrieved": lines,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "error": f"Failed to get logs for {agent_type}: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def cleanup(self):
        """Cleanup tool manager"""
        logger.info("IntelliBank Tool Manager cleanup complete")