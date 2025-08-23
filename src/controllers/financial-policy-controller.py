#!/usr/bin/env python3
"""
Financial Policy Controller for IntelliBank
Kubernetes controller managing FinancialPolicy, RiskAssessment, and FraudDetection CRDs
"""

import asyncio
import json
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

import kopf
import yaml
from kubernetes import client, config
from kubernetes.client.rest import ApiException
import google.generativeai as genai
import httpx

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FinancialPolicyController:
    """Controller for managing financial policies and assessments"""
    
    def __init__(self):
        self.config = self._load_config()
        self.model = None
        self.k8s_client = None
        self.ai_agent_clients = {}
        
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from environment"""
        return {
            "gemini_api_key": os.getenv("GEMINI_API_KEY"),
            "model_name": os.getenv("GEMINI_MODEL", "gemini-1.5-pro"),
            "namespace": os.getenv("KUBERNETES_NAMESPACE", "intellibank"),
            "risk_agent_url": os.getenv("RISK_AGENT_URL", "http://risk-agent:8001"),
            "fraud_agent_url": os.getenv("FRAUD_AGENT_URL", "http://fraud-agent:8002"),
            "advisory_agent_url": os.getenv("ADVISORY_AGENT_URL", "http://advisory-agent:8003"),
            "orchestration_url": os.getenv("ORCHESTRATION_SERVICE_URL", "http://orchestration-service:8004")
        }
    
    async def initialize(self):
        """Initialize AI model and Kubernetes clients"""
        try:
            # Initialize Gemini
            if self.config.get("gemini_api_key"):
                genai.configure(api_key=self.config["gemini_api_key"])
                self.model = genai.GenerativeModel(
                    model_name=self.config["model_name"],
                    generation_config=genai.types.GenerationConfig(
                        temperature=0.1,
                        max_output_tokens=4000
                    )
                )
            
            # Initialize Kubernetes client
            try:
                config.load_incluster_config()
            except:
                config.load_kube_config()
            
            self.k8s_client = client.ApiClient()
            
            # Initialize HTTP clients for AI agents
            self.ai_agent_clients = {
                "risk-agent": httpx.AsyncClient(base_url=self.config["risk_agent_url"]),
                "fraud-agent": httpx.AsyncClient(base_url=self.config["fraud_agent_url"]),
                "advisory-agent": httpx.AsyncClient(base_url=self.config["advisory_agent_url"]),
                "orchestration-service": httpx.AsyncClient(base_url=self.config["orchestration_url"])
            }
            
            logger.info("Financial Policy Controller initialized")
            
        except Exception as e:
            logger.error(f"Controller initialization failed: {e}")
            raise


# Initialize controller instance
controller = FinancialPolicyController()


@kopf.on.startup()
async def startup_handler(logger, **kwargs):
    """Handle controller startup"""
    await controller.initialize()
    logger.info("IntelliBank Financial Policy Controller started")


@kopf.on.create('intellibank.com', 'v1', 'financialpolicies')
async def create_financial_policy(body, meta, spec, logger, **kwargs):
    """Handle FinancialPolicy creation"""
    try:
        policy_name = meta['name']
        namespace = meta['namespace']
        
        logger.info(f"Creating FinancialPolicy: {policy_name}")
        
        # Validate policy configuration
        validation_result = await validate_policy_config(spec)
        if not validation_result.get("valid"):
            raise kopf.PermanentError(f"Policy validation failed: {validation_result.get('error')}")
        
        # Initialize policy monitoring
        await setup_policy_monitoring(policy_name, namespace, spec)
        
        # Update policy status
        await update_policy_status(policy_name, namespace, {
            "state": "active",
            "lastEvaluated": datetime.utcnow().isoformat(),
            "violationsToday": 0,
            "aiAgentHealth": "healthy",
            "complianceScore": 95.0
        })
        
        logger.info(f"FinancialPolicy {policy_name} created successfully")
        
    except Exception as e:
        logger.error(f"Failed to create FinancialPolicy: {e}")
        raise


@kopf.on.update('intellibank.com', 'v1', 'financialpolicies')
async def update_financial_policy(body, meta, spec, status, old, new, diff, logger, **kwargs):
    """Handle FinancialPolicy updates"""
    try:
        policy_name = meta['name']
        namespace = meta['namespace']
        
        logger.info(f"Updating FinancialPolicy: {policy_name}")
        
        # Validate updated configuration
        validation_result = await validate_policy_config(spec)
        if not validation_result.get("valid"):
            raise kopf.PermanentError(f"Policy update validation failed: {validation_result.get('error')}")
        
        # Reconfigure monitoring based on changes
        if any(change[0] in ['enforcement', 'rules', 'aiConfiguration'] for change in diff):
            await setup_policy_monitoring(policy_name, namespace, spec)
        
        # Update status to reflect changes
        await update_policy_status(policy_name, namespace, {
            "lastEvaluated": datetime.utcnow().isoformat()
        })
        
        logger.info(f"FinancialPolicy {policy_name} updated successfully")
        
    except Exception as e:
        logger.error(f"Failed to update FinancialPolicy: {e}")
        raise


@kopf.on.delete('intellibank.com', 'v1', 'financialpolicies')
async def delete_financial_policy(body, meta, logger, **kwargs):
    """Handle FinancialPolicy deletion"""
    try:
        policy_name = meta['name']
        namespace = meta['namespace']
        
        logger.info(f"Deleting FinancialPolicy: {policy_name}")
        
        # Clean up policy monitoring
        await cleanup_policy_monitoring(policy_name, namespace)
        
        logger.info(f"FinancialPolicy {policy_name} deleted successfully")
        
    except Exception as e:
        logger.error(f"Failed to delete FinancialPolicy: {e}")


@kopf.on.create('intellibank.com', 'v1', 'riskassessments')
async def process_risk_assessment(body, meta, spec, logger, **kwargs):
    """Process RiskAssessment requests"""
    try:
        assessment_name = meta['name']
        namespace = meta['namespace']
        
        logger.info(f"Processing RiskAssessment: {assessment_name}")
        
        # Update status to processing
        await update_risk_assessment_status(assessment_name, namespace, {
            "phase": "processing"
        })
        
        # Call appropriate AI agent for assessment
        ai_agent = spec.get("aiConfiguration", {}).get("aiAgent", "risk-agent")
        assessment_result = await call_ai_agent_for_assessment(ai_agent, spec)
        
        # Update status with results
        await update_risk_assessment_status(assessment_name, namespace, {
            "phase": "completed",
            "riskScore": assessment_result.get("riskScore", 0),
            "riskCategory": assessment_result.get("riskCategory", "medium"),
            "recommendation": assessment_result.get("recommendation", "review"),
            "confidence": assessment_result.get("confidence", 0.5),
            "reasoning": assessment_result.get("reasoning", ""),
            "processedAt": datetime.utcnow().isoformat(),
            "processingTime": assessment_result.get("processingTime", 0),
            "aiAgent": ai_agent,
            "complianceFlags": assessment_result.get("complianceFlags", [])
        })
        
        # Check if assessment triggers any policies
        await check_policy_violations(assessment_result, spec)
        
        logger.info(f"RiskAssessment {assessment_name} completed")
        
    except Exception as e:
        logger.error(f"RiskAssessment processing failed: {e}")
        await update_risk_assessment_status(assessment_name, namespace, {
            "phase": "failed",
            "error": str(e)
        })


@kopf.on.create('intellibank.com', 'v1', 'frauddetections')
async def process_fraud_detection(body, meta, spec, logger, **kwargs):
    """Process FraudDetection requests"""
    try:
        detection_name = meta['name']
        namespace = meta['namespace']
        
        logger.info(f"Processing FraudDetection: {detection_name}")
        
        # Update status to analyzing
        await update_fraud_detection_status(detection_name, namespace, {
            "phase": "analyzing"
        })
        
        # Perform fraud analysis using specified model
        detection_model = spec.get("detectionModel", "hybrid")
        fraud_result = await perform_fraud_analysis(detection_model, spec)
        
        # Update status with results
        await update_fraud_detection_status(detection_name, namespace, {
            "phase": "completed",
            "fraudScore": fraud_result.get("fraudScore", 0),
            "fraudProbability": fraud_result.get("fraudProbability", 0.0),
            "decision": fraud_result.get("decision", "inconclusive"),
            "confidence": fraud_result.get("confidence", 0.5),
            "mlResults": fraud_result.get("mlResults", {}),
            "aiAnalysis": fraud_result.get("aiAnalysis", {}),
            "detectionTime": fraud_result.get("detectionTime", 0),
            "alertsTriggered": fraud_result.get("alertsTriggered", []),
            "investigationRequired": fraud_result.get("investigationRequired", False)
        })
        
        # Trigger alerts if fraud detected
        if fraud_result.get("fraudScore", 0) > 70:
            await trigger_fraud_alerts(fraud_result, spec)
        
        logger.info(f"FraudDetection {detection_name} completed")
        
    except Exception as e:
        logger.error(f"FraudDetection processing failed: {e}")
        await update_fraud_detection_status(detection_name, namespace, {
            "phase": "failed",
            "error": str(e)
        })


@kopf.timer('intellibank.com', 'v1', 'financialpolicies', interval=60)
async def monitor_policies(body, meta, spec, status, logger, **kwargs):
    """Monitor financial policies and update compliance metrics"""
    try:
        policy_name = meta['name']
        namespace = meta['namespace']
        
        # Skip if policy is not active
        if status.get("state") != "active":
            return
        
        # Collect compliance metrics
        compliance_metrics = await collect_compliance_metrics(policy_name, spec)
        
        # Update policy status with current metrics
        await update_policy_status(policy_name, namespace, {
            "lastEvaluated": datetime.utcnow().isoformat(),
            "violationsToday": compliance_metrics.get("violationsToday", 0),
            "complianceScore": compliance_metrics.get("complianceScore", 95.0),
            "aiAgentHealth": compliance_metrics.get("aiAgentHealth", "healthy")
        })
        
    except Exception as e:
        logger.error(f"Policy monitoring failed for {meta['name']}: {e}")


async def validate_policy_config(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Validate financial policy configuration"""
    try:
        # Basic validation
        required_fields = ["policyType", "severity", "description", "rules", "enforcement"]
        for field in required_fields:
            if field not in spec:
                return {"valid": False, "error": f"Missing required field: {field}"}
        
        # Validate enforcement configuration
        enforcement = spec.get("enforcement", {})
        if "aiAgent" in enforcement:
            ai_agent = enforcement["aiAgent"]
            if ai_agent not in controller.ai_agent_clients:
                return {"valid": False, "error": f"Unknown AI agent: {ai_agent}"}
        
        # Validate AI configuration if present
        if "aiConfiguration" in spec:
            ai_config = spec["aiConfiguration"]
            if "geminiModel" in ai_config:
                model = ai_config["geminiModel"]
                if model not in ["gemini-1.5-pro", "gemini-1.5-flash"]:
                    return {"valid": False, "error": f"Unsupported model: {model}"}
        
        return {"valid": True}
        
    except Exception as e:
        return {"valid": False, "error": str(e)}


