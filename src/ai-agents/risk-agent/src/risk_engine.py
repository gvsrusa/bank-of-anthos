"""
Risk Assessment Engine using Google Gemini AI
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List, Optional, Tuple

from google import genai
from google.genai import types
import redis.asyncio as redis
import asyncpg

from .models import RiskAssessmentRequest, RiskAssessmentResponse, RiskFactorAnalysis, UserContext, TransactionContext, AgentStats
from ..shared.models import RiskScore, RiskLevel


class RiskEngine:
    """
    AI-powered risk assessment engine using Google Gemini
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
            "total_assessments": 0,
            "total_processing_time": 0.0,
            "high_risk_count": 0,
            "start_time": datetime.utcnow()
        }
        
        # Risk assessment prompts
        self.risk_assessment_prompt = self._build_risk_assessment_prompt()
        
    async def initialize(self):
        """Initialize database connections and caches"""
        try:
            # Initialize PostgreSQL connection pool
            self.db_pool = await asyncpg.create_pool(
                self.config["database_url"],
                min_size=5,
                max_size=20,
                command_timeout=60
            )
            
            # Initialize Redis connection
            self.redis_client = redis.from_url(
                self.config["redis_url"],
                encoding="utf-8",
                decode_responses=True
            )
            
            # Test connections
            async with self.db_pool.acquire() as conn:
                await conn.execute("SELECT 1")
            
            await self.redis_client.ping()
            
            self.logger.info("Risk engine initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize risk engine: {e}")
            raise
    
    async def is_ready(self) -> bool:
        """Check if the risk engine is ready to process requests"""
        try:
            if not self.db_pool or not self.redis_client:
                return False
                
            # Test database connection
            async with self.db_pool.acquire() as conn:
                await conn.execute("SELECT 1")
            
            # Test Redis connection
            await self.redis_client.ping()
            
            return True
        except Exception:
            return False
    
    async def assess_risk(self, request: RiskAssessmentRequest) -> RiskAssessmentResponse:
        """
        Perform comprehensive risk assessment for a transaction
        """
        start_time = time.time()
        request_id = f"risk_{int(time.time() * 1000)}"
        
        try:
            # Get user risk profile from cache or database
            user_profile = await self._get_user_risk_profile(request.user_context.user_id)
            
            # Analyze transaction context
            context_analysis = await self._analyze_transaction_context(
                request.transaction, 
                request.transaction_context
            )
            
            # Perform AI-powered risk assessment
            ai_assessment = await self._perform_ai_risk_assessment(
                request, user_profile, context_analysis
            )
            
            # Calculate final risk score
            final_risk_score = await self._calculate_final_risk_score(
                ai_assessment, context_analysis, user_profile
            )
            
            # Generate detailed risk factors analysis
            risk_factors = await self._analyze_risk_factors(
                request, ai_assessment, context_analysis
            )
            
            # Generate recommendations
            recommendations = await self._generate_recommendations(final_risk_score, risk_factors)
            
            # Update user risk profile
            await self._update_user_risk_profile(
                request.user_context.user_id, 
                request.transaction, 
                final_risk_score
            )
            
            processing_time = (time.time() - start_time) * 1000
            
            # Build response
            response = RiskAssessmentResponse(
                request_id=request_id,
                transaction_id=request.transaction.transaction_id,
                user_id=request.user_context.user_id,
                risk_score=final_risk_score,
                risk_factors=risk_factors,
                behavioral_indicators=context_analysis.get("behavioral_flags", []),
                contextual_flags=context_analysis.get("contextual_flags", []),
                recommended_actions=recommendations["actions"],
                monitoring_recommendations=recommendations["monitoring"],
                model_version="1.0.0",
                processing_time_ms=processing_time,
                gemini_model_used=self.model_name,
                confidence_score=ai_assessment.get("confidence", 0.8)
            )
            
            # Update statistics
            self.stats["total_assessments"] += 1
            self.stats["total_processing_time"] += processing_time
            if final_risk_score.score > 70:
                self.stats["high_risk_count"] += 1
            
            self.logger.info(f"Risk assessment completed: {final_risk_score.score}/100")
            return response
            
        except Exception as e:
            self.logger.error(f"Risk assessment failed: {e}", exc_info=True)
            raise
    
    async def _get_user_risk_profile(self, user_id: str) -> Dict[str, Any]:
        """Get user's historical risk profile"""
        try:
            # Try cache first
            cache_key = f"risk_profile:{user_id}"
            cached_profile = await self.redis_client.get(cache_key)
            
            if cached_profile:
                return json.loads(cached_profile)
            
            # Query database
            async with self.db_pool.acquire() as conn:
                query = """
                    SELECT 
                        avg_transaction_amount,
                        transaction_count,
                        last_30_days_volume,
                        typical_hours,
                        risk_score_history,
                        fraud_incidents
                    FROM user_risk_profiles 
                    WHERE user_id = $1
                """
                row = await conn.fetchrow(query, user_id)
                
                if row:
                    profile = dict(row)
                    # Cache for 1 hour
                    await self.redis_client.setex(cache_key, 3600, json.dumps(profile, default=str))
                    return profile
                else:
                    # Create default profile for new user
                    default_profile = {
                        "avg_transaction_amount": 0,
                        "transaction_count": 0,
                        "last_30_days_volume": 0,
                        "typical_hours": [],
                        "risk_score_history": [],
                        "fraud_incidents": 0
                    }
                    return default_profile
                    
        except Exception as e:
            self.logger.error(f"Failed to get user risk profile: {e}")
            return {}
    
    async def _analyze_transaction_context(self, transaction, context: TransactionContext) -> Dict[str, Any]:
        """Analyze transaction context for risk indicators"""
        flags = {
            "behavioral_flags": [],
            "contextual_flags": [],
            "risk_multipliers": {}
        }
        
        # Time-based analysis
        current_hour = datetime.utcnow().hour
        if current_hour < 6 or current_hour > 22:
            flags["contextual_flags"].append("unusual_time")
            flags["risk_multipliers"]["time"] = 1.2
        
        # Amount analysis
        if transaction.amount > Decimal("10000"):
            flags["contextual_flags"].append("high_amount")
            flags["risk_multipliers"]["amount"] = 1.5
        
        # International transaction
        if context.is_international:
            flags["contextual_flags"].append("international")
            flags["risk_multipliers"]["international"] = 1.3
        
        # Velocity analysis
        if context.time_since_last_transaction and context.time_since_last_transaction < 5:
            flags["behavioral_flags"].append("high_velocity")
            flags["risk_multipliers"]["velocity"] = 1.4
        
        return flags
    
    async def _perform_ai_risk_assessment(
        self, 
        request: RiskAssessmentRequest, 
        user_profile: Dict[str, Any],
        context_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Use Gemini AI for sophisticated risk assessment"""
        try:
            # Prepare context for AI analysis
            analysis_context = {
                "transaction": {
                    "amount": str(request.transaction.amount),
                    "type": request.transaction.transaction_type,
                    "merchant": request.transaction.merchant,
                    "description": request.transaction.description,
                    "timestamp": request.transaction.timestamp.isoformat()
                },
                "user_profile": user_profile,
                "context_flags": context_analysis,
                "user_context": {
                    "account_age_days": request.user_context.account_age_days,
                    "avg_transaction_amount": str(request.user_context.average_transaction_amount),
                    "typical_hours": request.user_context.typical_transaction_times,
                    "locations": request.user_context.geographical_patterns
                }
            }
            
            # Create the prompt
            prompt = self.risk_assessment_prompt.format(
                context=json.dumps(analysis_context, indent=2)
            )
            
            # Call Gemini API
            response = await self._call_gemini_async(prompt)
            
            # Parse AI response
            ai_result = self._parse_ai_response(response)
            
            return ai_result
            
        except Exception as e:
            self.logger.error(f"AI risk assessment failed: {e}")
            # Fallback to rule-based assessment
            return await self._fallback_risk_assessment(request, context_analysis)
    
    async def _call_gemini_async(self, prompt: str) -> str:
        """Make async call to Gemini API"""
        try:
            # Configure generation parameters
            generation_config = types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=1000,
                response_mime_type="application/json"
            )
            
            # Generate content
            response = self.gemini_client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=generation_config
            )
            
            return response.text
            
        except Exception as e:
            self.logger.error(f"Gemini API call failed: {e}")
            raise
    
    def _parse_ai_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini AI response into structured data"""
        try:
            # Attempt to parse JSON response
            parsed_response = json.loads(response_text)
            return parsed_response
        except json.JSONDecodeError:
            # Fallback parsing for non-JSON responses
            self.logger.warning("Failed to parse AI response as JSON, using fallback")
            return {
                "risk_score": 50,
                "confidence": 0.5,
                "explanation": response_text,
                "risk_factors": ["ai_parsing_error"]
            }
    
    async def _fallback_risk_assessment(
        self, 
        request: RiskAssessmentRequest,
        context_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Rule-based fallback risk assessment"""
        base_score = 30.0
        risk_factors = []
        
        # Apply risk multipliers
        for factor, multiplier in context_analysis.get("risk_multipliers", {}).items():
            base_score *= multiplier
            risk_factors.append(f"context_{factor}")
        
        # Cap at 100
        final_score = min(base_score, 100.0)
        
        return {
            "risk_score": final_score,
            "confidence": 0.6,
            "explanation": f"Rule-based assessment: {final_score}/100",
            "risk_factors": risk_factors
        }
    
    async def _calculate_final_risk_score(
        self, 
        ai_assessment: Dict[str, Any],
        context_analysis: Dict[str, Any],
        user_profile: Dict[str, Any]
    ) -> RiskScore:
        """Calculate final risk score combining AI and rule-based factors"""
        
        ai_score = ai_assessment.get("risk_score", 50)
        confidence = ai_assessment.get("confidence", 0.8)
        
        # Determine risk level
        if ai_score < 25:
            risk_level = RiskLevel.LOW
        elif ai_score < 50:
            risk_level = RiskLevel.MEDIUM
        elif ai_score < 75:
            risk_level = RiskLevel.HIGH
        else:
            risk_level = RiskLevel.CRITICAL
        
        # Generate explanation
        explanation = ai_assessment.get("explanation", "Risk assessment completed")
        
        return RiskScore(
            score=ai_score,
            confidence=confidence,
            factors=ai_assessment.get("risk_factors", []),
            explanation=explanation,
            threshold_exceeded=ai_score > 75,
            recommended_actions=ai_assessment.get("recommended_actions", []),
            model_version="1.0.0",
            computed_at=datetime.utcnow()
        )
    
    async def _analyze_risk_factors(
        self,
        request: RiskAssessmentRequest,
        ai_assessment: Dict[str, Any],
        context_analysis: Dict[str, Any]
    ) -> List[RiskFactorAnalysis]:
        """Generate detailed risk factor analysis"""
        risk_factors = []
        
        # AI-identified factors
        for factor in ai_assessment.get("risk_factors", []):
            risk_factors.append(RiskFactorAnalysis(
                factor_name=factor,
                impact_score=ai_assessment.get("factor_scores", {}).get(factor, 50),
                confidence=0.8,
                description=f"AI-identified risk factor: {factor}",
                mitigation_suggestions=[]
            ))
        
        # Context-based factors
        for flag in context_analysis.get("contextual_flags", []):
            impact = context_analysis.get("risk_multipliers", {}).get(flag.split("_")[0], 1.0)
            risk_factors.append(RiskFactorAnalysis(
                factor_name=flag,
                impact_score=(impact - 1.0) * 100,
                confidence=0.9,
                description=f"Context-based risk indicator: {flag}",
                mitigation_suggestions=self._get_mitigation_suggestions(flag)
            ))
        
        return risk_factors
    
    def _get_mitigation_suggestions(self, factor: str) -> List[str]:
        """Get mitigation suggestions for specific risk factors"""
        suggestions_map = {
            "unusual_time": ["Verify user identity", "Send notification to user"],
            "high_amount": ["Require additional authentication", "Set transaction limit"],
            "international": ["Verify travel plans", "Check IP geolocation"],
            "high_velocity": ["Implement rate limiting", "Require cooling-off period"]
        }
        return suggestions_map.get(factor, ["Monitor closely"])
    
    async def _generate_recommendations(
        self, 
        risk_score: RiskScore, 
        risk_factors: List[RiskFactorAnalysis]
    ) -> Dict[str, List[str]]:
        """Generate action and monitoring recommendations"""
        actions = []
        monitoring = []
        
        if risk_score.score > 90:
            actions.extend([
                "Block transaction immediately",
                "Freeze account temporarily",
                "Trigger manual review"
            ])
            monitoring.extend([
                "Monitor all account activity",
                "Alert security team",
                "Require identity verification for future transactions"
            ])
        elif risk_score.score > 75:
            actions.extend([
                "Require additional authentication",
                "Send real-time alert to user",
                "Limit transaction amount"
            ])
            monitoring.extend([
                "Monitor for 24 hours",
                "Flag similar transactions",
                "Track user behavior patterns"
            ])
        elif risk_score.score > 50:
            actions.extend([
                "Send notification to user",
                "Log for review"
            ])
            monitoring.extend([
                "Monitor for unusual patterns",
                "Track transaction frequency"
            ])
        else:
            actions.append("Process normally")
            monitoring.append("Standard monitoring")
        
        return {"actions": actions, "monitoring": monitoring}
    
    async def _update_user_risk_profile(
        self, 
        user_id: str, 
        transaction, 
        risk_score: RiskScore
    ):
        """Update user's risk profile with new transaction data"""
        try:
            async with self.db_pool.acquire() as conn:
                # Update risk profile in database
                await conn.execute("""
                    INSERT INTO user_risk_profiles (
                        user_id, last_transaction_amount, last_risk_score, 
                        updated_at, transaction_count
                    ) VALUES ($1, $2, $3, $4, 1)
                    ON CONFLICT (user_id) DO UPDATE SET
                        last_transaction_amount = $2,
                        last_risk_score = $3,
                        updated_at = $4,
                        transaction_count = user_risk_profiles.transaction_count + 1
                """, user_id, float(transaction.amount), risk_score.score, datetime.utcnow())
            
            # Invalidate cache
            cache_key = f"risk_profile:{user_id}"
            await self.redis_client.delete(cache_key)
            
        except Exception as e:
            self.logger.error(f"Failed to update user risk profile: {e}")
    
    async def update_risk_profile(self, user_id: str, risk_data: Dict[str, Any]):
        """Update user risk profile with external data"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE user_risk_profiles 
                    SET risk_adjustments = $2, updated_at = $3
                    WHERE user_id = $1
                """, user_id, json.dumps(risk_data), datetime.utcnow())
            
            # Invalidate cache
            cache_key = f"risk_profile:{user_id}"
            await self.redis_client.delete(cache_key)
            
        except Exception as e:
            self.logger.error(f"Failed to update risk profile: {e}")
            raise
    
    async def get_risk_profile(self, user_id: str) -> Dict[str, Any]:
        """Get current risk profile for a user"""
        return await self._get_user_risk_profile(user_id)
    
    async def get_stats(self) -> AgentStats:
        """Get agent performance statistics"""
        uptime = (datetime.utcnow() - self.stats["start_time"]).total_seconds()
        avg_processing_time = (
            self.stats["total_processing_time"] / self.stats["total_assessments"] 
            if self.stats["total_assessments"] > 0 else 0
        )
        
        return AgentStats(
            total_assessments=self.stats["total_assessments"],
            average_processing_time_ms=avg_processing_time,
            high_risk_detections=self.stats["high_risk_count"],
            false_positive_rate=0.05,  # Would be calculated from feedback
            model_accuracy=0.92,  # Would be calculated from validation
            uptime_percentage=(uptime / (uptime + 1)) * 100,  # Simplified calculation
            last_model_update=datetime.utcnow() - timedelta(days=1),
            cache_hit_rate=0.75  # Would be calculated from Redis metrics
        )
    
    def _build_risk_assessment_prompt(self) -> str:
        """Build the risk assessment prompt for Gemini"""
        return """
You are an expert financial risk analyst for IntelliBank. Analyze the following transaction and provide a comprehensive risk assessment.

Context Data:
{context}

Please provide your analysis as a JSON response with the following structure:
{{
    "risk_score": <0-100 numerical score>,
    "confidence": <0.0-1.0 confidence level>,
    "explanation": "<clear natural language explanation>",
    "risk_factors": ["<list of identified risk factors>"],
    "factor_scores": {{"<factor>": <impact score 0-100>}},
    "recommended_actions": ["<list of recommended actions>"],
    "behavioral_anomalies": ["<list of behavioral anomalies detected>"]
}}

Consider these key risk factors:
1. Transaction amount relative to user's typical spending
2. Time of transaction vs user's normal patterns
3. Location/geography vs user's typical locations
4. Transaction velocity and frequency
5. Merchant category and reputation
6. User's historical risk profile
7. Any contextual anomalies

Provide a risk score from 0-100 where:
- 0-25: Low risk (normal transaction)
- 26-50: Medium risk (some unusual factors)
- 51-75: High risk (multiple risk factors)
- 76-100: Critical risk (likely fraudulent)

Be thorough but concise in your analysis.
"""
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            if self.db_pool:
                await self.db_pool.close()
            if self.redis_client:
                await self.redis_client.close()
            self.logger.info("Risk engine cleanup completed")
        except Exception as e:
            self.logger.error(f"Cleanup failed: {e}")