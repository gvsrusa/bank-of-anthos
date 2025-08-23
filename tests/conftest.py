#!/usr/bin/env python3
"""
Pytest configuration and fixtures for IntelliBank test suite
Provides common fixtures and test configuration for all test modules
"""

import pytest
import asyncio
import os
import tempfile
import shutil
from datetime import datetime
from unittest.mock import Mock, AsyncMock
from typing import Dict, Any
import httpx

# Test configuration
TEST_CONFIG = {
    "gemini_api_key": "test-gemini-key-12345",
    "model_name": "gemini-1.5-pro",
    "database_url": "sqlite:///:memory:",
    "namespace": "intellibank-test",
    "temperature": 0.1,
    "risk_agent_url": "http://risk-agent-test:8001",
    "fraud_agent_url": "http://fraud-agent-test:8002", 
    "advisory_agent_url": "http://advisory-agent-test:8003",
    "orchestration_url": "http://orchestration-service-test:8004",
    "mcp_server_url": "http://mcp-server-test:8005"
}


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def test_config():
    """Provide test configuration"""
    return TEST_CONFIG.copy()


@pytest.fixture
def temp_dir():
    """Create temporary directory for tests"""
    temp_dir = tempfile.mkdtemp(prefix="intellibank_test_")
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def sample_customer():
    """Sample customer data for testing"""
    return {
        "customer_id": "CUST-TEST-12345",
        "account_id": "ACC-TEST-12345",
        "personal_info": {
            "first_name": "John",
            "last_name": "Doe",
            "date_of_birth": "1990-01-15",
            "ssn": "123-45-6789",
            "email": "john.doe@test.com",
            "phone": "+1-555-0123"
        },
        "address": {
            "street": "123 Test Street",
            "city": "San Francisco",
            "state": "CA",
            "zip_code": "94105",
            "country": "US"
        },
        "account_info": {
            "account_type": "checking",
            "balance": 2500.00,
            "currency": "USD",
            "opened_date": "2023-01-15T10:00:00Z",
            "status": "active"
        },
        "risk_profile": {
            "risk_score": 35.0,
            "risk_category": "low",
            "kyc_status": "verified",
            "aml_status": "clear"
        }
    }


@pytest.fixture
def sample_transaction():
    """Sample transaction data for testing"""
    return {
        "transaction_id": "TXN-TEST-001",
        "customer_id": "CUST-TEST-12345",
        "from_account_id": "ACC-TEST-12345",
        "to_account_id": "ACC-TEST-67890",
        "amount": 250.00,
        "currency": "USD",
        "description": "Test transaction",
        "merchant": "Test Merchant",
        "merchant_category": "5411",
        "location": {
            "country": "US",
            "state": "CA",
            "city": "San Francisco",
            "coordinates": {
                "lat": 37.7749,
                "lng": -122.4194
            }
        },
        "timestamp": datetime.utcnow().isoformat(),
        "device_info": {
            "device_id": "DEVICE-TEST-123",
            "ip_address": "192.168.1.100",
            "user_agent": "Mozilla/5.0 (Test Browser)"
        }
    }


@pytest.fixture
def high_risk_transaction():
    """High-risk transaction data for testing"""
    return {
        "transaction_id": "TXN-HIGH-RISK-001",
        "customer_id": "CUST-TEST-12345",
        "from_account_id": "ACC-TEST-12345",
        "to_account_id": "ACC-UNKNOWN-999",
        "amount": 15000.00,
        "currency": "USD",
        "description": "Large transfer to unknown account",
        "merchant": "Unknown Merchant",
        "merchant_category": "0000",
        "location": {
            "country": "Unknown",
            "state": "Unknown",
            "city": "Unknown",
            "coordinates": {
                "lat": 0.0,
                "lng": 0.0
            }
        },
        "timestamp": "2025-01-01T03:00:00Z",  # Unusual time
        "device_info": {
            "device_id": "DEVICE-UNKNOWN-999",
            "ip_address": "1.2.3.4",  # Foreign IP
            "user_agent": "Unknown Browser"
        }
    }


@pytest.fixture
def mock_gemini_response():
    """Mock Gemini API response factory"""
    def create_response(response_data: Dict[str, Any]):
        mock_response = Mock()
        mock_response.text = str(response_data) if isinstance(response_data, dict) else response_data
        return mock_response
    return create_response


@pytest.fixture
def mock_ai_agent_client():
    """Mock HTTP client for AI agent communications"""
    class MockAIAgentClient:
        def __init__(self):
            self.responses = {}
            self.call_count = {}
        
        def set_response(self, endpoint: str, response_data: Dict[str, Any], status_code: int = 200):
            """Set mock response for an endpoint"""
            self.responses[endpoint] = {
                "data": response_data,
                "status_code": status_code
            }
        
        async def post(self, endpoint: str, **kwargs):
            """Mock POST request"""
            self.call_count[endpoint] = self.call_count.get(endpoint, 0) + 1
            
            if endpoint in self.responses:
                mock_response = Mock()
                mock_response.status_code = self.responses[endpoint]["status_code"]
                mock_response.json = lambda: self.responses[endpoint]["data"]
                return mock_response
            
            # Default response
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json = lambda: {"status": "success", "mock": True}
            return mock_response
        
        async def get(self, endpoint: str, **kwargs):
            """Mock GET request"""
            return await self.post(endpoint, **kwargs)
    
    return MockAIAgentClient()