async def setup_policy_monitoring(policy_name: str, namespace: str, spec: Dict[str, Any]):
    """Setup monitoring for a financial policy"""
    try:
        # In a real implementation, this would configure monitoring systems
        # For now, we'll log the setup
        ai_agent = spec.get("enforcement", {}).get("aiAgent", "unknown")
        logger.info(f"Setting up monitoring for policy {policy_name} with agent {ai_agent}")
        
    except Exception as e:
        logger.error(f"Failed to setup monitoring for policy {policy_name}: {e}")


async def cleanup_policy_monitoring(policy_name: str, namespace: str):
    """Clean up monitoring for a deleted policy"""
    try:
        # In a real implementation, this would clean up monitoring configurations
        logger.info(f"Cleaning up monitoring for policy {policy_name}")
        
    except Exception as e:
        logger.error(f"Failed to cleanup monitoring for policy {policy_name}: {e}")


async def call_ai_agent_for_assessment(ai_agent: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    """Call AI agent to perform risk assessment"""
    try:
        if ai_agent not in controller.ai_agent_clients:
            raise ValueError(f"Unknown AI agent: {ai_agent}")
        
        client = controller.ai_agent_clients[ai_agent]
        
        # Prepare assessment request
        assessment_request = {
            "transaction_id": spec.get("transactionId"),
            "customer_id": spec.get("customerId"),
            "assessment_type": spec.get("assessmentType"),
            "input_data": spec.get("inputData", {}),
            "ai_configuration": spec.get("aiConfiguration", {})
        }
        
        # Make request to AI agent
        response = await client.post("/assess", json=assessment_request, timeout=30.0)
        
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"AI agent request failed with status {response.status_code}")
            
    except Exception as e:
        logger.error(f"AI agent assessment failed: {e}")
        return {
            "riskScore": 50,
            "riskCategory": "medium",
            "recommendation": "review",
            "confidence": 0.1,
            "reasoning": f"Assessment failed: {str(e)}",
            "processingTime": 0,
            "complianceFlags": ["assessment_error"]
        }


async def perform_fraud_analysis(detection_model: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    """Perform fraud analysis using specified model"""
    try:
        client = controller.ai_agent_clients.get("fraud-agent")
        if not client:
            raise ValueError("Fraud agent not available")
        
        # Prepare fraud detection request
        detection_request = {
            "transaction_id": spec.get("transactionId"),
            "customer_id": spec.get("customerId"),
            "detection_model": detection_model,
            "input_features": spec.get("inputFeatures", {}),
            "thresholds": spec.get("thresholds", {})
        }
        
        # Make request to fraud agent
        response = await client.post("/detect", json=detection_request, timeout=30.0)
        
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Fraud agent request failed with status {response.status_code}")
            
    except Exception as e:
        logger.error(f"Fraud analysis failed: {e}")
        return {
            "fraudScore": 0,
            "fraudProbability": 0.0,
            "decision": "inconclusive",
            "confidence": 0.1,
            "mlResults": {"error": str(e)},
            "aiAnalysis": {"reasoning": f"Analysis failed: {str(e)}"},
            "detectionTime": 0,
            "alertsTriggered": [],
            "investigationRequired": True
        }


async def check_policy_violations(assessment_result: Dict[str, Any], spec: Dict[str, Any]):
    """Check if assessment results violate any policies"""
    try:
        # In a real implementation, this would check assessment results against active policies
        # and trigger appropriate actions
        risk_score = assessment_result.get("riskScore", 0)
        
        if risk_score > 80:
            logger.warning(f"High risk score detected: {risk_score} for transaction {spec.get('transactionId')}")
            # Would trigger policy enforcement actions here
            
    except Exception as e:
        logger.error(f"Policy violation check failed: {e}")


async def trigger_fraud_alerts(fraud_result: Dict[str, Any], spec: Dict[str, Any]):
    """Trigger fraud alerts and notifications"""
    try:
        fraud_score = fraud_result.get("fraudScore", 0)
        transaction_id = spec.get("transactionId")
        
        logger.warning(f"Fraud detected: Score {fraud_score} for transaction {transaction_id}")
        
        # In a real implementation, this would:
        # - Send alerts to fraud team
        # - Block transaction if score > threshold
        # - Create investigation case
        # - Update customer risk profile
        
    except Exception as e:
        logger.error(f"Fraud alert triggering failed: {e}")


async def collect_compliance_metrics(policy_name: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    """Collect compliance metrics for a policy"""
    try:
        # In a real implementation, this would query monitoring systems
        # For now, return simulated metrics
        return {
            "violationsToday": 0,
            "complianceScore": 98.5,
            "aiAgentHealth": "healthy"
        }
        
    except Exception as e:
        logger.error(f"Compliance metrics collection failed: {e}")
        return {
            "violationsToday": 0,
            "complianceScore": 50.0,
            "aiAgentHealth": "unknown"
        }


async def update_policy_status(name: str, namespace: str, status_update: Dict[str, Any]):
    """Update FinancialPolicy status"""
    try:
        custom_api = client.CustomObjectsApi()
        
        # Get current policy
        current_policy = custom_api.get_namespaced_custom_object(
            group="intellibank.com",
            version="v1",
            namespace=namespace,
            plural="financialpolicies",
            name=name
        )
        
        # Update status
        if "status" not in current_policy:
            current_policy["status"] = {}
        current_policy["status"].update(status_update)
        
        # Patch the policy
        custom_api.patch_namespaced_custom_object(
            group="intellibank.com",
            version="v1",
            namespace=namespace,
            plural="financialpolicies",
            name=name,
            body=current_policy
        )
        
    except Exception as e:
        logger.error(f"Failed to update policy status: {e}")


async def update_risk_assessment_status(name: str, namespace: str, status_update: Dict[str, Any]):
    """Update RiskAssessment status"""
    try:
        custom_api = client.CustomObjectsApi()
        
        # Get current assessment
        current_assessment = custom_api.get_namespaced_custom_object(
            group="intellibank.com",
            version="v1",
            namespace=namespace,
            plural="riskassessments",
            name=name
        )
        
        # Update status
        if "status" not in current_assessment:
            current_assessment["status"] = {}
        current_assessment["status"].update(status_update)
        
        # Patch the assessment
        custom_api.patch_namespaced_custom_object(
            group="intellibank.com",
            version="v1",
            namespace=namespace,
            plural="riskassessments",
            name=name,
            body=current_assessment
        )
        
    except Exception as e:
        logger.error(f"Failed to update risk assessment status: {e}")


async def update_fraud_detection_status(name: str, namespace: str, status_update: Dict[str, Any]):
    """Update FraudDetection status"""
    try:
        custom_api = client.CustomObjectsApi()
        
        # Get current detection
        current_detection = custom_api.get_namespaced_custom_object(
            group="intellibank.com",
            version="v1",
            namespace=namespace,
            plural="frauddetections",
            name=name
        )
        
        # Update status
        if "status" not in current_detection:
            current_detection["status"] = {}
        current_detection["status"].update(status_update)
        
        # Patch the detection
        custom_api.patch_namespaced_custom_object(
            group="intellibank.com",
            version="v1",
            namespace=namespace,
            plural="frauddetections",
            name=name,
            body=current_detection
        )
        
    except Exception as e:
        logger.error(f"Failed to update fraud detection status: {e}")


if __name__ == "__main__":
    kopf.run()