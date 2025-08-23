"""
CrewAI-based orchestration for multi-agent financial tasks
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional

import google.generativeai as genai
from crewai import Agent, Task, Crew, Process
from crewai.tools import BaseTool
from langchain_google_genai import ChatGoogleGenerativeAI
import redis.asyncio as redis

from .config import get_config
from .models import (
    OrchestrationRequest, OrchestrationResponse, AgentTaskResult,
    AgentCollaborationRequest, CollaborationResult, TaskExecutionStatus,
    AgentType, TaskType, CollaborationType, CrewExecutionPlan
)
from .agent_registry import AgentRegistry
from ...shared.models import FinancialInsight, InsightType


logger = logging.getLogger(__name__)


class FinancialAnalysisTool(BaseTool):
    """Custom tool for financial analysis tasks"""
    name: str = "financial_analysis"
    description: str = "Analyze financial data and generate insights"
    
    def __init__(self, agent_registry: AgentRegistry, **kwargs):
        super().__init__(**kwargs)
        self.agent_registry = agent_registry
    
    def _run(self, analysis_type: str, user_data: Dict[str, Any]) -> str:
        """Execute financial analysis"""
        # This would be called synchronously by CrewAI
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(self._async_run(analysis_type, user_data))
    
    async def _async_run(self, analysis_type: str, user_data: Dict[str, Any]) -> str:
        """Async execution of financial analysis"""
        try:
            if analysis_type == "risk":
                agents = await self.agent_registry.get_agents_by_type(AgentType.RISK_ASSESSMENT)
                if agents:
                    result = await self.agent_registry.execute_agent_task(
                        agents[0].agent_id,
                        {"task": "assess_risk", "data": user_data}
                    )
                    return json.dumps(result)
            
            elif analysis_type == "fraud":
                agents = await self.agent_registry.get_agents_by_type(AgentType.FRAUD_DETECTION)
                if agents:
                    result = await self.agent_registry.execute_agent_task(
                        agents[0].agent_id,
                        {"task": "detect_fraud", "data": user_data}
                    )
                    return json.dumps(result)
            
            elif analysis_type == "advisory":
                agents = await self.agent_registry.get_agents_by_type(AgentType.FINANCIAL_ADVISORY)
                if agents:
                    result = await self.agent_registry.execute_agent_task(
                        agents[0].agent_id,
                        {"task": "analyze_finances", "data": user_data}
                    )
                    return json.dumps(result)
            
            return json.dumps({"error": "No suitable agent found"})
            
        except Exception as e:
            logger.error(f"Financial analysis tool error: {e}")
            return json.dumps({"error": str(e)})


class CrewOrchestrator:
    """Orchestrates AI agents using CrewAI framework"""
    
    def __init__(self, config: Dict[str, Any], agent_registry: AgentRegistry):
        self.config = config
        self.agent_registry = agent_registry
        self.redis_client = None
        self.llm = None
        self.active_orchestrations: Dict[str, Dict[str, Any]] = {}
        
    async def initialize(self):
        """Initialize CrewAI orchestrator"""
        try:
            # Initialize Redis for task state management
            self.redis_client = redis.from_url(
                self.config["redis_url"],
                encoding="utf-8", 
                decode_responses=True
            )
            await self.redis_client.ping()
            
            # Initialize Gemini LLM for CrewAI
            genai.configure(api_key=self.config["gemini_api_key"])
            self.llm = ChatGoogleGenerativeAI(
                model=self.config["model_name"],
                temperature=self.config["temperature"],
                google_api_key=self.config["gemini_api_key"]
            )
            
            logger.info("CrewAI orchestrator initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize CrewAI orchestrator: {e}")
            raise
    
    async def cleanup(self):
        """Cleanup orchestrator resources"""
        if self.redis_client:
            await self.redis_client.close()
    
    def _create_financial_analyst_agent(self) -> Agent:
        """Create financial analyst agent for CrewAI"""
        return Agent(
            role="Senior Financial Analyst",
            goal="Provide comprehensive financial analysis and recommendations",
            backstory="""You are a senior financial analyst with expertise in risk assessment, 
            fraud detection, and investment advisory. You coordinate with specialized AI agents 
            to provide holistic financial insights.""",
            verbose=self.config["crew_verbose"],
            allow_delegation=True,
            llm=self.llm,
            tools=[FinancialAnalysisTool(self.agent_registry)]
        )
    
    def _create_risk_specialist_agent(self) -> Agent:
        """Create risk specialist agent for CrewAI"""
        return Agent(
            role="Risk Assessment Specialist", 
            goal="Evaluate and quantify financial risks across all dimensions",
            backstory="""You are a risk assessment specialist who works with AI-powered 
            risk engines to evaluate credit risk, market risk, operational risk, and 
            regulatory compliance.""",
            verbose=self.config["crew_verbose"],
            allow_delegation=False,
            llm=self.llm,
            tools=[FinancialAnalysisTool(self.agent_registry)]
        )
    
    def _create_fraud_investigator_agent(self) -> Agent:
        """Create fraud investigator agent for CrewAI"""
        return Agent(
            role="Fraud Investigation Specialist",
            goal="Detect and investigate suspicious financial activities",
            backstory="""You are a fraud investigation specialist who uses machine learning 
            and AI to detect patterns, anomalies, and potential fraudulent activities in 
            financial transactions.""",
            verbose=self.config["crew_verbose"],
            allow_delegation=False,
            llm=self.llm,
            tools=[FinancialAnalysisTool(self.agent_registry)]
        )
    
    def _create_investment_advisor_agent(self) -> Agent:
        """Create investment advisor agent for CrewAI"""
        return Agent(
            role="Investment Advisory Specialist",
            goal="Provide personalized investment recommendations and financial planning",
            backstory="""You are an investment advisor who provides personalized 
            recommendations, portfolio optimization, and financial planning advice 
            using advanced AI analysis of market trends and individual financial profiles.""",
            verbose=self.config["crew_verbose"],
            allow_delegation=False,
            llm=self.llm,
            tools=[FinancialAnalysisTool(self.agent_registry)]
        )
    
    def _create_tasks_for_request(self, request: OrchestrationRequest) -> List[Task]:
        """Create CrewAI tasks based on orchestration request"""
        tasks = []
        
        if TaskType.COMPREHENSIVE_ANALYSIS == request.task_type:
            # Risk assessment task
            if AgentType.RISK_ASSESSMENT in request.agents:
                risk_task = Task(
                    description=f"""Conduct comprehensive risk assessment for user {request.user_id}.
                    Analyze credit risk, market exposure, and regulatory compliance.
                    Context: {request.task_description}
                    Data: {json.dumps(request.context_data)}""",
                    expected_output="Detailed risk assessment with scores and explanations",
                    agent=self._create_risk_specialist_agent()
                )
                tasks.append(risk_task)
            
            # Fraud detection task
            if AgentType.FRAUD_DETECTION in request.agents:
                fraud_task = Task(
                    description=f"""Analyze transaction patterns for fraud detection for user {request.user_id}.
                    Look for anomalies, suspicious patterns, and potential fraud indicators.
                    Context: {request.task_description}
                    Data: {json.dumps(request.context_data)}""",
                    expected_output="Fraud analysis report with risk indicators and recommendations",
                    agent=self._create_fraud_investigator_agent()
                )
                tasks.append(fraud_task)
            
            # Financial advisory task
            if AgentType.FINANCIAL_ADVISORY in request.agents:
                advisory_task = Task(
                    description=f"""Provide comprehensive financial advisory for user {request.user_id}.
                    Analyze spending patterns, investment opportunities, and budget optimization.
                    Context: {request.task_description}
                    Data: {json.dumps(request.context_data)}""",
                    expected_output="Financial advisory report with personalized recommendations",
                    agent=self._create_investment_advisor_agent()
                )
                tasks.append(advisory_task)
            
            # Coordination task
            coordination_task = Task(
                description=f"""Synthesize insights from all specialized agents to provide 
                comprehensive financial analysis for user {request.user_id}.
                Combine risk assessment, fraud analysis, and financial advisory insights 
                into actionable recommendations.
                Task: {request.task_description}""",
                expected_output="Comprehensive financial analysis with prioritized recommendations",
                agent=self._create_financial_analyst_agent(),
                context=tasks  # Use results from previous tasks
            )
            tasks.append(coordination_task)
        
        elif TaskType.RISK_ASSESSMENT == request.task_type:
            risk_task = Task(
                description=f"""Perform detailed risk assessment for user {request.user_id}.
                Context: {request.task_description}
                Data: {json.dumps(request.context_data)}""",
                expected_output="Risk assessment with detailed analysis and mitigation strategies",
                agent=self._create_risk_specialist_agent()
            )
            tasks.append(risk_task)
        
        elif TaskType.FRAUD_INVESTIGATION == request.task_type:
            fraud_task = Task(
                description=f"""Investigate potential fraud for user {request.user_id}.
                Context: {request.task_description}
                Data: {json.dumps(request.context_data)}""",
                expected_output="Fraud investigation report with findings and recommendations",
                agent=self._create_fraud_investigator_agent()
            )
            tasks.append(fraud_task)
        
        elif TaskType.INVESTMENT_PLANNING == request.task_type:
            investment_task = Task(
                description=f"""Create investment plan for user {request.user_id}.
                Context: {request.task_description}
                Data: {json.dumps(request.context_data)}""",
                expected_output="Investment plan with portfolio recommendations and strategy",
                agent=self._create_investment_advisor_agent()
            )
            tasks.append(investment_task)
        
        return tasks
    
    async def execute_collaboration(self, request: OrchestrationRequest) -> OrchestrationResponse:
        """Execute multi-agent collaboration using CrewAI"""
        orchestration_id = str(uuid.uuid4())
        start_time = time.time()
        
        try:
            logger.info(f"Starting orchestration {orchestration_id}")
            
            # Create execution plan
            plan = await self._create_execution_plan(request)
            
            # Store orchestration state
            await self._store_orchestration_state(orchestration_id, request, plan)
            
            # Create CrewAI crew
            tasks = self._create_tasks_for_request(request)
            
            # Determine process type based on collaboration type
            process_type = Process.sequential
            if request.collaboration_type == CollaborationType.PARALLEL:
                process_type = Process.sequential  # CrewAI handles parallelization internally
            elif request.collaboration_type == CollaborationType.HIERARCHICAL:
                process_type = Process.hierarchical
            
            crew = Crew(
                agents=[task.agent for task in tasks],
                tasks=tasks,
                verbose=self.config["crew_verbose"],
                memory=self.config["crew_memory_enabled"],
                process=process_type
            )
            
            # Execute crew in background thread to avoid blocking
            loop = asyncio.get_event_loop()
            crew_result = await loop.run_in_executor(
                None, 
                crew.kickoff
            )
            
            # Process results
            processing_time = (time.time() - start_time) * 1000
            
            # Extract insights from crew result
            insights = await self._extract_insights_from_result(crew_result, request.user_id)
            
            # Create agent task results
            agent_results = await self._create_agent_results(tasks, crew_result, orchestration_id)
            
            # Generate recommendations
            recommendations = await self._generate_recommendations(crew_result, insights)
            
            response = OrchestrationResponse(
                orchestration_id=orchestration_id,
                user_id=request.user_id,
                task_type=request.task_type,
                status=TaskExecutionStatus.COMPLETED,
                agent_results=agent_results,
                insights=insights,
                recommendations=recommendations,
                confidence_score=await self._calculate_confidence_score(agent_results),
                processing_time_ms=processing_time,
                agents_involved=request.agents,
                gemini_tokens_used=await self._estimate_tokens_used(crew_result)
            )
            
            # Store final result
            await self._store_orchestration_result(orchestration_id, response)
            
            logger.info(f"Orchestration {orchestration_id} completed successfully")
            return response
            
        except Exception as e:
            logger.error(f"Orchestration {orchestration_id} failed: {e}")
            
            # Store failure state
            await self._store_orchestration_error(orchestration_id, str(e))
            
            raise Exception(f"Orchestration failed: {str(e)}")
    
    async def facilitate_collaboration(self, request: AgentCollaborationRequest) -> Dict[str, Any]:
        """Facilitate direct agent-to-agent collaboration"""
        collaboration_id = str(uuid.uuid4())
        
        try:
            logger.info(f"Starting agent collaboration {collaboration_id}")
            
            # Create specialized crew for agent collaboration
            agents = []
            tasks = []
            
            # Create agents based on collaboration request
            for agent_type in [request.initiating_agent] + request.target_agents:
                if agent_type == AgentType.RISK_ASSESSMENT:
                    agents.append(self._create_risk_specialist_agent())
                elif agent_type == AgentType.FRAUD_DETECTION:
                    agents.append(self._create_fraud_investigator_agent())
                elif agent_type == AgentType.FINANCIAL_ADVISORY:
                    agents.append(self._create_investment_advisor_agent())
            
            # Create collaboration task
            collaboration_task = Task(
                description=f"""Collaborate to achieve: {request.task_objective}
                Shared context: {json.dumps(request.shared_context)}
                Each agent should contribute their expertise and build on others' insights.
                Maximum iterations: {request.max_iterations}""",
                expected_output="Collaborative analysis with consensus recommendations",
                agent=agents[0] if agents else self._create_financial_analyst_agent()
            )
            tasks.append(collaboration_task)
            
            # Create and execute crew
            crew = Crew(
                agents=agents,
                tasks=tasks,
                verbose=self.config["crew_verbose"],
                memory=True,
                process=Process.sequential
            )
            
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, crew.kickoff)
            
            return {
                "collaboration_id": collaboration_id,
                "status": "completed",
                "result": str(result),
                "participants": len(agents),
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Agent collaboration {collaboration_id} failed: {e}")
            raise
    
    async def _create_execution_plan(self, request: OrchestrationRequest) -> CrewExecutionPlan:
        """Create execution plan for orchestration"""
        plan_id = str(uuid.uuid4())
        
        # Determine agent sequence based on task type
        if request.task_type == TaskType.COMPREHENSIVE_ANALYSIS:
            # Risk first, then fraud, then advisory
            agents_sequence = [AgentType.RISK_ASSESSMENT, AgentType.FRAUD_DETECTION, AgentType.FINANCIAL_ADVISORY]
        elif request.task_type == TaskType.FRAUD_INVESTIGATION:
            agents_sequence = [AgentType.FRAUD_DETECTION, AgentType.RISK_ASSESSMENT]
        elif request.task_type == TaskType.INVESTMENT_PLANNING:
            agents_sequence = [AgentType.FINANCIAL_ADVISORY, AgentType.RISK_ASSESSMENT]
        else:
            agents_sequence = request.agents
        
        # Filter to only requested agents
        agents_sequence = [agent for agent in agents_sequence if agent in request.agents]
        
        estimated_duration = len(agents_sequence) * 30  # 30 seconds per agent baseline
        
        return CrewExecutionPlan(
            plan_id=plan_id,
            task_type=request.task_type,
            agents_sequence=agents_sequence,
            collaboration_strategy=request.collaboration_type,
            estimated_duration=estimated_duration,
            resource_requirements={"memory": "2GB", "cpu": "0.5"},
            success_criteria=[
                "All agents complete successfully",
                "Insights generated with confidence > 0.6",
                "Recommendations provided"
            ]
        )
    
    async def _extract_insights_from_result(self, crew_result: Any, user_id: str) -> List[FinancialInsight]:
        """Extract financial insights from CrewAI result"""
        insights = []
        
        try:
            result_text = str(crew_result)
            
            # Use Gemini to extract structured insights
            genai.configure(api_key=self.config["gemini_api_key"])
            model = genai.GenerativeModel(self.config["model_name"])
            
            prompt = f"""
            Analyze the following financial analysis result and extract key insights.
            Format each insight as a JSON object with these fields:
            - insight_type: one of [SPENDING_PATTERN, RISK_ALERT, INVESTMENT_OPPORTUNITY, BUDGET_RECOMMENDATION, SAVINGS_OPPORTUNITY]
            - title: brief title
            - description: detailed description
            - confidence: float between 0 and 1
            - actionable: boolean
            - priority: integer 1-10
            - category: string category
            
            Financial Analysis Result:
            {result_text}
            
            Return only a JSON array of insights, no other text.
            """
            
            response = model.generate_content(prompt)
            
            try:
                insights_data = json.loads(response.text)
                for insight_data in insights_data:
                    insight = FinancialInsight(
                        insight_id=str(uuid.uuid4()),
                        user_id=user_id,
                        insight_type=InsightType(insight_data["insight_type"]),
                        title=insight_data["title"],
                        description=insight_data["description"],
                        confidence=insight_data["confidence"],
                        actionable=insight_data["actionable"],
                        priority=insight_data["priority"],
                        category=insight_data["category"],
                        generated_by="orchestration-service",
                        created_at=datetime.utcnow()
                    )
                    insights.append(insight)
                    
            except (json.JSONDecodeError, KeyError) as e:
                logger.warning(f"Failed to parse insights from Gemini response: {e}")
                
                # Create fallback insight
                insights.append(FinancialInsight(
                    insight_id=str(uuid.uuid4()),
                    user_id=user_id,
                    insight_type=InsightType.GENERAL_ANALYSIS,
                    title="Comprehensive Financial Analysis Completed",
                    description=result_text[:500],
                    confidence=0.8,
                    actionable=True,
                    priority=5,
                    category="analysis",
                    generated_by="orchestration-service",
                    created_at=datetime.utcnow()
                ))
                
        except Exception as e:
            logger.error(f"Failed to extract insights: {e}")
        
        return insights
    
    async def _create_agent_results(
        self, 
        tasks: List[Task], 
        crew_result: Any, 
        orchestration_id: str
    ) -> List[AgentTaskResult]:
        """Create agent task results from CrewAI execution"""
        results = []
        
        for i, task in enumerate(tasks):
            # Determine agent type from task agent role
            agent_type = AgentType.RISK_ASSESSMENT
            if "Fraud" in task.agent.role:
                agent_type = AgentType.FRAUD_DETECTION
            elif "Investment" in task.agent.role or "Financial" in task.agent.role:
                agent_type = AgentType.FINANCIAL_ADVISORY
            
            result = AgentTaskResult(
                agent_type=agent_type,
                agent_id=f"{agent_type.value}-crew-{i}",
                task_id=f"{orchestration_id}-task-{i}",
                status=TaskExecutionStatus.COMPLETED,
                result_data={"output": str(crew_result)},
                execution_time_ms=1000.0,  # Placeholder
                confidence_score=0.85,
                metadata={"crew_task_index": i, "agent_role": task.agent.role}
            )
            results.append(result)
        
        return results
    
    async def _generate_recommendations(self, crew_result: Any, insights: List[FinancialInsight]) -> List[str]:
        """Generate actionable recommendations from results"""
        recommendations = []
        
        # Extract actionable insights
        for insight in insights:
            if insight.actionable and insight.priority >= 7:
                recommendations.append(insight.title)
        
        # Add general recommendations from crew result
        result_text = str(crew_result)
        if "save" in result_text.lower():
            recommendations.append("Consider increasing your savings rate")
        if "invest" in result_text.lower():
            recommendations.append("Explore diversified investment opportunities")
        if "risk" in result_text.lower():
            recommendations.append("Review and optimize your risk exposure")
        
        return recommendations[:10]  # Limit to top 10
    
    async def _calculate_confidence_score(self, agent_results: List[AgentTaskResult]) -> float:
        """Calculate overall confidence score"""
        if not agent_results:
            return 0.0
        
        total_confidence = sum(result.confidence_score for result in agent_results)
        return total_confidence / len(agent_results)
    
    async def _estimate_tokens_used(self, crew_result: Any) -> int:
        """Estimate Gemini tokens used"""
        result_length = len(str(crew_result))
        return int(result_length * 1.3)  # Rough estimation
    
    async def _store_orchestration_state(
        self, 
        orchestration_id: str, 
        request: OrchestrationRequest,
        plan: CrewExecutionPlan
    ):
        """Store orchestration state in Redis"""
        state = {
            "orchestration_id": orchestration_id,
            "request": request.dict(),
            "plan": plan.dict(),
            "status": TaskExecutionStatus.RUNNING,
            "started_at": datetime.utcnow().isoformat()
        }
        
        await self.redis_client.setex(
            f"orchestration:{orchestration_id}",
            self.config["result_cache_ttl"],
            json.dumps(state)
        )
    
    async def _store_orchestration_result(self, orchestration_id: str, response: OrchestrationResponse):
        """Store orchestration result in Redis"""
        await self.redis_client.setex(
            f"orchestration_result:{orchestration_id}",
            self.config["result_cache_ttl"],
            response.json()
        )
    
    async def _store_orchestration_error(self, orchestration_id: str, error: str):
        """Store orchestration error state"""
        error_state = {
            "orchestration_id": orchestration_id,
            "status": TaskExecutionStatus.FAILED,
            "error": error,
            "failed_at": datetime.utcnow().isoformat()
        }
        
        await self.redis_client.setex(
            f"orchestration_error:{orchestration_id}",
            self.config["result_cache_ttl"],
            json.dumps(error_state)
        )
    
    async def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get status of orchestration task"""
        try:
            # Try to get from Redis
            state = await self.redis_client.get(f"orchestration:{task_id}")
            if state:
                return json.loads(state)
            
            # Try error state
            error_state = await self.redis_client.get(f"orchestration_error:{task_id}")
            if error_state:
                return json.loads(error_state)
            
            # Try completed result
            result = await self.redis_client.get(f"orchestration_result:{task_id}")
            if result:
                return {"status": "completed", "result": json.loads(result)}
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get task status {task_id}: {e}")
            return None
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for orchestrator"""
        try:
            await self.redis_client.ping()
            redis_status = "healthy"
        except Exception:
            redis_status = "unhealthy"
        
        return {
            "status": "healthy" if redis_status == "healthy" else "degraded",
            "redis_connection": redis_status,
            "active_orchestrations": len(self.active_orchestrations),
            "crewai_initialized": self.llm is not None
        }