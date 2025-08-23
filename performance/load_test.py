#!/usr/bin/env python3
"""
Load testing for IntelliBank AI-powered banking platform
Tests system performance under various load conditions
"""

import asyncio
import aiohttp
import time
import json
import random
import statistics
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import logging
import argparse
import yaml

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class LoadTestConfig:
    """Load test configuration"""
    base_url: str = "http://localhost:8080"
    concurrent_users: int = 10
    test_duration_seconds: int = 60
    ramp_up_seconds: int = 10
    endpoints: List[str] = None
    request_timeout: int = 30
    think_time_min: float = 0.1
    think_time_max: float = 2.0
    
    def __post_init__(self):
        if self.endpoints is None:
            self.endpoints = [
                "/api/ai/chat",
                "/api/orchestrate", 
                "/api/transactions",
                "/api/balance",
                "/api/history"
            ]


@dataclass
class RequestResult:
    """Individual request result"""
    endpoint: str
    response_time: float
    status_code: int
    success: bool
    error: Optional[str] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


@dataclass
class LoadTestResults:
    """Load test results summary"""
    total_requests: int
    successful_requests: int
    failed_requests: int
    average_response_time: float
    median_response_time: float
    p95_response_time: float
    p99_response_time: float
    min_response_time: float
    max_response_time: float
    requests_per_second: float
    error_rate: float
    errors_by_type: Dict[str, int]
    endpoint_stats: Dict[str, Dict[str, Any]]