@pytest.fixture
def mock_risk_assessment_response():
    """Standard mock risk assessment response"""
    return {
        "risk_score": 35.5,
        "risk_category": "low",
        "recommendation": "approve",
        "confidence": 0.85,
        "risk_factors": [],
        "explanation": "Transaction appears normal based on customer patterns",
        "processing_time_ms": 45,
        "model_version": "risk-v1.0",
        "timestamp": datetime.utcnow().isoformat()
    }


@pytest.fixture  
def mock_fraud_detection_response():
    """Standard mock fraud detection response"""
    return {
        "fraud_score": 15.2,
        "fraud_probability": 0.15,
        "decision": "legitimate",
        "confidence": 0.92,
        "ml_results": {
            "model_version": "fraud-ml-v2.1",
            "prediction": "legitimate",
            "confidence": 0.88,
            "feature_importance": {
                "amount": 0.3,
                "location": 0.2,
                "time": 0.1,
                "merchant": 0.4
            }
        },
        "ai_analysis": {
            "reasoning": "Transaction patterns consistent with legitimate activity",
            "risk_factors": [],
            "recommendations": []
        },
        "processing_time_ms": 120,
        "timestamp": datetime.utcnow().isoformat()
    }


@pytest.fixture
def mock_advisory_response():
    """Standard mock advisory response"""
    return {
        "recommendation": "Based on your spending patterns, consider setting up automated savings",
        "reasoning": "Analysis shows consistent income with opportunity for increased savings rate",
        "confidence": 0.78,
        "action_items": [
            "Set up automatic transfer of $200/month to savings",
            "Review subscription services for potential savings",
            "Consider high-yield savings account"
        ],
        "risk_assessment": "low",
        "financial_health_score": 75,
        "insights": [
            "Spending has decreased 5% over last 3 months",
            "Emergency fund is at recommended 3-month level"
        ],
        "timestamp": datetime.utcnow().isoformat()
    }


@pytest.fixture
def mock_orchestration_response():
    """Standard mock orchestration response"""
    return {
        "task_id": "TASK-TEST-001",
        "status": "completed",
        "orchestration_result": "Multi-agent analysis completed successfully",
        "agent_responses": {
            "risk-agent": {
                "risk_score": 25,
                "recommendation": "approve",
                "confidence": 0.90
            },
            "fraud-agent": {
                "fraud_probability": 0.08,
                "decision": "legitimate", 
                "confidence": 0.94
            },
            "advisory-agent": {
                "recommendation": "Transaction approved with spending insights",
                "confidence": 0.82
            }
        },
        "final_recommendation": "approve_with_insights",
        "overall_confidence": 0.89,
        "processing_time_ms": 180,
        "timestamp": datetime.utcnow().isoformat()
    }


@pytest.fixture
def financial_policy_crd():
    """Sample FinancialPolicy CRD for testing"""
    return {
        "apiVersion": "intellibank.com/v1",
        "kind": "FinancialPolicy", 
        "metadata": {
            "name": "test-risk-policy",
            "namespace": "intellibank-test",
            "labels": {
                "policy-category": "risk",
                "compliance": "PCI-DSS"
            }
        },
        "spec": {
            "policyType": "risk",
            "severity": "high",
            "description": "Test policy for high-value transactions",
            "rules": [
                {
                    "name": "high-amount-threshold",
                    "condition": "transaction.amount > 5000",
                    "action": "review",
                    "threshold": {
                        "value": 5000,
                        "operator": "gt",
                        "unit": "USD"
                    }
                }
            ],
            "enforcement": {
                "mode": "strict",
                "aiAgent": "risk-agent",
                "automatedResponse": True,
                "escalationPath": ["risk-manager@test.com"]
            },
            "compliance": {
                "frameworks": ["PCI-DSS"],
                "auditTrail": True,
                "reportingFrequency": "realtime"
            },
            "aiConfiguration": {
                "geminiModel": "gemini-1.5-pro",
                "contextWindow": 50000,
                "temperature": 0.1
            }
        }
    }


