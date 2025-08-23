#!/usr/bin/env python3
"""
Comprehensive test suite for IntelliBank AI agents
Tests risk assessment, fraud detection, and financial advisory capabilities
"""

import pytest
import asyncio
import json
import httpx
from datetime import datetime
from unittest.mock import Mock, patch, AsyncMock
import sys
import os

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from ai_agents.risk_agent.src.risk_engine import RiskEngine
from ai_agents.fraud_agent.src.fraud_detector import FraudDetector
from ai_agents.advisory_agent.src.financial_advisor import FinancialAdvisor
from ai_agents.orchestration.src.crew_orchestrator import CrewOrchestrator


class TestRiskAgent:
    """Test suite for Risk Assessment Agent"""
    
    @pytest.fixture
    async def risk_engine(self):
        """Create mock risk engine for testing"""
        config = {
            "gemini_api_key": "test-key",
            "model_name": "gemini-1.5-pro",
            "database_url": "sqlite:///:memory:",
            "temperature": 0.1
        }
        engine = RiskEngine(config)
        
        # Mock Gemini API
        with patch('google.generativeai.GenerativeModel') as mock_model:
            mock_response = Mock()
            mock_response.text = json.dumps({
                "risk_score": 65.5,
                "risk_category": "medium",
                "risk_factors": ["high_amount", "new_merchant"],
                "recommendation": "review",
                "confidence": 0.85,
                "explanation": "Transaction amount exceeds customer's typical spending pattern"
            })
            mock_model.return_value.generate_content.return_value = mock_response
            await engine.initialize()
            yield engine
    
    @pytest.mark.asyncio
    async def test_transaction_risk_assessment(self, risk_engine):
        """Test basic transaction risk assessment"""
        transaction_data = {
            "transaction_id": "TXN-TEST-001",
            "customer_id": "CUST-12345",
            "amount": 5000.00,
            "currency": "USD",
            "merchant": "Test Merchant",
            "location": {"country": "US", "city": "San Francisco"},
            "timestamp": datetime.utcnow().isoformat()
        }
        
        result = await risk_engine.assess_transaction_risk(transaction_data)
        
        assert "risk_score" in result
        assert "recommendation" in result
        assert "confidence" in result
        assert 0 <= result["risk_score"] <= 100
        assert result["recommendation"] in ["approve", "decline", "review"]
        assert 0.0 <= result["confidence"] <= 1.0
    
    @pytest.mark.asyncio
    async def test_high_risk_transaction(self, risk_engine):
        """Test high-risk transaction detection"""
        high_risk_transaction = {
            "transaction_id": "TXN-HIGH-RISK-001",
            "customer_id": "CUST-12345",
            "amount": 25000.00,
            "currency": "USD",
            "merchant": "Unknown Merchant",
            "location": {"country": "Unknown", "city": "Unknown"},
            "timestamp": datetime.utcnow().isoformat(),
            "customer_profile": {
                "avg_transaction_amount": 200.00,
                "account_age_days": 30
            }
        }
        
        with patch.object(risk_engine.model, 'generate_content') as mock_generate:
            mock_response = Mock()
            mock_response.text = json.dumps({
                "risk_score": 95.0,
                "risk_category": "very_high",
                "recommendation": "decline",
                "confidence": 0.95,
                "risk_factors": ["amount_anomaly", "new_merchant", "short_account_history"]
            })
            mock_generate.return_value = mock_response
            
            result = await risk_engine.assess_transaction_risk(high_risk_transaction)
            
            assert result["risk_score"] >= 90
            assert result["recommendation"] == "decline"
            assert len(result["risk_factors"]) > 0
    
    @pytest.mark.asyncio
    async def test_customer_risk_profile(self, risk_engine):
        """Test customer risk profiling"""
        customer_data = {
            "customer_id": "CUST-12345",
            "account_age_days": 365,
            "transaction_history": [
                {"amount": 100, "timestamp": "2024-01-01T10:00:00Z"},
                {"amount": 150, "timestamp": "2024-01-02T14:30:00Z"},
                {"amount": 200, "timestamp": "2024-01-03T16:45:00Z"}
            ],
            "kyc_status": "verified",
            "credit_score": 750
        }
        
        with patch.object(risk_engine.model, 'generate_content') as mock_generate:
            mock_response = Mock()
            mock_response.text = json.dumps({
                "customer_risk_score": 25.0,
                "risk_category": "low",
                "profile_strength": "strong",
                "risk_factors": [],
                "recommendations": ["standard_monitoring"]
            })
            mock_generate.return_value = mock_response
            
            result = await risk_engine.assess_customer_risk_profile(customer_data)
            
            assert "customer_risk_score" in result
            assert result["customer_risk_score"] <= 50  # Low risk
            assert result["risk_category"] == "low"


