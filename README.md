# TheDocAI

An AI learning workspace for multimodal document analysis, autonomous agents,
team collaboration, and personalized learning decisions.

TheDocAI brings source-grounded conversations, configurable agents, shared
team tasks, and notebook assistance into one workspace.

![TheDocAI chat workspace](docs/reports/final/assets/02_chat.png)

## Features

- **Multimodal learning materials:** manage documents, images, tables, and
  supported audio sources with processing status and source previews.
- **Chat:** ask questions about selected materials, follow citations, continue
  conversations, and control streaming responses.
- **Independent agents:** configure instructions, skills, models, authorized
  tools, learning materials, and approved memory.
- **Agent teams:** a lead coordinates shared tasks; teammates run their own
  bounded tool loops, exchange addressed messages, and return task results.
- **Notebook assistant:** discuss a page or selected passage, use authorized
  sources, and explicitly insert, copy, or export an answer.
- **Learning support:** generate study materials, practice, review saved
  progress, and receive evidence-based learning suggestions.

## Architecture

| Layer | Components |
| --- | --- |
| Web application | React, TypeScript, Vite; static bundle served by Nginx |
| API | FastAPI, typed request/response contracts, streamed chat events |
| AI runtime | Shared turn controls, evidence review, independent actor loops, team task scheduling |
| Background work | Celery workers for OCR, indexing, enrichment, agents, study, and memory |
| Persistence | PostgreSQL with pgvector, Neo4j, MinIO, Redis, and scoped file storage |

The four interaction surfaces share runtime services without sharing private
conversation state or bypassing permissions. Agent teams are distinct from the
fixed research workflow used by Chat. Agents are logical actors, not separate
Docker containers for each teammate.

See the [architecture diagrams](docs/uml/surfaces/README.md) and
[detailed flows](docs/uml/README.md).

## Quick Start

Requirements: Docker Desktop or Docker Engine with Compose v2, sufficient disk
space for container images and document models, and a valid AI account or API
key. A machine with at least 16 GB RAM is recommended for a local demo.

Run from the repository root:

```powershell
if (-not (Test-Path server/.env)) {
    Copy-Item server/.env.example server/.env
}
```

Configure `server/.env` for your environment before starting. Do not overwrite
an existing configuration or place real credentials in shared documentation.

```powershell
docker compose up -d --build
docker compose exec backend alembic upgrade head
docker compose ps
```

| Endpoint | Address |
| --- | --- |
| Application | <http://127.0.0.1:5173> |
| Interactive API documentation | <http://127.0.0.1:8000/docs> |
| Frontend health | <http://127.0.0.1:5173/healthz> |
| Backend health | <http://127.0.0.1:8000/api/health> |

Register or sign in, configure an AI connection in Settings, create a workspace,
and upload learning materials. Wait for source processing before asking
document-specific questions.

The default Compose configuration is for local development and demonstrations.
Public deployment requires separate security, TLS, credential, and storage
configuration. See [installation and configuration](docs/INSTALLATION.md).

## Usage

1. Add learning materials and select the sources relevant to your question.
2. Use Chat for direct discussion and source-grounded answers.
3. Configure an independent agent for a recurring role or specialized task.
4. Create a team, select a lead, and inspect assignments in the Tasks panel.
5. Use a notebook to keep your own notes and discuss a page with its assistant.
6. Open Learning to work with generated study materials and recorded practice.

A completed run is not a guarantee of factual correctness. Check citations,
source versions, task results, and reported limitations before using an answer
to make a decision.

## Repository Structure

```text
doc-chat-ai/
  fe/                 Web application and Nginx configuration
  server/
    app/              API, services, actor runtime, and background tasks
    alembic/          Database migrations
    config/           Runtime configuration and tokenizer assets
    storage/          Local runtime data; not a public source artifact
  docs/               Architecture, API, reports, and demonstration materials
  docker-compose.yml  Local application stack
```

## Development And Operations

For optional frontend development on the host, see [fe/README.md](fe/README.md).
Node dependencies are installed with `npm ci`; they are not required on the host
when running the Docker frontend.

```powershell
docker compose ps
docker compose logs --tail 100 backend
docker compose logs --tail 100 celery-worker-agentic
```

Rebuild only the frontend after a UI change:

```powershell
docker compose up -d --build --no-deps frontend
```

Back up databases, object storage, and encryption keys before migration or
moving the application. Do not use `docker compose down -v` unless you intend
to delete persistent volumes.

## Documentation

- [Documentation index](docs/README.md)
- [API reference](docs/API_REFERENCE.md)
- [Architecture and source flows](docs/uml/README.md)
- [Detailed project guide](docs/final/THEDOCAI_HUONG_DAN_HOC_TOAN_BO_DU_AN.html)
- [Final report](docs/reports/final/README.md)
- [Demo workspace and scenario](docs/demo/README.md)
- [Verification scope and results](docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md)

Do not distribute environment files, credentials, database dumps, or private
workspace storage with a source archive.
