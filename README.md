# GymOperations

A full-stack workflow automation and interoperability
prototype for fitness facility operations.

[![CI](https://github.com/houstontristin-oss/GymOperations/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/houstontristin-oss/GymOperations/actions/workflows/ci.yml)

**[Live Demonstration](https://gymoperations.onrender.com)** |
[Requirements](docs/requirements.md) |
[Discovery](docs/discovery.md)

![GymOperations dashboard](docs/images/screenshots/overview.png)

## Overview

GymOperations explores how independent fitness management
systems can exchange information more reliably while reducing
manual administrative work.

The project originated from operational problems I encountered
while working at a fitness facility, particularly the manual
reconciliation of signed digital waivers with membership
records maintained in separate systems.

Rather than replacing existing platforms, GymOperations
demonstrates how a middleware application could coordinate
these workflows through identity matching, synchronization,
exception handling, and audit reporting.

This is an independent portfolio project using simulated
vendor integrations and entirely synthetic data.

## Features

- Member identity reconciliation using multiple identifying
  fields.
- Automated waiver synchronization for confidently matched
  member records.
- Duplicate detection and protection against repeated
  synchronization.
- Manual review queue for ambiguous or insufficient identity
  evidence.
- Required verification explanations for manual resolutions.
- Persistent synchronization history and audit records.
- Operational dashboard with compliance statistics,
  searchable records, and outcome filtering.
- Read-only public demonstration mode enforced by the backend.
- Containerized deployment with persistent local SQLite storage.

## Application

### Manual Review

When the matching engine cannot confidently determine a
member's identity, the waiver is routed to a manual review
queue rather than automatically synchronized.

![Manual review queue](docs/images/screenshots/review-queue.png)

### Audit Reporting

Synchronization attempts are recorded with their outcomes,
processing timestamps, and associated member identifiers.
Successful manual resolutions also retain the submitted
verification explanation.

![Synchronization audit log](docs/images/screenshots/audit-log.png)

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Data validation | Pydantic |
| Database | SQLite |
| Vendor integration | Simulated adapters |
| Containerization | Docker, Docker Compose |
| Testing | Pytest, Ruff, Oxlint |
| CI | GitHub Actions |
| Deployment | Render |

## Architecture

```mermaid
flowchart TD
    A[React and TypeScript Dashboard]
    B[FastAPI REST API]
    C[Identity Matching Engine]
    D[Synchronization Service]
    E[Manual Review Service]
    F[Reporting Service]
    G[(SQLite)]
    H[Simulated Club Automation Adapter]
    I[Simulated Smartwaiver Adapter]
    J[Synthetic JSON Datasets]

    A --> B
    B --> C
    B --> D
    B --> E
    B --> F
    D --> C
    E --> D
    C --> H
    C --> I
    H --> J
    I --> J
    D --> G
    F --> G
```

The application separates vendor-specific data access,
identity matching, synchronization logic, persistent storage,
and presentation.

This separation makes the matching and synchronization logic
testable without requiring access to external commercial
platforms.

SQLite transactions and database constraints provide
duplicate protection and consistent storage of synchronization
results.

## Getting Started

### Docker

The simplest way to run GymOperations is with Docker and
Docker Compose.

```bash
git clone https://github.com/houstontristin-oss/GymOperations.git
cd GymOperations
docker compose up --build -d
```

Open the application at:

http://localhost:8080

API documentation:

http://localhost:8080/api/docs

The local Docker deployment supports interactive
synchronization and manual review workflows.

Stop the application:

```bash
docker compose down
```

Synchronization records are retained in a named Docker volume
across container recreation.

### Local Development

Requirements:

- Python 3.11 or newer
- Node.js 24
- npm

Backend:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m uvicorn gymops.api.main:app --reload
```

Frontend, in a separate terminal:

```bash
cd frontend
npm ci
npm run dev
```

Development dashboard:

http://localhost:5173

Development API documentation:

http://localhost:8000/docs

## API Reference

The production and Docker deployment exposes API routes
under the `/api` prefix.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Service health |
| GET | /api/members | Member records |
| GET | /api/waivers | Available waivers |
| GET | /api/waivers/{id}/reconciliation | Evaluate member match |
| POST | /api/waivers/{id}/synchronize | Process synchronization |
| GET | /api/reviews | Pending manual reviews |
| GET | /api/reviews/{id} | Review details |
| POST | /api/reviews/{id}/resolve | Resolve verified match |
| GET | /api/reviews/decisions | Manual resolution history |
| GET | /api/synchronizations | Synchronization history |
| GET | /api/synchronizations/summary | Outcome statistics |
| GET | /api/demo-mode | Demonstration configuration |

## Testing and Quality

The project includes 76 automated backend tests covering:

- Data model validation
- Synthetic datasets
- Member identity matching
- Vendor adapters
- REST API endpoints
- Synchronization and duplicate prevention
- Manual review workflows
- Audit reporting
- Production application configuration
- Public demonstration safeguards

Run the backend checks:

```bash
python -m ruff check src tests scripts
python -m pytest
```

Run the frontend checks:

```bash
cd frontend
npm run lint
npm run build
```

GitHub Actions validates the backend, frontend, and complete
containerized application.

Additional container smoke tests exercise live HTTP
requests and verify that synchronization records and manual
review history survive container recreation.

## Public Demonstration

https://gymoperations.onrender.com

The public demonstration uses synthetic records and is
read-only. Visitors can explore the dashboard, inspect
matching candidates, evaluate reconciliation results, and
browse audit history.

Data modification is enforced at the API level rather than
only through disabled interface controls.

The hosted service may experience cold-start delays and
storage resets. Demonstration data is automatically
initialized when needed.

Run the application locally through Docker to access the
complete interactive workflow.

## Engineering Decisions

### Conservative identity matching

Matching prioritizes avoiding incorrect associations over
maximizing automatic synchronization. Ambiguous records
require independent manual verification.

### SQLite persistence

SQLite provides transactional storage without requiring a
separate database service for this prototype.

### Simulated integrations

Vendor adapters allow the core workflow to be developed and
tested using synthetic data without unauthorized access to
commercial systems.

### Containerized deployment

A multi-stage Docker build compiles the frontend and packages
it with the backend into a single distributable application
image.

## Project Documentation

The following documents record the project's original
discovery, planning, and requirements-development process.
Some describe earlier project phases.

- [Stakeholder Discovery](docs/discovery.md)
- [Software Requirements Specification](docs/requirements.md)
- [Initial System Architecture](docs/architecture.md)
- [Problem Backlog](docs/problem-backlog.md)

## Privacy, Risks, and Limitations

- All member and waiver records are synthetic.
- Club Automation and Smartwaiver integrations are simulated.
- The application does not write to real vendor systems.
- No employer authorization, endorsement, or affiliation is
  implied.
- Manual verification relies on the operator's confirmation;
  the system cannot independently prove identity verification.
- Production authentication and employee-level authorization
  have not been implemented.
- Operational efficiency improvements have not been measured
  through a real workplace pilot.
- The hosted demonstration is not intended for processing
  actual customer records.

Any production deployment would require authorized vendor
access, authentication, role-based permissions, data
protection controls, and stakeholder approval.

## Author

Developed by Tristin Houston as an independent software
engineering portfolio project motivated by real fitness
facility operations.

[GitHub Profile](https://github.com/houstontristin-oss)

## License

No license has been selected.