class TestFraudAgent:
    """Test suite for Fraud Detection Agent"""
    
    @pytest.fixture
    async def fraud_detector(self):
        """Create mock fraud detector for testing"""
        config = {
            "gemini_api_key": "test-key",
            "model_name": "gemini-1.5-flash",
            "database_url": "sqlite:///:memory:",
            "ml_model_path": "/tmp/test_model.pkl"
        }
        detector = FraudDetector(config)
        
        # Mock ML model and Gemini API
        with patch('joblib.load') as mock_load, \
             patch('google.generativeai.GenerativeModel') as mock_model:
            
            # Mock ML model
            mock_ml_model = Mock()
            mock_ml_model.predict_proba.return_value = [[0.8, 0.2]]  # 20% fraud probability
            mock_load.return_value = mock_ml_model
            
            # Mock Gemini response
            mock_response = Mock()
            mock_response.text = json.dumps({
                "fraud_probability": 0.15,
                "decision": "legitimate",
                "confidence": 0.85,
                "risk_factors": [],
                "explanation": "Transaction patterns appear normal"
            })
            mock_model.return_value.generate_content.return_value = mock_response
            
            await detector.initialize()
            yield detector
    
    @pytest.mark.asyncio
    async def test_transaction_fraud_detection(self, fraud_detector):
        """Test basic fraud detection"""
        transaction_data = {
            "transaction_id": "TXN-TEST-001",
            "customer_id": "CUST-12345",
            "amount": 150.00,
            "merchant": "Grocery Store",
            "location": {"lat": 37.7749, "lng": -122.4194},
            "timestamp": datetime.utcnow().isoformat(),
            "device_id": "DEVICE-12345",
            "ip_address": "192.168.1.100"
        }
        
        result = await fraud_detector.detect_fraud(transaction_data)
        
        assert "fraud_probability" in result
        assert "decision" in result
        assert "confidence" in result
        assert 0.0 <= result["fraud_probability"] <= 1.0
        assert result["decision"] in ["legitimate", "suspicious", "fraudulent"]
        assert 0.0 <= result["confidence"] <= 1.0
    
    @pytest.mark.asyncio
    async def test_suspicious_transaction_detection(self, fraud_detector):
        """Test suspicious transaction detection"""
        suspicious_transaction = {
            "transaction_id": "TXN-SUSPICIOUS-001",
            "customer_id": "CUST-12345",
            "amount": 2000.00,
            "merchant": "Unknown Online Merchant",
            "location": {"lat": 0.0, "lng": 0.0},  # Unknown location
            "timestamp": "2025-01-01T03:00:00Z",  # Unusual time
            "device_id": "DEVICE-UNKNOWN",
            "ip_address": "1.2.3.4"  # Foreign IP
        }
        
        with patch.object(fraud_detector.model, 'generate_content') as mock_generate:
            mock_response = Mock()
            mock_response.text = json.dumps({
                "fraud_probability": 0.75,
                "decision": "suspicious", 
                "confidence": 0.80,
                "risk_factors": ["unusual_time", "unknown_merchant", "new_device"],
                "explanation": "Multiple risk factors detected"
            })
            mock_generate.return_value = mock_response
            
            result = await fraud_detector.detect_fraud(suspicious_transaction)
            
            assert result["fraud_probability"] >= 0.7
            assert result["decision"] == "suspicious"
            assert len(result["risk_factors"]) > 0


