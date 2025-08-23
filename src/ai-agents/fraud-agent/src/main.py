"""
Fraud Detection Agent - Main Application
ML-based anomaly detection with Gemini AI context analysis
"""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Dict, Any

import uvicorn
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from prometheus_client import start_http_server

from .models import FraudDetectionRequest, FraudDetectionResponse, FraudAlertRequest
from .fraud_engine import FraudEngine
from .config import get_config
from .auth import verify_jwt_token


# Prometheus metrics
FRAUD_CHECKS = Counter('fraud_agent_checks_total', 'Total fraud detection checks', ['result'])
PROCESSING_TIME = Histogram('fraud_agent_processing_seconds', 'Fraud detection processing time')
FRAUD_ALERTS = Counter('fraud_agent_alerts_total', 'Total fraud alerts generated', ['severity'])
ACTIVE_INVESTIGATIONS = Gauge('fraud_agent_active_investigations', 'Active fraud investigations')
MODEL_ACCURACY = Gauge('fraud_agent_model_accuracy', 'Current model accuracy')

# Global fraud engine instance
fraud_engine: FraudEngine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global fraud_engine
    
    # Startup
    logging.info("Starting Fraud Detection Agent...")
    config = get_config()
    fraud_engine = FraudEngine(config)
    await fraud_engine.initialize()
    
    # Start Prometheus metrics server
    metrics_port = int(os.getenv("METRICS_PORT", "9090"))
    start_http_server(metrics_port)
    logging.info(f"Metrics server started on port {metrics_port}")
    
    yield
    
    # Shutdown
    logging.info("Shutting down Fraud Detection Agent...")
    if fraud_engine:
        await fraud_engine.cleanup()


# FastAPI application
app = FastAPI(
    title="IntelliBank Fraud Detection Agent",
    description="ML-based fraud detection with AI-powered pattern analysis",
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
    return {"status": "healthy", "agent": "fraud-detection", "version": "1.0.0"}


@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint"""
    if fraud_engine and await fraud_engine.is_ready():
        return {"status": "ready", "agent": "fraud-detection"}
    raise HTTPException(status_code=503, detail="Agent not ready")


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return generate_latest()


@app.post("/api/v1/detect-fraud", response_model=FraudDetectionResponse)
async def detect_fraud(
    request: FraudDetectionRequest,
    background_tasks: BackgroundTasks,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """
    Detect fraud in a transaction using ML and AI analysis
    """
    with PROCESSING_TIME.time():
        try:
            logging.info(f"Processing fraud detection for transaction {request.transaction.transaction_id}")
            
            # Perform fraud detection
            result = await fraud_engine.detect_fraud(request)
            
            # Track metrics
            fraud_result = "fraud" if result.is_fraud else "legitimate"
            FRAUD_CHECKS.labels(result=fraud_result).inc()
            
            if result.fraud_alert:
                FRAUD_ALERTS.labels(severity=result.fraud_alert.severity).inc()
                # Schedule background alert processing
                background_tasks.add_task(
                    fraud_engine.process_fraud_alert, 
                    result.fraud_alert
                )
            
            logging.info(
                f"Fraud detection completed",
                extra={
                    "transaction_id": request.transaction.transaction_id,
                    "fraud_score": result.fraud_score,
                    "is_fraud": result.is_fraud,
                    "processing_time_ms": result.processing_time_ms
                }
            )
            
            return result
            
        except Exception as e:
            FRAUD_CHECKS.labels(result='error').inc()
            logging.error(f"Fraud detection failed: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Fraud detection failed: {str(e)}")


@app.post("/api/v1/report-fraud")
async def report_fraud_alert(
    alert_request: FraudAlertRequest,
    background_tasks: BackgroundTasks,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Report and process fraud alert"""
    try:
        # Process the fraud alert
        alert = await fraud_engine.create_fraud_alert(alert_request)
        
        # Schedule background processing
        background_tasks.add_task(
            fraud_engine.process_fraud_alert,
            alert
        )
        
        FRAUD_ALERTS.labels(severity=alert.severity).inc()
        
        return {"status": "success", "alert_id": alert.alert_id}
        
    except Exception as e:
        logging.error(f"Failed to report fraud: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/fraud-alerts/{user_id}")
async def get_fraud_alerts(
    user_id: str,
    limit: int = 10,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Get fraud alerts for a user"""
    try:
        alerts = await fraud_engine.get_fraud_alerts(user_id, limit)
        return {"alerts": alerts}
    except Exception as e:
        logging.error(f"Failed to get fraud alerts: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/train-model")
async def train_fraud_model(
    training_data: Dict[str, Any],
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Trigger fraud detection model retraining"""
    try:
        # Verify user has admin permissions
        if "admin" not in token_data.get("permissions", []):
            raise HTTPException(status_code=403, detail="Admin permissions required")
        
        # Schedule model training
        training_id = await fraud_engine.schedule_model_training(training_data)
        
        return {"status": "scheduled", "training_id": training_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Model training failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/model-metrics")
async def get_model_metrics(
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Get fraud detection model performance metrics"""
    try:
        metrics = await fraud_engine.get_model_metrics()
        
        # Update Prometheus gauge
        MODEL_ACCURACY.set(metrics["accuracy"])
        ACTIVE_INVESTIGATIONS.set(metrics["active_investigations"])
        
        return metrics
        
    except Exception as e:
        logging.error(f"Failed to get model metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/stats")
async def get_agent_stats(
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Get agent performance statistics"""
    try:
        stats = await fraud_engine.get_stats()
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
    port = int(os.getenv("PORT", "8002"))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
        access_log=True
    )