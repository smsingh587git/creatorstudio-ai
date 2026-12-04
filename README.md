# CreatorStudio AI — Phase 0 Foundation

CreatorStudio AI is a modular, multi-tenant AI creative studio platform designed for future SaaS commercialization across image, video, audio, voiceover, music, storyboard, and Remotion composition workflows.

## Stack

- **Frontend:** Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS v4, shadcn/ui, TanStack Query, Zustand
- **Backend:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic
- **Infrastructure:** PostgreSQL 16, Redis 7, Celery, Docker & Docker Compose, RustFS (S3-compatible object storage)
- **Media:** FFmpeg + isolated Node.js Remotion 4 composition environment

## Quick Start (Docker Compose)

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Start all services:
   ```bash
   docker compose up --build
   ```
3. Verify health:
   - Backend Liveness: `http://localhost:8000/health`
   - Backend Deep Health (PostgreSQL + Redis): `http://localhost:8000/api/v1/health`
   - Frontend Studio UI: `http://localhost:3000`
   - Media (Remotion) Service: `http://localhost:3100/health`
   - RustFS S3 Console: `http://localhost:9001`

## Local Development Without Full Compose

- **Frontend:** `cd frontend && npm install && npm run dev`
- **Media (Remotion):** `cd media && npm install && npm run serve`
- **Backend:** `cd backend && pip install -e ".[dev]" && alembic upgrade head && uvicorn app.main:app --reload`
- **Celery Worker:** `cd backend && celery -A app.workers.celery_app:celery_app worker --loglevel=info`
