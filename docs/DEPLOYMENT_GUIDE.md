# 🚀 IntelliBank Deployment Guide
## Complete Setup Instructions for GKE Deployment

---

## 📋 Prerequisites

### **Required Tools**
```bash
# Install required CLI tools
gcloud --version         # Google Cloud SDK
kubectl --version        # Kubernetes CLI  
helm --version          # Helm package manager (optional)
git --version           # Git for repository access
python3 --version       # Python 3.9+ for local development
```

### **Google Cloud Requirements**
- Google Cloud Project with billing enabled
- GKE API enabled
- Gemini API access and API key
- Cloud SQL API enabled (for PostgreSQL)
- Artifact Registry API enabled

### **Minimum Resource Quotas**
- **vCPUs**: 20 cores
- **Memory**: 40 GB
- **Persistent Disk**: 200 GB
- **Load Balancers**: 2

---

## 🏗️ Infrastructure Setup

### **Step 1: Clone Repository**
```bash
git clone https://github.com/gvsrusa/bank-of-anthos.git
cd bank-of-anthos
```

### **Step 2: Set Environment Variables**
```bash
# Project Configuration
export PROJECT_ID="your-project-id"
export REGION="us-central1"
export ZONE="us-central1-a"
export CLUSTER_NAME="intellibank-cluster"

# API Keys
export GEMINI_API_KEY="your-gemini-api-key"
export JWT_SECRET="your-jwt-secret-key"

# Set active project
gcloud config set project $PROJECT_ID
gcloud config set compute/region $REGION
gcloud config set compute/zone $ZONE
```

### **Step 3: Enable Required APIs**
```bash
# Enable Google Cloud APIs
gcloud services enable container.googleapis.com
gcloud services enable cloudsql.googleapis.com
gcloud services enable redis.googleapis.com
gcloud services enable monitoring.googleapis.com
gcloud services enable logging.googleapis.com
gcloud services enable artifactregistry.googleapis.com
gcloud services enable cloudbuild.googleapis.com
```

### **Step 4: Create GKE Autopilot Cluster**
```bash
# Create GKE Autopilot cluster with Istio
gcloud container clusters create-auto $CLUSTER_NAME \
    --region=$REGION \
    --release-channel=rapid \
    --network=default \
    --subnetwork=default \
    --enable-private-nodes \
    --enable-autorepair \
    --enable-autoupgrade \
    --enable-autoscaling \
    --labels=project=intellibank,env=production

# Get cluster credentials
gcloud container clusters get-credentials $CLUSTER_NAME --region=$REGION

# Verify cluster is ready
kubectl get nodes
```

---

## 🗄️ Database Setup

### **Step 1: Create Cloud SQL PostgreSQL Instance**
```bash
# Create PostgreSQL instance
gcloud sql instances create intellibank-postgres \
    --database-version=POSTGRES_15 \
    --tier=db-custom-2-8192 \
    --region=$REGION \
    --storage-type=SSD \
    --storage-size=100GB \
    --storage-auto-increase \
    --backup-start-time=03:00 \
    --maintenance-window-day=SUN \
    --maintenance-window-hour=04 \
    --deletion-protection

# Create database
gcloud sql databases create intellibank --instance=intellibank-postgres

# Create database user
gcloud sql users create intellibank-user \
    --instance=intellibank-postgres \
    --password=$(openssl rand -base64 32)

# Get connection details
export DB_CONNECTION_NAME=$(gcloud sql instances describe intellibank-postgres --format="value(connectionName)")
export DB_PASSWORD=$(gcloud sql users describe intellibank-user --instance=intellibank-postgres --format="value(password)")
```

### **Step 2: Create Redis Cache**
```bash
# Create Redis instance
gcloud redis instances create intellibank-redis \
    --region=$REGION \
    --memory-size=2 \
    --network=default \
    --redis-version=redis_6_x

# Get Redis connection details  
export REDIS_HOST=$(gcloud redis instances describe intellibank-redis --region=$REGION --format="value(host)")
export REDIS_PORT=$(gcloud redis instances describe intellibank-redis --region=$REGION --format="value(port)")
```

