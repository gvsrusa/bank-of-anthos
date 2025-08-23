"""
Risk Assessment Agent - Main Application
Real-time transaction risk scoring with Gemini AI
"""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Dict, Any

import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from prometheus_client import start_http_server

from .models import RiskAssessmentRequest, RiskAssessmentResponse
from .risk_engine import RiskEngine
from .config import get_config
from .auth import verify_jwt_token


# Prometheus metrics
REQUEST_COUNT = Counter('risk_agent_requests_total', 'Total risk assessment requests', ['status'])
REQUEST_DURATION = Histogram('risk_agent_request_duration_seconds', 'Request duration')
RISK_SCORE_HISTOGRAM = Histogram('risk_agent_scores', 'Distribution of risk scores', buckets=(0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100))

# Global risk engine instance
risk_engine: RiskEngine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global risk_engine
    
    # Startup
    logging.info("Starting Risk Assessment Agent...")
    config = get_config()
    risk_engine = RiskEngine(config)
    await risk_engine.initialize()
    
    # Start Prometheus metrics server
    metrics_port = int(os.getenv("METRICS_PORT", "9090"))
    start_http_server(metrics_port)
    logging.info(f"Metrics server started on port {metrics_port}")
    
    yield
    
    # Shutdown
    logging.info("Shutting down Risk Assessment Agent...")
    if risk_engine:
        await risk_engine.cleanup()


# FastAPI application
app = FastAPI(
    title="IntelliBank Risk Assessment Agent",
    description="Real-time transaction risk scoring with AI-powered explanations",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "agent": "risk-assessment", "version": "1.0.0"}


@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint"""
    if risk_engine and await risk_engine.is_ready():
        return {"status": "ready", "agent": "risk-assessment"}
    raise HTTPException(status_code=503, detail="Agent not ready")


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return generate_latest()


@app.post("/api/v1/assess-risk", response_model=RiskAssessmentResponse)
async def assess_transaction_risk(
    request: RiskAssessmentRequest,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """
    Assess risk for a transaction using AI analysis
    
    Args:
        request: Transaction data and user context
        token_data: JWT token verification data
    
    Returns:
        Risk assessment with score and explanation
    """
    with REQUEST_DURATION.time():
        try:
            logging.info(f"Processing risk assessment for transaction {request.transaction.transaction_id}")
            
            # Perform risk assessment
            result = await risk_engine.assess_risk(request)
            
            # Track metrics
            REQUEST_COUNT.labels(status='success').inc()
            RISK_SCORE_HISTOGRAM.observe(result.risk_score.score)
            
            logging.info(
                f"Risk assessment completed",
                extra={
                    "transaction_id": request.transaction.transaction_id,
                    "risk_score": result.risk_score.score,
                    "risk_level": result.risk_score.risk_level,
                    "processing_time_ms": result.processing_time_ms
                }
            )
            
            return result
            
        except Exception as e:
            REQUEST_COUNT.labels(status='error').inc()
            logging.error(f"Risk assessment failed: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Risk assessment failed: {str(e)}")


@app.post("/api/v1/update-risk-profile")
async def update_user_risk_profile(
    user_id: str,
    risk_data: Dict[str, Any],
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Update user's risk profile with new data"""
    try:
        await risk_engine.update_risk_profile(user_id, risk_data)
        return {"status": "success", "message": "Risk profile updated"}
    except Exception as e:
        logging.error(f"Failed to update risk profile: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/risk-profile/{user_id}")
async def get_risk_profile(
    user_id: str,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Get user's current risk profile"""
    try:
        profile = await risk_engine.get_risk_profile(user_id)
        return profile
    except Exception as e:
        logging.error(f"Failed to get risk profile: {str(e)}")
        raise HTTPException(status_code=404, detail="Risk profile not found")


@app.get("/api/v1/stats")
async def get_agent_stats(
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Get agent performance statistics"""
    try:
        stats = await risk_engine.get_stats()
        return stats
    except Exception as e:
        logging.error(f"Failed to get stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run the application
    port = int(os.getenv("PORT", "8001"))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
        access_log=True
    )