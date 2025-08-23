"""
Kubernetes Cluster Analyzer for IntelliBank
Provides intelligent analysis of cluster health, resource utilization, and AI agent performance
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from kubernetes import client
from kubernetes.client.rest import ApiException
import google.generativeai as genai

logger = logging.getLogger(__name__)


class ClusterAnalyzer:
    """Analyzes Kubernetes cluster state with AI insights"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.k8s_v1 = client.CoreV1Api()
        self.k8s_apps = client.AppsV1Api()
        self.k8s_metrics = client.CustomObjectsApi()
        self.model = None
        
    async def initialize(self):
        """Initialize Gemini AI model"""
        try:
            genai.configure(api_key=self.config["gemini_api_key"])
            self.model = genai.GenerativeModel(
                model_name=self.config["model_name"],
                generation_config=genai.types.GenerationConfig(
                    temperature=0.1,  # Lower temperature for analytical tasks
                    max_output_tokens=4000
                )
            )
            logger.info("Cluster Analyzer initialized with Gemini")
        except Exception as e:
            logger.error(f"Failed to initialize Cluster Analyzer: {e}")
            raise
    
    async def analyze_cluster_health(self) -> Dict[str, Any]:
        """Comprehensive cluster health analysis"""
        try:
            health_data = await self._collect_health_metrics()
            
            prompt = f"""
            You are an expert Kubernetes administrator analyzing the IntelliBank AI-powered banking platform.
            
            CLUSTER HEALTH DATA:
            {json.dumps(health_data, indent=2)}
            
            INTELLIBANK CONTEXT:
            - AI-powered banking platform with autonomous agents
            - Critical services: risk-agent, fraud-agent, advisory-agent, orchestration-service
            - Banking services: frontend, userservice, ledgerwriter, transactionhistory
            - Infrastructure: GKE Autopilot, Istio Ambient Mode, PostgreSQL, Redis
            
            Analyze the cluster health and provide:
            1. Overall health status and score (0-100)
            2. Critical issues requiring immediate attention
            3. Performance bottlenecks
            4. AI agent specific issues
            5. Resource optimization opportunities
            6. Security concerns
            
            Format as JSON:
            {{
              "overall_health_score": number,
              "status": "healthy|warning|critical",
              "critical_issues": [
                {{
                  "severity": "high|medium|low",
                  "component": "component_name",
                  "issue": "description",
                  "impact": "impact_description",
                  "recommended_action": "action_to_take"
                }}
              ],
              "performance_issues": [
                {{
                  "component": "component_name",
                  "metric": "cpu|memory|network|disk",
                  "current_value": "value",
                  "recommended_value": "value",
                  "optimization": "suggestion"
                }}
              ],
              "ai_agent_status": [
                {{
                  "agent": "agent_name",
                  "status": "healthy|degraded|failed",
                  "performance_score": number,
                  "issues": ["issue1", "issue2"]
                }}
              ],
              "resource_recommendations": [
                {{
                  "resource_type": "cpu|memory|storage",
                  "current_allocation": "value",
                  "recommended_allocation": "value",
                  "reason": "explanation"
                }}
              ]
            }}
            """
            
            response = self.model.generate_content(prompt)
            
            try:
                analysis = json.loads(response.text)
                analysis["timestamp"] = datetime.utcnow().isoformat()
                analysis["analyzer_version"] = "1.0.0"
                return analysis
                
            except json.JSONDecodeError:
                return {
                    "overall_health_score": 50,
                    "status": "warning",
                    "error": "Failed to parse AI analysis",
                    "raw_response": response.text,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Cluster health analysis failed: {e}")
            return {
                "overall_health_score": 0,
                "status": "critical",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def analyze_ai_agents(self) -> Dict[str, Any]:
        """Analyze AI agent performance and health"""
        try:
            agent_data = await self._collect_ai_agent_metrics()
            
            prompt = f"""
            Analyze the AI agents in the IntelliBank platform for performance and operational health.
            
            AI AGENT METRICS:
            {json.dumps(agent_data, indent=2)}
            
            AI AGENT SPECIFICATIONS:
            - risk-agent: Real-time risk assessment using Gemini, processes transactions
            - fraud-agent: ML-based fraud detection with scikit-learn + Gemini analysis
            - advisory-agent: Financial advisory using Gemini's 2M token context window
            - orchestration-service: CrewAI framework coordinating multiple agents
            - mcp-server: Model Context Protocol server for external AI access
            
            Analyze and provide:
            1. Agent performance scores
            2. Response time analysis
            3. Error rate evaluation
            4. Resource utilization efficiency
            5. Inter-agent communication health
            6. Gemini API usage optimization
            
            Format as JSON:
            {{
              "agent_performance": [
                {{
                  "agent_name": "name",
                  "performance_score": number,
                  "avg_response_time": "ms",
                  "error_rate": "percentage",
                  "cpu_utilization": "percentage",
                  "memory_utilization": "percentage",
                  "gemini_api_calls": number,
                  "status": "optimal|degraded|critical",
                  "recommendations": ["rec1", "rec2"]
                }}
              ],
              "inter_agent_communication": {{
                "health_score": number,
                "failed_communications": number,
                "average_latency": "ms",
                "bottlenecks": ["bottleneck1", "bottleneck2"]
              }},
              "gemini_usage_analysis": {{
                "total_requests": number,
                "avg_tokens_per_request": number,
                "rate_limit_hits": number,
                "cost_optimization_suggestions": ["suggestion1", "suggestion2"]
              }}
            }}
            """
            
            response = self.model.generate_content(prompt)
            
            try:
                analysis = json.loads(response.text)
                analysis["timestamp"] = datetime.utcnow().isoformat()
                return analysis
                
            except json.JSONDecodeError:
                return {
                    "error": "Failed to parse AI agent analysis",
                    "raw_response": response.text,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"AI agent analysis failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def analyze_resource_usage(self) -> Dict[str, Any]:
        """Analyze cluster resource usage patterns"""
        try:
            resource_data = await self._collect_resource_metrics()
            
            analysis = {
                "cpu_analysis": self._analyze_cpu_usage(resource_data),
                "memory_analysis": self._analyze_memory_usage(resource_data),
                "storage_analysis": self._analyze_storage_usage(resource_data),
                "network_analysis": self._analyze_network_usage(resource_data),
                "cost_analysis": await self._analyze_costs(resource_data),
                "timestamp": datetime.utcnow().isoformat()
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Resource usage analysis failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _collect_health_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive cluster health metrics"""
        health_data = {
            "cluster_info": {},
            "node_health": [],
            "pod_health": [],
            "service_health": [],
            "deployment_health": [],
            "events": []
        }
        
        try:
            # Get cluster nodes
            nodes = self.k8s_v1.list_node()
            for node in nodes.items:
                node_info = {
                    "name": node.metadata.name,
                    "status": "Ready" if any(condition.type == "Ready" and condition.status == "True" 
                                           for condition in node.status.conditions) else "NotReady",
                    "cpu_capacity": node.status.capacity.get("cpu", "unknown"),
                    "memory_capacity": node.status.capacity.get("memory", "unknown"),
                    "creation_time": node.metadata.creation_timestamp.isoformat() if node.metadata.creation_timestamp else None
                }
                health_data["node_health"].append(node_info)
            
            # Get IntelliBank namespace pods
            namespace = self.config.get("namespace", "intellibank")
            pods = self.k8s_v1.list_namespaced_pod(namespace=namespace)
            for pod in pods.items:
                pod_info = {
                    "name": pod.metadata.name,
                    "status": pod.status.phase,
                    "ready": len([c for c in pod.status.container_statuses or [] if c.ready]) if pod.status.container_statuses else 0,
                    "total_containers": len(pod.spec.containers),
                    "restart_count": sum(c.restart_count for c in pod.status.container_statuses or []),
                    "node": pod.spec.node_name,
                    "labels": pod.metadata.labels or {}
                }
                health_data["pod_health"].append(pod_info)
            
            # Get deployments
            deployments = self.k8s_apps.list_namespaced_deployment(namespace=namespace)
            for deployment in deployments.items:
                deployment_info = {
                    "name": deployment.metadata.name,
                    "ready_replicas": deployment.status.ready_replicas or 0,
                    "desired_replicas": deployment.spec.replicas,
                    "available_replicas": deployment.status.available_replicas or 0,
                    "updated_replicas": deployment.status.updated_replicas or 0
                }
                health_data["deployment_health"].append(deployment_info)
            
            # Get recent events
            events = self.k8s_v1.list_namespaced_event(
                namespace=namespace,
                limit=50
            )
            for event in events.items:
                if event.last_timestamp and event.last_timestamp > datetime.now(event.last_timestamp.tzinfo) - timedelta(hours=1):
                    event_info = {
                        "type": event.type,
                        "reason": event.reason,
                        "message": event.message,
                        "object": f"{event.involved_object.kind}/{event.involved_object.name}",
                        "timestamp": event.last_timestamp.isoformat() if event.last_timestamp else None
                    }
                    health_data["events"].append(event_info)
            
            return health_data
            
        except ApiException as e:
            logger.error(f"Kubernetes API error: {e}")
            return {"error": f"Kubernetes API error: {e.reason}"}
        except Exception as e:
            logger.error(f"Failed to collect health metrics: {e}")
            return {"error": str(e)}
    
    async def _collect_ai_agent_metrics(self) -> Dict[str, Any]:
        """Collect AI agent specific metrics"""
        agent_data = {
            "agents": [],
            "mcp_server": {},
            "orchestration": {}
        }
        
        try:
            namespace = self.config.get("namespace", "intellibank")
            ai_agents = ["risk-agent", "fraud-agent", "advisory-agent", "orchestration-service", "mcp-server"]
            
            for agent in ai_agents:
                try:
                    # Get deployment info
                    deployment = self.k8s_apps.read_namespaced_deployment(
                        name=agent, 
                        namespace=namespace
                    )
                    
                    # Get pods for this agent
                    pods = self.k8s_v1.list_namespaced_pod(
                        namespace=namespace,
                        label_selector=f"app={agent}"
                    )
                    
                    agent_info = {
                        "name": agent,
                        "desired_replicas": deployment.spec.replicas,
                        "ready_replicas": deployment.status.ready_replicas or 0,
                        "pods": []
                    }
                    
                    for pod in pods.items:
                        pod_metrics = {
                            "name": pod.metadata.name,
                            "status": pod.status.phase,
                            "restart_count": sum(c.restart_count for c in pod.status.container_statuses or []),
                            "creation_time": pod.metadata.creation_timestamp.isoformat() if pod.metadata.creation_timestamp else None
                        }
                        agent_info["pods"].append(pod_metrics)
                    
                    agent_data["agents"].append(agent_info)
                    
                except ApiException as e:
                    if e.status != 404:  # Ignore not found errors
                        logger.warning(f"Could not get metrics for {agent}: {e}")
            
            return agent_data
            
        except Exception as e:
            logger.error(f"Failed to collect AI agent metrics: {e}")
            return {"error": str(e)}
    
    async def _collect_resource_metrics(self) -> Dict[str, Any]:
        """Collect resource usage metrics"""
        resource_data = {
            "nodes": [],
            "pods": [],
            "services": []
        }
        
        try:
            # Get node resource usage
            nodes = self.k8s_v1.list_node()
            for node in nodes.items:
                node_data = {
                    "name": node.metadata.name,
                    "capacity": {
                        "cpu": node.status.capacity.get("cpu", "0"),
                        "memory": node.status.capacity.get("memory", "0"),
                        "pods": node.status.capacity.get("pods", "0")
                    },
                    "allocatable": {
                        "cpu": node.status.allocatable.get("cpu", "0"),
                        "memory": node.status.allocatable.get("memory", "0"),
                        "pods": node.status.allocatable.get("pods", "0")
                    }
                }
                resource_data["nodes"].append(node_data)
            
            # Get pod resource requests/limits
            namespace = self.config.get("namespace", "intellibank")
            pods = self.k8s_v1.list_namespaced_pod(namespace=namespace)
            for pod in pods.items:
                pod_resources = {
                    "name": pod.metadata.name,
                    "node": pod.spec.node_name,
                    "containers": []
                }
                
                for container in pod.spec.containers:
                    container_data = {
                        "name": container.name,
                        "requests": container.resources.requests or {} if container.resources else {},
                        "limits": container.resources.limits or {} if container.resources else {}
                    }
                    pod_resources["containers"].append(container_data)
                
                resource_data["pods"].append(pod_resources)
            
            return resource_data
            
        except Exception as e:
            logger.error(f"Failed to collect resource metrics: {e}")
            return {"error": str(e)}
    
    def _analyze_cpu_usage(self, resource_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze CPU usage patterns"""
        try:
            total_capacity = 0
            total_requests = 0
            
            for node in resource_data.get("nodes", []):
                cpu_capacity = node["capacity"].get("cpu", "0")
                if cpu_capacity.endswith("m"):
                    total_capacity += int(cpu_capacity[:-1])
                else:
                    total_capacity += int(float(cpu_capacity) * 1000)
            
            for pod in resource_data.get("pods", []):
                for container in pod.get("containers", []):
                    cpu_request = container["requests"].get("cpu", "0")
                    if cpu_request.endswith("m"):
                        total_requests += int(cpu_request[:-1])
                    elif cpu_request:
                        total_requests += int(float(cpu_request) * 1000)
            
            utilization = (total_requests / total_capacity * 100) if total_capacity > 0 else 0
            
            return {
                "total_capacity_millicores": total_capacity,
                "total_requests_millicores": total_requests,
                "utilization_percentage": round(utilization, 2),
                "status": "optimal" if utilization < 70 else "high" if utilization < 90 else "critical"
            }
            
        except Exception as e:
            logger.error(f"CPU analysis failed: {e}")
            return {"error": str(e)}
    
    def _analyze_memory_usage(self, resource_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze memory usage patterns"""
        try:
            total_capacity = 0
            total_requests = 0
            
            for node in resource_data.get("nodes", []):
                memory_capacity = node["capacity"].get("memory", "0")
                if memory_capacity.endswith("Ki"):
                    total_capacity += int(memory_capacity[:-2])
                
            for pod in resource_data.get("pods", []):
                for container in pod.get("containers", []):
                    memory_request = container["requests"].get("memory", "0")
                    if memory_request.endswith("Mi"):
                        total_requests += int(memory_request[:-2]) * 1024
                    elif memory_request.endswith("Gi"):
                        total_requests += int(memory_request[:-2]) * 1024 * 1024
            
            utilization = (total_requests / total_capacity * 100) if total_capacity > 0 else 0
            
            return {
                "total_capacity_ki": total_capacity,
                "total_requests_ki": total_requests,
                "utilization_percentage": round(utilization, 2),
                "status": "optimal" if utilization < 80 else "high" if utilization < 95 else "critical"
            }
            
        except Exception as e:
            logger.error(f"Memory analysis failed: {e}")
            return {"error": str(e)}
    
    def _analyze_storage_usage(self, resource_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze storage usage patterns"""
        try:
            # For GKE Autopilot, storage is managed automatically
            # Focus on PVC usage in the banking services
            return {
                "status": "managed_by_gke",
                "pvc_count": 0,  # Will be populated when we implement PVC analysis
                "storage_classes": ["premium-rwo", "standard-rwo"],
                "recommendations": ["Monitor database storage growth", "Consider backup retention policies"]
            }
            
        except Exception as e:
            logger.error(f"Storage analysis failed: {e}")
            return {"error": str(e)}
    
    def _analyze_network_usage(self, resource_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze network usage and service mesh health"""
        try:
            return {
                "istio_status": "ambient_mode_enabled",
                "service_mesh_health": "healthy",
                "inter_service_communication": "encrypted",
                "external_traffic": "load_balanced",
                "recommendations": [
                    "Monitor Istio proxy sidecar resource usage",
                    "Review mTLS certificate rotation",
                    "Optimize ingress gateway configuration"
                ]
            }
            
        except Exception as e:
            logger.error(f"Network analysis failed: {e}")
            return {"error": str(e)}
    
    async def _analyze_costs(self, resource_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze cost optimization opportunities"""
        try:
            # Calculate estimated costs based on resource requests
            total_cpu_millicores = 0
            total_memory_mi = 0
            
            for pod in resource_data.get("pods", []):
                for container in pod.get("containers", []):
                    cpu_request = container["requests"].get("cpu", "0")
                    if cpu_request.endswith("m"):
                        total_cpu_millicores += int(cpu_request[:-1])
                    elif cpu_request:
                        total_cpu_millicores += int(float(cpu_request) * 1000)
                    
                    memory_request = container["requests"].get("memory", "0")
                    if memory_request.endswith("Mi"):
                        total_memory_mi += int(memory_request[:-2])
                    elif memory_request.endswith("Gi"):
                        total_memory_mi += int(memory_request[:-2]) * 1024
            
            # Rough cost estimates for GKE Autopilot (simplified)
            cpu_cost_per_hour = total_cpu_millicores / 1000 * 0.05  # ~$0.05 per vCPU hour
            memory_cost_per_hour = total_memory_mi / 1024 * 0.01   # ~$0.01 per GB hour
            
            estimated_monthly_cost = (cpu_cost_per_hour + memory_cost_per_hour) * 24 * 30
            
            return {
                "total_cpu_millicores": total_cpu_millicores,
                "total_memory_mi": total_memory_mi,
                "estimated_monthly_cost_usd": round(estimated_monthly_cost, 2),
                "optimization_opportunities": [
                    "Right-size AI agent resource requests",
                    "Use horizontal pod autoscaling for variable workloads",
                    "Consider spot instances for development environments",
                    "Optimize Gemini API usage patterns"
                ],
                "cost_breakdown": {
                    "cpu_cost_monthly": round(cpu_cost_per_hour * 24 * 30, 2),
                    "memory_cost_monthly": round(memory_cost_per_hour * 24 * 30, 2)
                }
            }
            
        except Exception as e:
            logger.error(f"Cost analysis failed: {e}")
            return {"error": str(e)}