---

## 🔐 Security & Secrets Setup

### **Step 1: Create Kubernetes Namespace**
```bash
kubectl create namespace intellibank
kubectl config set-context --current --namespace=intellibank
```

### **Step 2: Create Secrets**
```bash
# Create AI agent secrets
kubectl create secret generic ai-agent-secrets \
    --from-literal=gemini-api-key="$GEMINI_API_KEY" \
    --from-literal=jwt-secret="$JWT_SECRET" \
    --from-literal=database-url="postgresql://intellibank-user:$DB_PASSWORD@$DB_CONNECTION_NAME/intellibank" \
    --from-literal=redis-url="redis://$REDIS_HOST:$REDIS_PORT" \
    --from-literal=mcp-api-key="$(openssl rand -base64 32)" \
    -n intellibank

# Create TLS certificates (for production)
kubectl create secret tls intellibank-tls \
    --cert=path/to/tls.crt \
    --key=path/to/tls.key \
    -n intellibank
```

### **Step 3: Set up Service Accounts and RBAC**
```bash
# Apply RBAC configurations
kubectl apply -f k8s/rbac/

# Create Workload Identity bindings (if using Workload Identity)
gcloud iam service-accounts create intellibank-gsa \
    --display-name="IntelliBank Service Account"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:intellibank-gsa@$PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/cloudsql.client"

# Bind Kubernetes SA to Google SA
gcloud iam service-accounts add-iam-policy-binding \
    --role roles/iam.workloadIdentityUser \
    --member "serviceAccount:$PROJECT_ID.svc.id.goog[intellibank/intellibank-ai-agents]" \
    intellibank-gsa@$PROJECT_ID.iam.gserviceaccount.com
```

---

## 🌐 Istio Service Mesh Setup

### **Step 1: Install Istio**
```bash
# Download Istio
curl -L https://istio.io/downloadIstio | sh -
cd istio-*
export PATH=$PWD/bin:$PATH

# Install Istio with Ambient Mode
istioctl install --set values.pilot.env.EXTERNAL_ISTIOD=false \
                 --set values.ambient.enabled=true \
                 --set values.defaultRevision=default -y

# Enable ambient mode for intellibank namespace
kubectl label namespace intellibank istio.io/dataplane-mode=ambient

# Verify Istio installation
kubectl get pods -n istio-system
istioctl verify-install
```

### **Step 2: Apply Istio Configuration**
```bash
# Apply Istio security policies
kubectl apply -f k8s/istio/

# Verify ambient mode is working
kubectl get pods -n intellibank -o wide
```

---

## 🛠️ Build and Deploy Applications

### **Step 1: Set up Artifact Registry**
```bash
# Create repository
gcloud artifacts repositories create intellibank \
    --repository-format=docker \
    --location=$REGION \
    --description="IntelliBank container images"

# Configure Docker authentication
gcloud auth configure-docker $REGION-docker.pkg.dev
```

### **Step 2: Build AI Agent Images**
```bash
# Build all AI agent images
cd src/ai-agents

# Build Risk Agent
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/risk-agent:latest risk-agent/
docker push $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/risk-agent:latest

# Build Fraud Agent  
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/fraud-agent:latest fraud-agent/
docker push $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/fraud-agent:latest

# Build Advisory Agent
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/advisory-agent:latest advisory-agent/
docker push $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/advisory-agent:latest

# Build Orchestration Service
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/orchestration-service:latest orchestration/
docker push $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/orchestration-service:latest

# Build MCP Server
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/mcp-server:latest mcp-server/
docker push $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/mcp-server:latest
```

### **Step 3: Build Banking Services**
```bash
# Build enhanced banking services
cd ../../

# Frontend service
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/frontend:latest src/frontend/
docker push $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/frontend:latest

# User service
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/userservice:latest src/userservice/
docker push $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/userservice:latest

# Ledger writer
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/ledgerwriter:latest src/ledger/ledgerwriter/
docker push $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/ledgerwriter:latest

# Transaction history
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/transactionhistory:latest src/ledger/transactionhistory/
docker push $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/transactionhistory:latest
```

