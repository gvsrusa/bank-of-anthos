"""
Financial Resource Manager for MCP Server
Provides access to financial data through MCP Resource protocol
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from mcp.types import Resource, TextContent, ImageContent
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from kubernetes import client
import httpx

from .config import get_mcp_config


logger = logging.getLogger(__name__)


class FinancialResourceManager:
    """Manages financial resources for MCP access"""
    
    def __init__(self, config: Dict[str, Any], session_maker, k8s_client):
        self.config = config
        self.session_maker = session_maker
        self.k8s_client = k8s_client
        self.resource_cache = {}
        
    async def initialize(self):
        """Initialize resource manager"""
        logger.info("Financial Resource Manager initialized")
    
    async def list_resources(self) -> List[Resource]:
        """List all available financial resources"""
        resources = []
        
        # Account resources
        resources.extend([
            Resource(
                uri="intellibank://accounts",
                name="User Accounts",
                description="Access to user account information and profiles",
                mimeType="application/json"
            ),
            Resource(
                uri="intellibank://transactions",
                name="Transaction Data",
                description="Historical transaction data and patterns",
                mimeType="application/json"
            ),
            Resource(
                uri="intellibank://balances",
                name="Account Balances",
                description="Current account balances and financial positions",
                mimeType="application/json"
            )
        ])
        
        # AI Analysis resources
        resources.extend([
            Resource(
                uri="intellibank://risk-scores",
                name="Risk Assessment Scores",
                description="AI-generated risk scores and assessments",
                mimeType="application/json"
            ),
            Resource(
                uri="intellibank://fraud-alerts",
                name="Fraud Detection Alerts",
                description="Fraud detection results and suspicious activity alerts",
                mimeType="application/json"
            ),
            Resource(
                uri="intellibank://financial-insights",
                name="Financial Insights",
                description="AI-generated financial insights and recommendations",
                mimeType="application/json"
            )
        ])
        
        # System resources
        resources.extend([
            Resource(
                uri="intellibank://system/metrics",
                name="System Metrics",
                description="Performance metrics and system health data",
                mimeType="application/json"
            ),
            Resource(
                uri="intellibank://system/agents",
                name="AI Agent Status",
                description="Status and health of AI agents in the system",
                mimeType="application/json"
            )
        ])
        
        # Kubernetes resources
        if self.config["enable_k8s_tools"]:
            resources.extend([
                Resource(
                    uri="intellibank://k8s/pods",
                    name="Kubernetes Pods",
                    description="IntelliBank Kubernetes pod information",
                    mimeType="application/json"
                ),
                Resource(
                    uri="intellibank://k8s/services",
                    name="Kubernetes Services",
                    description="IntelliBank Kubernetes service information",
                    mimeType="application/json"
                )
            ])
        
        return resources
    
    async def read_resource(self, uri: str) -> TextContent:
        """Read specific financial resource"""
        logger.info(f"Reading resource: {uri}")
        
        try:
            if uri == "intellibank://accounts":
                data = await self._get_account_data()
            elif uri == "intellibank://transactions":
                data = await self._get_transaction_data()
            elif uri == "intellibank://balances":
                data = await self._get_balance_data()
            elif uri == "intellibank://risk-scores":
                data = await self._get_risk_score_data()
            elif uri == "intellibank://fraud-alerts":
                data = await self._get_fraud_alert_data()
            elif uri == "intellibank://financial-insights":
                data = await self._get_financial_insights_data()
            elif uri == "intellibank://system/metrics":
                data = await self._get_system_metrics()
            elif uri == "intellibank://system/agents":
                data = await self._get_agent_status()
            elif uri == "intellibank://k8s/pods":
                data = await self._get_kubernetes_pods()
            elif uri == "intellibank://k8s/services":
                data = await self._get_kubernetes_services()
            else:
                raise ValueError(f"Unknown resource URI: {uri}")
            
            return TextContent(
                type="text",
                text=json.dumps(data, indent=2, default=str)
            )
            
        except Exception as e:
            logger.error(f"Error reading resource {uri}: {e}")
            raise
    
    async def _get_account_data(self) -> Dict[str, Any]:
        """Get account data from database"""
        async with self.session_maker() as session:
            try:
                # Get account summaries (anonymized for privacy)
                result = await session.execute(text("""
                    SELECT 
                        COUNT(*) as total_accounts,
                        AVG(CASE WHEN balance > 0 THEN balance ELSE 0 END) as avg_balance,
                        COUNT(CASE WHEN balance > 100000 THEN 1 END) as high_value_accounts,
                        MIN(created_at) as oldest_account,
                        MAX(created_at) as newest_account
                    FROM accounts 
                    WHERE active = true
                """))
                
                row = result.fetchone()
                
                return {
                    "summary": {
                        "total_accounts": row[0] if row else 0,
                        "average_balance": float(row[1]) if row and row[1] else 0,
                        "high_value_accounts": row[2] if row else 0,
                        "oldest_account": row[3].isoformat() if row and row[3] else None,
                        "newest_account": row[4].isoformat() if row and row[4] else None
                    },
                    "timestamp": datetime.utcnow().isoformat()
                }
                
            except Exception as e:
                logger.error(f"Database query error: {e}")
                return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def _get_transaction_data(self) -> Dict[str, Any]:
        """Get transaction data summary"""
        async with self.session_maker() as session:
            try:
                # Get transaction patterns (anonymized)
                result = await session.execute(text("""
                    SELECT 
                        DATE(timestamp) as date,
                        COUNT(*) as transaction_count,
                        AVG(amount) as avg_amount,
                        SUM(amount) as total_volume
                    FROM transactions 
                    WHERE timestamp >= NOW() - INTERVAL '30 days'
                    GROUP BY DATE(timestamp)
                    ORDER BY date DESC
                    LIMIT 30
                """))
                
                rows = result.fetchall()
                
                daily_stats = []
                for row in rows:
                    daily_stats.append({
                        "date": row[0].isoformat() if row[0] else None,
                        "transaction_count": row[1],
                        "average_amount": float(row[2]) if row[2] else 0,
                        "total_volume": float(row[3]) if row[3] else 0
                    })
                
                return {
                    "daily_statistics": daily_stats,
                    "period": "last_30_days",
                    "timestamp": datetime.utcnow().isoformat()
                }
                
            except Exception as e:
                logger.error(f"Transaction query error: {e}")
                return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def _get_balance_data(self) -> Dict[str, Any]:
        """Get balance information summary"""
        async with self.session_maker() as session:
            try:
                result = await session.execute(text("""
                    SELECT 
                        SUM(balance) as total_deposits,
                        COUNT(*) as active_accounts,
                        AVG(balance) as avg_balance,
                        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY balance) as median_balance
                    FROM account_balances 
                    WHERE last_updated >= NOW() - INTERVAL '1 day'
                """))
                
                row = result.fetchone()
                
                return {
                    "system_totals": {
                        "total_deposits": float(row[0]) if row and row[0] else 0,
                        "active_accounts": row[1] if row else 0,
                        "average_balance": float(row[2]) if row and row[2] else 0,
                        "median_balance": float(row[3]) if row and row[3] else 0
                    },
                    "timestamp": datetime.utcnow().isoformat()
                }
                
            except Exception as e:
                logger.error(f"Balance query error: {e}")
                return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def _get_risk_score_data(self) -> Dict[str, Any]:
        """Get risk assessment data from AI agents"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.config['risk_agent_url']}/metrics",
                    timeout=10
                )
                
                if response.status_code == 200:
                    return {
                        "risk_metrics": response.json(),
                        "source": "risk_assessment_agent",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "error": f"Risk agent unavailable: {response.status_code}",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
        except Exception as e:
            logger.error(f"Risk score query error: {e}")
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def _get_fraud_alert_data(self) -> Dict[str, Any]:
        """Get fraud detection alerts"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.config['fraud_agent_url']}/alerts",
                    timeout=10
                )
                
                if response.status_code == 200:
                    return {
                        "fraud_alerts": response.json(),
                        "source": "fraud_detection_agent", 
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "error": f"Fraud agent unavailable: {response.status_code}",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
        except Exception as e:
            logger.error(f"Fraud alert query error: {e}")
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def _get_financial_insights_data(self) -> Dict[str, Any]:
        """Get AI-generated financial insights"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.config['advisory_agent_url']}/insights",
                    timeout=10
                )
                
                if response.status_code == 200:
                    return {
                        "financial_insights": response.json(),
                        "source": "financial_advisory_agent",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "error": f"Advisory agent unavailable: {response.status_code}",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
        except Exception as e:
            logger.error(f"Financial insights query error: {e}")
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def _get_system_metrics(self) -> Dict[str, Any]:
        """Get system performance metrics"""
        try:
            metrics = {}
            
            # Get metrics from all AI agents
            agents = [
                ("risk_agent", self.config['risk_agent_url']),
                ("fraud_agent", self.config['fraud_agent_url']),
                ("advisory_agent", self.config['advisory_agent_url']),
                ("orchestration", self.config['orchestration_url'])
            ]
            
            async with httpx.AsyncClient() as client:
                for agent_name, agent_url in agents:
                    try:
                        response = await client.get(
                            f"{agent_url}/metrics",
                            timeout=5
                        )
                        if response.status_code == 200:
                            metrics[agent_name] = response.text
                        else:
                            metrics[agent_name] = f"unavailable ({response.status_code})"
                    except Exception as e:
                        metrics[agent_name] = f"error: {str(e)}"
            
            return {
                "agent_metrics": metrics,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"System metrics error: {e}")
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def _get_agent_status(self) -> Dict[str, Any]:
        """Get AI agent health status"""
        try:
            status = {}
            
            agents = [
                ("risk_agent", self.config['risk_agent_url']),
                ("fraud_agent", self.config['fraud_agent_url']),
                ("advisory_agent", self.config['advisory_agent_url']),
                ("orchestration", self.config['orchestration_url'])
            ]
            
            async with httpx.AsyncClient() as client:
                for agent_name, agent_url in agents:
                    try:
                        response = await client.get(
                            f"{agent_url}/health",
                            timeout=5
                        )
                        if response.status_code == 200:
                            status[agent_name] = {
                                "status": "healthy",
                                "details": response.json(),
                                "response_time_ms": response.elapsed.total_seconds() * 1000
                            }
                        else:
                            status[agent_name] = {
                                "status": "unhealthy",
                                "error": f"HTTP {response.status_code}"
                            }
                    except Exception as e:
                        status[agent_name] = {
                            "status": "unreachable", 
                            "error": str(e)
                        }
            
            return {
                "agent_status": status,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Agent status error: {e}")
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def _get_kubernetes_pods(self) -> Dict[str, Any]:
        """Get Kubernetes pod information"""
        if not self.config["enable_k8s_tools"]:
            return {"error": "Kubernetes tools disabled"}
        
        try:
            v1 = client.CoreV1Api(self.k8s_client)
            namespace = self.config["k8s_namespace"]
            
            # Get pods in IntelliBank namespace
            pods = v1.list_namespaced_pod(namespace=namespace)
            
            pod_info = []
            for pod in pods.items:
                pod_data = {
                    "name": pod.metadata.name,
                    "status": pod.status.phase,
                    "ready": sum(1 for c in pod.status.container_statuses or [] if c.ready),
                    "total_containers": len(pod.status.container_statuses or []),
                    "node": pod.spec.node_name,
                    "created": pod.metadata.creation_timestamp.isoformat() if pod.metadata.creation_timestamp else None
                }
                
                # Add AI agent specific info
                if any(label in pod.metadata.name for label in ['risk-agent', 'fraud-agent', 'advisory-agent', 'orchestration']):
                    pod_data["component"] = "ai_agent"
                    pod_data["labels"] = pod.metadata.labels or {}
                
                pod_info.append(pod_data)
            
            return {
                "pods": pod_info,
                "namespace": namespace,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Kubernetes pods query error: {e}")
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def _get_kubernetes_services(self) -> Dict[str, Any]:
        """Get Kubernetes service information"""
        if not self.config["enable_k8s_tools"]:
            return {"error": "Kubernetes tools disabled"}
        
        try:
            v1 = client.CoreV1Api(self.k8s_client)
            namespace = self.config["k8s_namespace"]
            
            # Get services in IntelliBank namespace
            services = v1.list_namespaced_service(namespace=namespace)
            
            service_info = []
            for svc in services.items:
                service_data = {
                    "name": svc.metadata.name,
                    "type": svc.spec.type,
                    "cluster_ip": svc.spec.cluster_ip,
                    "ports": [
                        {
                            "port": port.port,
                            "target_port": port.target_port,
                            "protocol": port.protocol
                        }
                        for port in svc.spec.ports or []
                    ],
                    "selector": svc.spec.selector or {},
                    "created": svc.metadata.creation_timestamp.isoformat() if svc.metadata.creation_timestamp else None
                }
                
                service_info.append(service_data)
            
            return {
                "services": service_info,
                "namespace": namespace,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Kubernetes services query error: {e}")
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    async def cleanup(self):
        """Cleanup resource manager"""
        self.resource_cache.clear()
        logger.info("Financial Resource Manager cleanup complete")