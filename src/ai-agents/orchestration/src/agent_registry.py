"""
Agent Registry for discovering and managing AI agents
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import httpx
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from .config import get_config
from .models import AgentRegistration, AgentType, TaskExecutionStatus


logger = logging.getLogger(__name__)


class AgentRegistry:
    """Registry for managing and discovering AI agents"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.redis_client = None
        self.db_engine = None
        self.async_session = None
        self.registered_agents: Dict[str, AgentRegistration] = {}
        self.agent_health_status: Dict[str, Dict[str, Any]] = {}
        
    async def initialize(self):
        """Initialize registry connections"""
        try:
            # Initialize Redis connection
            self.redis_client = redis.from_url(
                self.config["redis_url"],
                encoding="utf-8",
                decode_responses=True
            )
            await self.redis_client.ping()
            
            # Initialize database connection
            database_url = self.config["database_url"].replace("postgresql://", "postgresql+asyncpg://")
            self.db_engine = create_async_engine(database_url, echo=False)
            self.async_session = sessionmaker(
                self.db_engine, 
                class_=AsyncSession, 
                expire_on_commit=False
            )
            
            # Discover and register agents
            await self._discover_agents()
            
            # Start background health monitoring
            asyncio.create_task(self._health_monitor_loop())
            
            logger.info("Agent registry initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize agent registry: {e}")
            raise
    
    async def cleanup(self):
        """Cleanup registry resources"""
        if self.redis_client:
            await self.redis_client.close()
        if self.db_engine:
            await self.db_engine.dispose()
    
    async def _discover_agents(self):
        """Discover available AI agents"""
        agent_configs = [
            {
                "agent_id": "risk-agent-001",
                "agent_type": AgentType.RISK_ASSESSMENT,
                "agent_name": "Risk Assessment Agent",
                "endpoint_url": self.config["risk_agent_url"],
                "capabilities": ["risk_scoring", "compliance_check", "regulatory_analysis"],
                "supported_tasks": ["risk_assessment", "comprehensive_analysis"]
            },
            {
                "agent_id": "fraud-agent-001", 
                "agent_type": AgentType.FRAUD_DETECTION,
                "agent_name": "Fraud Detection Agent",
                "endpoint_url": self.config["fraud_agent_url"],
                "capabilities": ["fraud_detection", "anomaly_detection", "pattern_analysis"],
                "supported_tasks": ["fraud_investigation", "transaction_review"]
            },
            {
                "agent_id": "advisory-agent-001",
                "agent_type": AgentType.FINANCIAL_ADVISORY,
                "agent_name": "Financial Advisory Agent", 
                "endpoint_url": self.config["advisory_agent_url"],
                "capabilities": ["financial_analysis", "investment_advice", "budget_optimization"],
                "supported_tasks": ["investment_planning", "budget_optimization", "financial_planning"]
            }
        ]
        
        for agent_config in agent_configs:
            try:
                registration = AgentRegistration(
                    agent_id=agent_config["agent_id"],
                    agent_type=agent_config["agent_type"],
                    agent_name=agent_config["agent_name"],
                    agent_version="1.0.0",
                    endpoint_url=agent_config["endpoint_url"],
                    capabilities=agent_config["capabilities"],
                    supported_tasks=agent_config["supported_tasks"],
                    health_check_url=f"{agent_config['endpoint_url']}/health"
                )
                
                await self.register_agent(registration)
                
            except Exception as e:
                logger.error(f"Failed to register agent {agent_config['agent_id']}: {e}")
    
    async def register_agent(self, registration: AgentRegistration):
        """Register a new agent"""
        try:
            # Store in Redis for quick access
            await self.redis_client.hset(
                "agent_registry",
                registration.agent_id,
                registration.json()
            )
            
            # Store in memory cache
            self.registered_agents[registration.agent_id] = registration
            
            # Initial health check
            health_status = await self._check_agent_health(registration)
            self.agent_health_status[registration.agent_id] = health_status
            
            logger.info(f"Agent registered successfully: {registration.agent_id}")
            
        except Exception as e:
            logger.error(f"Failed to register agent {registration.agent_id}: {e}")
            raise
    
    async def get_agent(self, agent_id: str) -> Optional[AgentRegistration]:
        """Get agent by ID"""
        if agent_id in self.registered_agents:
            return self.registered_agents[agent_id]
        
        # Try Redis if not in memory
        try:
            agent_data = await self.redis_client.hget("agent_registry", agent_id)
            if agent_data:
                return AgentRegistration.parse_raw(agent_data)
        except Exception as e:
            logger.error(f"Failed to get agent {agent_id} from Redis: {e}")
        
        return None
    
    async def get_agents_by_type(self, agent_type: AgentType) -> List[AgentRegistration]:
        """Get all agents of specific type"""
        agents = []
        for agent in self.registered_agents.values():
            if agent.agent_type == agent_type and self._is_agent_healthy(agent.agent_id):
                agents.append(agent)
        return agents
    
    async def get_agents_for_task(self, task_type: TaskType) -> List[AgentRegistration]:
        """Get agents capable of handling specific task type"""
        capable_agents = []
        for agent in self.registered_agents.values():
            if (task_type.value in agent.supported_tasks and 
                self._is_agent_healthy(agent.agent_id)):
                capable_agents.append(agent)
        return capable_agents
    
    async def _check_agent_health(self, registration: AgentRegistration) -> Dict[str, Any]:
        """Check health of individual agent"""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(registration.health_check_url)
                
                if response.status_code == 200:
                    health_data = response.json()
                    return {
                        "status": "healthy",
                        "last_check": datetime.utcnow().isoformat(),
                        "response_time_ms": response.elapsed.total_seconds() * 1000,
                        "details": health_data
                    }
                else:
                    return {
                        "status": "unhealthy",
                        "last_check": datetime.utcnow().isoformat(),
                        "error": f"HTTP {response.status_code}"
                    }
                    
        except Exception as e:
            return {
                "status": "unreachable",
                "last_check": datetime.utcnow().isoformat(),
                "error": str(e)
            }
    
    def _is_agent_healthy(self, agent_id: str) -> bool:
        """Check if agent is healthy"""
        if agent_id not in self.agent_health_status:
            return False
        
        health = self.agent_health_status[agent_id]
        return health.get("status") == "healthy"
    
    async def _health_monitor_loop(self):
        """Background task to monitor agent health"""
        while True:
            try:
                for agent_id, registration in self.registered_agents.items():
                    health_status = await self._check_agent_health(registration)
                    self.agent_health_status[agent_id] = health_status
                    
                    # Update last heartbeat in registration
                    registration.last_heartbeat = datetime.utcnow()
                    
                    # Update Redis
                    await self.redis_client.hset(
                        "agent_registry",
                        agent_id,
                        registration.json()
                    )
                
                await asyncio.sleep(self.config["agent_health_check_interval"])
                
            except Exception as e:
                logger.error(f"Health monitor error: {e}")
                await asyncio.sleep(10)  # Wait before retrying
    
    async def get_all_agent_status(self) -> Dict[str, Any]:
        """Get status of all registered agents"""
        status = {}
        for agent_id, registration in self.registered_agents.items():
            health = self.agent_health_status.get(agent_id, {"status": "unknown"})
            status[agent_id] = {
                "agent_type": registration.agent_type,
                "agent_name": registration.agent_name,
                "endpoint_url": registration.endpoint_url,
                "capabilities": registration.capabilities,
                "health": health,
                "last_heartbeat": registration.last_heartbeat.isoformat()
            }
        return status
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for registry service"""
        try:
            # Check Redis connection
            await self.redis_client.ping()
            redis_status = "healthy"
        except Exception:
            redis_status = "unhealthy"
        
        healthy_agents = sum(1 for health in self.agent_health_status.values() 
                           if health.get("status") == "healthy")
        
        return {
            "status": "healthy" if redis_status == "healthy" else "degraded",
            "redis_connection": redis_status,
            "registered_agents": len(self.registered_agents),
            "healthy_agents": healthy_agents,
            "last_discovery": datetime.utcnow().isoformat()
        }
    
    async def execute_agent_task(
        self, 
        agent_id: str, 
        task_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute task on specific agent"""
        agent = await self.get_agent(agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")
        
        if not self._is_agent_healthy(agent_id):
            raise ValueError(f"Agent {agent_id} is not healthy")
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{agent.endpoint_url}/execute",
                    json=task_data,
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    raise Exception(f"Agent task failed: HTTP {response.status_code}")
                    
        except Exception as e:
            logger.error(f"Failed to execute task on agent {agent_id}: {e}")
            raise