### **Step 4: Deploy Custom Resource Definitions**
```bash
# Apply CRDs first
kubectl apply -f k8s/crds/

# Verify CRDs are created
kubectl get crds | grep intellibank.com
```

### **Step 5: Deploy Applications**
```bash
# Update image references in manifests
sed -i "s/gcr.io\/bank-of-anthos-469601/$REGION-docker.pkg.dev\/$PROJECT_ID\/intellibank/g" k8s/ai-agents/base/*.yaml
sed -i "s/gcr.io\/bank-of-anthos-469601/$REGION-docker.pkg.dev\/$PROJECT_ID\/intellibank/g" k8s/banking-services/*.yaml

# Deploy AI agents
kubectl apply -f k8s/ai-agents/base/

# Deploy banking services
kubectl apply -f k8s/banking-services/

# Deploy controllers
kubectl apply -f k8s/controllers/

# Wait for all pods to be ready
kubectl wait --for=condition=Ready pod --all -n intellibank --timeout=300s
```

---

## 🔧 Configuration & Initialization

### **Step 1: Database Schema Setup**
```bash
# Connect to PostgreSQL and run schema migrations
kubectl run postgresql-client --rm --tty -i --restart='Never' --image postgres:15 -- bash

# Inside the pod:
export PGPASSWORD="$DB_PASSWORD"
psql -h $DB_CONNECTION_NAME -U intellibank-user -d intellibank -f /path/to/schema.sql
```

### **Step 2: Load Sample Data**
```bash
# Apply sample financial policies
kubectl apply -f k8s/crds/examples/sample-financial-policies.yaml

# Verify policies are created
kubectl get financialpolicies -n intellibank
kubectl get riskassessments -n intellibank
kubectl get frauddetections -n intellibank
```

### **Step 3: Configure Monitoring**
```bash
# Deploy monitoring stack (if not using Google Cloud Monitoring)
kubectl apply -f k8s/monitoring/

# Create dashboards and alerts
kubectl apply -f k8s/monitoring/dashboards/
kubectl apply -f k8s/monitoring/alerts/
```

---

## 🚀 Verification & Testing

### **Step 1: Health Checks**
```bash
# Check all pods are running
kubectl get pods -n intellibank

# Check services
kubectl get services -n intellibank

# Check Istio configuration
istioctl proxy-status

# Check logs for any errors
kubectl logs -l app=risk-agent -n intellibank --tail=50
kubectl logs -l app=fraud-agent -n intellibank --tail=50
kubectl logs -l app=advisory-agent -n intellibank --tail=50
```

### **Step 2: Connectivity Tests**
```bash
# Test internal service communication
kubectl run test-pod --rm -i --tty --image=curlimages/curl -- sh

# Inside the pod, test services:
curl -X GET http://risk-agent:8001/health
curl -X GET http://fraud-agent:8002/health  
curl -X GET http://advisory-agent:8003/health
curl -X GET http://orchestration-service:8004/health
curl -X GET http://mcp-server:8005/health
```

### **Step 3: Functional Testing**
```bash
# Run integration tests
cd tests/
python -m pytest test_integration.py -v

# Run load tests
cd ../performance/
python load_test.py --users 10 --duration 60 --base-url http://$EXTERNAL_IP

# Run AI agent specific tests
python -m pytest test_ai_agents.py -v
```

### **Step 4: Security Validation**
```bash
# Verify Istio security policies
istioctl authn tls-check

# Check RBAC permissions
kubectl auth can-i --list --as=system:serviceaccount:intellibank:intellibank-ai-agents

# Verify secrets are properly mounted
kubectl describe pod -l app=risk-agent -n intellibank | grep -A 10 "Environment:"
```

---

## 🌐 Ingress & External Access

