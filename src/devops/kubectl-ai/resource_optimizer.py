"""
Kubernetes Resource Optimizer for IntelliBank
Provides AI-powered resource optimization recommendations and automatic scaling adjustments
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

from kubernetes import client
from kubernetes.client.rest import ApiException
import google.generativeai as genai

logger = logging.getLogger(__name__)


class ResourceOptimizer:
    """AI-powered Kubernetes resource optimizer"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.k8s_v1 = client.CoreV1Api()
        self.k8s_apps = client.AppsV1Api()
        self.k8s_autoscaling = client.AutoscalingV2Api()
        self.model = None
        
    async def initialize(self):
        """Initialize Gemini AI model"""
        try:
            genai.configure(api_key=self.config["gemini_api_key"])
            self.model = genai.GenerativeModel(
                model_name=self.config["model_name"],
                generation_config=genai.types.GenerationConfig(
                    temperature=0.1,
                    max_output_tokens=4000
                )
            )
            logger.info("Resource Optimizer initialized with Gemini")
        except Exception as e:
            logger.error(f"Failed to initialize Resource Optimizer: {e}")
            raise
    
    async def optimize_resources(self, dry_run: bool = True) -> Dict[str, Any]:
        """Generate and optionally apply resource optimization recommendations"""
        try:
            resource_analysis = await self._analyze_current_resources()
            optimization_plan = await self._generate_optimization_plan(resource_analysis)
            
            if not dry_run:
                application_results = await self._apply_optimizations(optimization_plan)
                optimization_plan["application_results"] = application_results
            
            optimization_plan["dry_run"] = dry_run
            optimization_plan["timestamp"] = datetime.utcnow().isoformat()
            
            return optimization_plan
            
        except Exception as e:
            logger.error(f"Resource optimization failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def optimize_ai_agents(self) -> Dict[str, Any]:
        """Specific optimization for AI agents based on workload patterns"""
        try:
            agent_metrics = await self._collect_ai_agent_performance()
            
            prompt = f"""
            You are optimizing AI agent resources for the IntelliBank banking platform.
            
            AI AGENT PERFORMANCE DATA:
            {json.dumps(agent_metrics, indent=2)}
            
            AI AGENT WORKLOAD PATTERNS:
            - risk-agent: High-frequency, low-latency risk assessments (100-1000 requests/min)
            - fraud-agent: Medium-frequency ML inference + AI analysis (10-100 requests/min)
            - advisory-agent: Low-frequency, high-context financial advice (1-10 requests/min)
            - orchestration-service: Coordination layer managing agent workflows
            - mcp-server: External AI access gateway (variable load)
            
            OPTIMIZATION CRITERIA:
            1. Maintain <100ms response time for risk-agent (critical business requirement)
            2. Cost efficiency for AI/ML workloads
            3. Handle traffic spikes during market hours
            4. Optimize Gemini API usage costs
            5. Ensure high availability for financial transactions
            
            Provide specific recommendations for each agent:
            1. Resource requests/limits (CPU/memory)
            2. Horizontal Pod Autoscaler (HPA) settings
            3. Vertical Pod Autoscaler (VPA) recommendations
            4. Gemini API optimization strategies
            5. Cost reduction opportunities
            
            Format as JSON:
            {{
              "agent_optimizations": [
                {{
                  "agent_name": "name",
                  "current_resources": {{
                    "cpu_request": "value",
                    "memory_request": "value",
                    "cpu_limit": "value",
                    "memory_limit": "value"
                  }},
                  "recommended_resources": {{
                    "cpu_request": "value",
                    "memory_request": "value", 
                    "cpu_limit": "value",
                    "memory_limit": "value"
                  }},
                  "hpa_config": {{
                    "min_replicas": number,
                    "max_replicas": number,
                    "target_cpu_utilization": number,
                    "target_memory_utilization": number
                  }},
                  "cost_impact": "percentage_change",
                  "performance_impact": "expected_improvement",
                  "rationale": "explanation"
                }}
              ],
              "gemini_usage_optimization": {{
                "current_monthly_cost": "estimated_usd",
                "optimized_monthly_cost": "estimated_usd",
                "optimization_strategies": ["strategy1", "strategy2"]
              }},
              "overall_impact": {{
                "cost_reduction_percentage": number,
                "performance_improvement": "description",
                "estimated_monthly_savings": "usd"
              }}
            }}
            """
            
            response = self.model.generate_content(prompt)
            
            try:
                optimization = json.loads(response.text)
                optimization["timestamp"] = datetime.utcnow().isoformat()
                return optimization
                
            except json.JSONDecodeError:
                return {
                    "error": "Failed to parse AI optimization response",
                    "raw_response": response.text,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"AI agent optimization failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def create_hpa_recommendations(self) -> Dict[str, Any]:
        """Create HPA recommendations for IntelliBank services"""
        try:
            services = [
                "risk-agent", "fraud-agent", "advisory-agent", 
                "orchestration-service", "mcp-server",
                "frontend", "userservice", "ledgerwriter", "transactionhistory"
            ]
            
            recommendations = []
            
            for service in services:
                service_type = "ai_agent" if "agent" in service or service == "orchestration-service" or service == "mcp-server" else "banking_service"
                
                if service_type == "ai_agent":
                    if service == "risk-agent":
                        # High-frequency, critical service
                        hpa_config = {
                            "min_replicas": 3,
                            "max_replicas": 10,
                            "target_cpu_utilization": 60,
                            "target_memory_utilization": 70,
                            "scale_up_rules": {
                                "stabilization_window": "30s",
                                "select_policy": "Max"
                            },
                            "scale_down_rules": {
                                "stabilization_window": "300s",
                                "select_policy": "Min"
                            }
                        }
                    elif service == "fraud-agent":
                        # Medium-frequency ML service
                        hpa_config = {
                            "min_replicas": 2,
                            "max_replicas": 6,
                            "target_cpu_utilization": 70,
                            "target_memory_utilization": 75
                        }
                    elif service == "advisory-agent":
                        # Low-frequency, high-context service
                        hpa_config = {
                            "min_replicas": 1,
                            "max_replicas": 3,
                            "target_cpu_utilization": 80,
                            "target_memory_utilization": 80
                        }
                    else:
                        # orchestration-service, mcp-server
                        hpa_config = {
                            "min_replicas": 2,
                            "max_replicas": 5,
                            "target_cpu_utilization": 70,
                            "target_memory_utilization": 75
                        }
                else:
                    # Banking services
                    hpa_config = {
                        "min_replicas": 2,
                        "max_replicas": 8,
                        "target_cpu_utilization": 70,
                        "target_memory_utilization": 75
                    }
                
                hpa_config["service_name"] = service
                hpa_config["service_type"] = service_type
                recommendations.append(hpa_config)
            
            return {
                "hpa_recommendations": recommendations,
                "implementation_notes": [
                    "Deploy HPAs during low-traffic periods",
                    "Monitor scaling behavior for 24-48 hours",
                    "Adjust thresholds based on actual traffic patterns",
                    "Ensure resource requests are properly set before enabling HPA"
                ],
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"HPA recommendation generation failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def optimize_gemini_usage(self) -> Dict[str, Any]:
        """Optimize Gemini API usage across all AI agents"""
        try:
            current_usage = await self._analyze_gemini_usage_patterns()
            
            prompt = f"""
            Optimize Gemini API usage for the IntelliBank AI banking platform.
            
            CURRENT USAGE PATTERNS:
            {json.dumps(current_usage, indent=2)}
            
            GEMINI API CONSTRAINTS:
            - Rate limits: 1000 requests per minute (RPM) for Gemini 1.5 Pro
            - Context window: 2M tokens for Gemini 1.5 Pro
            - Cost: $7 per 1M input tokens, $21 per 1M output tokens
            
            INTELLIBANK REQUIREMENTS:
            - risk-agent: Sub-100ms response times, high volume
            - fraud-agent: Complex analysis, moderate volume
            - advisory-agent: Deep context analysis, low volume
            - orchestration-service: Agent coordination, variable volume
            
            Provide optimization strategies:
            1. Request batching and caching strategies
            2. Model selection optimization (Pro vs Flash)
            3. Context window optimization
            4. Rate limiting and queue management
            5. Cost reduction techniques
            
            Format as JSON:
            {{
              "optimization_strategies": [
                {{
                  "agent": "agent_name",
                  "current_model": "current_model",
                  "recommended_model": "recommended_model",
                  "batching_strategy": "description",
                  "caching_strategy": "description",
                  "cost_impact": "percentage_reduction"
                }}
              ],
              "rate_limiting": {{
                "recommended_rpm_per_agent": {{
                  "risk-agent": number,
                  "fraud-agent": number,
                  "advisory-agent": number,
                  "orchestration-service": number
                }},
                "queue_management": "strategy_description"
              }},
              "cost_optimization": {{
                "current_estimated_monthly_cost": "usd",
                "optimized_estimated_monthly_cost": "usd",
                "savings_percentage": number,
                "optimization_techniques": ["technique1", "technique2"]
              }}
            }}
            """
            
            response = self.model.generate_content(prompt)
            
            try:
                optimization = json.loads(response.text)
                optimization["timestamp"] = datetime.utcnow().isoformat()
                return optimization
                
            except json.JSONDecodeError:
                return {
                    "error": "Failed to parse Gemini optimization response",
                    "raw_response": response.text,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Gemini usage optimization failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _analyze_current_resources(self) -> Dict[str, Any]:
        """Analyze current resource allocation across the cluster"""
        try:
            namespace = self.config.get("namespace", "intellibank")
            deployments = self.k8s_apps.list_namespaced_deployment(namespace=namespace)
            
            resource_analysis = {
                "deployments": [],
                "total_resources": {
                    "cpu_requests": 0,
                    "memory_requests": 0,
                    "cpu_limits": 0,
                    "memory_limits": 0
                }
            }
            
            for deployment in deployments.items:
                deployment_info = {
                    "name": deployment.metadata.name,
                    "replicas": deployment.spec.replicas,
                    "containers": []
                }
                
                for container in deployment.spec.template.spec.containers:
                    container_resources = {
                        "name": container.name,
                        "requests": container.resources.requests or {} if container.resources else {},
                        "limits": container.resources.limits or {} if container.resources else {}
                    }
                    deployment_info["containers"].append(container_resources)
                
                resource_analysis["deployments"].append(deployment_info)
            
            return resource_analysis
            
        except Exception as e:
            logger.error(f"Resource analysis failed: {e}")
            return {"error": str(e)}
    
    async def _generate_optimization_plan(self, resource_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate AI-powered optimization plan"""
        try:
            prompt = f"""
            Generate a comprehensive resource optimization plan for IntelliBank AI banking platform.
            
            CURRENT RESOURCE ALLOCATION:
            {json.dumps(resource_analysis, indent=2)}
            
            INTELLIBANK SERVICE CHARACTERISTICS:
            - risk-agent: CPU-intensive real-time risk scoring, requires fast response
            - fraud-agent: Memory-intensive ML model inference + AI analysis
            - advisory-agent: High-context AI analysis, variable memory needs
            - orchestration-service: Coordination overhead, moderate resources
            - mcp-server: Gateway service, network and CPU focused
            - banking services: Traditional Java microservices, predictable patterns
            
            OPTIMIZATION OBJECTIVES:
            1. Minimize costs while maintaining SLA requirements
            2. Ensure auto-scaling readiness for traffic spikes
            3. Optimize for GKE Autopilot efficiency
            4. Balance resource requests vs limits for stability
            
            Provide detailed optimization plan:
            1. Resource request/limit adjustments
            2. HPA configuration recommendations
            3. VPA enablement suggestions
            4. Cost impact analysis
            5. Implementation priority and risks
            
            Format as JSON:
            {{
              "optimization_plan": [
                {{
                  "service": "service_name",
                  "priority": "high|medium|low",
                  "current_config": {{
                    "cpu_request": "value",
                    "memory_request": "value",
                    "replicas": number
                  }},
                  "optimized_config": {{
                    "cpu_request": "value",
                    "memory_request": "value",
                    "cpu_limit": "value",
                    "memory_limit": "value",
                    "replicas": number
                  }},
                  "hpa_recommendation": {{
                    "enable": boolean,
                    "min_replicas": number,
                    "max_replicas": number,
                    "metrics": ["cpu", "memory", "custom"]
                  }},
                  "rationale": "explanation",
                  "cost_impact": "percentage",
                  "performance_impact": "expected_change",
                  "implementation_risk": "low|medium|high"
                }}
              ],
              "cluster_wide_recommendations": [
                {{
                  "category": "category_name",
                  "recommendation": "description",
                  "impact": "high|medium|low",
                  "implementation_effort": "easy|moderate|complex"
                }}
              ],
              "estimated_savings": {{
                "monthly_cost_reduction": "usd",
                "cpu_efficiency_gain": "percentage",
                "memory_efficiency_gain": "percentage"
              }}
            }}
            """
            
            response = self.model.generate_content(prompt)
            
            try:
                plan = json.loads(response.text)
                return plan
                
            except json.JSONDecodeError:
                return {
                    "error": "Failed to parse optimization plan",
                    "raw_response": response.text
                }
                
        except Exception as e:
            logger.error(f"Optimization plan generation failed: {e}")
            return {"error": str(e)}
    
    async def create_hpa_manifests(self, service_name: str, hpa_config: Dict[str, Any]) -> str:
        """Generate HPA manifest for a specific service"""
        try:
            namespace = self.config.get("namespace", "intellibank")
            
            hpa_manifest = f"""apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {service_name}-hpa
  namespace: {namespace}
  labels:
    app: {service_name}
    component: {"ai-agent" if "agent" in service_name or service_name in ["orchestration-service", "mcp-server"] else "banking-service"}
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {service_name}
  minReplicas: {hpa_config.get("min_replicas", 1)}
  maxReplicas: {hpa_config.get("max_replicas", 5)}
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: {hpa_config.get("target_cpu_utilization", 70)}
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: {hpa_config.get("target_memory_utilization", 75)}"""

            # Add custom metrics for AI agents
            if "agent" in service_name:
                hpa_manifest += f"""
  - type: Pods
    pods:
      metric:
        name: requests_per_second
      target:
        type: AverageValue
        averageValue: "{hpa_config.get('target_rps', '10')}\""""
            
            # Add scaling behavior for critical services
            if service_name == "risk-agent":
                hpa_manifest += """
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 30
      policies:
      - type: Percent
        value: 100
        periodSeconds: 30
      - type: Pods
        value: 2
        periodSeconds: 30
      selectPolicy: Max
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 50
        periodSeconds: 60
      selectPolicy: Min"""
            
            return hpa_manifest
            
        except Exception as e:
            logger.error(f"HPA manifest generation failed: {e}")
            return f"# Error generating HPA manifest: {e}"
    
    async def create_vpa_manifests(self, service_name: str) -> str:
        """Generate VPA manifest for a specific service"""
        try:
            namespace = self.config.get("namespace", "intellibank")
            
            # VPA update mode based on service criticality
            update_mode = "Auto" if service_name not in ["risk-agent", "ledgerwriter"] else "Off"
            
            vpa_manifest = f"""apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: {service_name}-vpa
  namespace: {namespace}
  labels:
    app: {service_name}
    component: {"ai-agent" if "agent" in service_name or service_name in ["orchestration-service", "mcp-server"] else "banking-service"}
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {service_name}
  updatePolicy:
    updateMode: {update_mode}
  resourcePolicy:
    containerPolicies:
    - containerName: {service_name}
      minAllowed:
        cpu: {"50m" if "agent" in service_name else "100m"}
        memory: {"128Mi" if "agent" in service_name else "256Mi"}
      maxAllowed:
        cpu: {"2000m" if service_name == "advisory-agent" else "1000m"}
        memory: {"4Gi" if service_name == "advisory-agent" else "2Gi"}
      controlledResources: ["cpu", "memory"]"""
            
            return vpa_manifest
            
        except Exception as e:
            logger.error(f"VPA manifest generation failed: {e}")
            return f"# Error generating VPA manifest: {e}"
    
    async def _collect_ai_agent_performance(self) -> Dict[str, Any]:
        """Collect performance metrics for AI agents"""
        try:
            namespace = self.config.get("namespace", "intellibank")
            ai_agents = ["risk-agent", "fraud-agent", "advisory-agent", "orchestration-service", "mcp-server"]
            
            performance_data = {"agents": []}
            
            for agent in ai_agents:
                try:
                    deployment = self.k8s_apps.read_namespaced_deployment(
                        name=agent,
                        namespace=namespace
                    )
                    
                    agent_perf = {
                        "name": agent,
                        "current_replicas": deployment.status.ready_replicas or 0,
                        "desired_replicas": deployment.spec.replicas,
                        "resource_requests": {},
                        "resource_limits": {}
                    }
                    
                    # Extract resource configuration
                    if deployment.spec.template.spec.containers:
                        container = deployment.spec.template.spec.containers[0]
                        if container.resources:
                            agent_perf["resource_requests"] = container.resources.requests or {}
                            agent_perf["resource_limits"] = container.resources.limits or {}
                    
                    performance_data["agents"].append(agent_perf)
                    
                except ApiException as e:
                    if e.status != 404:
                        logger.warning(f"Could not get performance data for {agent}: {e}")
            
            return performance_data
            
        except Exception as e:
            logger.error(f"Failed to collect AI agent performance: {e}")
            return {"error": str(e)}
    
    async def _analyze_gemini_usage_patterns(self) -> Dict[str, Any]:
        """Analyze Gemini API usage patterns across agents"""
        try:
            # In a real implementation, this would collect metrics from monitoring systems
            # For now, provide simulated realistic data
            return {
                "daily_requests": {
                    "risk-agent": 50000,      # High-frequency risk assessments
                    "fraud-agent": 5000,      # ML + AI analysis
                    "advisory-agent": 500,    # Deep financial advice
                    "orchestration-service": 2000  # Agent coordination
                },
                "average_tokens_per_request": {
                    "risk-agent": 800,        # Quick risk context
                    "fraud-agent": 2000,      # Transaction + ML context
                    "advisory-agent": 15000,  # Full financial context
                    "orchestration-service": 1200  # Agent coordination context
                },
                "response_times": {
                    "risk-agent": "45ms",
                    "fraud-agent": "180ms",
                    "advisory-agent": "850ms",
                    "orchestration-service": "120ms"
                },
                "estimated_monthly_cost": 2500,  # USD
                "rate_limit_hits": 12  # Times rate limit was hit this month
            }
            
        except Exception as e:
            logger.error(f"Gemini usage analysis failed: {e}")
            return {"error": str(e)}
    
    async def _apply_optimizations(self, optimization_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Apply optimization recommendations to the cluster"""
        try:
            application_results = {
                "applied_optimizations": [],
                "failed_optimizations": [],
                "warnings": []
            }
            
            for optimization in optimization_plan.get("optimization_plan", []):
                try:
                    service_name = optimization["service"]
                    namespace = self.config.get("namespace", "intellibank")
                    
                    # Update deployment resources
                    deployment = self.k8s_apps.read_namespaced_deployment(
                        name=service_name,
                        namespace=namespace
                    )
                    
                    # Update container resources
                    container = deployment.spec.template.spec.containers[0]
                    optimized_config = optimization["optimized_config"]
                    
                    if not container.resources:
                        container.resources = client.V1ResourceRequirements()
                    
                    container.resources.requests = {
                        "cpu": optimized_config.get("cpu_request", container.resources.requests.get("cpu", "100m") if container.resources.requests else "100m"),
                        "memory": optimized_config.get("memory_request", container.resources.requests.get("memory", "256Mi") if container.resources.requests else "256Mi")
                    }
                    
                    container.resources.limits = {
                        "cpu": optimized_config.get("cpu_limit", container.resources.limits.get("cpu", "500m") if container.resources.limits else "500m"),
                        "memory": optimized_config.get("memory_limit", container.resources.limits.get("memory", "1Gi") if container.resources.limits else "1Gi")
                    }
                    
                    # Apply the update
                    self.k8s_apps.patch_namespaced_deployment(
                        name=service_name,
                        namespace=namespace,
                        body=deployment
                    )
                    
                    application_results["applied_optimizations"].append({
                        "service": service_name,
                        "action": "updated_resources",
                        "status": "success"
                    })
                    
                except ApiException as e:
                    application_results["failed_optimizations"].append({
                        "service": service_name,
                        "error": str(e),
                        "status": "failed"
                    })
                except Exception as e:
                    application_results["failed_optimizations"].append({
                        "service": service_name,
                        "error": str(e),
                        "status": "failed"
                    })
            
            return application_results
            
        except Exception as e:
            logger.error(f"Optimization application failed: {e}")
            return {"error": str(e)}