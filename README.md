# Gym Operations Lab

A discovery-led software engineering project exploring ways to reduce operational friction at fitness facilities.

**Status:** Discovery / pre-MVP. This is an independent portfolio project, not an official product of any employer. Features below are hypotheses, not confirmed business requirements.

## Motivation

Fitness facility staff coordinate member requests, equipment issues, handoffs, schedules and other daily tasks. This project aims to identify one recurring problem through staff interviews and build a small, measurable solution.

## Discovery and scope

Interviews are planned for Tuesday, December 15, 2026. See [interview guide](docs/discovery.md) and [problem backlog](docs/problem-backlog.md). Choose one workflow after discovery based on frequency, impact, feasibility and permission.

Potential workflows:
- Shift handoffs and unresolved tasks
- Equipment issue reporting and resolution
- Member request routing (without personal member data)
- Facility utilization reporting using synthetic data

Non-goals for the first release: payment processing, replacing existing membership systems, real member records, production integrations, or employee monitoring.

## Professional development strategy

This project is designed to demonstrate the complete engineering lifecycle, not just a functional interface.

| Practice | Evidence |
|---|---|
| Requirements discovery | Interview notes and validated problem statement |
| Agile delivery | Small issues with acceptance criteria; weekly iterations |
| Version control | Focused commits, feature branches, reviewed pull requests |
| Architecture | Decision records and documented trade-offs |
| Quality | Automated tests, linting and CI |
| Security and privacy | Synthetic data, least privilege, no employer data without approval |
| Deployment | Reproducible environments and a public synthetic-data demo |
| Stakeholder communication | Prototype feedback, revisions, and a final case study |

Proposed stack (subject to discovery): React + TypeScript, Python + FastAPI, PostgreSQL, Docker and GitHub Actions. Do not add infrastructure before it serves an identified need.


## Roadmap

1. Interview staff; document anonymized findings.
2. Select one problem and define a measurable MVP.
3. Sketch workflow and obtain feedback before implementation.
4. Build a vertical slice with test coverage.
5. Deploy a synthetic-data demo; collect approved feedback.
6. Document trade-offs, limitations and measured results.

## Old starter

A Python-only project skeleton with a small, tested readiness check and CI. No gym-specific features have been implemented yet.

Requires Python 3.11+.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m gymops
python -m pytest
python -m ruff check .
```


### Agile Development Workflow

This project follows a Kanban-based development
workflow to manage requirements, prioritize tasks,
track implementation progress, and maintain
software quality.

![Kanban Development Workflow](docs/images/kanban-workflow.png)





## Ethics and limitations

Ask permission before interviewing during work or piloting software. Do not collect names, contact details, payment information, health information, screenshots of internal systems, credentials or proprietary exports. Avoid representing this prototype as employer-approved. Report only observed outcomes; do not invent impact metrics.

## License

No license has been selected yet. Do not distribute third-party or employer-owned assets.
