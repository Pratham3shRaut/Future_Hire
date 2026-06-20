# FutureHire AI — Backend

The backend for **FutureHire AI**, an AI Career Operating System for engineering
students. FastAPI + PostgreSQL + SQLAlchemy 2.0 (async) + Redis + Celery +
Qdrant, with a provider-agnostic **AI Gateway** in front of OpenAI / Anthropic /
OpenRouter.

It is built specifically to serve the existing frontend (`future-hired-ai-87`):
every endpoint maps to a screen, and the dashboard endpoint returns the exact
shape the SPA consumes (`src/lib/mock-data.ts`).

---

## Architecture

Clean / Hexagonal architecture with a feature-based layout and DDD-flavoured
boundaries.

```
HTTP ─▶ Router (api/transport)
          │  validates with Pydantic schemas
          ▼
        Service  (use-cases / business rules)
          │  orchestrates repositories + AI Gateway, owns transactions
          ▼
        Repository  (data access, Repository pattern)
          │
          ▼
        SQLAlchemy models  ◀── single Unit of Work = request-scoped AsyncSession
```

Cross-cutting concerns (auth, logging, request-id, error envelope, rate
limiting, metrics) live in `app/core` and are applied as middleware /
dependencies. All LLM access is funnelled through `app/ai/gateway.py` — **no
feature calls a provider SDK directly**.

### Folder structure

```
backend/
├── app/
│   ├── main.py                 # FastAPI app factory
│   ├── api/v1/router.py        # aggregates all feature routers under /api/v1
│   ├── core/                   # config, db, redis, security, exceptions,
│   │                           #   responses, pagination, middleware, DI
│   ├── models/                 # SQLAlchemy 2.0 models (the full schema)
│   ├── shared/repository.py    # generic async BaseRepository (Repo + UoW)
│   ├── features/               # feature modules (one package per domain)
│   │   ├── auth/               #   router · schemas · service · repository
│   │   └── dashboard/
│   ├── ai/                     # AI Gateway: providers, prompts, pricing, routing
│   └── workers/                # Celery app + background tasks
├── alembic/                    # migrations
├── tests/                      # unit · api/integration
├── monitoring/                 # prometheus config
├── Dockerfile · docker-compose.yml · Makefile
└── requirements*.txt · pyproject.toml · .env.example
```

### Patterns applied

- **Repository pattern** — `app/shared/repository.py`, subclassed per aggregate.
- **Unit of Work** — the request-scoped `AsyncSession`; services own commits.
- **Service layer** — business logic isolated from transport and persistence.
- **Dependency injection** — FastAPI `Depends`; `CurrentUser`, `require_roles`.
- **Ports & adapters** — `LLMProvider` port + provider adapters.
- **Event-driven** — heavy work (onboarding pipeline, notifications) on Celery.

---

## Data model (ERD overview)

All tables carry: UUID PK · `created_at` · `updated_at` · soft delete
(`is_deleted` / `deleted_at`). System-wide **audit** is the append-only
`audit_logs` table (cleaner than redundant columns on every table).

```
User 1─1 Profile
User 1─* OAuthAccount · AuthSession · UserSkill · Education · Experience
       · Project · Certification · ResumeUpload · JobReadinessScore
       · Roadmap · WeeklyMission · Application · MockInterview · …
User 1─1 Subscription 1─* Payment
User 1─1 CareerGPS 1─* CareerGPSSnapshot
User 1─1 GitHubProfile 1─* GitHubSnapshot
User 1─1 LinkedInProfile

Skill *─* User  (via UserSkill)
ResumeUpload 1─* ResumeAnalysis
Roadmap 1─* RoadmapTask
WeeklyMission 1─1 MissionProgress
Achievement *─* User (via UserAchievement)
MockInterview 1─* InterviewQuestion 1─1 InterviewResponse
RecruiterSimulation, ProjectRecommendation        (per user)
Application 1─* ApplicationEvent ; HiddenOpportunity
NetworkingTemplate 1─* NetworkingHistory
MarketTrend · SalaryTrend · PlacementHeatmap       (intelligence)
Notification · AuditLog · AdminActivity · AIRequestLog   (system/ops)
```

