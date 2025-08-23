"""
Pydantic models for Financial Advisory Agent API
"""

from datetime import datetime, date
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

from ...shared.models import FinancialInsight, InsightType, CashFlowForecast


class AnalysisType(str, Enum):
    COMPREHENSIVE = "comprehensive"
    SPENDING_ONLY = "spending_only"
    INVESTMENT_FOCUS = "investment_focus"
    BUDGET_REVIEW = "budget_review"


class RiskTolerance(str, Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"


class InvestmentGoal(str, Enum):
    RETIREMENT = "retirement"
    EMERGENCY_FUND = "emergency_fund"
    HOUSE_DOWN_PAYMENT = "house_down_payment"
    EDUCATION = "education"
    VACATION = "vacation"
    GENERAL_WEALTH = "general_wealth"


class FinancialAnalysisRequest(BaseModel):
    """Request for comprehensive financial analysis"""
    user_id: str = Field(..., description="User identifier")
    analysis_type: AnalysisType = Field(default=AnalysisType.COMPREHENSIVE, description="Type of analysis")
    time_period_days: int = Field(default=90, description="Analysis time period in days")
    include_projections: bool = Field(default=True, description="Include future projections")
    focus_areas: List[str] = Field(default_factory=list, description="Specific areas to focus on")


class SpendingAnalysis(BaseModel):
    """Detailed spending pattern analysis"""
    total_spending: Decimal = Field(..., description="Total spending in period")
    category_breakdown: Dict[str, Decimal] = Field(..., description="Spending by category")
    monthly_trend: List[Dict[str, Any]] = Field(..., description="Monthly spending trends")
    unusual_patterns: List[str] = Field(..., description="Unusual spending patterns detected")
    top_merchants: List[Dict[str, Any]] = Field(..., description="Top merchants by spending")
    average_transaction_size: Decimal = Field(..., description="Average transaction amount")
    spending_velocity: float = Field(..., description="Rate of spending increase/decrease")

    class Config:
        json_encoders = {
            Decimal: lambda v: str(v)
        }


class IncomeAnalysis(BaseModel):
    """Income pattern analysis"""
    total_income: Decimal = Field(..., description="Total income in period")
    income_sources: List[Dict[str, Any]] = Field(..., description="Breakdown of income sources")
    income_stability: float = Field(..., ge=0, le=1, description="Income stability score")
    projected_income: Decimal = Field(..., description="Projected future income")
    income_growth_rate: float = Field(..., description="Income growth rate percentage")

    class Config:
        json_encoders = {
            Decimal: lambda v: str(v)
        }


class FinancialHealthMetrics(BaseModel):
    """Financial health indicators"""
    overall_score: float = Field(..., ge=0, le=100, description="Overall financial health score")
    debt_to_income_ratio: float = Field(..., description="Debt-to-income ratio")
    savings_rate: float = Field(..., description="Savings rate percentage")
    emergency_fund_months: float = Field(..., description="Months of emergency fund coverage")
    credit_utilization: Optional[float] = Field(None, description="Credit utilization percentage")
    diversification_score: float = Field(..., description="Investment diversification score")
    
    # Individual component scores
    budgeting_score: float = Field(..., ge=0, le=100, description="Budget adherence score")
    savings_score: float = Field(..., ge=0, le=100, description="Savings adequacy score")
    investment_score: float = Field(..., ge=0, le=100, description="Investment performance score")
    debt_management_score: float = Field(..., ge=0, le=100, description="Debt management score")


class FinancialAnalysisResponse(BaseModel):
    """Response for financial analysis"""
    request_id: str = Field(..., description="Request identifier")
    user_id: str = Field(..., description="User identifier")
    analysis_period: Dict[str, date] = Field(..., description="Analysis period start/end dates")
    
    # Core analysis results
    financial_health_score: float = Field(..., ge=0, le=100, description="Overall financial health")
    health_metrics: FinancialHealthMetrics = Field(..., description="Detailed health metrics")
    spending_analysis: SpendingAnalysis = Field(..., description="Spending pattern analysis")
    income_analysis: IncomeAnalysis = Field(..., description="Income analysis")
    
    # AI-generated insights
    insights: List[FinancialInsight] = Field(..., description="Personalized financial insights")
    key_recommendations: List[str] = Field(..., description="Top 5 actionable recommendations")
    
    # Projections and forecasts
    cash_flow_forecast: Optional[CashFlowForecast] = Field(None, description="Cash flow forecast")
    savings_projection: Dict[str, Any] = Field(..., description="Savings growth projections")
    
    # AI analysis metadata
    ai_confidence: float = Field(..., ge=0, le=1, description="AI confidence in analysis")
    data_completeness: float = Field(..., ge=0, le=1, description="Completeness of available data")
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow, description="Analysis timestamp")
    processing_time_ms: float = Field(..., description="Processing time in milliseconds")
    gemini_model_used: str = Field(..., description="Gemini model used for analysis")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            date: lambda v: v.isoformat(),
            Decimal: lambda v: str(v)
        }


