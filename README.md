# EatWell Backend

FastAPI + SQLAlchemy + Alembic + PostgreSQL/SQLite.

## Setup

```bash
cp .env.example .env
uv sync
uv run python scripts/seed_admin.py
uv run uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

Default seeded admin (after seed script): `admin@example.com` / `ChangeMe123!`

## Migrations

```bash
uv run alembic upgrade head
```

## Firestore export migration

Import legacy Firestore JSON + `storage-export` assets from the monorepo `exports/` folder:

```bash
uv run alembic upgrade head
uv run python -m scripts.migrate_firestore
```

Options:

- `--exports` — path to JSON exports (default: `../exports` relative to this package)
- `--storage-export` — image/PDF dump (default: `<exports>/storage-export`)
- `--uploads` — destination uploads root (default: `./uploads`)
- `--id-map` — old→new UUID map file (default: `<exports>/.id_map.json`)

Migrated users get unverifiable passwords and must use **forgot-password**. Bootstrap admin remains `admin@example.com` / `ChangeMe123!` (id `5985bf68-9fa6-40c0-9f23-a40d1ca2c062`). `codes.json` is skipped.

## Tests

```bash
uv run pytest
```