### **Step 1: Configure Ingress**
```bash
# Apply ingress configuration
kubectl apply -f k8s/ingress/

# Get external IP
kubectl get ingress intellibank-ingress -n intellibank
export EXTERNAL_IP=$(kubectl get ingress intellibank-ingress -n intellibank -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

echo "IntelliBank frontend available at: http://$EXTERNAL_IP"
```

### **Step 2: DNS Configuration** (Optional)
```bash
# If using custom domain
gcloud dns managed-zones create intellibank-zone --dns-name=intellibank.example.com. --description="IntelliBank DNS zone"

gcloud dns record-sets transaction start --zone=intellibank-zone
gcloud dns record-sets transaction add $EXTERNAL_IP --name=intellibank.example.com. --ttl=300 --type=A --zone=intellibank-zone
gcloud dns record-sets transaction execute --zone=intellibank-zone
```

---

## 📊 Monitoring & Observability

### **Step 1: Access Monitoring Dashboards**
```bash
# Port forward to Grafana (if deployed)
kubectl port-forward svc/grafana 3000:3000 -n monitoring

# Access Grafana at http://localhost:3000

# Port forward to Prometheus
kubectl port-forward svc/prometheus 9090:9090 -n monitoring
```

### **Step 2: View Application Metrics**
```bash
# Check AI agent metrics
kubectl port-forward svc/risk-agent 9091:9091 -n intellibank
curl http://localhost:9091/metrics

# Check application logs
kubectl logs -f deployment/risk-agent -n intellibank
kubectl logs -f deployment/fraud-agent -n intellibank
kubectl logs -f deployment/advisory-agent -n intellibank
```

### **Step 3: Set up Alerting**
```bash
# Configure alert manager (if using Prometheus)
kubectl apply -f k8s/monitoring/alertmanager-config.yaml

# Test alerts
kubectl apply -f k8s/monitoring/test-alerts.yaml
```

---

## 🛠️ DevOps Tools Setup

### **Step 1: kubectl-ai Installation**
```bash
# Install kubectl-ai
cd src/devops/kubectl-ai
pip install -r requirements.txt

# Set up configuration
export GEMINI_API_KEY="$GEMINI_API_KEY"
export KUBERNETES_NAMESPACE="intellibank"

# Test kubectl-ai
python kubectl_ai.py analyze --dry-run
python kubectl_ai.py diagnose risk-agent
```

### **Step 2: Gemini CLI Setup**
```bash
# Install Gemini CLI
cd ../gemini-cli
pip install -r requirements.txt

# Test Gemini CLI
python gemini_devops.py chat
```

---

## 🔄 GitOps Setup (Optional)

### **Step 1: ArgoCD Installation**
```bash
# Install ArgoCD
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# Get ArgoCD admin password
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d

# Port forward to ArgoCD
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

### **Step 2: Configure ArgoCD Applications**
```bash
# Apply ArgoCD application configurations
kubectl apply -f k8s/argocd/

# Sync applications
argocd app sync intellibank-ai-agents
argocd app sync intellibank-banking-services
```

---

## 🧪 Running the Demo

### **Step 1: Demo Setup**
```bash
# Install demo dependencies
cd demo/
pip install -r requirements.txt

# Configure demo environment
export DEMO_BASE_URL="http://$EXTERNAL_IP"
```

### **Step 2: Run Interactive Demo**
```bash
# Start interactive demo
python demo_scenarios.py

# Or run specific scenario
python demo_scenarios.py --scenario 7  # Complete journey
```

---

## 🔍 Troubleshooting

### **Common Issues**

#### **Pods Not Starting**
```bash
# Check pod status
kubectl describe pod -l app=risk-agent -n intellibank

# Check resource constraints
kubectl top nodes
kubectl top pods -n intellibank

# Check logs
kubectl logs -l app=risk-agent -n intellibank --previous
```

#### **Service Communication Issues**
```bash
# Check service discovery
kubectl get endpoints -n intellibank

