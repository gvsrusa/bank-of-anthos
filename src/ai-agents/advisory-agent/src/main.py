"""
Financial Advisory Agent - Main Application
Personalized financial recommendations using Gemini AI
"""

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Dict, Any, List

import uvicorn
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Histogram, Gauge, generate_latest
from prometheus_client import start_http_server

from .models import (
    FinancialAnalysisRequest, FinancialAnalysisResponse,
    InvestmentRecommendationRequest, BudgetOptimizationRequest,
    CashFlowForecastRequest
)
from .advisory_engine import AdvisoryEngine
from .config import get_config
from .auth import verify_jwt_token


# Prometheus metrics
ANALYSIS_REQUESTS = Counter('advisory_agent_requests_total', 'Total advisory requests', ['type'])
PROCESSING_TIME = Histogram('advisory_agent_processing_seconds', 'Advisory processing time')
RECOMMENDATIONS_GENERATED = Counter('advisory_agent_recommendations_total', 'Total recommendations', ['category'])
USER_SATISFACTION = Gauge('advisory_agent_satisfaction_score', 'User satisfaction score')

# Global advisory engine instance
advisory_engine: AdvisoryEngine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global advisory_engine
    
    # Startup
    logging.info("Starting Financial Advisory Agent...")
    config = get_config()
    advisory_engine = AdvisoryEngine(config)
    await advisory_engine.initialize()
    
    # Start Prometheus metrics server
    metrics_port = int(os.getenv("METRICS_PORT", "9090"))
    start_http_server(metrics_port)
    logging.info(f"Metrics server started on port {metrics_port}")
    
    yield
    
    # Shutdown
    logging.info("Shutting down Financial Advisory Agent...")
    if advisory_engine:
        await advisory_engine.cleanup()


# FastAPI application
app = FastAPI(
    title="IntelliBank Financial Advisory Agent",
    description="AI-powered personalized financial recommendations and insights",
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
    return {"status": "healthy", "agent": "financial-advisory", "version": "1.0.0"}


@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint"""
    if advisory_engine and await advisory_engine.is_ready():
        return {"status": "ready", "agent": "financial-advisory"}
    raise HTTPException(status_code=503, detail="Agent not ready")


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return generate_latest()


@app.post("/api/v1/analyze-finances", response_model=FinancialAnalysisResponse)
async def analyze_finances(
    request: FinancialAnalysisRequest,
    background_tasks: BackgroundTasks,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """
    Comprehensive financial analysis for a user
    """
    with PROCESSING_TIME.time():
        try:
            logging.info(f"Processing financial analysis for user {request.user_id}")
            
            # Perform comprehensive financial analysis
            result = await advisory_engine.analyze_finances(request)
            
            # Track metrics
            ANALYSIS_REQUESTS.labels(type='comprehensive').inc()
            for insight in result.insights:
                RECOMMENDATIONS_GENERATED.labels(category=insight.insight_type).inc()
            
            # Schedule background tasks for insights delivery
            background_tasks.add_task(
                advisory_engine.schedule_insight_delivery,
                result.insights
            )
            
            logging.info(
                f"Financial analysis completed",
                extra={
                    "user_id": request.user_id,
                    "insights_count": len(result.insights),
                    "financial_health_score": result.financial_health_score,
                    "processing_time_ms": result.processing_time_ms
                }
            )
            
            return result
            
        except Exception as e:
            ANALYSIS_REQUESTS.labels(type='error').inc()
            logging.error(f"Financial analysis failed: {str(e)}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Financial analysis failed: {str(e)}")


@app.post("/api/v1/investment-recommendations")
async def get_investment_recommendations(
    request: InvestmentRecommendationRequest,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Get personalized investment recommendations"""
    try:
        recommendations = await advisory_engine.generate_investment_recommendations(request)
        
        ANALYSIS_REQUESTS.labels(type='investment').inc()
        RECOMMENDATIONS_GENERATED.labels(category='investment').inc()
        
        return {"recommendations": recommendations}
        
    except Exception as e:
        logging.error(f"Investment recommendations failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/budget-optimization")
async def optimize_budget(
    request: BudgetOptimizationRequest,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Generate budget optimization recommendations"""
    try:
        optimization = await advisory_engine.optimize_budget(request)
        
        ANALYSIS_REQUESTS.labels(type='budget').inc()
        RECOMMENDATIONS_GENERATED.labels(category='budget').inc()
        
        return optimization
        
    except Exception as e:
        logging.error(f"Budget optimization failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/cash-flow-forecast")
async def forecast_cash_flow(
    request: CashFlowForecastRequest,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Generate cash flow forecast"""
    try:
        forecast = await advisory_engine.forecast_cash_flow(request)
        
        ANALYSIS_REQUESTS.labels(type='forecast').inc()
        RECOMMENDATIONS_GENERATED.labels(category='forecast').inc()
        
        return forecast
        
    except Exception as e:
        logging.error(f"Cash flow forecast failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/insights/{user_id}")
async def get_user_insights(
    user_id: str,
    limit: int = 10,
    category: Optional[str] = None,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Get financial insights for a user"""
    try:
        insights = await advisory_engine.get_user_insights(user_id, limit, category)
        return {"insights": insights}
    except Exception as e:
        logging.error(f"Failed to get insights: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/feedback")
async def submit_recommendation_feedback(
    insight_id: str,
    feedback: Dict[str, Any],
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Submit feedback on recommendation quality"""
    try:
        await advisory_engine.process_feedback(insight_id, feedback)
        
        # Update satisfaction metrics
        if "satisfaction_score" in feedback:
            USER_SATISFACTION.set(feedback["satisfaction_score"])
        
        return {"status": "success", "message": "Feedback recorded"}
        
    except Exception as e:
        logging.error(f"Failed to process feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/financial-health/{user_id}")
async def get_financial_health_score(
    user_id: str,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Get user's financial health score"""
    try:
        health_score = await advisory_engine.calculate_financial_health(user_id)
        return health_score
    except Exception as e:
        logging.error(f"Failed to get financial health: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/goals")
async def set_financial_goals(
    user_id: str,
    goals: List[Dict[str, Any]],
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Set financial goals for a user"""
    try:
        result = await advisory_engine.set_financial_goals(user_id, goals)
        return result
    except Exception as e:
        logging.error(f"Failed to set financial goals: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/market-insights")
async def get_market_insights(
    categories: List[str] = None,
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Get current market insights and trends"""
    try:
        insights = await advisory_engine.get_market_insights(categories)
        return {"market_insights": insights}
    except Exception as e:
        logging.error(f"Failed to get market insights: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/stats")
async def get_agent_stats(
    token_data: Dict[str, Any] = Depends(verify_jwt_token)
):
    """Get agent performance statistics"""
    try:
        stats = await advisory_engine.get_stats()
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
    port = int(os.getenv("PORT", "8003"))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
        access_log=True
    )