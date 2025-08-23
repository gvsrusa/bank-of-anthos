"""
Agent-to-Agent (A2A) Protocol Communication Module
Implements direct communication between AI agents using structured protocols
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from enum import Enum

import httpx
import redis.asyncio as redis
from pydantic import BaseModel, Field

from .config import get_config
from .models import AgentType, TaskExecutionStatus
from .agent_registry import AgentRegistry


logger = logging.getLogger(__name__)


class MessageType(str, Enum):
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    HANDSHAKE = "handshake"
    HEARTBEAT = "heartbeat"
    ERROR = "error"


class ProtocolVersion(str, Enum):
    V1_0 = "1.0"


class A2AMessage(BaseModel):
    """Base A2A protocol message structure"""
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    protocol_version: ProtocolVersion = Field(default=ProtocolVersion.V1_0)
    message_type: MessageType = Field(...)
    sender_agent_id: str = Field(...)
    sender_agent_type: AgentType = Field(...)
    recipient_agent_id: str = Field(...)
    recipient_agent_type: AgentType = Field(...)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    correlation_id: Optional[str] = Field(None, description="For request-response correlation")
    payload: Dict[str, Any] = Field(...)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class A2ARequest(A2AMessage):
    """A2A request message"""
    message_type: MessageType = Field(default=MessageType.REQUEST)
    timeout_seconds: int = Field(default=30)
    requires_response: bool = Field(default=True)


class A2AResponse(A2AMessage):
    """A2A response message"""
    message_type: MessageType = Field(default=MessageType.RESPONSE)
    success: bool = Field(...)
    error_details: Optional[str] = Field(None)


class A2ANotification(A2AMessage):
    """A2A notification message"""
    message_type: MessageType = Field(default=MessageType.NOTIFICATION)
    broadcast: bool = Field(default=False)


class CollaborationSession(BaseModel):
    """Active collaboration session between agents"""
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    participating_agents: List[str] = Field(...)
    session_type: str = Field(...)
    started_at: datetime = Field(default_factory=datetime.utcnow)
    last_activity: datetime = Field(default_factory=datetime.utcnow)
    shared_context: Dict[str, Any] = Field(default_factory=dict)
    status: str = Field(default="active")
    message_history: List[str] = Field(default_factory=list)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class A2AProtocolHandler:
    """Handles Agent-to-Agent protocol communication"""
    
    def __init__(self, config: Dict[str, Any], agent_registry: AgentRegistry):
        self.config = config
        self.agent_registry = agent_registry
        self.redis_client = None
        self.message_handlers: Dict[MessageType, Callable] = {}
        self.active_sessions: Dict[str, CollaborationSession] = {}
        self.message_queue_prefix = "a2a_messages"
        
    async def initialize(self):
        """Initialize A2A protocol handler"""
        try:
            # Initialize Redis for message passing
            self.redis_client = redis.from_url(
                self.config["redis_url"],
                encoding="utf-8",
                decode_responses=True
            )
            await self.redis_client.ping()
            
            # Register message handlers
            self._register_message_handlers()
            
            # Start message processing loop
            asyncio.create_task(self._message_processing_loop())
            
            logger.info("A2A protocol handler initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize A2A protocol handler: {e}")
            raise
    
    def _register_message_handlers(self):
        """Register handlers for different message types"""
        self.message_handlers = {
            MessageType.REQUEST: self._handle_request,
            MessageType.RESPONSE: self._handle_response,
            MessageType.NOTIFICATION: self._handle_notification,
            MessageType.HANDSHAKE: self._handle_handshake,
            MessageType.HEARTBEAT: self._handle_heartbeat,
            MessageType.ERROR: self._handle_error
        }
    
    async def send_message(self, message: A2AMessage) -> Optional[A2AResponse]:
        """Send message to another agent"""
        try:
            # Validate recipient agent exists
            recipient = await self.agent_registry.get_agent(message.recipient_agent_id)
            if not recipient:
                raise ValueError(f"Recipient agent {message.recipient_agent_id} not found")
            
            # Store message in Redis
            message_key = f"{self.message_queue_prefix}:{message.recipient_agent_id}"
            await self.redis_client.lpush(message_key, message.json())
            
            # Set TTL for message cleanup
            await self.redis_client.expire(message_key, 3600)  # 1 hour TTL
            
            logger.debug(f"Message {message.message_id} sent to {message.recipient_agent_id}")
            
            # If request requires response, wait for it
            if isinstance(message, A2ARequest) and message.requires_response:
                return await self._wait_for_response(message)
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to send A2A message: {e}")
            raise
    
    async def _wait_for_response(self, request: A2ARequest) -> Optional[A2AResponse]:
        """Wait for response to a request message"""
        response_key = f"a2a_responses:{request.message_id}"
        
        try:
            # Wait for response with timeout
            for _ in range(request.timeout_seconds):
                response_data = await self.redis_client.get(response_key)
                if response_data:
                    await self.redis_client.delete(response_key)
                    return A2AResponse.parse_raw(response_data)
                await asyncio.sleep(1)
            
            logger.warning(f"Timeout waiting for response to message {request.message_id}")
            return None
            
        except Exception as e:
            logger.error(f"Error waiting for response: {e}")
            return None
    
    async def _message_processing_loop(self):
        """Background loop to process incoming messages"""
        while True:
            try:
                # Get all agent message queues
                for agent_id in self.agent_registry.registered_agents.keys():
                    message_key = f"{self.message_queue_prefix}:{agent_id}"
                    
                    # Process messages for this agent
                    while True:
                        message_data = await self.redis_client.rpop(message_key)
                        if not message_data:
                            break
                        
                        try:
                            message = A2AMessage.parse_raw(message_data)
                            await self._process_message(message)
                        except Exception as e:
                            logger.error(f"Failed to process message: {e}")
                
                await asyncio.sleep(1)  # Brief pause between iterations
                
            except Exception as e:
                logger.error(f"Message processing loop error: {e}")
                await asyncio.sleep(5)  # Wait before retrying
    
    async def _process_message(self, message: A2AMessage):
        """Process individual A2A message"""
        try:
            handler = self.message_handlers.get(message.message_type)
            if handler:
                await handler(message)
            else:
                logger.warning(f"No handler for message type {message.message_type}")
                
        except Exception as e:
            logger.error(f"Error processing message {message.message_id}: {e}")
            
            # Send error response if needed
            if isinstance(message, A2ARequest) and message.requires_response:
                error_response = A2AResponse(
                    sender_agent_id=message.recipient_agent_id,
                    sender_agent_type=message.recipient_agent_type,
                    recipient_agent_id=message.sender_agent_id,
                    recipient_agent_type=message.sender_agent_type,
                    correlation_id=message.message_id,
                    payload={"error": str(e)},
                    success=False,
                    error_details=str(e)
                )
                await self._send_response(error_response)
    
    async def _handle_request(self, message: A2AMessage):
        """Handle incoming request message"""
        logger.info(f"Handling A2A request {message.message_id} from {message.sender_agent_id}")
        
        try:
            # Route request to appropriate agent
            result = await self.agent_registry.execute_agent_task(
                message.recipient_agent_id,
                message.payload
            )
            
            # Send response
            response = A2AResponse(
                sender_agent_id=message.recipient_agent_id,
                sender_agent_type=message.recipient_agent_type,
                recipient_agent_id=message.sender_agent_id,
                recipient_agent_type=message.sender_agent_type,
                correlation_id=message.message_id,
                payload=result,
                success=True
            )
            
            await self._send_response(response)
            
        except Exception as e:
            logger.error(f"Failed to handle request {message.message_id}: {e}")
            raise
    
    async def _handle_response(self, message: A2AMessage):
        """Handle response message"""
        logger.debug(f"Received A2A response {message.message_id}")
        
        # Store response for correlation
        if message.correlation_id:
            response_key = f"a2a_responses:{message.correlation_id}"
            await self.redis_client.setex(response_key, 300, message.json())  # 5 min TTL
    
    async def _handle_notification(self, message: A2AMessage):
        """Handle notification message"""
        logger.info(f"Received A2A notification from {message.sender_agent_id}")
        
        # Process notification based on payload
        notification_type = message.payload.get("type")
        
        if notification_type == "agent_status_change":
            # Handle agent status change
            agent_id = message.payload.get("agent_id")
            new_status = message.payload.get("status")
            logger.info(f"Agent {agent_id} status changed to {new_status}")
            
        elif notification_type == "collaboration_invite":
            # Handle collaboration invitation
            await self._handle_collaboration_invite(message)
            
        elif notification_type == "task_completion":
            # Handle task completion notification
            await self._handle_task_completion_notification(message)
    
    async def _handle_handshake(self, message: A2AMessage):
        """Handle handshake message for agent discovery"""
        logger.info(f"Received handshake from {message.sender_agent_id}")
        
        # Respond with our capabilities
        response = A2AResponse(
            sender_agent_id="orchestration-service-001",
            sender_agent_type=AgentType.ORCHESTRATION,
            recipient_agent_id=message.sender_agent_id,
            recipient_agent_type=message.sender_agent_type,
            correlation_id=message.message_id,
            payload={
                "capabilities": ["orchestration", "coordination", "task_management"],
                "supported_protocols": ["A2A-1.0"],
                "status": "ready"
            },
            success=True
        )
        
        await self._send_response(response)
    
    async def _handle_heartbeat(self, message: A2AMessage):
        """Handle heartbeat message"""
        logger.debug(f"Received heartbeat from {message.sender_agent_id}")
        
        # Update agent last seen time
        agent = await self.agent_registry.get_agent(message.sender_agent_id)
        if agent:
            agent.last_heartbeat = datetime.utcnow()
    
    async def _handle_error(self, message: A2AMessage):
        """Handle error message"""
        logger.error(f"Received error from {message.sender_agent_id}: {message.payload}")
    
    async def _handle_collaboration_invite(self, message: A2AMessage):
        """Handle collaboration invitation"""
        session_id = message.payload.get("session_id")
        session_type = message.payload.get("session_type", "general")
        
        # Create collaboration session
        session = CollaborationSession(
            session_id=session_id,
            participating_agents=[message.sender_agent_id, message.recipient_agent_id],
            session_type=session_type,
            shared_context=message.payload.get("context", {})
        )
        
        self.active_sessions[session_id] = session
        
        # Store in Redis
        await self.redis_client.setex(
            f"collaboration_session:{session_id}",
            3600,  # 1 hour TTL
            session.json()
        )
        
        logger.info(f"Created collaboration session {session_id}")
    
    async def _handle_task_completion_notification(self, message: A2AMessage):
        """Handle task completion notification"""
        task_id = message.payload.get("task_id")
        result = message.payload.get("result")
        
        logger.info(f"Task {task_id} completed by {message.sender_agent_id}")
        
        # Store task result
        await self.redis_client.setex(
            f"task_result:{task_id}",
            3600,
            json.dumps({
                "agent_id": message.sender_agent_id,
                "result": result,
                "completed_at": datetime.utcnow().isoformat()
            })
        )
    
    async def _send_response(self, response: A2AResponse):
        """Send response message"""
        response_key = f"a2a_responses:{response.correlation_id}"
        await self.redis_client.setex(response_key, 300, response.json())
    
    async def initiate_collaboration(
        self, 
        initiating_agent_id: str,
        target_agent_ids: List[str],
        collaboration_type: str,
        shared_context: Dict[str, Any]
    ) -> str:
        """Initiate collaboration session between agents"""
        session_id = str(uuid.uuid4())
        
        try:
            # Create collaboration session
            session = CollaborationSession(
                session_id=session_id,
                participating_agents=[initiating_agent_id] + target_agent_ids,
                session_type=collaboration_type,
                shared_context=shared_context
            )
            
            self.active_sessions[session_id] = session
            
            # Send collaboration invites to target agents
            for target_agent_id in target_agent_ids:
                target_agent = await self.agent_registry.get_agent(target_agent_id)
                if target_agent:
                    invite_message = A2ANotification(
                        sender_agent_id=initiating_agent_id,
                        sender_agent_type=AgentType.ORCHESTRATION,  # Orchestrator facilitates
                        recipient_agent_id=target_agent_id,
                        recipient_agent_type=target_agent.agent_type,
                        payload={
                            "type": "collaboration_invite",
                            "session_id": session_id,
                            "session_type": collaboration_type,
                            "context": shared_context,
                            "initiating_agent": initiating_agent_id
                        }
                    )
                    
                    await self.send_message(invite_message)
            
            logger.info(f"Initiated collaboration session {session_id}")
            return session_id
            
        except Exception as e:
            logger.error(f"Failed to initiate collaboration: {e}")
            raise
    
    async def broadcast_notification(
        self, 
        sender_agent_id: str,
        notification_type: str,
        payload: Dict[str, Any]
    ):
        """Broadcast notification to all agents"""
        try:
            for agent_id in self.agent_registry.registered_agents.keys():
                if agent_id != sender_agent_id:  # Don't send to self
                    agent = await self.agent_registry.get_agent(agent_id)
                    if agent:
                        notification = A2ANotification(
                            sender_agent_id=sender_agent_id,
                            sender_agent_type=AgentType.ORCHESTRATION,
                            recipient_agent_id=agent_id,
                            recipient_agent_type=agent.agent_type,
                            payload={
                                "type": notification_type,
                                **payload
                            },
                            broadcast=True
                        )
                        
                        await self.send_message(notification)
            
            logger.info(f"Broadcast notification {notification_type} from {sender_agent_id}")
            
        except Exception as e:
            logger.error(f"Failed to broadcast notification: {e}")
            raise
    
    async def request_agent_collaboration(
        self,
        requesting_agent_id: str,
        target_agent_id: str,
        task_description: str,
        shared_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Request collaboration from another agent"""
        try:
            target_agent = await self.agent_registry.get_agent(target_agent_id)
            if not target_agent:
                raise ValueError(f"Target agent {target_agent_id} not found")
            
            # Create collaboration request
            request = A2ARequest(
                sender_agent_id=requesting_agent_id,
                sender_agent_type=AgentType.ORCHESTRATION,
                recipient_agent_id=target_agent_id,
                recipient_agent_type=target_agent.agent_type,
                payload={
                    "task": "collaborate",
                    "description": task_description,
                    "shared_data": shared_data,
                    "collaboration_type": "peer_to_peer"
                },
                timeout_seconds=self.config["collaboration_timeout"]
            )
            
            response = await self.send_message(request)
            
            if response and response.success:
                return response.payload
            else:
                error_detail = response.error_details if response else "No response received"
                raise Exception(f"Collaboration request failed: {error_detail}")
                
        except Exception as e:
            logger.error(f"Failed to request agent collaboration: {e}")
            raise
    
    async def get_collaboration_session(self, session_id: str) -> Optional[CollaborationSession]:
        """Get collaboration session by ID"""
        if session_id in self.active_sessions:
            return self.active_sessions[session_id]
        
        # Try Redis
        try:
            session_data = await self.redis_client.get(f"collaboration_session:{session_id}")
            if session_data:
                return CollaborationSession.parse_raw(session_data)
        except Exception as e:
            logger.error(f"Failed to get collaboration session from Redis: {e}")
        
        return None
    
    async def end_collaboration_session(self, session_id: str):
        """End collaboration session"""
        try:
            session = await self.get_collaboration_session(session_id)
            if session:
                session.status = "ended"
                session.last_activity = datetime.utcnow()
                
                # Notify participants
                for agent_id in session.participating_agents:
                    agent = await self.agent_registry.get_agent(agent_id)
                    if agent:
                        notification = A2ANotification(
                            sender_agent_id="orchestration-service-001",
                            sender_agent_type=AgentType.ORCHESTRATION,
                            recipient_agent_id=agent_id,
                            recipient_agent_type=agent.agent_type,
                            payload={
                                "type": "collaboration_ended",
                                "session_id": session_id
                            }
                        )
                        await self.send_message(notification)
                
                # Clean up
                if session_id in self.active_sessions:
                    del self.active_sessions[session_id]
                
                await self.redis_client.delete(f"collaboration_session:{session_id}")
                
                logger.info(f"Ended collaboration session {session_id}")
                
        except Exception as e:
            logger.error(f"Failed to end collaboration session {session_id}: {e}")
    
    async def get_agent_communication_stats(self) -> Dict[str, Any]:
        """Get communication statistics"""
        try:
            stats = {
                "active_sessions": len(self.active_sessions),
                "message_queues": {},
                "session_details": {}
            }
            
            # Get message queue lengths
            for agent_id in self.agent_registry.registered_agents.keys():
                queue_key = f"{self.message_queue_prefix}:{agent_id}"
                queue_length = await self.redis_client.llen(queue_key)
                stats["message_queues"][agent_id] = queue_length
            
            # Get session details
            for session_id, session in self.active_sessions.items():
                stats["session_details"][session_id] = {
                    "participants": len(session.participating_agents),
                    "type": session.session_type,
                    "duration_minutes": (datetime.utcnow() - session.started_at).total_seconds() / 60,
                    "messages": len(session.message_history)
                }
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get communication stats: {e}")
            return {}
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for A2A protocol"""
        try:
            await self.redis_client.ping()
            redis_status = "healthy"
        except Exception:
            redis_status = "unhealthy"
        
        return {
            "status": "healthy" if redis_status == "healthy" else "degraded",
            "redis_connection": redis_status,
            "active_sessions": len(self.active_sessions),
            "protocol_version": ProtocolVersion.V1_0
        }