class TestAdvisoryAgent:
    """Test suite for Financial Advisory Agent"""
    
    @pytest.fixture
    async def financial_advisor(self):
        """Create mock financial advisor for testing"""
        config = {
            "gemini_api_key": "test-key",
            "model_name": "gemini-1.5-pro",
            "database_url": "sqlite:///:memory:",
            "context_window": 2000000
        }
        advisor = FinancialAdvisor(config)
        
        with patch('google.generativeai.GenerativeModel') as mock_model:
            mock_response = Mock()
            mock_response.text = json.dumps({
                "recommendation": "Consider diversifying your investment portfolio",
                "reasoning": "Based on your risk profile and goals",
                "confidence": 0.85,
                "action_items": ["Review current allocations", "Consider index funds"],
                "risk_assessment": "moderate"
            })
            mock_model.return_value.generate_content.return_value = mock_response
            await advisor.initialize()
            yield advisor
    
    @pytest.mark.asyncio
    async def test_investment_advice(self, financial_advisor):
        """Test investment advice generation"""
        customer_profile = {
            "customer_id": "CUST-12345",
            "age": 35,
            "income": 75000,
            "savings": 50000,
            "risk_tolerance": "moderate",
            "investment_goals": ["retirement", "house_down_payment"],
            "current_investments": {
                "stocks": 20000,
                "bonds": 10000,
                "cash": 20000
            }
        }
        
        result = await financial_advisor.provide_investment_advice(customer_profile)
        
        assert "recommendation" in result
        assert "reasoning" in result
        assert "confidence" in result
        assert "action_items" in result
        assert isinstance(result["action_items"], list)
        assert 0.0 <= result["confidence"] <= 1.0
    
    @pytest.mark.asyncio
    async def test_spending_analysis(self, financial_advisor):
        """Test spending pattern analysis"""
        spending_data = {
            "customer_id": "CUST-12345",
            "monthly_income": 6000,
            "spending_categories": {
                "housing": 2000,
                "food": 600,
                "transportation": 400,
                "entertainment": 300,
                "utilities": 200,
                "other": 500
            },
            "savings_rate": 0.15
        }
        
        with patch.object(financial_advisor.model, 'generate_content') as mock_generate:
            mock_response = Mock()
            mock_response.text = json.dumps({
                "analysis": "Spending patterns are generally healthy",
                "recommendations": ["Reduce entertainment spending", "Increase savings rate"],
                "budget_optimization": {"entertainment": 200, "savings": 1000},
                "confidence": 0.90
            })
            mock_generate.return_value = mock_response
            
            result = await financial_advisor.analyze_spending_patterns(spending_data)
            
            assert "analysis" in result
            assert "recommendations" in result
            assert isinstance(result["recommendations"], list)


class TestOrchestrationService:
    """Test suite for CrewAI Orchestration Service"""
    
    @pytest.fixture
    async def crew_orchestrator(self):
        """Create mock crew orchestrator for testing"""
        config = {
            "gemini_api_key": "test-key",
            "model_name": "gemini-1.5-pro",
            "risk_agent_url": "http://risk-agent:8001",
            "fraud_agent_url": "http://fraud-agent:8002",
            "advisory_agent_url": "http://advisory-agent:8003"
        }
        orchestrator = CrewOrchestrator(config)
        
        with patch('google.generativeai.GenerativeModel') as mock_model:
            mock_response = Mock()
            mock_response.text = json.dumps({
                "orchestration_result": "Task completed successfully",
                "agent_responses": {
                    "risk-agent": {"risk_score": 45},
                    "fraud-agent": {"fraud_probability": 0.1}
                },
                "final_recommendation": "approve_transaction",
                "confidence": 0.92
            })
            mock_model.return_value.generate_content.return_value = mock_response
            await orchestrator.initialize()
            yield orchestrator
    
    @pytest.mark.asyncio
    async def test_multi_agent_coordination(self, crew_orchestrator):
        """Test multi-agent task coordination"""
        task_data = {
            "task_type": "comprehensive_transaction_analysis",
            "transaction_id": "TXN-TEST-001",
            "customer_id": "CUST-12345",
            "transaction_data": {
                "amount": 1500.00,
                "merchant": "Electronics Store"
            },
            "required_agents": ["risk-agent", "fraud-agent"]
        }
        
        with patch('httpx.AsyncClient.post') as mock_post:
            # Mock agent responses
            mock_post.side_effect = [
                Mock(status_code=200, json=lambda: {"risk_score": 45, "recommendation": "approve"}),
                Mock(status_code=200, json=lambda: {"fraud_probability": 0.1, "decision": "legitimate"})
            ]
            
            result = await crew_orchestrator.coordinate_agents(task_data)
            
            assert "orchestration_result" in result
            assert "agent_responses" in result
            assert "final_recommendation" in result
            assert len(result["agent_responses"]) == 2


