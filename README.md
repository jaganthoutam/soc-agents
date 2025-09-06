# AI Agent Security Orchestration SaaS Platform

A comprehensive AI-driven security orchestration platform that transforms traditional SOC operations through intelligent automation and multi-agent orchestration.

## 🚀 Architecture Overview

The platform follows a microservices architecture with clear separation between Control Plane and Data Plane:

### Control Plane (Cloud)
- **API Gateway & Web UI Service** - Central routing and authentication
- **Authentication & Identity Service** - JWT-based user management
- **Orchestration Engine** - Workflow coordination and policy enforcement
- **AI Agent Manager** - Multi-agent threat analysis and response
- **Case Management Service** - Security case lifecycle management
- **Compliance Service** - Regulatory compliance monitoring
- **RBAC Service** - Role-based access control
- **Data Enrichment Service** - Threat intelligence integration
- **Analytics Service** - Real-time analytics and reporting
- **Notifications Service** - Real-time alerting and notifications

### Data Plane (Customer Edge/Cloud)
- **Kafka Event Pipeline** - Real-time event streaming
- **ClickHouse Analytics Database** - High-performance analytics storage
- **Ingestion & Stream Processing Service** - Event processing and threat detection
- **Connector/Integration Services** - External tool integrations (CrowdStrike, VirusTotal, Slack)

## 🎯 Key Features

### 🤖 AI-Powered Security Analysis
- **5 Specialized AI Agents**:
  - Security Analyst Agent - Threat analysis and response recommendations
  - Threat Intelligence Agent - IOC extraction and attack pattern recognition
  - Behavioral Analyst Agent - User behavior analytics and anomaly detection
  - Compliance Analyst Agent - Regulatory compliance monitoring
  - Incident Response Agent - Response coordination and planning
- **Real-time LLM Integration** - OpenAI GPT models for intelligent analysis
- **Multi-agent Orchestration** - Parallel analysis with coordinated responses
- **Confidence Scoring** - AI decision confidence tracking and optimization

### 📊 Advanced Monitoring & Analytics
- **Real-time AI Monitoring Dashboard** - Live agent health and performance tracking
- **Prometheus Metrics** - Comprehensive system and AI performance metrics
- **Cost Tracking** - LLM token usage and cost monitoring
- **Performance Analytics** - Response times, success rates, and confidence scores
- **Interactive Dashboards** - Threat trends, case status, and compliance metrics

### 🔐 Security & Compliance
- **Policy-as-Code** - OPA-based policy enforcement for security guardrails
- **Multi-tenant Architecture** - Secure isolation and RBAC
- **Compliance Ready** - SOC 2, GDPR, HIPAA, EU AI Act compliance features
- **Audit Logging** - Comprehensive audit trails for all actions
- **JWT Authentication** - Secure token-based authentication

### 🔌 Extensible Integrations
- **CrowdStrike Integration** - Endpoint detection and response
- **VirusTotal Integration** - Malware analysis and threat intelligence
- **Slack Integration** - Real-time notifications and collaboration
- **Custom Connectors** - Easy integration with security tools and platforms

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Node.js 18+
- 8GB+ RAM recommended
- 20GB+ disk space

### Development Setup

1. **Clone the Repository**
   ```bash
   git clone <repository-url>
   cd SOCs_Agent
   ```

2. **Environment Configuration**
   ```bash
   # Copy environment template
   cp env.example .env
   
   # Edit environment variables (optional for development)
   nano .env
   ```

3. **Start All Services**
   ```bash
   # Start all services with Docker Compose
   docker-compose up -d
   
   # Check service status
   docker-compose ps
   ```

4. **Verify Installation**
   ```bash
   # Check API Gateway health
   curl http://localhost:8000/health
   
   # Check AI agents health
   curl http://localhost:8003/health
   
   # Check Prometheus metrics
   curl http://localhost:8003/metrics
   ```

5. **Access the Platform**
   - **Web UI**: http://localhost:3000
   - **API Gateway**: http://localhost:8000
   - **API Documentation**: http://localhost:8000/docs
   - **Prometheus**: http://localhost:9090
   - **Grafana**: http://localhost:3001 (admin/admin)
   - **Kafka UI**: http://localhost:8080
   - **ClickHouse**: http://localhost:8123

### Default Login Credentials
- **Username**: admin
- **Password**: admin123

## 📁 Project Structure

```
SOCs_Agent/
├── control-plane/              # Control Plane microservices
│   ├── api-gateway/            # API Gateway & routing
│   ├── auth-service/           # Authentication & Identity
│   ├── orchestration/          # Orchestration Engine
│   ├── ai-agents/              # AI Agent Manager with monitoring
│   ├── case-management/        # Case Management Service
│   ├── compliance/             # Compliance monitoring
│   ├── rbac/                   # Role-based access control
│   ├── data-enrichment/        # Data enrichment service
│   ├── analytics/              # Analytics service
│   ├── notifications/          # Real-time notifications
│   └── file-upload/            # File upload service
├── data-plane/                 # Data Plane microservices
│   ├── ingestion/              # Event Ingestion Service
│   ├── connectors/             # External Integrations
│   │   ├── crowdstrike/        # CrowdStrike connector
│   │   ├── virustotal/         # VirusTotal connector
│   │   └── slack/              # Slack connector
│   └── analytics/              # ClickHouse Analytics
├── frontend/                   # React Web UI
│   ├── src/
│   │   ├── components/         # React components
│   │   │   ├── Dashboard.js    # Main dashboard
│   │   │   ├── AIMonitoring.js # AI monitoring dashboard
│   │   │   ├── Analytics.js    # Analytics dashboard
│   │   │   ├── Cases.js        # Case management
│   │   │   ├── ThreatAnalysis.js # Threat analysis
│   │   │   ├── IncidentResponse.js # Incident response
│   │   │   ├── Compliance.js   # Compliance monitoring
│   │   │   ├── RBAC.js         # User management
│   │   │   ├── DataEnrichment.js # Data enrichment
│   │   │   └── Settings.js     # System settings
│   │   └── App.js              # Main application
│   └── package.json
├── shared/                     # Shared libraries and utilities
│   ├── config.py              # Configuration settings
│   └── models.py              # Data models
├── monitoring/                 # Monitoring configuration
│   ├── prometheus.yml         # Prometheus configuration
│   └── grafana/               # Grafana dashboards
├── docker-compose.yml         # Development environment
├── requirements.txt           # Python dependencies
└── README.md
```

## 🔧 Service Details

### Core Services

| Service | Port | Description |
|---------|------|-------------|
| API Gateway | 8000 | Central routing and authentication |
| Auth Service | 8001 | User authentication and JWT management |
| Orchestration | 8002 | Workflow coordination and policy enforcement |
| AI Agents | 8003 | Multi-agent threat analysis with monitoring |
| Case Management | 8004 | Security case lifecycle management |
| Ingestion | 8005 | Event processing and threat detection |
| Notifications | 8006 | Real-time notifications |
| Analytics | 8007 | Analytics and reporting |
| File Upload | 8008 | File upload and processing |

### Data Services

| Service | Port | Description |
|---------|------|-------------|
| PostgreSQL | 5432 | Operational database |
| ClickHouse | 8123 | Analytics database |
| Redis | 6379 | Caching and session storage |
| Kafka | 9092 | Event streaming |
| Zookeeper | 2181 | Kafka coordination |

### Monitoring Services

| Service | Port | Description |
|---------|------|-------------|
| Prometheus | 9090 | Metrics collection |
| Grafana | 3001 | Monitoring dashboards |

## 📊 AI Monitoring Dashboard

The platform includes a comprehensive AI monitoring dashboard accessible at `/ai-monitoring`:

### Key Metrics
- **Agent Health Status** - Real-time health monitoring for all 5 AI agents
- **Performance Metrics** - Response times, success rates, and confidence scores
- **Cost Tracking** - LLM token usage and cost monitoring
- **System Performance** - Parallel analyses and queue monitoring

### Features
- **Real-time Updates** - 30-second auto-refresh
- **Visual Indicators** - Color-coded health status with icons
- **Cost Analysis** - Detailed cost breakdown and per-token pricing
- **Performance Charts** - Interactive charts for success rates and confidence
- **LLM Usage** - Token usage breakdown by model

## 🔌 API Endpoints

### Authentication
- `POST /auth/login` - User login
- `GET /users/me` - Get current user info

### AI Agents
- `GET /ai-metrics` - AI monitoring metrics
- `GET /metrics` - Prometheus metrics
- `POST /analyze` - Analyze security event
- `POST /comprehensive-analysis` - Multi-agent analysis

### Analytics
- `GET /analytics/overview` - Overview metrics
- `GET /analytics/threat-trends` - Threat trend data
- `GET /analytics/top-threats` - Top threats analysis
- `GET /analytics/case-status` - Case status distribution
- `GET /analytics/response-time` - Response time metrics
- `GET /analytics/user-activity` - User activity data
- `GET /analytics/compliance-score` - Compliance scores

### Cases & Events
- `GET /cases` - List security cases
- `GET /events` - List security events
- `GET /threats` - List threat events
- `POST /cases/{id}/actions` - Execute case actions

## 🚀 Deployment Options

### Development Deployment
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Production Deployment

1. **Environment Configuration**
   ```bash
   # Set production environment variables
   export NODE_ENV=production
   export DATABASE_URL=postgresql://user:pass@host:5432/db
   export REDIS_URL=redis://host:6379
   export KAFKA_BOOTSTRAP_SERVERS=host:9092
   export OPENAI_API_KEY=your_openai_key
   ```

2. **Docker Compose Production**
   ```bash
   # Use production compose file
   docker-compose -f docker-compose.prod.yml up -d
   ```

3. **Kubernetes Deployment**
   ```bash
   # Apply Kubernetes manifests
   kubectl apply -f k8s/
   ```

### Cloud Deployment

#### AWS Deployment
```bash
# Deploy to AWS ECS
aws ecs create-cluster --cluster-name socs-agent
aws ecs register-task-definition --cli-input-json file://ecs-task-definition.json
aws ecs create-service --cluster socs-agent --service-name socs-agent-service --task-definition socs-agent
```

#### Azure Deployment
```bash
# Deploy to Azure Container Instances
az container create --resource-group myResourceGroup --name socs-agent --image socs-agent:latest --ports 8000 3000
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://socs_user:socs_password@localhost:5432/socs_platform` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379` |
| `KAFKA_BOOTSTRAP_SERVERS` | Kafka servers | `localhost:9092` |
| `OPENAI_API_KEY` | OpenAI API key | Required for AI agents |
| `JWT_SECRET_KEY` | JWT signing key | `your-secret-key-change-in-production` |
| `CORS_ORIGINS` | Allowed CORS origins | `["http://localhost:3000"]` |

### AI Agent Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `DEFAULT_LLM_MODEL` | Default LLM model | `gpt-3.5-turbo` |
| `MAX_TOKENS` | Maximum tokens per request | `2000` |
| `TEMPERATURE` | LLM temperature | `0.1` |
| `ENABLE_AI_AGENTS` | Enable AI agents | `true` |

## 📈 Monitoring & Observability

### Prometheus Metrics
- **AI Analysis Metrics**: Request counts, durations, confidence scores
- **LLM Usage Metrics**: Token usage, costs, model performance
- **System Metrics**: CPU, memory, disk usage
- **Business Metrics**: Cases, events, response times

### Grafana Dashboards
- **System Overview**: High-level system health
- **AI Performance**: Agent performance and LLM usage
- **Security Metrics**: Threat detection and case management
- **Cost Analysis**: LLM costs and resource usage

### Logging
- **Structured Logging**: JSON-formatted logs with context
- **Log Levels**: DEBUG, INFO, WARNING, ERROR
- **Centralized Logging**: All services log to stdout for container collection

## 🧪 Testing

### Unit Tests
```bash
# Run Python tests
python -m pytest tests/

# Run frontend tests
cd frontend
npm test
```

### Integration Tests
```bash
# Run integration tests
python -m pytest tests/integration/
```

### Load Testing
```bash
# Run load tests
python -m pytest tests/load/
```

## 🔒 Security Considerations

### Authentication & Authorization
- JWT-based authentication with configurable expiration
- Role-based access control (RBAC)
- Multi-tenant data isolation
- API rate limiting and throttling

### Data Protection
- Encryption at rest and in transit
- Secure secret management
- Audit logging for all operations
- GDPR compliance features

### AI Security
- Input validation and sanitization
- Output filtering and validation
- Rate limiting for AI API calls
- Cost monitoring and budget controls

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details

## 🆘 Support

- **Documentation**: [Wiki](https://github.com/your-repo/wiki)
- **Issues**: [GitHub Issues](https://github.com/your-repo/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-repo/discussions)
- **Email**: support@socs-agent.com

## 🗺️ Roadmap

### Phase 1 (Completed) ✅
- Core microservices architecture
- AI agent implementation
- Basic monitoring and analytics
- Web UI with all major features
- Docker containerization

### Phase 2 (In Progress) 🚧
- Advanced AI monitoring
- Cost optimization features
- Enhanced security features
- Performance optimizations

### Phase 3 (Planned) 📋
- Machine learning model training
- Advanced threat intelligence
- Multi-cloud deployment
- Enterprise features

---

**Built with ❤️ for the security community**