# Test DNS resolution
kubectl run debug --rm -i --tty --image=busybox -- nslookup risk-agent.intellibank.svc.cluster.local

# Check Istio configuration
istioctl proxy-config cluster -n intellibank deployment/risk-agent
```

#### **Database Connection Issues**
```bash
# Test database connectivity
kubectl run postgresql-test --rm -i --tty --image=postgres:15 -- psql -h $DB_CONNECTION_NAME -U intellibank-user -d intellibank -c "SELECT version();"

# Check Cloud SQL proxy
kubectl logs -l app=cloud-sql-proxy -n intellibank
```

#### **Gemini API Issues**
```bash
# Test API key
curl -H "Authorization: Bearer $GEMINI_API_KEY" https://generativelanguage.googleapis.com/v1beta/models

# Check quota and billing
gcloud billing accounts list
gcloud billing projects link $PROJECT_ID --billing-account=BILLING_ACCOUNT_ID
```

---

## 🔧 Maintenance & Updates

### **Update AI Agent Images**
```bash
# Build new image
docker build -t $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/risk-agent:v2 risk-agent/
docker push $REGION-docker.pkg.dev/$PROJECT_ID/intellibank/risk-agent:v2

# Rolling update
kubectl set image deployment/risk-agent risk-agent=$REGION-docker.pkg.dev/$PROJECT_ID/intellibank/risk-agent:v2 -n intellibank

# Monitor rollout
kubectl rollout status deployment/risk-agent -n intellibank
```

### **Scale Services**
```bash
# Manual scaling
kubectl scale deployment risk-agent --replicas=5 -n intellibank

# Configure HPA
kubectl apply -f k8s/hpa/risk-agent-hpa.yaml
```

### **Backup and Recovery**
```bash
# Backup PostgreSQL
gcloud sql export sql intellibank-postgres gs://your-backup-bucket/intellibank-backup-$(date +%Y%m%d).sql --database=intellibank

# Backup Kubernetes configurations
kubectl get all,secrets,configmaps -n intellibank -o yaml > intellibank-backup-$(date +%Y%m%d).yaml
```

---

## 🎯 Production Checklist

### **Security** ✅
- [ ] Enable Workload Identity
- [ ] Configure network policies
- [ ] Set up vulnerability scanning  
- [ ] Enable audit logging
- [ ] Configure secret rotation

### **Performance** ✅
- [ ] Configure resource limits
- [ ] Set up horizontal pod autoscaling
- [ ] Configure cluster autoscaling
- [ ] Optimize database connections
- [ ] Enable caching layers

### **Monitoring** ✅
- [ ] Set up comprehensive dashboards
- [ ] Configure alerting rules
- [ ] Enable distributed tracing
- [ ] Set up log aggregation
- [ ] Configure SLO monitoring

### **Compliance** ✅
- [ ] Enable data encryption
- [ ] Configure audit trails
- [ ] Implement data retention policies
- [ ] Set up compliance monitoring
- [ ] Document security procedures

### **Disaster Recovery** ✅
- [ ] Set up database backups
- [ ] Configure multi-region replication
- [ ] Test recovery procedures
- [ ] Document runbooks
- [ ] Establish RTO/RPO targets

---

## 📞 Support & Resources

### **Documentation**
- [Architecture Guide](./architecture.md)
- [API Documentation](./api.md) 
- [Security Guide](./security.md)
- [Monitoring Guide](./monitoring.md)

### **Getting Help**
- **Issues**: [GitHub Issues](https://github.com/gvsrusa/bank-of-anthos/issues)
- **Discussions**: [GitHub Discussions](https://github.com/gvsrusa/bank-of-anthos/discussions)
- **Email**: [your-email@example.com]

### **Community**
- **Slack**: #intellibank-support
- **Discord**: IntelliBank Community
- **Stack Overflow**: Tag `intellibank`

---

**🎉 Congratulations! IntelliBank is now deployed and ready for use!**

Access your AI-powered banking platform at: `http://$EXTERNAL_IP` 🏦✨