class IntelliLoadTester:
    """Load tester for IntelliBank platform"""
    
    def __init__(self, config: LoadTestConfig):
        self.config = config
        self.results: List[RequestResult] = []
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def __aenter__(self):
        timeout = aiohttp.ClientTimeout(total=self.config.request_timeout)
        self.session = aiohttp.ClientSession(timeout=timeout)
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def run_load_test(self) -> LoadTestResults:
        """Run complete load test"""
        logger.info(f"Starting load test with {self.config.concurrent_users} users for {self.config.test_duration_seconds}s")
        
        start_time = time.time()
        
        # Create user tasks with staggered start times
        tasks = []
        ramp_delay = self.config.ramp_up_seconds / self.config.concurrent_users
        
        for user_id in range(self.config.concurrent_users):
            delay = user_id * ramp_delay
            task = asyncio.create_task(
                self._simulate_user(user_id, delay, start_time + self.config.test_duration_seconds)
            )
            tasks.append(task)
        
        # Wait for all users to complete
        await asyncio.gather(*tasks, return_exceptions=True)
        
        # Analyze results
        return self._analyze_results()
    
    async def _simulate_user(self, user_id: int, start_delay: float, end_time: float):
        """Simulate individual user behavior"""
        await asyncio.sleep(start_delay)
        
        logger.info(f"User {user_id} started")
        request_count = 0
        
        while time.time() < end_time:
            try:
                # Select random endpoint
                endpoint = random.choice(self.config.endpoints)
                
                # Make request
                result = await self._make_request(endpoint, user_id)
                self.results.append(result)
                request_count += 1
                
                # Think time between requests
                think_time = random.uniform(
                    self.config.think_time_min,
                    self.config.think_time_max
                )
                await asyncio.sleep(think_time)
                
            except Exception as e:
                logger.error(f"User {user_id} error: {e}")
                self.results.append(RequestResult(
                    endpoint="unknown",
                    response_time=0.0,
                    status_code=0,
                    success=False,
                    error=str(e)
                ))
        
        logger.info(f"User {user_id} completed {request_count} requests")
    
    async def _make_request(self, endpoint: str, user_id: int) -> RequestResult:
        """Make HTTP request and measure performance"""
        start_time = time.time()
        
        try:
            # Prepare request data based on endpoint
            request_data = self._prepare_request_data(endpoint, user_id)
            url = f"{self.config.base_url}{endpoint}"
            
            if endpoint in ["/api/ai/chat", "/api/orchestrate", "/api/transactions"]:
                # POST requests
                async with self.session.post(url, json=request_data) as response:
                    await response.text()  # Read response body
                    response_time = time.time() - start_time
                    
                    return RequestResult(
                        endpoint=endpoint,
                        response_time=response_time,
                        status_code=response.status,
                        success=response.status < 400
                    )
            else:
                # GET requests
                async with self.session.get(url) as response:
                    await response.text()
                    response_time = time.time() - start_time
                    
                    return RequestResult(
                        endpoint=endpoint,
                        response_time=response_time,
                        status_code=response.status,
                        success=response.status < 400
                    )
                    
        except asyncio.TimeoutError:
            response_time = time.time() - start_time
            return RequestResult(
                endpoint=endpoint,
                response_time=response_time,
                status_code=408,
                success=False,
                error="timeout"
            )
        except Exception as e:
            response_time = time.time() - start_time
            return RequestResult(
                endpoint=endpoint,
                response_time=response_time,
                status_code=0,
                success=False,
                error=str(e)
            )
    
    def _prepare_request_data(self, endpoint: str, user_id: int) -> Dict[str, Any]:
        """Prepare request data for different endpoints"""
        base_customer_id = f"LOAD-TEST-USER-{user_id:04d}"
        
        if endpoint == "/api/ai/chat":
            messages = [
                "What's my account balance?",
                "Show me my recent transactions",
                "Help me understand my spending patterns",
                "Can you help me set up a budget?",
                "What are some good investment options?",
                "How can I improve my credit score?",
                "Show me my monthly expenses breakdown"
            ]
            return {
                "message": random.choice(messages),
                "conversation_id": f"conv-{user_id}-{int(time.time())}",
                "context": {
                    "customer_id": base_customer_id,
                    "account_id": f"ACC-{user_id:04d}"
                }
            }
            
        elif endpoint == "/api/orchestrate":
            task_types = [
                "account_analysis",
                "spending_analysis", 
                "risk_assessment",
                "fraud_check",
                "investment_advice"
            ]
            return {
                "task_type": random.choice(task_types),
                "customer_id": base_customer_id,
                "parameters": {
                    "analysis_period": "30_days",
                    "include_predictions": True
                }
            }
            
        elif endpoint == "/api/transactions":
            return {
                "from_account_id": f"ACC-{user_id:04d}",
                "to_account_id": f"ACC-{random.randint(1000, 9999):04d}",
                "amount": round(random.uniform(10.0, 1000.0), 2),
                "currency": "USD",
                "description": f"Load test transaction {int(time.time())}"
            }
            
        return {}
    
    def _analyze_results(self) -> LoadTestResults:
        """Analyze load test results"""
        if not self.results:
            logger.warning("No results to analyze")
            return LoadTestResults(
                total_requests=0,
                successful_requests=0,
                failed_requests=0,
                average_response_time=0.0,
                median_response_time=0.0,
                p95_response_time=0.0,
                p99_response_time=0.0,
                min_response_time=0.0,
                max_response_time=0.0,
                requests_per_second=0.0,
                error_rate=0.0,
                errors_by_type={},
                endpoint_stats={}
            )
        
        successful_results = [r for r in self.results if r.success]
        failed_results = [r for r in self.results if not r.success]
        
        response_times = [r.response_time for r in successful_results if r.response_time > 0]
        
        if not response_times:
            response_times = [0.0]
        
        # Calculate test duration
        timestamps = [r.timestamp for r in self.results if r.timestamp]
        if timestamps:
            test_duration = (max(timestamps) - min(timestamps)).total_seconds()
        else:
            test_duration = self.config.test_duration_seconds
        
        # Error analysis
        errors_by_type = {}
        for result in failed_results:
            error_key = result.error or f"status_{result.status_code}"
            errors_by_type[error_key] = errors_by_type.get(error_key, 0) + 1
        
        # Endpoint-specific analysis
        endpoint_stats = {}
        for endpoint in self.config.endpoints:
            endpoint_results = [r for r in self.results if r.endpoint == endpoint]
            if endpoint_results:
                endpoint_response_times = [r.response_time for r in endpoint_results if r.success and r.response_time > 0]
                endpoint_stats[endpoint] = {
                    "total_requests": len(endpoint_results),
                    "successful_requests": len([r for r in endpoint_results if r.success]),
                    "average_response_time": statistics.mean(endpoint_response_times) if endpoint_response_times else 0.0,
                    "error_rate": len([r for r in endpoint_results if not r.success]) / len(endpoint_results) * 100
                }
        
        return LoadTestResults(
            total_requests=len(self.results),
            successful_requests=len(successful_results),
            failed_requests=len(failed_results),
            average_response_time=statistics.mean(response_times),
            median_response_time=statistics.median(response_times),
            p95_response_time=self._percentile(response_times, 95),
            p99_response_time=self._percentile(response_times, 99),
            min_response_time=min(response_times),
            max_response_time=max(response_times),
            requests_per_second=len(self.results) / test_duration if test_duration > 0 else 0,
            error_rate=len(failed_results) / len(self.results) * 100,
            errors_by_type=errors_by_type,
            endpoint_stats=endpoint_stats
        )
    
    @staticmethod
    def _percentile(data: List[float], percentile: float) -> float:
        """Calculate percentile value"""
        if not data:
            return 0.0
        sorted_data = sorted(data)
        index = int((percentile / 100.0) * len(sorted_data))
        if index >= len(sorted_data):
            index = len(sorted_data) - 1
        return sorted_data[index]