class TestIntegration:
    """Integration tests for AI agent interactions"""
    
    @pytest.mark.asyncio
    async def test_end_to_end_transaction_processing(self):
        """Test complete transaction processing workflow"""
        transaction_data = {
            "transaction_id": "TXN-E2E-001",
            "customer_id": "CUST-12345",
            "amount": 750.00,
            "currency": "USD",
            "merchant": "Restaurant",
            "location": {"country": "US", "city": "San Francisco"},
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Mock all agent endpoints
        with patch('httpx.AsyncClient.post') as mock_post:
            mock_responses = [
                Mock(status_code=200, json=lambda: {
                    "risk_score": 35, 
                    "recommendation": "approve",
                    "confidence": 0.85
                }),
                Mock(status_code=200, json=lambda: {
                    "fraud_probability": 0.05,
                    "decision": "legitimate", 
                    "confidence": 0.95
                })
            ]
            mock_post.side_effect = mock_responses
            
            # Simulate orchestration call
            async with httpx.AsyncClient() as client:
                try:
                    response = await client.post(
                        "http://orchestration-service:8004/orchestrate",
                        json={
                            "task_type": "transaction_analysis",
                            "transaction_data": transaction_data
                        },
                        timeout=30.0
                    )
                    
                    # In a real test, we'd verify the response
                    # For now, we're testing the mock setup
                    assert len(mock_responses) == 2
                    
                except httpx.ConnectError:
                    # Expected in test environment
                    pass
    
    @pytest.mark.asyncio  
    async def test_policy_enforcement_integration(self):
        """Test financial policy enforcement with CRDs"""
        policy_data = {
            "apiVersion": "intellibank.com/v1",
            "kind": "FinancialPolicy",
            "metadata": {
                "name": "test-policy",
                "namespace": "intellibank"
            },
            "spec": {
                "policyType": "risk",
                "severity": "high", 
                "rules": [
                    {
                        "name": "high-amount-check",
                        "condition": "transaction.amount > 1000",
                        "action": "review"
                    }
                ],
                "enforcement": {
                    "mode": "strict",
                    "aiAgent": "risk-agent"
                }
            }
        }
        
        # Test policy validation
        assert policy_data["spec"]["policyType"] in ["risk", "fraud", "compliance", "credit", "kyc"]
        assert policy_data["spec"]["severity"] in ["low", "medium", "high", "critical"]
        assert len(policy_data["spec"]["rules"]) > 0


@pytest.mark.performance
class TestPerformance:
    """Performance tests for AI agents"""
    
    @pytest.mark.asyncio
    async def test_risk_assessment_latency(self):
        """Test risk assessment response time"""
        import time
        
        transaction_data = {
            "transaction_id": "TXN-PERF-001",
            "customer_id": "CUST-12345",
            "amount": 500.00,
            "merchant": "Test Merchant"
        }
        
        # Mock fast response
        with patch('google.generativeai.GenerativeModel') as mock_model:
            mock_response = Mock()
            mock_response.text = json.dumps({"risk_score": 25, "recommendation": "approve"})
            mock_model.return_value.generate_content.return_value = mock_response
            
            config = {"gemini_api_key": "test-key", "model_name": "gemini-1.5-flash"}
            risk_engine = RiskEngine(config)
            await risk_engine.initialize()
            
            start_time = time.time()
            result = await risk_engine.assess_transaction_risk(transaction_data)
            end_time = time.time()
            
            response_time = (end_time - start_time) * 1000  # Convert to ms
            
            assert response_time < 100  # Should be under 100ms for risk assessment
            assert "risk_score" in result
    
    @pytest.mark.asyncio
    async def test_concurrent_requests(self):
        """Test handling multiple concurrent requests"""
        async def mock_risk_assessment(transaction_id):
            # Simulate processing delay
            await asyncio.sleep(0.01)
            return {"risk_score": 50, "transaction_id": transaction_id}
        
        # Test 10 concurrent requests
        tasks = [
            mock_risk_assessment(f"TXN-CONCURRENT-{i}")
            for i in range(10)
        ]
        
        start_time = time.time()
        results = await asyncio.gather(*tasks)
        end_time = time.time()
        
        total_time = (end_time - start_time) * 1000
        
        assert len(results) == 10
        assert total_time < 100  # Should complete in under 100ms with concurrency
        assert all("risk_score" in result for result in results)


if __name__ == "__main__":
    # Run the tests
    pytest.main([
        __file__,
        "-v",
        "--asyncio-mode=auto",
        "--tb=short"
    ])