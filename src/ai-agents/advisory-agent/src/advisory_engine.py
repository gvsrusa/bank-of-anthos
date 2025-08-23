"""
Financial Advisory Engine using Gemini AI
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Dict, Any, List, Optional

import pandas as pd
import numpy as np
from google import genai
from google.genai import types
import redis.asyncio as redis
import asyncpg

from .models import (
    FinancialAnalysisRequest, FinancialAnalysisResponse,
    SpendingAnalysis, IncomeAnalysis, FinancialHealthMetrics,
    InvestmentRecommendationRequest, InvestmentRecommendation,
    BudgetOptimizationRequest, BudgetOptimization,
    CashFlowForecastRequest, MarketInsight, FinancialGoal
)
from ..shared.models import FinancialInsight, InsightType, CashFlowForecast


class AdvisoryEngine:
    """
    AI-powered financial advisory engine using Gemini's 2M token context
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Initialize Gemini client
        self.gemini_client = genai.Client(api_key=config["gemini_api_key"])
        self.model_name = config.get("model_name", "gemini-1.5-pro")
        
        # Database connections
        self.db_pool: Optional[asyncpg.Pool] = None
        self.redis_client: Optional[redis.Redis] = None
        
        # Performance tracking
        self.stats = {
            "total_analyses": 0,
            "recommendations_generated": 0,
            "user_satisfaction_scores": [],
            "processing_times": [],
            "start_time": datetime.utcnow()
        }
        
        # Market data cache
        self.market_data_cache = {}
        self.last_market_update = None
        
    async def initialize(self):
        """Initialize the advisory engine"""
        try:
            # Initialize database connections
            self.db_pool = await asyncpg.create_pool(
                self.config["database_url"],
                min_size=5,
                max_size=20,
                command_timeout=60
            )
            
            self.redis_client = redis.from_url(
                self.config["redis_url"],
                encoding="utf-8",
                decode_responses=True
            )
            
            # Initialize market data
            await self._update_market_data()
            
            # Test connections
            async with self.db_pool.acquire() as conn:
                await conn.execute("SELECT 1")
            await self.redis_client.ping()
            
            self.logger.info("Financial advisory engine initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize advisory engine: {e}")
            raise
    
    async def is_ready(self) -> bool:
        """Check if advisory engine is ready"""
        try:
            return (
                self.db_pool is not None and
                self.redis_client is not None
            )
        except Exception:
            return False
    
    async def analyze_finances(self, request: FinancialAnalysisRequest) -> FinancialAnalysisResponse:
        """
        Comprehensive financial analysis using AI
        """
        start_time = time.time()
        request_id = f"analysis_{int(time.time() * 1000)}"
        
        try:
            # Get user's financial data
            financial_data = await self._get_user_financial_data(request.user_id, request.time_period_days)
            
            # Perform spending analysis
            spending_analysis = await self._analyze_spending_patterns(financial_data)
            
            # Perform income analysis
            income_analysis = await self._analyze_income_patterns(financial_data)
            
            # Calculate financial health metrics
            health_metrics = await self._calculate_financial_health(financial_data, spending_analysis, income_analysis)
            
            # Generate AI-powered insights using Gemini's 2M token context
            insights = await self._generate_ai_insights(request, financial_data, spending_analysis, income_analysis)
            
            # Generate key recommendations
            recommendations = await self._generate_key_recommendations(insights, health_metrics)
            
            # Generate projections if requested
            cash_flow_forecast = None
            savings_projection = {}
            if request.include_projections:
                cash_flow_forecast = await self._generate_cash_flow_forecast(financial_data)
                savings_projection = await self._generate_savings_projection(financial_data, spending_analysis)
            
            processing_time = (time.time() - start_time) * 1000
            
            # Build response
            response = FinancialAnalysisResponse(
                request_id=request_id,
                user_id=request.user_id,
                analysis_period={
                    "start": (datetime.utcnow() - timedelta(days=request.time_period_days)).date(),
                    "end": datetime.utcnow().date()
                },
                financial_health_score=health_metrics.overall_score,
                health_metrics=health_metrics,
                spending_analysis=spending_analysis,
                income_analysis=income_analysis,
                insights=insights,
                key_recommendations=recommendations,
                cash_flow_forecast=cash_flow_forecast,
                savings_projection=savings_projection,
                ai_confidence=0.85,  # Would be calculated from AI response
                data_completeness=financial_data.get("completeness", 0.8),
                processing_time_ms=processing_time,
                gemini_model_used=self.model_name
            )
            
            # Update statistics
            self.stats["total_analyses"] += 1
            self.stats["recommendations_generated"] += len(insights)
            self.stats["processing_times"].append(processing_time)
            
            return response
            
        except Exception as e:
            self.logger.error(f"Financial analysis failed: {e}", exc_info=True)
            raise
    
    async def _get_user_financial_data(self, user_id: str, days: int) -> Dict[str, Any]:
        """Get comprehensive user financial data"""
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)
            
            async with self.db_pool.acquire() as conn:
                # Get transaction data
                tx_query = """
                    SELECT 
                        t.amount, t.transaction_type, t.timestamp, t.description,
                        t.merchant, t.from_account_id, t.to_account_id
                    FROM transactions t
                    JOIN accounts a ON (t.from_account_id = a.account_id OR t.to_account_id = a.account_id)
                    WHERE a.user_id = $1 AND t.timestamp >= $2 AND t.timestamp <= $3
                    ORDER BY t.timestamp DESC
                """
                transactions = await conn.fetch(tx_query, user_id, start_date, end_date)
                
                # Get account balances
                balance_query = """
                    SELECT account_id, balance, account_type
                    FROM accounts
                    WHERE user_id = $1
                """
                accounts = await conn.fetch(balance_query, user_id)
                
                # Get user profile
                profile_query = """
                    SELECT annual_income, age, occupation, risk_tolerance
                    FROM user_profiles
                    WHERE user_id = $1
                """
                profile = await conn.fetchrow(profile_query, user_id)
            
            return {
                "transactions": [dict(tx) for tx in transactions],
                "accounts": [dict(acc) for acc in accounts],
                "profile": dict(profile) if profile else {},
                "period_days": days,
                "completeness": 0.9 if len(transactions) > 10 else 0.6
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get financial data: {e}")
            return {"transactions": [], "accounts": [], "profile": {}, "completeness": 0.0}
    
    async def _analyze_spending_patterns(self, financial_data: Dict[str, Any]) -> SpendingAnalysis:
        """Analyze user's spending patterns"""
        transactions = financial_data.get("transactions", [])
        
        if not transactions:
            return SpendingAnalysis(
                total_spending=Decimal("0"),
                category_breakdown={},
                monthly_trend=[],
                unusual_patterns=[],
                top_merchants=[],
                average_transaction_size=Decimal("0"),
                spending_velocity=0.0
            )
        
        # Convert to DataFrame for analysis
        df = pd.DataFrame(transactions)
        df['amount'] = pd.to_numeric(df['amount'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Filter outgoing transactions (spending)
        spending_df = df[df['amount'] < 0].copy()
        spending_df['amount'] = spending_df['amount'].abs()
        
        # Calculate metrics
        total_spending = Decimal(str(spending_df['amount'].sum()))
        avg_transaction = Decimal(str(spending_df['amount'].mean())) if len(spending_df) > 0 else Decimal("0")
        
        # Category breakdown (simplified)
        category_breakdown = await self._categorize_spending(spending_df)
        
        # Monthly trend
        spending_df['month'] = spending_df['timestamp'].dt.to_period('M')
        monthly_trend = []
        for month, group in spending_df.groupby('month'):
            monthly_trend.append({
                "month": str(month),
                "total": float(group['amount'].sum()),
                "transaction_count": len(group)
            })
        
        # Top merchants
        merchant_spending = spending_df.groupby('merchant')['amount'].agg(['sum', 'count']).reset_index()
        merchant_spending = merchant_spending.sort_values('sum', ascending=False).head(10)
        top_merchants = [
            {
                "merchant": row['merchant'],
                "total_spent": float(row['sum']),
                "transaction_count": int(row['count'])
            }
            for _, row in merchant_spending.iterrows()
        ]
        
        # Detect unusual patterns
        unusual_patterns = await self._detect_spending_anomalies(spending_df)
        
        return SpendingAnalysis(
            total_spending=total_spending,
            category_breakdown=category_breakdown,
            monthly_trend=monthly_trend,
            unusual_patterns=unusual_patterns,
            top_merchants=top_merchants,
            average_transaction_size=avg_transaction,
            spending_velocity=self._calculate_spending_velocity(monthly_trend)
        )
    
    async def _analyze_income_patterns(self, financial_data: Dict[str, Any]) -> IncomeAnalysis:
        """Analyze user's income patterns"""
        transactions = financial_data.get("transactions", [])
        profile = financial_data.get("profile", {})
        
        if not transactions:
            return IncomeAnalysis(
                total_income=Decimal("0"),
                income_sources=[],
                income_stability=0.0,
                projected_income=Decimal("0"),
                income_growth_rate=0.0
            )
        
        # Convert to DataFrame
        df = pd.DataFrame(transactions)
        df['amount'] = pd.to_numeric(df['amount'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Filter incoming transactions (income)
        income_df = df[df['amount'] > 0].copy()
        
        total_income = Decimal(str(income_df['amount'].sum()))
        
        # Analyze income sources
        income_sources = []
        if len(income_df) > 0:
            source_analysis = income_df.groupby('description')['amount'].agg(['sum', 'count', 'std']).reset_index()
            for _, row in source_analysis.iterrows():
                income_sources.append({
                    "source": row['description'],
                    "total": float(row['sum']),
                    "frequency": int(row['count']),
                    "stability": 1.0 - (row['std'] / row['sum']) if row['sum'] > 0 else 0.0
                })
        
        # Calculate income stability
        income_stability = self._calculate_income_stability(income_df)
        
        # Project future income
        projected_income = self._project_income(income_df, profile)
        
        return IncomeAnalysis(
            total_income=total_income,
            income_sources=income_sources,
            income_stability=income_stability,
            projected_income=projected_income,
            income_growth_rate=self._calculate_income_growth_rate(income_df)
        )
    
    async def _calculate_financial_health(
        self, 
        financial_data: Dict[str, Any],
        spending_analysis: SpendingAnalysis,
        income_analysis: IncomeAnalysis
    ) -> FinancialHealthMetrics:
        """Calculate comprehensive financial health metrics"""
        
        # Get account balances
        accounts = financial_data.get("accounts", [])
        total_balance = sum(Decimal(str(acc["balance"])) for acc in accounts)
        
        # Calculate ratios
        monthly_income = income_analysis.total_income / 3  # Assuming 3-month analysis
        monthly_spending = spending_analysis.total_spending / 3
        
        savings_rate = float((monthly_income - monthly_spending) / monthly_income * 100) if monthly_income > 0 else 0
        
        # Emergency fund calculation
        emergency_fund_months = float(total_balance / monthly_spending) if monthly_spending > 0 else 0
        
        # Component scores (simplified calculations)
        budgeting_score = min(100, max(0, 100 - abs(savings_rate - 20) * 2))  # Target 20% savings rate
        savings_score = min(100, emergency_fund_months * 16.67)  # Target 6 months emergency fund
        investment_score = 75  # Would be calculated from actual investment performance
        debt_management_score = 85  # Would be calculated from debt data
        
        # Overall score
        overall_score = (budgeting_score + savings_score + investment_score + debt_management_score) / 4
        
        return FinancialHealthMetrics(
            overall_score=overall_score,
            debt_to_income_ratio=0.0,  # Would be calculated from debt data
            savings_rate=savings_rate,
            emergency_fund_months=emergency_fund_months,
            credit_utilization=None,  # Would be fetched from credit data
            diversification_score=60.0,  # Would be calculated from portfolio
            budgeting_score=budgeting_score,
            savings_score=savings_score,
            investment_score=investment_score,
            debt_management_score=debt_management_score
        )
    
    async def _generate_ai_insights(
        self,
        request: FinancialAnalysisRequest,
        financial_data: Dict[str, Any],
        spending_analysis: SpendingAnalysis,
        income_analysis: IncomeAnalysis
    ) -> List[FinancialInsight]:
        """Generate AI-powered financial insights using Gemini"""
        
        try:
            # Prepare comprehensive context for Gemini (utilizing 2M token context)
            analysis_context = {
                "user_profile": financial_data.get("profile", {}),
                "transactions": financial_data.get("transactions", [])[-100:],  # Recent transactions
                "spending_summary": {
                    "total": str(spending_analysis.total_spending),
                    "categories": {k: str(v) for k, v in spending_analysis.category_breakdown.items()},
                    "trends": spending_analysis.monthly_trend,
                    "patterns": spending_analysis.unusual_patterns
                },
                "income_summary": {
                    "total": str(income_analysis.total_income),
                    "sources": income_analysis.income_sources,
                    "stability": income_analysis.income_stability
                },
                "accounts": financial_data.get("accounts", []),
                "market_context": self.market_data_cache,
                "analysis_period": request.time_period_days
            }
            
            prompt = self._build_insights_prompt().format(
                context=json.dumps(analysis_context, indent=2, default=str)
            )
            
            # Call Gemini with extended context
            response = await self._call_gemini_async(prompt, max_tokens=2000)
            ai_insights = self._parse_insights_response(response)
            
            # Convert to FinancialInsight objects
            insights = []
            for insight_data in ai_insights.get("insights", []):
                insight = FinancialInsight(
                    insight_id=str(uuid.uuid4()),
                    user_id=request.user_id,
                    insight_type=InsightType(insight_data.get("type", "spending_analysis")),
                    title=insight_data.get("title", "Financial Insight"),
                    description=insight_data.get("description", ""),
                    actionable_recommendations=insight_data.get("recommendations", []),
                    potential_impact=insight_data.get("impact", {}),
                    priority=insight_data.get("priority", 5),
                    confidence=insight_data.get("confidence", 0.8),
                    data_sources=["transaction_history", "gemini_analysis"],
                    timeframe=insight_data.get("timeframe", "1 month"),
                    category=insight_data.get("category", "general")
                )
                insights.append(insight)
            
            return insights
            
        except Exception as e:
            self.logger.error(f"AI insights generation failed: {e}")
            # Return basic insights as fallback
            return await self._generate_fallback_insights(request.user_id, spending_analysis, income_analysis)
    
    async def _call_gemini_async(self, prompt: str, max_tokens: int = 2000) -> str:
        """Make async call to Gemini API with extended context"""
        try:
            generation_config = types.GenerateContentConfig(
                temperature=self.config.get("temperature", 0.3),
                max_output_tokens=max_tokens,
                response_mime_type="application/json"
            )
            
            response = self.gemini_client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=generation_config
            )
            
            return response.text
            
        except Exception as e:
            self.logger.error(f"Gemini API call failed: {e}")
            raise
    
    def _parse_insights_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini insights response"""
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            self.logger.warning("Failed to parse insights response as JSON")
            return {"insights": []}
    
    async def _categorize_spending(self, spending_df: pd.DataFrame) -> Dict[str, Decimal]:
        """Categorize spending using AI and rules"""
        if len(spending_df) == 0:
            return {}
        
        # Simple categorization (would use more sophisticated NLP in production)
        categories = {
            "Food & Dining": ["restaurant", "cafe", "food", "dining", "grocery"],
            "Transportation": ["gas", "fuel", "uber", "lyft", "taxi", "parking"],
            "Shopping": ["amazon", "store", "retail", "shop"],
            "Entertainment": ["movie", "theater", "music", "game"],
            "Utilities": ["electric", "gas", "water", "internet", "phone"],
            "Healthcare": ["medical", "doctor", "pharmacy", "health"],
            "Other": []
        }
        
        category_totals = {cat: Decimal("0") for cat in categories.keys()}
        
        for _, tx in spending_df.iterrows():
            merchant = str(tx.get("merchant", "")).lower()
            description = str(tx.get("description", "")).lower()
            amount = Decimal(str(tx["amount"]))
            
            categorized = False
            for category, keywords in categories.items():
                if category == "Other":
                    continue
                if any(keyword in merchant or keyword in description for keyword in keywords):
                    category_totals[category] += amount
                    categorized = True
                    break
            
            if not categorized:
                category_totals["Other"] += amount
        
        return category_totals
    
    def _build_insights_prompt(self) -> str:
        """Build comprehensive financial insights prompt for Gemini"""
        return """
You are a certified financial planner and advisor for IntelliBank. Analyze the comprehensive financial data and provide personalized insights and recommendations.

Financial Data Context:
{context}

Please provide a JSON response with detailed financial insights:
{{
    "insights": [
        {{
            "type": "spending_analysis|investment_recommendation|budget_optimization|cash_flow_forecast|savings_opportunity",
            "title": "<insight title>",
            "description": "<detailed analysis>",
            "recommendations": ["<actionable recommendations>"],
            "impact": {{"potential_savings": <amount>, "risk_level": "<low|medium|high>"}},
            "priority": <1-10>,
            "confidence": <0.0-1.0>,
            "timeframe": "<implementation timeframe>",
            "category": "<financial category>"
        }}
    ],
    "overall_assessment": "<comprehensive financial health assessment>",
    "key_priorities": ["<top 3-5 financial priorities>"],
    "risk_factors": ["<financial risk factors identified>"],
    "opportunities": ["<financial opportunities identified>"]
}}

Focus on:
1. Spending optimization opportunities
2. Investment recommendations based on profile and goals
3. Budget improvements and adjustments
4. Cash flow optimization
5. Long-term financial planning
6. Risk management and emergency preparedness
7. Tax optimization opportunities
8. Debt management strategies

Provide specific, actionable advice with clear financial impact estimates. Consider the user's risk tolerance, income stability, and spending patterns. Use Gemini's extensive context window to provide comprehensive, nuanced recommendations.
"""
    
    async def generate_investment_recommendations(
        self, 
        request: InvestmentRecommendationRequest
    ) -> List[InvestmentRecommendation]:
        """Generate personalized investment recommendations"""
        try:
            # Get user's financial profile
            financial_data = await self._get_user_financial_data(request.user_id, 90)
            
            # Prepare context for AI analysis
            investment_context = {
                "investment_amount": str(request.investment_amount),
                "risk_tolerance": request.risk_tolerance,
                "goals": [goal.value for goal in request.investment_goals],
                "time_horizon": request.time_horizon_years,
                "current_portfolio": {k: str(v) for k, v in (request.current_portfolio or {}).items()},
                "user_profile": financial_data.get("profile", {}),
                "market_data": self.market_data_cache
            }
            
            prompt = self._build_investment_prompt().format(
                context=json.dumps(investment_context, indent=2)
            )
            
            response = await self._call_gemini_async(prompt)
            recommendations_data = self._parse_insights_response(response)
            
            recommendations = []
            for rec_data in recommendations_data.get("recommendations", []):
                rec = InvestmentRecommendation(
                    recommendation_id=str(uuid.uuid4()),
                    asset_type=rec_data.get("asset_type", ""),
                    asset_name=rec_data.get("asset_name", ""),
                    recommended_allocation=Decimal(str(rec_data.get("allocation", 0))),
                    allocation_percentage=rec_data.get("percentage", 0),
                    expected_return=rec_data.get("expected_return", 0),
                    risk_level=rec_data.get("risk_level", "medium"),
                    rationale=rec_data.get("rationale", ""),
                    time_horizon=rec_data.get("time_horizon", "long-term"),
                    confidence=rec_data.get("confidence", 0.7)
                )
                recommendations.append(rec)
            
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Investment recommendations failed: {e}")
            return []
    
    def _build_investment_prompt(self) -> str:
        """Build investment recommendation prompt"""
        return """
You are an expert investment advisor. Based on the user's financial profile and goals, provide personalized investment recommendations.

Investment Context:
{context}

Provide JSON response with investment recommendations:
{{
    "recommendations": [
        {{
            "asset_type": "<stocks|bonds|etf|mutual_fund|real_estate|commodities>",
            "asset_name": "<specific investment name or symbol>",
            "allocation": <dollar amount>,
            "percentage": <percentage of total investment>,
            "expected_return": <annual return percentage>,
            "risk_level": "<low|medium|high>",
            "rationale": "<detailed explanation>",
            "time_horizon": "<short|medium|long-term>",
            "confidence": <0.0-1.0>
        }}
    ],
    "portfolio_strategy": "<overall strategy explanation>",
    "risk_assessment": "<portfolio risk analysis>",
    "rebalancing_schedule": "<recommended rebalancing frequency>"
}}

Consider diversification, risk tolerance, time horizon, and current market conditions.
"""
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get advisory agent statistics"""
        avg_processing = (
            sum(self.stats["processing_times"]) / len(self.stats["processing_times"])
            if self.stats["processing_times"] else 0
        )
        
        avg_satisfaction = (
            sum(self.stats["user_satisfaction_scores"]) / len(self.stats["user_satisfaction_scores"])
            if self.stats["user_satisfaction_scores"] else 0
        )
        
        return {
            "total_analyses": self.stats["total_analyses"],
            "recommendations_generated": self.stats["recommendations_generated"],
            "average_processing_time_ms": avg_processing,
            "user_satisfaction_score": avg_satisfaction,
            "uptime_hours": (datetime.utcnow() - self.stats["start_time"]).total_seconds() / 3600,
            "market_data_freshness": "current" if self.last_market_update else "stale"
        }
    
    # Helper methods
    async def _detect_spending_anomalies(self, spending_df: pd.DataFrame) -> List[str]:
        """Detect unusual spending patterns"""
        anomalies = []
        
        if len(spending_df) < 5:
            return anomalies
        
        # Large transaction detection
        mean_amount = spending_df['amount'].mean()
        std_amount = spending_df['amount'].std()
        
        large_tx = spending_df[spending_df['amount'] > mean_amount + 2 * std_amount]
        if len(large_tx) > 0:
            anomalies.append(f"Detected {len(large_tx)} unusually large transactions")
        
        # Frequency anomalies
        daily_counts = spending_df.groupby(spending_df['timestamp'].dt.date).size()
        if daily_counts.max() > daily_counts.mean() + 2 * daily_counts.std():
            anomalies.append("Unusually high transaction frequency on some days")
        
        return anomalies
    
    def _calculate_spending_velocity(self, monthly_trend: List[Dict[str, Any]]) -> float:
        """Calculate rate of spending change"""
        if len(monthly_trend) < 2:
            return 0.0
        
        amounts = [month["total"] for month in monthly_trend]
        return (amounts[-1] - amounts[0]) / amounts[0] * 100 if amounts[0] > 0 else 0.0
    
    def _calculate_income_stability(self, income_df: pd.DataFrame) -> float:
        """Calculate income stability score"""
        if len(income_df) < 3:
            return 0.5
        
        monthly_income = income_df.groupby(income_df['timestamp'].dt.to_period('M'))['amount'].sum()
        if len(monthly_income) < 2:
            return 0.5
        
        cv = monthly_income.std() / monthly_income.mean() if monthly_income.mean() > 0 else 1.0
        return max(0.0, min(1.0, 1.0 - cv))
    
    def _project_income(self, income_df: pd.DataFrame, profile: Dict[str, Any]) -> Decimal:
        """Project future income based on trends"""
        if len(income_df) == 0:
            annual_income = profile.get("annual_income", 0)
            return Decimal(str(annual_income / 12)) if annual_income else Decimal("0")
        
        monthly_income = income_df.groupby(income_df['timestamp'].dt.to_period('M'))['amount'].sum()
        if len(monthly_income) > 0:
            return Decimal(str(monthly_income.mean()))
        
        return Decimal(str(income_df['amount'].sum() / 3))  # 3-month average
    
    def _calculate_income_growth_rate(self, income_df: pd.DataFrame) -> float:
        """Calculate income growth rate"""
        if len(income_df) < 10:
            return 0.0
        
        monthly_income = income_df.groupby(income_df['timestamp'].dt.to_period('M'))['amount'].sum()
        if len(monthly_income) < 2:
            return 0.0
        
        first_month = monthly_income.iloc[0]
        last_month = monthly_income.iloc[-1]
        
        return ((last_month - first_month) / first_month * 100) if first_month > 0 else 0.0
    
    async def _generate_fallback_insights(
        self, 
        user_id: str, 
        spending_analysis: SpendingAnalysis,
        income_analysis: IncomeAnalysis
    ) -> List[FinancialInsight]:
        """Generate basic insights when AI is unavailable"""
        insights = []
        
        # Basic spending insight
        if spending_analysis.total_spending > 0:
            top_category = max(spending_analysis.category_breakdown.items(), key=lambda x: x[1])
            insights.append(FinancialInsight(
                insight_id=str(uuid.uuid4()),
                user_id=user_id,
                insight_type=InsightType.SPENDING_ANALYSIS,
                title="Top Spending Category",
                description=f"Your highest spending category is {top_category[0]} at ${top_category[1]}",
                actionable_recommendations=[f"Consider reviewing {top_category[0]} expenses"],
                priority=5,
                confidence=0.9
            ))
        
        return insights
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            if self.db_pool:
                await self.db_pool.close()
            if self.redis_client:
                await self.redis_client.close()
            self.logger.info("Advisory engine cleanup completed")
        except Exception as e:
            self.logger.error(f"Cleanup failed: {e}")
    
    # Placeholder methods for additional functionality
    async def optimize_budget(self, request: BudgetOptimizationRequest) -> BudgetOptimization:
        """Generate budget optimization recommendations"""
        # Implementation would use AI to optimize budget allocation
        return BudgetOptimization(
            user_id=request.user_id,
            optimized_budget=request.current_budget,
            potential_savings=Decimal("0"),
            optimization_notes=[],
            goal_alignment={},
            recommended_adjustments=[],
            implementation_timeline=[]
        )
    
    async def forecast_cash_flow(self, request: CashFlowForecastRequest) -> CashFlowForecast:
        """Generate cash flow forecast"""
        # Implementation would use AI and historical data
        return CashFlowForecast(
            user_id=request.user_id,
            forecast_date=date.today(),
            predicted_balance=Decimal("1000"),
            confidence_interval={"lower": Decimal("800"), "upper": Decimal("1200")},
            model_accuracy=0.85
        )
    
    async def _update_market_data(self):
        """Update market data cache"""
        # Would fetch real market data via MCP
        self.market_data_cache = {
            "sp500_trend": "bullish",
            "interest_rates": "rising",
            "inflation": "moderate",
            "last_updated": datetime.utcnow().isoformat()
        }
        self.last_market_update = datetime.utcnow()
    
    # Additional placeholder methods
    async def get_user_insights(self, user_id: str, limit: int, category: Optional[str]) -> List[Dict[str, Any]]:
        """Get stored insights for user"""
        return []
    
    async def process_feedback(self, insight_id: str, feedback: Dict[str, Any]):
        """Process user feedback on recommendations"""
        pass
    
    async def calculate_financial_health(self, user_id: str) -> Dict[str, Any]:
        """Calculate financial health score"""
        return {"health_score": 75, "components": {}}
    
    async def set_financial_goals(self, user_id: str, goals: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Set financial goals for user"""
        return {"status": "success", "goals_set": len(goals)}
    
    async def get_market_insights(self, categories: List[str]) -> List[MarketInsight]:
        """Get current market insights"""
        return []
    
    async def schedule_insight_delivery(self, insights: List[FinancialInsight]):
        """Schedule background delivery of insights"""
        pass