class AIAgentLoadTester:
    """Specialized load tester for AI agents"""
    
    def __init__(self, config: LoadTestConfig):
        self.config = config
        self.results: List[RequestResult] = []
    
    async def test_risk_agent_performance(self, concurrent_requests: int = 50) -> Dict[str, Any]:
        """Test risk agent under load"""
        logger.info(f"Testing risk agent with {concurrent_requests} concurrent requests")
        
        async def make_risk_request(session, request_id):
            transaction_data = {
                "transaction_id": f"TXN-LOAD-{request_id}",
                "customer_id": f"CUST-LOAD-{request_id % 100}",
                "amount": random.uniform(100.0, 5000.0),
                "currency": "USD",
                "merchant": f"Test Merchant {request_id % 10}",
                "location": {"country": "US", "city": "San Francisco"}
            }
            
            start_time = time.time()
            try:
                async with session.post(
                    f"{self.config.base_url.replace('8080', '8001')}/assess",
                    json=transaction_data,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    await response.json()
                    response_time = (time.time() - start_time) * 1000  # ms
                    
                    return {
                        "request_id": request_id,
                        "response_time": response_time,
                        "status_code": response.status,
                        "success": response.status == 200
                    }
            except Exception as e:
                return {
                    "request_id": request_id,
                    "response_time": (time.time() - start_time) * 1000,
                    "status_code": 0,
                    "success": False,
                    "error": str(e)
                }
        
        # Execute concurrent requests
        async with aiohttp.ClientSession() as session:
            tasks = [
                make_risk_request(session, i)
                for i in range(concurrent_requests)
            ]
            
            start_time = time.time()
            results = await asyncio.gather(*tasks, return_exceptions=True)
            total_time = time.time() - start_time
        
        # Analyze results
        successful_results = [r for r in results if isinstance(r, dict) and r.get("success")]
        failed_results = [r for r in results if isinstance(r, dict) and not r.get("success")]
        
        response_times = [r["response_time"] for r in successful_results]
        
        return {
            "test_type": "risk_agent_load",
            "concurrent_requests": concurrent_requests,
            "total_time": total_time,
            "successful_requests": len(successful_results),
            "failed_requests": len(failed_results),
            "average_response_time": statistics.mean(response_times) if response_times else 0,
            "p95_response_time": IntelliLoadTester._percentile(response_times, 95) if response_times else 0,
            "throughput": len(successful_results) / total_time if total_time > 0 else 0,
            "error_rate": len(failed_results) / len(results) * 100 if results else 0
        }
    
    async def test_fraud_agent_performance(self, concurrent_requests: int = 30) -> Dict[str, Any]:
        """Test fraud agent under load"""
        logger.info(f"Testing fraud agent with {concurrent_requests} concurrent requests")
        
        async def make_fraud_request(session, request_id):
            fraud_data = {
                "transaction_id": f"TXN-FRAUD-{request_id}",
                "customer_id": f"CUST-LOAD-{request_id % 100}",
                "input_features": {
                    "transactionAmount": random.uniform(50.0, 2000.0),
                    "transactionTime": datetime.utcnow().isoformat(),
                    "merchantInfo": {
                        "name": f"Merchant {request_id % 20}",
                        "category": "5411"
                    },
                    "deviceFingerprint": {
                        "deviceId": f"DEVICE-{request_id % 50}",
                        "ipAddress": f"192.168.1.{request_id % 255}",
                        "newDevice": random.choice([True, False])
                    }
                }
            }
            
            start_time = time.time()
            try:
                async with session.post(
                    f"{self.config.base_url.replace('8080', '8002')}/detect",
                    json=fraud_data,
                    timeout=aiohttp.ClientTimeout(total=15)
                ) as response:
                    await response.json()
                    response_time = (time.time() - start_time) * 1000
                    
                    return {
                        "request_id": request_id,
                        "response_time": response_time,
                        "status_code": response.status,
                        "success": response.status == 200
                    }
            except Exception as e:
                return {
                    "request_id": request_id,
                    "response_time": (time.time() - start_time) * 1000,
                    "status_code": 0,
                    "success": False,
                    "error": str(e)
                }
        
        async with aiohttp.ClientSession() as session:
            tasks = [
                make_fraud_request(session, i)
                for i in range(concurrent_requests)
            ]
            
            start_time = time.time()
            results = await asyncio.gather(*tasks, return_exceptions=True)
            total_time = time.time() - start_time
        
        successful_results = [r for r in results if isinstance(r, dict) and r.get("success")]
        failed_results = [r for r in results if isinstance(r, dict) and not r.get("success")]
        
        response_times = [r["response_time"] for r in successful_results]
        
        return {
            "test_type": "fraud_agent_load",
            "concurrent_requests": concurrent_requests,
            "total_time": total_time,
            "successful_requests": len(successful_results),
            "failed_requests": len(failed_results),
            "average_response_time": statistics.mean(response_times) if response_times else 0,
            "p95_response_time": IntelliLoadTester._percentile(response_times, 95) if response_times else 0,
            "throughput": len(successful_results) / total_time if total_time > 0 else 0,
            "error_rate": len(failed_results) / len(results) * 100 if results else 0
        }


def print_results(results: LoadTestResults):
    """Print formatted load test results"""
    print("\n" + "="*80)
    print("INTELLIBANK LOAD TEST RESULTS")
    print("="*80)
    print(f"Total Requests:        {results.total_requests}")
    print(f"Successful Requests:   {results.successful_requests}")
    print(f"Failed Requests:       {results.failed_requests}")
    print(f"Error Rate:            {results.error_rate:.2f}%")
    print(f"Requests per Second:   {results.requests_per_second:.2f}")
    print()
    print("RESPONSE TIMES (seconds)")
    print("-" * 30)
    print(f"Average:   {results.average_response_time:.3f}s")
    print(f"Median:    {results.median_response_time:.3f}s") 
    print(f"95th %ile: {results.p95_response_time:.3f}s")
    print(f"99th %ile: {results.p99_response_time:.3f}s")
    print(f"Min:       {results.min_response_time:.3f}s")
    print(f"Max:       {results.max_response_time:.3f}s")
    
    if results.errors_by_type:
        print("\nERRORS BY TYPE")
        print("-" * 20)
        for error_type, count in results.errors_by_type.items():
            print(f"{error_type}: {count}")
    
    if results.endpoint_stats:
        print("\nENDPOINT STATISTICS")
        print("-" * 30)
        for endpoint, stats in results.endpoint_stats.items():
            print(f"\n{endpoint}:")
            print(f"  Requests: {stats['total_requests']}")
            print(f"  Success:  {stats['successful_requests']}")
            print(f"  Avg Time: {stats['average_response_time']:.3f}s")
            print(f"  Error Rate: {stats['error_rate']:.2f}%")


async def main():
    """Main load test execution"""
    parser = argparse.ArgumentParser(description="IntelliBank Load Tester")
    parser.add_argument("--config", help="Load test configuration file")
    parser.add_argument("--users", type=int, default=10, help="Number of concurrent users")
    parser.add_argument("--duration", type=int, default=60, help="Test duration in seconds")
    parser.add_argument("--base-url", default="http://localhost:8080", help="Base URL")
    parser.add_argument("--ai-agents-only", action="store_true", help="Test AI agents only")
    
    args = parser.parse_args()
    
    # Load configuration
    if args.config and os.path.exists(args.config):
        with open(args.config, 'r') as f:
            config_data = yaml.safe_load(f)
            config = LoadTestConfig(**config_data)
    else:
        config = LoadTestConfig(
            base_url=args.base_url,
            concurrent_users=args.users,
            test_duration_seconds=args.duration
        )
    
    if args.ai_agents_only:
        # Test AI agents specifically
        ai_tester = AIAgentLoadTester(config)
        
        print("Testing AI Agent Performance...")
        
        risk_results = await ai_tester.test_risk_agent_performance()
        print(f"\nRisk Agent Results:")
        print(f"  Throughput: {risk_results['throughput']:.2f} req/sec")
        print(f"  Avg Response: {risk_results['average_response_time']:.2f}ms")
        print(f"  P95 Response: {risk_results['p95_response_time']:.2f}ms") 
        print(f"  Error Rate: {risk_results['error_rate']:.2f}%")
        
        fraud_results = await ai_tester.test_fraud_agent_performance()
        print(f"\nFraud Agent Results:")
        print(f"  Throughput: {fraud_results['throughput']:.2f} req/sec")
        print(f"  Avg Response: {fraud_results['average_response_time']:.2f}ms")
        print(f"  P95 Response: {fraud_results['p95_response_time']:.2f}ms")
        print(f"  Error Rate: {fraud_results['error_rate']:.2f}%")
    else:
        # Full platform load test
        async with IntelliLoadTester(config) as tester:
            results = await tester.run_load_test()
            print_results(results)


if __name__ == "__main__":
    import os
    asyncio.run(main())