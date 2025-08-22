# IntelliBank AI Agents

This directory contains the autonomous AI agents that power IntelliBank's intelligent financial services. The agents work together using the Agent Development Kit (ADK) framework and CrewAI orchestration.

## Agent Architecture

### Core Agents

1. **Risk Assessment Agent** (`risk-agent/`)
   - Real-time transaction risk scoring (0-100 scale)
   - Natural language risk explanations using Gemini
   - Behavioral pattern analysis and anomaly detection
   - Dynamic threshold adjustments based on user behavior

2. **Fraud Detection Agent** (`fraud-agent/`)
   - ML-based anomaly detection using scikit-learn
   - Cross-transaction pattern analysis
   - Automated account protection measures
   - Integration with external fraud databases via MCP

3. **Financial Advisory Agent** (`advisory-agent/`)
   - Personalized financial recommendations
   - Spending pattern analysis and optimization
   - Investment and savings guidance
   - Cash flow forecasting using Gemini's 2M token context

4. **Agent Orchestrator** (`orchestrator/`)
   - Multi-agent coordination using CrewAI
   - Agent2Agent (A2A) protocol implementation
   - Hierarchical decision-making with conflict resolution
   - Task delegation and result aggregation

### Shared Components

- **Models** (`shared/models/`): Pydantic data models for type safety
- **Utilities** (`shared/utils/`): Common utilities for logging, metrics, security
- **Protocols** (`shared/protocols/`): A2A and MCP communication protocols

## Technology Stack

- **AI Models**: Google Gemini Pro/Flash for natural language processing
- **ML Framework**: scikit-learn for anomaly detection
- **Agent Framework**: CrewAI for role-based task delegation
- **Communication**: Agent2Agent (A2A) protocol for inter-agent messaging
- **Data Integration**: Model Context Protocol (MCP) for external data sources
- **API Framework**: FastAPI for high-performance agent services
- **Database**: PostgreSQL for structured data, Redis for caching
- **Monitoring**: Prometheus metrics, OpenTelemetry tracing

## Quick Start

### Prerequisites

```bash
# Install Python dependencies
pip install -r requirements.txt

# Set up environment variables
export GEMINI_API_KEY="your-gemini-api-key"
export DATABASE_URL="postgresql://user:pass@localhost/intellibank"
export REDIS_URL="redis://localhost:6379"
```

### Running Individual Agents

```bash
# Risk Assessment Agent
cd risk-agent && python -m src.main

# Fraud Detection Agent  
cd fraud-agent && python -m src.main

# Financial Advisory Agent
cd advisory-agent && python -m src.main

# Agent Orchestrator
cd orchestrator && python -m src.main
```

### Running with Docker

```bash
# Build all agent images
docker-compose -f docker-compose.agents.yml build

# Start all agents
docker-compose -f docker-compose.agents.yml up
```

## Development

### Adding New Agents

1. Create new agent directory: `mkdir new-agent-name`
2. Copy structure from existing agent: `cp -r risk-agent/* new-agent-name/`
3. Update configuration and implementation
4. Register with orchestrator
5. Add Kubernetes manifests

### Testing

```bash
# Run all tests
pytest tests/

# Run specific agent tests
pytest risk-agent/tests/

# Integration tests
pytest tests/integration/
```

### Code Quality

```bash
# Format code
black src/

# Lint code
flake8 src/

# Type checking
mypy src/
```

## API Documentation

Each agent exposes a REST API for integration:

- **Risk Agent**: `http://localhost:8001/docs`
- **Fraud Agent**: `http://localhost:8002/docs`
- **Advisory Agent**: `http://localhost:8003/docs`
- **Orchestrator**: `http://localhost:8000/docs`

## Configuration

Agents are configured via environment variables and YAML files:

```yaml
# config/agents.yml
risk_agent:
  model: "gemini-pro"
  temperature: 0.1
  max_tokens: 1000
  risk_threshold: 75

fraud_agent:
  model: "gemini-flash"
  anomaly_threshold: 0.95
  auto_block_threshold: 90

advisory_agent:
  model: "gemini-pro"
  context_window: 2000000
  recommendation_confidence: 0.8
```

## Monitoring and Observability

### Metrics

All agents expose Prometheus metrics:

- Request latency and throughput
- Model inference times
- Error rates and types
- Business metrics (risk scores, fraud detections)

### Logging

Structured logging with correlation IDs:

```python
logger.info(
    "Risk assessment completed",
    transaction_id="tx_123",
    risk_score=85.5,
    processing_time_ms=150
)
```

### Tracing

OpenTelemetry distributed tracing across agent calls:

```python
with tracer.start_as_current_span("risk_assessment"):
    # Agent processing logic
```

## Security

### Authentication

- JWT tokens for API access
- Service account authentication for GKE
- API key management via Kubernetes secrets

### Data Protection

- PII data hashing and encryption
- Audit logging for all decisions
- GDPR compliance for data processing

## Deployment

### Kubernetes

```bash
# Deploy to development
kubectl apply -k k8s/overlays/development/

# Deploy to production
kubectl apply -k k8s/overlays/production/
```

### GitOps with ArgoCD

```yaml
# argocd/agents-app.yml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: intellibank-agents
spec:
  source:
    repoURL: https://github.com/gvsrusa/bank-of-anthos
    path: src/ai-agents/k8s/overlays/production
```

## Performance Targets

- **Risk Assessment Latency**: <200ms per transaction
- **Fraud Detection Accuracy**: >95% true positive rate
- **System Availability**: 99.9% uptime
- **Cost Efficiency**: <$0.10 per 1000 transactions

## Contributing

See [CONTRIBUTING.md](../CONTRIBUTING.md) for development guidelines and coding standards.

## License

This project is licensed under the Apache License 2.0 - see [LICENSE](../LICENSE) for details.