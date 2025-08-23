"""
Main FastAPI application for AI Agent Orchestration Service
"""

import asyncio
import logging
import time
from datetime import datetime
from typing import Dict, Any, List, Optional

import structlog
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

from .config import get_config
from .auth import verify_jwt_token
from .models import (
    OrchestrationRequest, 
    OrchestrationResponse,
    AgentCollaborationRequest,
    TaskExecutionStatus
)
from .crew_orchestrator import CrewOrchestrator
from .agent_registry import AgentRegistry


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

app = FastAPI(
    title="IntelliBank AI Agent Orchestration Service",
    description="Multi-agent orchestration for financial services using CrewAI",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestration_requests = Counter(
    'orchestration_requests_total',
    'Total orchestration requests',
    ['request_type', 'status']
)

orchestration_duration = Histogram(
    'orchestration_duration_seconds',
    'Time spent processing orchestration requests',
    ['request_type']
)

crew_orchestrator = None
agent_registry = None


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global crew_orchestrator, agent_registry
    
    config = get_config()
    logger.info("Starting AI Agent Orchestration Service", config=config["agent_id"])
    
    agent_registry = AgentRegistry(config)
    await agent_registry.initialize()
    
    crew_orchestrator = CrewOrchestrator(config, agent_registry)
    await crew_orchestrator.initialize()
    
    logger.info("AI Agent Orchestration Service started successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global crew_orchestrator, agent_registry
    
    if crew_orchestrator:
        await crew_orchestrator.cleanup()
    if agent_registry:
        await agent_registry.cleanup()
    
    logger.info("AI Agent Orchestration Service shutdown complete")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    global crew_orchestrator, agent_registry
    
    if not crew_orchestrator or not agent_registry:
        raise HTTPException(status_code=503, detail="Service not ready")
    
    registry_status = await agent_registry.health_check()
    orchestrator_status = await crew_orchestrator.health_check()
    
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "orchestration-service",
        "version": "1.0.0",
        "components": {
            "agent_registry": registry_status,
            "crew_orchestrator": orchestrator_status
        }
    }


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/orchestrate", response_model=OrchestrationResponse)
async def orchestrate_agents(
    request: OrchestrationRequest,
    background_tasks: BackgroundTasks,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
) -> OrchestrationResponse:
    """
    Orchestrate multiple AI agents for complex financial tasks
    """
    start_time = time.time()
    
    try:
        logger.info(
            "Starting agent orchestration",
            user_id=request.user_id,
            task_type=request.task_type,
            agents_requested=request.agents
        )
        
        orchestration_requests.labels(
            request_type=request.task_type,
            status="started"
        ).inc()
        
        result = await crew_orchestrator.execute_collaboration(request)
        
        processing_time = (time.time() - start_time) * 1000
        
        orchestration_duration.labels(
            request_type=request.task_type
        ).observe(time.time() - start_time)
        
        orchestration_requests.labels(
            request_type=request.task_type,
            status="completed"
        ).inc()
        
        logger.info(
            "Agent orchestration completed",
            user_id=request.user_id,
            processing_time_ms=processing_time,
            insights_generated=len(result.insights)
        )
        
        return result
        
    except Exception as e:
        orchestration_requests.labels(
            request_type=request.task_type,
            status="failed"
        ).inc()
        
        logger.error(
            "Agent orchestration failed",
            user_id=request.user_id,
            error=str(e),
            exc_info=True
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Orchestration failed: {str(e)}"
        )


@app.post("/collaborate", response_model=Dict[str, Any])
async def agent_collaboration(
    request: AgentCollaborationRequest,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
) -> Dict[str, Any]:
    """
    Enable direct agent-to-agent collaboration
    """
    try:
        logger.info(
            "Starting agent collaboration",
            initiating_agent=request.initiating_agent,
            target_agents=request.target_agents,
            collaboration_type=request.collaboration_type
        )
        
        result = await crew_orchestrator.facilitate_collaboration(request)
        
        logger.info(
            "Agent collaboration completed",
            collaboration_id=result.get("collaboration_id"),
            participants=len(request.target_agents) + 1
        )
        
        return result
        
    except Exception as e:
        logger.error(
            "Agent collaboration failed",
            error=str(e),
            exc_info=True
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Collaboration failed: {str(e)}"
        )


@app.get("/agents/status")
async def get_agent_status(
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
) -> Dict[str, Any]:
    """
    Get status of all registered agents
    """
    try:
        status = await agent_registry.get_all_agent_status()
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_agents": len(status),
            "agents": status
        }
        
    except Exception as e:
        logger.error("Failed to get agent status", error=str(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve agent status"
        )


@app.get("/orchestration/tasks/{task_id}")
async def get_task_status(
    task_id: str,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
) -> Dict[str, Any]:
    """
    Get status of a specific orchestration task
    """
    try:
        status = await crew_orchestrator.get_task_status(task_id)
        if not status:
            raise HTTPException(
                status_code=404,
                detail="Task not found"
            )
        return status
        
    except Exception as e:
        logger.error("Failed to get task status", task_id=task_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve task status"
        )


if __name__ == "__main__":
    import uvicorn
    config = get_config()
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=config["port"],
        log_level=config["log_level"].lower()
    )