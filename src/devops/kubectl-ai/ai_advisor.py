"""
Kubernetes AI Advisor using Gemini
Provides intelligent cluster management advice and troubleshooting
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

import google.generativeai as genai
from kubernetes import client

logger = logging.getLogger(__name__)


class KubernetesAIAdvisor:
    """AI-powered Kubernetes advisor using Gemini"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.model = None
        
    async def initialize(self):
        """Initialize Gemini AI model"""
        try:
            genai.configure(api_key=self.config["gemini_api_key"])
            self.model = genai.GenerativeModel(
                model_name=self.config["model_name"],
                generation_config=genai.types.GenerationConfig(
                    temperature=self.config["temperature"],
                    max_output_tokens=4000
                )
            )
            
            logger.info("Kubernetes AI Advisor initialized with Gemini")
            
        except Exception as e:
            logger.error(f"Failed to initialize AI Advisor: {e}")
            raise
    
    async def diagnose_issue(self, issue_description: str, cluster_state: Dict[str, Any]) -> Dict[str, Any]:
        """Diagnose Kubernetes issues using AI"""
        try:
            prompt = f"""
            You are an expert Kubernetes administrator and IntelliBank platform specialist. 
            Analyze the following issue and provide detailed diagnosis and resolution steps.
            
            ISSUE DESCRIPTION:
            {issue_description}
            
            CURRENT CLUSTER STATE:
            {json.dumps(cluster_state, indent=2)}
            
            CONTEXT:
            - This is the IntelliBank AI-powered banking platform
            - The cluster runs on Google Kubernetes Engine (GKE) Autopilot
            - AI agents include: risk-agent, fraud-agent, advisory-agent, orchestration-service
            - Core banking services: frontend, userservice, ledgerwriter, transactionhistory
            - Uses Istio service mesh with Ambient Mode
            - PostgreSQL and Redis for data storage
            
            Please provide:
            1. Root cause analysis
            2. Step-by-step resolution steps
            3. Specific kubectl commands to execute
            4. Prevention strategies
            5. Monitoring recommendations
            
            Format your response as JSON with the following structure:
            {
              "root_causes": ["cause1", "cause2"],
              "severity": "low|medium|high|critical",
              "resolution_steps": ["step1", "step2"],
              "suggested_commands": ["kubectl command1", "kubectl command2"],
              "prevention_strategies": ["strategy1", "strategy2"],
              "monitoring_recommendations": ["recommendation1", "recommendation2"]
            }
            """
            
            response = self.model.generate_content(prompt)
            
            try:
                diagnosis = json.loads(response.text)
                diagnosis["timestamp"] = datetime.utcnow().isoformat()
                diagnosis["ai_confidence"] = 0.85  # High confidence for structured analysis
                return diagnosis
                
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                return {
                    "root_causes": ["Analysis completed but formatting failed"],
                    "severity": "medium",
                    "resolution_steps": [response.text],
                    "suggested_commands": [],
                    "prevention_strategies": [],
                    "monitoring_recommendations": [],
                    "timestamp": datetime.utcnow().isoformat(),
                    "ai_confidence": 0.6
                }
                
        except Exception as e:
            logger.error(f"AI diagnosis failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def troubleshoot_ai_service(self, service_name: str) -> Dict[str, Any]:
        """Troubleshoot specific AI service issues"""
        try:
            # Get service-specific context
            service_context = await self._get_service_context(service_name)
            
            prompt = f"""
            You are troubleshooting the {service_name} AI service in the IntelliBank platform.
            
            SERVICE CONTEXT:
            {json.dumps(service_context, indent=2)}
            
            KNOWN AI SERVICE PATTERNS:
            - risk-agent: Handles risk assessment using Gemini AI, connects to PostgreSQL
            - fraud-agent: ML-based fraud detection with scikit-learn + Gemini analysis
            - advisory-agent: Financial advisory using Gemini's 2M token context window
            - orchestration-service: CrewAI-based multi-agent coordination
            - mcp-server: Model Context Protocol server for AI agent access
            
            Common AI service issues:
            1. Gemini API rate limits or quota exceeded
            2. Database connection issues (PostgreSQL/Redis)
            3. Memory issues with large language model processing
            4. Inter-agent communication failures
            5. Authentication/JWT token issues
            
            Provide specific troubleshooting steps for {service_name}:
            1. Identify likely issues based on service type
            2. Provide diagnostic commands
            3. Suggest resolution steps
            4. Include performance optimization tips
            
            Format as JSON:
            {
              "service_name": "{service_name}",
              "likely_issues": ["issue1", "issue2"],
              "diagnostic_commands": ["cmd1", "cmd2"],
              "resolution_steps": ["step1", "step2"],
              "performance_tips": ["tip1", "tip2"]
            }
            """
            
            response = self.model.generate_content(prompt)
            
            try:
                troubleshooting = json.loads(response.text)
                troubleshooting["timestamp"] = datetime.utcnow().isoformat()
                return troubleshooting
                
            except json.JSONDecodeError:
                return {
                    "service_name": service_name,
                    "issue_summary": response.text,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"AI troubleshooting failed: {e}")
            return {
                "error": str(e),
                "service_name": service_name,
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def answer_question(self, question: str, cluster_state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Answer general questions about cluster management"""
        try:
            cluster_context = ""
            if cluster_state:
                cluster_context = f"\nCURRENT CLUSTER STATE:\n{json.dumps(cluster_state, indent=2)}"
            
            prompt = f"""
            You are an expert Kubernetes administrator specializing in the IntelliBank AI-powered banking platform.
            
            QUESTION: {question}
            {cluster_context}
            
            PLATFORM CONTEXT:
            - IntelliBank runs on GKE Autopilot with Istio Ambient Mode
            - AI agents use Google Gemini models for financial analysis
            - Banking services are Java Spring Boot applications
            - AI agents are Python FastAPI applications
            - Uses PostgreSQL for data, Redis for caching
            - CrewAI framework for multi-agent coordination
            - Model Context Protocol (MCP) for external AI access
            
            Provide a helpful, specific answer with:
            1. Direct response to the question
            2. Relevant kubectl commands if applicable
            3. Best practices for IntelliBank platform
            4. Security considerations if relevant
            
            Format as JSON:
            {
              "answer": "detailed answer",
              "suggested_commands": ["command1", "command2"],
              "best_practices": ["practice1", "practice2"],
              "security_notes": ["note1", "note2"]
            }
            """
            
            response = self.model.generate_content(prompt)
            
            try:
                answer_data = json.loads(response.text)
                answer_data["timestamp"] = datetime.utcnow().isoformat()
                return answer_data
                
            except json.JSONDecodeError:
                return {
                    "answer": response.text,
                    "suggested_commands": [],
                    "best_practices": [],
                    "security_notes": [],
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"AI question answering failed: {e}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _get_service_context(self, service_name: str) -> Dict[str, Any]:
        """Get context information for specific service"""
        try:
            # This would integrate with cluster analyzer to get detailed service state
            return {
                "service_name": service_name,
                "service_type": "ai_agent" if "agent" in service_name else "banking_service",
                "namespace": self.config["namespace"],
                "analysis_timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get service context: {e}")
            return {
                "service_name": service_name,
                "error": str(e)
            }