Models are grouped by domain in `app/models/`:
`user`, `profile`, `intelligence`, `career`, `roadmap`, `interview`,
`application`, `market`, `system`.

---

## Running locally

### With Docker (recommended)

```bash
cd backend
cp .env.example .env          # fill in AI keys etc. (works without for non-AI routes)
docker compose up --build
# API:     http://localhost:8000
# Docs:    http://localhost:8000/docs
# Metrics: http://localhost:8000/metrics
```

`api` runs `alembic upgrade head` on boot. First time, generate the initial
migration once the DB is up:

```bash
docker compose exec api alembic revision --autogenerate -m "initial schema"
docker compose exec api alembic upgrade head
```

### Without Docker

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
# point POSTGRES_* / REDIS_* in .env at local services, then:
alembic upgrade head
uvicorn app.main:app --reload
```

---

## API conventions

- Versioned under `/api/v1`.
- Uniform envelope: `{ success, data, error, meta }` (see `core/responses.py`).
- Pagination: `?page=&page_size=&sort=&order=`.
- Auth: `Authorization: Bearer <access>`; refresh via rotating refresh token
  (body or httpOnly cookie). Token rotation + server-side session revocation.
- RBAC roles: `student · mentor · recruiter · admin · super_admin`.
- Errors are typed (`core/exceptions.py`) and formatted centrally.

### Implemented so far

| Area | Endpoints |
|------|-----------|
| Auth | `POST /auth/register`, `/verify-email`, `/login`, `/refresh`, `/logout`, `/logout-all`, `/forgot-password`, `/reset-password`, `GET /auth/me`, Google `GET /auth/google/login` + `POST /auth/google/callback` |
| Onboarding | `POST /onboarding/submit` (stores inputs + fires the pipeline), `GET /onboarding/status`, `POST /onboarding/run-now` |
| Resume Intelligence | `POST /resume/upload`, `POST /resume/analyze`, `GET /resume/analysis`, `GET /resume/uploads` |
| Career GPS | `GET /career-gps`, `POST /career-gps/generate` |
| Job Readiness | `GET /readiness`, `POST /readiness/recompute`, `GET /readiness/trend` |
| Skill Gap | `GET /skill-gap`, `POST /skill-gap/generate` |
| Roadmap | `GET /roadmap`, `POST /roadmap/generate`, `PATCH /roadmap/tasks/{id}` |
| Dashboard | `GET /dashboard` — single aggregated payload matching the frontend |
| System | `GET /health`, `GET /ready`, `GET /metrics` |

**Onboarding vertical slice (working, tested end-to-end):** the
onboarding submit fans out to a pipeline —
`resume analysis → skill gap → career GPS → job readiness → initial roadmap` —
that runs inline (FastAPI BackgroundTask) or on Celery (same `run_pipeline`).
Every engine is **AI-first via the gateway with a deterministic heuristic
fallback**, so the dashboard populates with real data even without AI keys.

The remaining engines (GitHub / LinkedIn intelligence, Weekly Missions,
Achievements, Recruiter Simulation, Mock Interviews, Application Tracker,
Networking, Market Intelligence, Placement Heatmap, Admin) have their **data
model, AI prompt templates, and pipeline wiring in place**; each lands as a
feature package under `app/features/` following this same template and registers
in `app/api/v1/router.py`.

---

## Testing

```bash
make test-unit     # fast, no services required
make test-db       # spin up a throwaway Postgres on :5433
make test          # full suite (unit + api/integration) → 15 passing
```

The integration tests exercise the **whole onboarding vertical slice**:
register → upload resume → submit onboarding → run the analysis pipeline →
assert the dashboard returns real generated data. They run with **no AI keys**
(every engine has a deterministic heuristic fallback). Point
`TEST_DATABASE_URL` at any Postgres to run elsewhere.

## Quality

```bash
make lint          # ruff
make typecheck     # mypy
make format        # ruff format
```
