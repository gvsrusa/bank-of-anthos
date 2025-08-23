"""
Pydantic models for AI Agent Orchestration Service
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from ...shared.models import FinancialInsight


class TaskType(str, Enum):
    COMPREHENSIVE_ANALYSIS = "comprehensive_analysis"
    TRANSACTION_REVIEW = "transaction_review"
    INVESTMENT_PLANNING = "investment_planning"
    RISK_ASSESSMENT = "risk_assessment"
    FRAUD_INVESTIGATION = "fraud_investigation"
    BUDGET_OPTIMIZATION = "budget_optimization"
    FINANCIAL_PLANNING = "financial_planning"


class CollaborationType(str, Enum):
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    HIERARCHICAL = "hierarchical"
    PEER_TO_PEER = "peer_to_peer"


class TaskExecutionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentType(str, Enum):
    RISK_ASSESSMENT = "risk_assessment"
    FRAUD_DETECTION = "fraud_detection"
    FINANCIAL_ADVISORY = "financial_advisory"
    ORCHESTRATION = "orchestration"


class OrchestrationRequest(BaseModel):
    """Request for agent orchestration"""
    user_id: str = Field(..., description="User identifier")
    task_type: TaskType = Field(..., description="Type of orchestration task")
    agents: List[AgentType] = Field(..., description="Agents to involve in orchestration")
    collaboration_type: CollaborationType = Field(
        default=CollaborationType.SEQUENTIAL, 
        description="How agents should collaborate"
    )
    task_description: str = Field(..., description="Natural language task description")
    context_data: Dict[str, Any] = Field(default_factory=dict, description="Additional context")
    priority: int = Field(default=5, ge=1, le=10, description="Task priority (1-10)")
    timeout_seconds: Optional[int] = Field(None, description="Task timeout override")


class AgentCollaborationRequest(BaseModel):
    """Request for direct agent-to-agent collaboration"""
    initiating_agent: AgentType = Field(..., description="Agent initiating collaboration")
    target_agents: List[AgentType] = Field(..., description="Target agents for collaboration")
    collaboration_type: CollaborationType = Field(..., description="Type of collaboration")
    shared_context: Dict[str, Any] = Field(..., description="Shared context for collaboration")
    task_objective: str = Field(..., description="Objective of the collaboration")
    max_iterations: int = Field(default=3, description="Maximum collaboration iterations")


class AgentTaskResult(BaseModel):
    """Result from individual agent task execution"""
    agent_type: AgentType = Field(..., description="Type of agent that executed task")
    agent_id: str = Field(..., description="Specific agent instance ID")
    task_id: str = Field(..., description="Task identifier")
    status: TaskExecutionStatus = Field(..., description="Task execution status")
    result_data: Dict[str, Any] = Field(..., description="Task execution results")
    insights: List[FinancialInsight] = Field(default_factory=list, description="Generated insights")
    execution_time_ms: float = Field(..., description="Execution time in milliseconds")
    confidence_score: float = Field(..., ge=0, le=1, description="Confidence in results")
    error_details: Optional[str] = Field(None, description="Error details if failed")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class CollaborationResult(BaseModel):
    """Result from agent collaboration"""
    collaboration_id: str = Field(..., description="Collaboration session identifier")
    participating_agents: List[AgentType] = Field(..., description="Agents that participated")
    collaboration_type: CollaborationType = Field(..., description="Type of collaboration used")
    iterations_completed: int = Field(..., description="Number of collaboration iterations")
    consensus_reached: bool = Field(..., description="Whether agents reached consensus")
    final_recommendation: Dict[str, Any] = Field(..., description="Final collaborative recommendation")
    individual_contributions: List[AgentTaskResult] = Field(..., description="Individual agent contributions")
    collaboration_metrics: Dict[str, Any] = Field(..., description="Collaboration performance metrics")


class OrchestrationResponse(BaseModel):
    """Response for orchestration requests"""
    orchestration_id: str = Field(..., description="Orchestration session identifier")
    user_id: str = Field(..., description="User identifier")
    task_type: TaskType = Field(..., description="Type of task orchestrated")
    status: TaskExecutionStatus = Field(..., description="Overall orchestration status")
    
    # Results from individual agents
    agent_results: List[AgentTaskResult] = Field(..., description="Results from individual agents")
    
    # Aggregated insights and recommendations
    insights: List[FinancialInsight] = Field(..., description="Consolidated insights")
    recommendations: List[str] = Field(..., description="Top recommendations from all agents")
    confidence_score: float = Field(..., ge=0, le=1, description="Overall confidence score")
    
    # Collaboration analysis
    collaboration_analysis: Optional[CollaborationResult] = Field(
        None, 
        description="Analysis of agent collaboration"
    )
    
    # Metadata
    processing_time_ms: float = Field(..., description="Total processing time")
    agents_involved: List[AgentType] = Field(..., description="Agents that participated")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")
    gemini_tokens_used: int = Field(..., description="Total Gemini tokens consumed")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: str(v)
        }


class TaskProgress(BaseModel):
    """Progress tracking for orchestration tasks"""
    task_id: str = Field(..., description="Task identifier")
    status: TaskExecutionStatus = Field(..., description="Current task status")
    progress_percentage: float = Field(..., ge=0, le=100, description="Progress percentage")
    current_agent: Optional[AgentType] = Field(None, description="Currently executing agent")
    completed_agents: List[AgentType] = Field(default_factory=list, description="Completed agents")
    estimated_completion: Optional[datetime] = Field(None, description="Estimated completion time")
    intermediate_results: List[Dict[str, Any]] = Field(default_factory=list, description="Intermediate results")


class AgentRegistration(BaseModel):
    """Agent registration information"""
    agent_id: str = Field(..., description="Unique agent identifier")
    agent_type: AgentType = Field(..., description="Type of agent")
    agent_name: str = Field(..., description="Human-readable agent name")
    agent_version: str = Field(..., description="Agent version")
    endpoint_url: str = Field(..., description="Agent API endpoint")
    capabilities: List[str] = Field(..., description="Agent capabilities")
    supported_tasks: List[TaskType] = Field(..., description="Supported task types")
    health_check_url: str = Field(..., description="Health check endpoint")
    status: str = Field(default="active", description="Agent status")
    last_heartbeat: datetime = Field(default_factory=datetime.utcnow, description="Last heartbeat")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class CrewExecutionPlan(BaseModel):
    """Execution plan for CrewAI orchestration"""
    plan_id: str = Field(..., description="Execution plan identifier")
    task_type: TaskType = Field(..., description="Type of task to execute")
    agents_sequence: List[AgentType] = Field(..., description="Sequence of agent execution")
    collaboration_strategy: CollaborationType = Field(..., description="Collaboration strategy")
    estimated_duration: int = Field(..., description="Estimated duration in seconds")
    resource_requirements: Dict[str, Any] = Field(..., description="Required resources")
    dependencies: List[str] = Field(default_factory=list, description="Task dependencies")
    success_criteria: List[str] = Field(..., description="Success criteria for completion")


class OrchestrationMetrics(BaseModel):
    """Metrics for orchestration performance"""
    total_orchestrations: int = Field(..., description="Total orchestrations executed")
    successful_orchestrations: int = Field(..., description="Successful orchestrations")
    failed_orchestrations: int = Field(..., description="Failed orchestrations")
    average_execution_time: float = Field(..., description="Average execution time in seconds")
    agent_utilization: Dict[str, float] = Field(..., description="Agent utilization rates")
    collaboration_efficiency: float = Field(..., description="Collaboration efficiency score")
    resource_usage: Dict[str, Any] = Field(..., description="Resource usage statistics")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Metrics timestamp")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }