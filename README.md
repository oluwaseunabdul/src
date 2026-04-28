# Publish or Perish - Modern Academic Discovery & Trend-Scoping Platform

## 🎯 Overview

A cloud-native, Cochrane-aligned web application for systematic review topic identification, evidence gap mapping, and trend-based research priority scoring.

### Architecture Diagram

```mermaid
graph TB
    subgraph Frontend
        A[React 19 + Vite] --> B[Tailwind CSS + shadcn/ui]
        A --> C[Recharts/D3.js]
        A --> D[React Query]
    end
    
    subgraph API Gateway
        E[FastAPI] --> F[OAuth2/JWT Auth]
        E --> G[Rate Limiter]
        E --> H[Request Validation]
    end
    
    subgraph Backend Services
        I[Search Service] --> J[OpenAlex Adapter]
        I --> K[CrossRef Adapter]
        I --> L[PubMed Adapter]
        I --> M[Semantic Scholar Adapter]
        
        N[Trend Engine] --> O[Publication Velocity Calculator]
        N --> P[Citation Impact Analyzer]
        N --> Q[Gap Scoring Matrix]
        
        R[PICO Builder] --> S[MeSH/Emtree Mapper]
        R --> T[Cochrane Schema Validator]
        
        U[AI/ML Pipeline] --> V[Semantic Clustering pgvector]
        U --> W[Time-Series Forecasting]
    end
    
    subgraph Data Layer
        X[PostgreSQL 16 + pgvector]
        Y[Redis Cache]
        Z[Celery Queue]
    end
    
    subgraph Async Workers
        AA[API Polling Tasks]
        AB[Metric Aggregation]
        AC[Deduplication Service]
    end
    
    A -->|REST/GraphQL| E
    E --> I
    E --> N
    E --> R
    E --> U
    I --> X
    N --> X
    R --> X
    U --> X
    E --> Y
    Z --> AA
    Z --> AB
    Z --> AC
    AA --> J
    AA --> K
    AA --> L
    AA --> M
```

## 📁 Project Structure

```
publish-or-perish/
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI routes
│   │   │   ├── v1/
│   │   │   │   ├── search.py
│   │   │   │   ├── trends.py
│   │   │   │   ├── pico.py
│   │   │   │   ├── workspaces.py
│   │   │   │   └── export.py
│   │   │   └── deps.py       # Dependency injection
│   │   ├── core/             # Config, security, logging
│   │   ├── db/               # Database session, base
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic v2 models
│   │   ├── services/         # Business logic
│   │   │   ├── search.py
│   │   │   ├── trend_engine.py
│   │   │   ├── pico_mapper.py
│   │   │   ├── gap_matrix.py
│   │   │   └── exporters.py
│   │   ├── tasks/            # Celery async tasks
│   │   └── utils/            # Helpers, API adapters
│   ├── alembic/              # DB migrations
│   ├── tests/                # pytest suite
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   ├── pages/            # Page components
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Search.tsx
│   │   │   ├── PicoBuilder.tsx
│   │   │   ├── TrendViz.tsx
│   │   │   ├── GapMatrix.tsx
│   │   │   └── Export.tsx
│   │   ├── hooks/            # Custom React hooks
│   │   ├── services/         # API clients
│   │   ├── types/            # TypeScript types
│   │   └── utils/            # Helper functions
│   ├── public/
│   ├── package.json
│   ├── vite.config.ts
│   └── tailwind.config.js
├── infra/
│   ├── docker/
│   │   ├── docker-compose.yml
│   │   ├── Dockerfile.backend
│   │   └── Dockerfile.frontend
│   └── k8s/                  # Kubernetes manifests
├── docs/
│   ├── setup.md
│   ├── cochrane-workflow.md
│   └── api-reference.md
├── .env.example
├── README.md
└── Makefile
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.12+ (for local dev)
- Node.js 20+ (for local dev)
- PostgreSQL 16+ (included in Docker)
- Redis (included in Docker)

### Environment Setup

1. **Copy environment variables:**
```bash
cp .env.example .env
```

2. **Configure API keys** (optional but recommended):
```bash
# Edit .env with your API keys
OPENALEX_API_KEY=your_key_here
CROSSREF_MAILTO=your_email@example.com
PUBMED_API_KEY=your_key_here
SEMANTIC_SCHOLAR_API_KEY=your_key_here
```

3. **Start all services:**
```bash
docker-compose up -d
```

4. **Run database migrations:**
```bash
docker-compose exec backend alembic upgrade head
```

5. **Access the application:**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Redis Insight: http://localhost:8081

### Local Development

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.api.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

## 🔍 Core Features

### 1. Multi-Source Academic Search
Unified interface to query:
- OpenAlex (open scholarly graph)
- CrossRef (DOI metadata)
- PubMed/MEDLINE (biomedical literature)
- Semantic Scholar (AI-powered search)
- arXiv (preprints)

**Respects API rate limits and terms of service.**

### 2. Trend-Based Gap Scoring Engine

Calculates research priority scores using:
- **Publication Velocity**: First and second derivatives of publication count over time
- **Citation Impact**: Field-Weighted Citation Impact (FWCI), h-index trajectories
- **Concept Evolution**: Semantic clustering drift detection
- **Geographic Distribution**: Intervention heterogeneity across regions

**Mathematical Formulation:**
```
Priority Score = w₁·Velocity + w₂·Uncertainty + w₃·Burden + w₄·Feasibility + w₅·Equity

Where:
- Velocity = d²(publications)/dt² (acceleration)
- Uncertainty = 1 - (systematic_reviews / primary_studies)
- Burden = DALYs / prevalence data (external data source)
- Feasibility = RCT_availability / total_studies
- Equity = LMIC_representation_score
```

### 3. PICO/PECO Builder
Interactive form that:
- Maps free-text to MeSH/Emtree controlled vocabulary
- Validates against Cochrane PICO schema
- Suggests synonyms and related terms
- Exports search strings for multiple databases

### 4. Evidence Gap Matrix
Auto-generates matrices highlighting underexplored intersections:
- Intervention × Outcome
- Population × Comparator
- Setting × Study Design

### 5. Protocol-Ready Exports
One-click generation of:
- PROSPERO draft registration
- PRISMA-Scoping checklist
- Search strategy syntax (PubMed, Embase, Cochrane Central)
- Data extraction templates (Excel, REDCap)
- RIS, BibTeX, CSV, JSON-LD

### 6. Living Review Triggers
Automated alerts when:
- Publication velocity exceeds threshold
- New RCTs or meta-analyses appear
- Terminology shifts detected (concept drift)

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest --cov=app --cov-report=html

# Frontend tests
cd frontend
npm test
npm run test:e2e  # Playwright

# Integration tests
make test-integration
```

## 📊 Cochrane Methodology Alignment

This platform implements key Cochrane Handbook v2+ recommendations:

1. **Topic Prioritization** (Chapter 2): Priority scoring aligns with Cochrane criteria
2. **PICO Framework** (Chapter 3): Structured question builder with controlled vocabulary
3. **Search Strategy** (Chapter 4): Multi-database search with documented syntax
4. **Study Selection** (Chapter 5): PRISMA-S compliant export formats
5. **Living Systematic Reviews** (Chapter IV): Automated trigger mechanisms
6. **Evidence Synthesis** (Chapter 10): Gap matrix for synthesis planning

## 🔒 Compliance & Ethics

- **GDPR-ready**: Data minimization, export/delete workflows
- **API ToS**: Strict adherence, no paywall circumvention
- **Academic Attribution**: Clear source tagging, DOI resolution
- **Transparent Methods**: All scoring algorithms documented
- **No Hallucinations**: All outputs traceable to source APIs

## 🛣️ Roadmap

### Phase 2 (Q2 2025)
- [ ] Cochrane Library direct integration
- [ ] Institutional SSO (Shibboleth, OpenAthens)
- [ ] Automated Risk of Bias extraction (RoB 2, ROBINS-I)
- [ ] GRADE evidence profiling

### Phase 3 (Q3 2025)
- [ ] LLM fine-tuning pipeline for PICO extraction
- [ ] Collaborative workspace features
- [ ] Real-time collaboration (WebSockets)
- [ ] Mobile-responsive PWA

### Phase 4 (Q4 2025)
- [ ] Integration with PROSPERO API
- [ ] Automated trial registry monitoring
- [ ] Network meta-analysis preparation tools
- [ ] Economic data extraction scaffolding

## 📄 License

MIT License - See LICENSE file for details.

## 🤝 Contributing

We welcome contributions from the academic community! Please read our contributing guidelines before submitting PRs.

## 📧 Support

For questions or issues:
- GitHub Issues: https://github.com/publish-or-perish/app/issues
- Email: support@publishorperish.org
- Documentation: https://docs.publishorperish.org