class InvestmentRecommendationRequest(BaseModel):
    """Request for investment recommendations"""
    user_id: str = Field(..., description="User identifier")
    investment_amount: Decimal = Field(..., description="Amount to invest")
    risk_tolerance: RiskTolerance = Field(..., description="Risk tolerance level")
    investment_goals: List[InvestmentGoal] = Field(..., description="Investment objectives")
    time_horizon_years: int = Field(..., description="Investment time horizon")
    current_portfolio: Optional[Dict[str, Decimal]] = Field(None, description="Current investment portfolio")


class BudgetOptimizationRequest(BaseModel):
    """Request for budget optimization"""
    user_id: str = Field(..., description="User identifier")
    current_budget: Dict[str, Decimal] = Field(..., description="Current budget allocation")
    financial_goals: List[Dict[str, Any]] = Field(..., description="User's financial goals")
    constraints: Dict[str, Any] = Field(default_factory=dict, description="Budget constraints")


class CashFlowForecastRequest(BaseModel):
    """Request for cash flow forecasting"""
    user_id: str = Field(..., description="User identifier")
    forecast_months: int = Field(default=12, description="Number of months to forecast")
    include_scenarios: bool = Field(default=True, description="Include best/worst case scenarios")
    planned_changes: List[Dict[str, Any]] = Field(default_factory=list, description="Planned financial changes")


class InvestmentRecommendation(BaseModel):
    """Individual investment recommendation"""
    recommendation_id: str = Field(..., description="Recommendation identifier")
    asset_type: str = Field(..., description="Type of investment asset")
    asset_name: str = Field(..., description="Specific investment name/symbol")
    recommended_allocation: Decimal = Field(..., description="Recommended allocation amount")
    allocation_percentage: float = Field(..., description="Percentage of total investment")
    expected_return: float = Field(..., description="Expected annual return percentage")
    risk_level: str = Field(..., description="Risk level of this investment")
    rationale: str = Field(..., description="AI explanation for recommendation")
    time_horizon: str = Field(..., description="Recommended holding period")
    confidence: float = Field(..., ge=0, le=1, description="Confidence in recommendation")

    class Config:
        json_encoders = {
            Decimal: lambda v: str(v)
        }


class BudgetOptimization(BaseModel):
    """Budget optimization results"""
    user_id: str = Field(..., description="User identifier")
    optimized_budget: Dict[str, Decimal] = Field(..., description="Optimized budget allocation")
    potential_savings: Decimal = Field(..., description="Potential monthly savings")
    optimization_notes: List[str] = Field(..., description="Notes on optimizations made")
    goal_alignment: Dict[str, float] = Field(..., description="How budget aligns with goals")
    recommended_adjustments: List[Dict[str, Any]] = Field(..., description="Specific budget adjustments")
    implementation_timeline: List[Dict[str, Any]] = Field(..., description="Timeline for implementing changes")

    class Config:
        json_encoders = {
            Decimal: lambda v: str(v)
        }


class MarketInsight(BaseModel):
    """Market trend and insight"""
    insight_type: str = Field(..., description="Type of market insight")
    title: str = Field(..., description="Insight title")
    description: str = Field(..., description="Detailed description")
    relevance_score: float = Field(..., ge=0, le=1, description="Relevance to user")
    impact_assessment: str = Field(..., description="Impact on user's finances")
    action_suggestions: List[str] = Field(..., description="Suggested actions")
    data_sources: List[str] = Field(..., description="Sources of the insight")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Insight creation time")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class FinancialGoal(BaseModel):
    """User financial goal"""
    goal_id: str = Field(..., description="Goal identifier")
    user_id: str = Field(..., description="User identifier")
    goal_type: InvestmentGoal = Field(..., description="Type of financial goal")
    target_amount: Decimal = Field(..., description="Target amount to achieve")
    target_date: date = Field(..., description="Target completion date")
    current_progress: Decimal = Field(default=Decimal("0"), description="Current progress amount")
    monthly_contribution: Decimal = Field(..., description="Required monthly contribution")
    progress_percentage: float = Field(..., description="Progress as percentage")
    on_track: bool = Field(..., description="Whether goal is on track")
    recommendations: List[str] = Field(..., description="Recommendations to achieve goal")

    class Config:
        json_encoders = {
            date: lambda v: v.isoformat(),
            Decimal: lambda v: str(v)
        }