@pytest.fixture
def risk_assessment_crd():
    """Sample RiskAssessment CRD for testing"""
    return {
        "apiVersion": "intellibank.com/v1",
        "kind": "RiskAssessment",
        "metadata": {
            "name": "test-risk-assessment",
            "namespace": "intellibank-test"
        },
        "spec": {
            "transactionId": "TXN-TEST-001",
            "customerId": "CUST-TEST-12345",
            "assessmentType": "operational",
            "priority": "normal",
            "inputData": {
                "amount": 1500.00,
                "currency": "USD",
                "merchantCategory": "5411",
                "location": {
                    "country": "US",
                    "region": "CA"
                },
                "customerProfile": {
                    "riskScore": 35.5,
                    "accountAge": 365
                }
            }
        }
    }


@pytest.fixture
def fraud_detection_crd():
    """Sample FraudDetection CRD for testing"""
    return {
        "apiVersion": "intellibank.com/v1", 
        "kind": "FraudDetection",
        "metadata": {
            "name": "test-fraud-detection",
            "namespace": "intellibank-test"
        },
        "spec": {
            "transactionId": "TXN-TEST-001",
            "customerId": "CUST-TEST-12345",
            "detectionModel": "hybrid",
            "inputFeatures": {
                "transactionAmount": 500.00,
                "transactionTime": datetime.utcnow().isoformat(),
                "merchantInfo": {
                    "name": "Test Merchant",
                    "category": "5411"
                },
                "deviceFingerprint": {
                    "deviceId": "DEVICE-TEST-123",
                    "ipAddress": "192.168.1.100",
                    "newDevice": False
                }
            },
            "thresholds": {
                "mlConfidence": 0.7,
                "aiConfidence": 0.8,
                "riskScore": 70
            }
        }
    }


@pytest.fixture
def mock_kubernetes_client():
    """Mock Kubernetes client for testing"""
    class MockK8sClient:
        def __init__(self):
            self.custom_objects = {}
            self.call_log = []
        
        def create_namespaced_custom_object(self, group, version, namespace, plural, body):
            key = f"{namespace}/{plural}/{body['metadata']['name']}"
            self.custom_objects[key] = body
            self.call_log.append(f"create_{key}")
            return body
        
        def get_namespaced_custom_object(self, group, version, namespace, plural, name):
            key = f"{namespace}/{plural}/{name}"
            if key in self.custom_objects:
                return self.custom_objects[key]
            raise Exception("Not found")
        
        def patch_namespaced_custom_object(self, group, version, namespace, plural, name, body):
            key = f"{namespace}/{plural}/{name}"
            if key in self.custom_objects:
                self.custom_objects[key].update(body)
            self.call_log.append(f"patch_{key}")
            return self.custom_objects[key]
        
        def delete_namespaced_custom_object(self, group, version, namespace, plural, name):
            key = f"{namespace}/{plural}/{name}"
            if key in self.custom_objects:
                del self.custom_objects[key]
            self.call_log.append(f"delete_{key}")
    
    return MockK8sClient()


@pytest.fixture(autouse=True)
def setup_test_environment():
    """Set up test environment variables"""
    test_env = {
        "GEMINI_API_KEY": TEST_CONFIG["gemini_api_key"],
        "GEMINI_MODEL": TEST_CONFIG["model_name"],
        "KUBERNETES_NAMESPACE": TEST_CONFIG["namespace"],
        "DATABASE_URL": TEST_CONFIG["database_url"],
        "RISK_AGENT_URL": TEST_CONFIG["risk_agent_url"],
        "FRAUD_AGENT_URL": TEST_CONFIG["fraud_agent_url"],
        "ADVISORY_AGENT_URL": TEST_CONFIG["advisory_agent_url"],
        "ORCHESTRATION_SERVICE_URL": TEST_CONFIG["orchestration_url"],
        "MCP_SERVER_URL": TEST_CONFIG["mcp_server_url"],
        "LOG_LEVEL": "DEBUG",
        "TESTING": "true"
    }
    
    # Set environment variables
    original_env = {}
    for key, value in test_env.items():
        original_env[key] = os.environ.get(key)
        os.environ[key] = value
    
    yield
    
    # Restore original environment
    for key, value in original_env.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests") 
    config.addinivalue_line("markers", "performance: Performance tests")
    config.addinivalue_line("markers", "security: Security tests")
    config.addinivalue_line("markers", "ai: AI agent tests")
    config.addinivalue_line("markers", "banking: Banking service tests")
    config.addinivalue_line("markers", "crd: Custom Resource Definition tests")


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers based on test location"""
    for item in items:
        # Add markers based on test file location
        if "test_ai_agents" in item.nodeid:
            item.add_marker(pytest.mark.ai)
        elif "test_banking_services" in item.nodeid:
            item.add_marker(pytest.mark.banking)
        elif "test_crds" in item.nodeid:
            item.add_marker(pytest.mark.crd)
        elif "test_performance" in item.nodeid:
            item.add_marker(pytest.mark.performance)
        elif "test_security" in item.nodeid:
            item.add_marker(pytest.mark.security)
        
        # Add integration marker for tests with "integration" in name
        if "integration" in item.name.lower():
            item.add_marker(pytest.mark.integration)
        else:
            item.add_marker(pytest.mark.unit)