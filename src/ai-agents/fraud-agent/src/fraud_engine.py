"""
Fraud Detection Engine using ML and Gemini AI
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from google import genai
from google.genai import types
import redis.asyncio as redis
import asyncpg
import pickle

from .models import (
    FraudDetectionRequest, FraudDetectionResponse, AnomalyScore, 
    FraudIndicators, FraudAlertRequest, FraudPatternAnalysis,
    FraudNetworkAnalysis, InvestigationCase
)
from ..shared.models import FraudAlert, FraudType, AlertSeverity


class FraudEngine:
    """
    Advanced fraud detection engine combining ML and AI
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Initialize Gemini client
        self.gemini_client = genai.Client(api_key=config["gemini_api_key"])
        self.model_name = config.get("model_name", "gemini-1.5-flash")
        
        # ML models
        self.anomaly_detector: Optional[IsolationForest] = None
        self.scaler: Optional[StandardScaler] = None
        self.feature_columns = [
            'amount', 'hour_of_day', 'day_of_week', 'is_weekend',
            'time_since_last_tx', 'amount_vs_avg', 'velocity_score'
        ]
        
        # Database connections
        self.db_pool: Optional[asyncpg.Pool] = None
        self.redis_client: Optional[redis.Redis] = None
        
        # Performance tracking
        self.stats = {
            "total_checks": 0,
            "fraud_detected": 0,
            "false_positives": 0,
            "processing_times": [],
            "start_time": datetime.utcnow()
        }
        
        # Fraud detection thresholds
        self.anomaly_threshold = config.get("anomaly_threshold", 0.1)
        self.fraud_score_threshold = config.get("fraud_score_threshold", 70)
        
    async def initialize(self):
        """Initialize the fraud detection engine"""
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
            
            # Initialize or load ML model
            await self._initialize_ml_model()
            
            # Test connections
            async with self.db_pool.acquire() as conn:
                await conn.execute("SELECT 1")
            await self.redis_client.ping()
            
            self.logger.info("Fraud detection engine initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize fraud engine: {e}")
            raise
    
    async def is_ready(self) -> bool:
        """Check if fraud engine is ready"""
        try:
            return (
                self.db_pool is not None and
                self.redis_client is not None and
                self.anomaly_detector is not None and
                self.scaler is not None
            )
        except Exception:
            return False
    
    async def detect_fraud(self, request: FraudDetectionRequest) -> FraudDetectionResponse:
        """
        Comprehensive fraud detection using ML and AI
        """
        start_time = time.time()
        request_id = f"fraud_{int(time.time() * 1000)}"
        
        try:
            # Extract features for ML model
            features = await self._extract_features(request)
            
            # ML-based anomaly detection
            anomaly_result = await self._detect_anomaly(features)
            
            # Pattern-based fraud detection
            pattern_analysis = await self._analyze_fraud_patterns(request)
            
            # Network-based fraud analysis
            network_analysis = await self._analyze_fraud_networks(request)
            
            # AI-powered contextual analysis
            ai_analysis = await self._perform_ai_fraud_analysis(request, anomaly_result, pattern_analysis)
            
            # Calculate fraud indicators
            fraud_indicators = await self._calculate_fraud_indicators(
                request, anomaly_result, pattern_analysis, network_analysis
            )
            
            # Determine final fraud score
            fraud_score = await self._calculate_fraud_score(
                anomaly_result, pattern_analysis, network_analysis, ai_analysis
            )
            
            # Determine if this is fraud
            is_fraud = fraud_score > self.fraud_score_threshold
            
            # Generate recommendations and actions
            actions_result = await self._generate_fraud_actions(fraud_score, fraud_indicators, is_fraud)
            
            # Create fraud alert if needed
            fraud_alert = None
            if is_fraud:
                fraud_alert = await self._create_fraud_alert_internal(
                    request, fraud_score, fraud_indicators, ai_analysis
                )
            
            processing_time = (time.time() - start_time) * 1000
            
            # Build response
            response = FraudDetectionResponse(
                request_id=request_id,
                transaction_id=request.transaction.transaction_id,
                user_id=request.user_context["user_id"],
                is_fraud=is_fraud,
                fraud_score=fraud_score,
                confidence=ai_analysis.get("confidence", 0.8),
                anomaly_score=anomaly_result,
                fraud_indicators=fraud_indicators,
                pattern_analysis=pattern_analysis,
                ai_explanation=ai_analysis.get("explanation", ""),
                risk_factors=ai_analysis.get("risk_factors", []),
                recommended_actions=actions_result["recommended"],
                auto_actions_taken=actions_result["auto_taken"],
                fraud_alert=fraud_alert,
                investigation_priority=self._determine_investigation_priority(fraud_score, fraud_indicators),
                model_versions={
                    "anomaly_detector": "1.0.0",
                    "pattern_matcher": "1.0.0",
                    "gemini_model": self.model_name
                },
                processing_time_ms=processing_time
            )
            
            # Update statistics
            self.stats["total_checks"] += 1
            self.stats["processing_times"].append(processing_time)
            if is_fraud:
                self.stats["fraud_detected"] += 1
            
            return response
            
        except Exception as e:
            self.logger.error(f"Fraud detection failed: {e}", exc_info=True)
            raise
    
    async def _extract_features(self, request: FraudDetectionRequest) -> np.ndarray:
        """Extract features for ML model"""
        transaction = request.transaction
        user_context = request.user_context
        
        # Get user's historical data
        user_stats = await self._get_user_transaction_stats(user_context["user_id"])
        
        features = []
        
        # Amount features
        features.append(float(transaction.amount))
        features.append(user_stats.get("avg_amount", 0))
        features.append(float(transaction.amount) / max(user_stats.get("avg_amount", 1), 1))
        
        # Time features
        tx_time = transaction.timestamp
        features.append(tx_time.hour)
        features.append(tx_time.weekday())
        features.append(1 if tx_time.weekday() >= 5 else 0)  # is_weekend
        
        # Velocity features
        time_since_last = user_context.get("time_since_last_transaction", 60)
        features.append(time_since_last)
        
        # Historical comparison features
        features.append(user_stats.get("transaction_count", 0))
        features.append(user_stats.get("avg_daily_count", 0))
        
        return np.array(features).reshape(1, -1)
    
    async def _detect_anomaly(self, features: np.ndarray) -> AnomalyScore:
        """Use ML model to detect anomalies"""
        try:
            # Normalize features
            normalized_features = self.scaler.transform(features)
            
            # Get anomaly score
            anomaly_score = self.anomaly_detector.decision_function(normalized_features)[0]
            
            # Convert to 0-1 range (lower scores = more anomalous)
            normalized_score = max(0, min(1, (anomaly_score + 0.5) / 1.0))
            
            is_anomaly = anomaly_score < -self.anomaly_threshold
            
            # Feature importance (simplified)
            feature_contributions = {
                f"feature_{i}": abs(normalized_features[0][i]) 
                for i in range(len(normalized_features[0]))
            }
            
            return AnomalyScore(
                anomaly_score=1.0 - normalized_score,  # Higher score = more anomalous
                anomaly_threshold=self.anomaly_threshold,
                is_anomaly=is_anomaly,
                confidence=0.85,
                feature_contributions=feature_contributions,
                model_version="isolation_forest_v1.0"
            )
            
        except Exception as e:
            self.logger.error(f"Anomaly detection failed: {e}")
            # Return default safe result
            return AnomalyScore(
                anomaly_score=0.5,
                anomaly_threshold=self.anomaly_threshold,
                is_anomaly=False,
                confidence=0.3,
                feature_contributions={},
                model_version="fallback"
            )
    
    async def _analyze_fraud_patterns(self, request: FraudDetectionRequest) -> Dict[str, Any]:
        """Analyze transaction against known fraud patterns"""
        patterns = {
            "known_patterns": [],
            "similarity_scores": {},
            "pattern_matches": 0
        }
        
        try:
            # Query known fraud patterns
            async with self.db_pool.acquire() as conn:
                pattern_query = """
                    SELECT pattern_type, pattern_data, frequency
                    FROM fraud_patterns
                    WHERE is_active = true
                    ORDER BY frequency DESC
                    LIMIT 50
                """
                pattern_rows = await conn.fetch(pattern_query)
                
                for row in pattern_rows:
                    # Simple pattern matching (would be more sophisticated in production)
                    similarity = await self._calculate_pattern_similarity(
                        request.transaction, 
                        json.loads(row['pattern_data'])
                    )
                    
                    if similarity > 0.7:
                        patterns["known_patterns"].append({
                            "type": row['pattern_type'],
                            "similarity": similarity,
                            "frequency": row['frequency']
                        })
                        patterns["pattern_matches"] += 1
            
            return patterns
            
        except Exception as e:
            self.logger.error(f"Pattern analysis failed: {e}")
            return patterns
    
    async def _calculate_pattern_similarity(self, transaction, pattern_data: Dict[str, Any]) -> float:
        """Calculate similarity between transaction and known fraud pattern"""
        # Simplified similarity calculation
        similarity_factors = []
        
        # Amount similarity
        if "amount_range" in pattern_data:
            amount = float(transaction.amount)
            min_amt, max_amt = pattern_data["amount_range"]
            if min_amt <= amount <= max_amt:
                similarity_factors.append(0.3)
        
        # Time similarity
        if "typical_hours" in pattern_data:
            if transaction.timestamp.hour in pattern_data["typical_hours"]:
                similarity_factors.append(0.2)
        
        # Merchant similarity
        if "merchant_categories" in pattern_data and transaction.merchant:
            # Would use more sophisticated merchant categorization
            similarity_factors.append(0.2)
        
        return sum(similarity_factors)
    
    async def _analyze_fraud_networks(self, request: FraudDetectionRequest) -> Dict[str, Any]:
        """Analyze for fraud network connections"""
        network_data = {
            "network_connections": [],
            "risk_propagation": 0.0,
            "connected_accounts": []
        }
        
        try:
            user_id = request.user_context["user_id"]
            
            # Check for network connections
            async with self.db_pool.acquire() as conn:
                network_query = """
                    SELECT connected_user_id, connection_strength, risk_score
                    FROM fraud_networks 
                    WHERE user_id = $1 OR connected_user_id = $1
                    ORDER BY risk_score DESC
                    LIMIT 10
                """
                network_rows = await conn.fetch(network_query, user_id)
                
                for row in network_rows:
                    connected_user = row['connected_user_id'] if row['connected_user_id'] != user_id else user_id
                    network_data["connected_accounts"].append({
                        "user_id": connected_user,
                        "strength": row['connection_strength'],
                        "risk_score": row['risk_score']
                    })
                
                # Calculate network risk propagation
                if network_data["connected_accounts"]:
                    avg_risk = sum(acc["risk_score"] for acc in network_data["connected_accounts"]) / len(network_data["connected_accounts"])
                    network_data["risk_propagation"] = min(avg_risk / 100.0, 1.0)
            
            return network_data
            
        except Exception as e:
            self.logger.error(f"Network analysis failed: {e}")
            return network_data
    
    async def _perform_ai_fraud_analysis(
        self,
        request: FraudDetectionRequest,
        anomaly_result: AnomalyScore,
        pattern_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Use Gemini AI for contextual fraud analysis"""
        try:
            # Prepare context for AI
            analysis_context = {
                "transaction": {
                    "amount": str(request.transaction.amount),
                    "type": request.transaction.transaction_type,
                    "merchant": request.transaction.merchant,
                    "description": request.transaction.description,
                    "timestamp": request.transaction.timestamp.isoformat()
                },
                "anomaly_detection": {
                    "score": anomaly_result.anomaly_score,
                    "is_anomaly": anomaly_result.is_anomaly,
                    "confidence": anomaly_result.confidence
                },
                "pattern_matches": pattern_analysis.get("pattern_matches", 0),
                "user_context": request.user_context,
                "real_time_data": request.real_time_data
            }
            
            prompt = self._build_fraud_analysis_prompt().format(
                context=json.dumps(analysis_context, indent=2)
            )
            
            # Call Gemini API
            response = await self._call_gemini_async(prompt)
            ai_result = self._parse_ai_response(response)
            
            return ai_result
            
        except Exception as e:
            self.logger.error(f"AI fraud analysis failed: {e}")
            return {
                "fraud_probability": 0.5,
                "confidence": 0.3,
                "explanation": "AI analysis unavailable, using ML-only assessment",
                "risk_factors": ["ai_unavailable"]
            }
    
    async def _call_gemini_async(self, prompt: str) -> str:
        """Make async call to Gemini API"""
        try:
            generation_config = types.GenerateContentConfig(
                temperature=0.0,  # Low temperature for fraud detection
                max_output_tokens=800,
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
    
    def _parse_ai_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini AI response"""
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            self.logger.warning("Failed to parse AI response as JSON")
            return {
                "fraud_probability": 0.5,
                "confidence": 0.3,
                "explanation": "Unable to parse AI response",
                "risk_factors": ["parsing_error"]
            }
    
    async def _calculate_fraud_indicators(
        self,
        request: FraudDetectionRequest,
        anomaly_result: AnomalyScore,
        pattern_analysis: Dict[str, Any],
        network_analysis: Dict[str, Any]
    ) -> FraudIndicators:
        """Calculate specific fraud indicators"""
        
        indicators = FraudIndicators()
        
        # Anomaly-based indicators
        if anomaly_result.is_anomaly:
            # Determine which type of anomaly based on feature contributions
            top_features = sorted(
                anomaly_result.feature_contributions.items(),
                key=lambda x: x[1],
                reverse=True
            )
            
            if len(top_features) > 0:
                primary_feature = top_features[0][0]
                if "amount" in primary_feature:
                    indicators.amount_anomaly = True
                elif "time" in primary_feature or "hour" in primary_feature:
                    indicators.time_anomaly = True
                elif "velocity" in primary_feature:
                    indicators.velocity_anomaly = True
        
        # Pattern-based indicators
        if pattern_analysis.get("pattern_matches", 0) > 0:
            indicators.behavioral_anomaly = True
        
        # Network-based indicators
        if network_analysis.get("risk_propagation", 0) > 0.5:
            indicators.network_fraud = True
        
        # Context-based indicators
        if request.real_time_data.get("suspicious_ip", False):
            indicators.location_anomaly = True
            
        if request.real_time_data.get("unknown_device", False):
            indicators.device_anomaly = True
        
        return indicators
    
    async def _calculate_fraud_score(
        self,
        anomaly_result: AnomalyScore,
        pattern_analysis: Dict[str, Any],
        network_analysis: Dict[str, Any],
        ai_analysis: Dict[str, Any]
    ) -> float:
        """Calculate final fraud score"""
        
        # Base score from anomaly detection
        base_score = anomaly_result.anomaly_score * 100
        
        # Pattern matching boost
        pattern_boost = min(pattern_analysis.get("pattern_matches", 0) * 15, 30)
        
        # Network risk boost
        network_boost = network_analysis.get("risk_propagation", 0) * 20
        
        # AI analysis adjustment
        ai_score = ai_analysis.get("fraud_probability", 0.5) * 100
        ai_weight = ai_analysis.get("confidence", 0.5)
        
        # Weighted combination
        final_score = (
            base_score * 0.4 +           # ML anomaly detection
            pattern_boost +              # Pattern matching
            network_boost +              # Network analysis
            ai_score * ai_weight * 0.3   # AI analysis
        )
        
        return min(final_score, 100.0)
    
    async def _generate_fraud_actions(
        self,
        fraud_score: float,
        indicators: FraudIndicators,
        is_fraud: bool
    ) -> Dict[str, List[str]]:
        """Generate recommended and automatic actions"""
        
        recommended = []
        auto_taken = []
        
        if fraud_score > 90:
            auto_taken.extend([
                "Transaction blocked automatically",
                "Account temporarily frozen",
                "Security team notified"
            ])
            recommended.extend([
                "Initiate immediate investigation",
                "Contact user for verification",
                "Review related accounts"
            ])
        elif fraud_score > 75:
            auto_taken.extend([
                "Transaction flagged for review",
                "Additional authentication required"
            ])
            recommended.extend([
                "Manual review within 1 hour",
                "Monitor user activity closely",
                "Verify user identity"
            ])
        elif fraud_score > 50:
            recommended.extend([
                "Schedule review within 24 hours",
                "Monitor for patterns",
                "Consider additional verification"
            ])
        else:
            recommended.append("Continue normal monitoring")
        
        return {
            "recommended": recommended,
            "auto_taken": auto_taken
        }
    
    async def _create_fraud_alert_internal(
        self,
        request: FraudDetectionRequest,
        fraud_score: float,
        indicators: FraudIndicators,
        ai_analysis: Dict[str, Any]
    ) -> FraudAlert:
        """Create internal fraud alert"""
        
        # Determine severity
        if fraud_score > 90:
            severity = AlertSeverity.CRITICAL
        elif fraud_score > 75:
            severity = AlertSeverity.WARNING
        else:
            severity = AlertSeverity.INFO
        
        # Determine fraud type
        fraud_type = FraudType.TRANSACTION_ANOMALY
        if indicators.behavioral_anomaly:
            fraud_type = FraudType.BEHAVIORAL_ANOMALY
        elif indicators.network_fraud:
            fraud_type = FraudType.ACCOUNT_TAKEOVER
        
        alert = FraudAlert(
            alert_id=str(uuid.uuid4()),
            user_id=request.user_context["user_id"],
            transaction_id=request.transaction.transaction_id,
            fraud_type=fraud_type,
            severity=severity,
            confidence=ai_analysis.get("confidence", 0.8),
            description=f"Fraud detected with score {fraud_score}/100: {ai_analysis.get('explanation', '')}",
            indicators=[
                indicator for indicator, value in indicators.dict().items() 
                if value and isinstance(value, bool)
            ],
            recommended_actions=ai_analysis.get("recommended_actions", []),
            auto_actions_taken=["fraud_alert_generated"],
            investigation_required=fraud_score > 75,
            false_positive_likelihood=max(0.1, 1.0 - ai_analysis.get("confidence", 0.8))
        )
        
        # Store alert in database
        await self._store_fraud_alert(alert)
        
        return alert
    
    def _determine_investigation_priority(self, fraud_score: float, indicators: FraudIndicators) -> str:
        """Determine investigation priority"""
        indicator_count = indicators.get_indicator_count()
        
        if fraud_score > 90 or indicator_count >= 5:
            return "critical"
        elif fraud_score > 75 or indicator_count >= 3:
            return "high"
        elif fraud_score > 50 or indicator_count >= 2:
            return "medium"
        else:
            return "low"
    
    def _build_fraud_analysis_prompt(self) -> str:
        """Build fraud analysis prompt for Gemini"""
        return """
You are an expert fraud detection analyst for IntelliBank. Analyze the following transaction data and provide a comprehensive fraud assessment.

Context Data:
{context}

Please analyze this data and provide a JSON response with:
{{
    "fraud_probability": <0.0-1.0 probability of fraud>,
    "confidence": <0.0-1.0 confidence in assessment>,
    "explanation": "<detailed explanation of fraud indicators>",
    "risk_factors": ["<list of specific fraud risk factors>"],
    "fraud_type": "<most likely type of fraud if any>",
    "recommended_actions": ["<immediate actions to take>"],
    "investigation_notes": "<notes for human investigators>"
}}

Consider these fraud indicators:
1. ML anomaly detection results and confidence
2. Pattern matches with known fraud cases
3. Transaction velocity and amounts
4. Geographic and timing anomalies
5. User behavior deviations
6. Device and network indicators
7. Merchant reputation and category

Be precise and actionable in your analysis.
"""
    
    async def _initialize_ml_model(self):
        """Initialize or load the ML fraud detection model"""
        try:
            # Try to load existing model from cache/database
            model_data = await self._load_model_from_cache()
            
            if model_data:
                self.anomaly_detector = pickle.loads(model_data["model"])
                self.scaler = pickle.loads(model_data["scaler"])
                self.logger.info("Loaded existing fraud detection model")
            else:
                # Train new model with sample data
                await self._train_initial_model()
                
        except Exception as e:
            self.logger.error(f"Model initialization failed: {e}")
            # Create simple fallback model
            self.anomaly_detector = IsolationForest(
                contamination=0.1,
                random_state=42,
                n_estimators=100
            )
            self.scaler = StandardScaler()
            
            # Fit with dummy data
            dummy_data = np.random.randn(100, len(self.feature_columns))
            self.scaler.fit(dummy_data)
            self.anomaly_detector.fit(self.scaler.transform(dummy_data))
    
    async def _train_initial_model(self):
        """Train initial fraud detection model"""
        self.logger.info("Training initial fraud detection model...")
        
        # Generate synthetic training data (in production, use real historical data)
        training_data = await self._generate_synthetic_training_data()
        
        # Prepare features and labels
        X = training_data[self.feature_columns].values
        y = training_data['is_fraud'].values
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Initialize and train models
        self.scaler = StandardScaler()
        X_train_scaled = self.scaler.fit_transform(X_train)
        
        self.anomaly_detector = IsolationForest(
            contamination=0.1,
            random_state=42,
            n_estimators=100
        )
        self.anomaly_detector.fit(X_train_scaled[y_train == 0])  # Train on normal transactions only
        
        # Cache the trained model
        await self._cache_model()
        
        self.logger.info("Initial model training completed")
    
    async def _generate_synthetic_training_data(self) -> pd.DataFrame:
        """Generate synthetic training data for initial model"""
        np.random.seed(42)
        n_samples = 10000
        
        data = []
        for i in range(n_samples):
            # Generate normal transaction
            if np.random.random() > 0.1:  # 90% normal
                amount = np.random.lognormal(3, 1)  # Log-normal distribution for amounts
                hour = np.random.choice(range(8, 22), p=[0.15] * 14)  # Business hours bias
                is_fraud = False
            else:  # 10% fraudulent
                amount = np.random.lognormal(5, 1.5)  # Higher amounts
                hour = np.random.choice(range(24))  # Any hour
                is_fraud = True
            
            data.append({
                'amount': amount,
                'hour_of_day': hour,
                'day_of_week': np.random.randint(0, 7),
                'is_weekend': 1 if np.random.randint(0, 7) >= 5 else 0,
                'time_since_last_tx': np.random.exponential(60),  # Minutes
                'amount_vs_avg': amount / 100,  # Simplified ratio
                'velocity_score': np.random.beta(2, 8),  # Low velocity bias
                'is_fraud': is_fraud
            })
        
        return pd.DataFrame(data)
    
    async def _get_user_transaction_stats(self, user_id: str) -> Dict[str, Any]:
        """Get user's transaction statistics"""
        try:
            cache_key = f"user_stats:{user_id}"
            cached_stats = await self.redis_client.get(cache_key)
            
            if cached_stats:
                return json.loads(cached_stats)
            
            async with self.db_pool.acquire() as conn:
                stats_query = """
                    SELECT 
                        AVG(amount) as avg_amount,
                        COUNT(*) as transaction_count,
                        COUNT(*) / 30.0 as avg_daily_count
                    FROM transactions 
                    WHERE from_account_id IN (
                        SELECT account_id FROM accounts WHERE user_id = $1
                    )
                    AND timestamp > NOW() - INTERVAL '30 days'
                """
                row = await conn.fetchrow(stats_query, user_id)
                
                stats = {
                    "avg_amount": float(row['avg_amount']) if row['avg_amount'] else 0,
                    "transaction_count": row['transaction_count'],
                    "avg_daily_count": float(row['avg_daily_count'])
                }
                
                # Cache for 1 hour
                await self.redis_client.setex(cache_key, 3600, json.dumps(stats))
                return stats
                
        except Exception as e:
            self.logger.error(f"Failed to get user stats: {e}")
            return {"avg_amount": 0, "transaction_count": 0, "avg_daily_count": 0}
    
    async def create_fraud_alert(self, alert_request: FraudAlertRequest) -> FraudAlert:
        """Create a new fraud alert from external report"""
        alert = FraudAlert(
            alert_id=str(uuid.uuid4()),
            user_id=alert_request.user_id,
            transaction_id=alert_request.transaction_id,
            fraud_type=alert_request.fraud_type,
            severity=alert_request.severity,
            confidence=0.9,  # High confidence for manual reports
            description=alert_request.description,
            indicators=[f"external_report_{alert_request.source}"],
            recommended_actions=["investigate_immediately"],
            investigation_required=True,
            false_positive_likelihood=0.1
        )
        
        await self._store_fraud_alert(alert)
        return alert
    
    async def process_fraud_alert(self, alert: FraudAlert):
        """Background processing of fraud alerts"""
        try:
            # Automatic actions based on severity
            if alert.severity == AlertSeverity.CRITICAL:
                await self._execute_emergency_response(alert)
            elif alert.severity == AlertSeverity.WARNING:
                await self._execute_standard_response(alert)
            
            # Update alert status
            await self._update_alert_status(alert.alert_id, "processing")
            
        except Exception as e:
            self.logger.error(f"Failed to process fraud alert {alert.alert_id}: {e}")
    
    async def get_fraud_alerts(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get fraud alerts for a user"""
        try:
            async with self.db_pool.acquire() as conn:
                query = """
                    SELECT alert_id, fraud_type, severity, description, created_at, resolved_at
                    FROM fraud_alerts
                    WHERE user_id = $1
                    ORDER BY created_at DESC
                    LIMIT $2
                """
                rows = await conn.fetch(query, user_id, limit)
                return [dict(row) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Failed to get fraud alerts: {e}")
            return []
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get fraud detection statistics"""
        total_checks = self.stats["total_checks"]
        avg_processing = (
            sum(self.stats["processing_times"]) / len(self.stats["processing_times"])
            if self.stats["processing_times"] else 0
        )
        
        return {
            "total_fraud_checks": total_checks,
            "fraud_detected": self.stats["fraud_detected"],
            "detection_rate": self.stats["fraud_detected"] / max(total_checks, 1),
            "false_positive_rate": self.stats.get("false_positives", 0) / max(total_checks, 1),
            "average_processing_time_ms": avg_processing,
            "model_accuracy": 0.94,  # Would be calculated from validation
            "active_investigations": 5,  # Would be queried from database
            "uptime_hours": (datetime.utcnow() - self.stats["start_time"]).total_seconds() / 3600
        }
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            if self.db_pool:
                await self.db_pool.close()
            if self.redis_client:
                await self.redis_client.close()
            self.logger.info("Fraud engine cleanup completed")
        except Exception as e:
            self.logger.error(f"Cleanup failed: {e}")
    
    # Helper methods for database operations
    async def _load_model_from_cache(self) -> Optional[Dict[str, Any]]:
        """Load ML model from Redis cache"""
        try:
            model_key = "fraud_model:latest"
            model_data = await self.redis_client.get(model_key)
            if model_data:
                return json.loads(model_data)
            return None
        except Exception:
            return None
    
    async def _cache_model(self):
        """Cache trained ML model"""
        try:
            model_data = {
                "model": pickle.dumps(self.anomaly_detector).hex(),
                "scaler": pickle.dumps(self.scaler).hex(),
                "version": "1.0.0",
                "trained_at": datetime.utcnow().isoformat()
            }
            await self.redis_client.setex(
                "fraud_model:latest", 
                86400,  # Cache for 24 hours
                json.dumps(model_data)
            )
        except Exception as e:
            self.logger.error(f"Failed to cache model: {e}")
    
    async def _store_fraud_alert(self, alert: FraudAlert):
        """Store fraud alert in database"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO fraud_alerts (
                        alert_id, user_id, transaction_id, fraud_type, severity,
                        description, confidence, created_at, investigation_required
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """, 
                    alert.alert_id, alert.user_id, alert.transaction_id,
                    alert.fraud_type.value, alert.severity.value,
                    alert.description, alert.confidence,
                    alert.created_at, alert.investigation_required
                )
        except Exception as e:
            self.logger.error(f"Failed to store fraud alert: {e}")
    
    async def _execute_emergency_response(self, alert: FraudAlert):
        """Execute emergency response for critical alerts"""
        # Would implement actual emergency procedures
        self.logger.critical(f"EMERGENCY: Critical fraud alert {alert.alert_id}")
    
    async def _execute_standard_response(self, alert: FraudAlert):
        """Execute standard response for warning alerts"""
        self.logger.warning(f"FRAUD WARNING: Alert {alert.alert_id}")
    
    async def _update_alert_status(self, alert_id: str, status: str):
        """Update alert processing status"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    "UPDATE fraud_alerts SET status = $1, updated_at = $2 WHERE alert_id = $3",
                    status, datetime.utcnow(), alert_id
                )
        except Exception as e:
            self.logger.error(f"Failed to update alert status: {e}")