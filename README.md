# Users API: FastAPI + PostgreSQL

A users CRUD API built with FastAPI, SQLModel and PostgreSQL, using a layered architecture
(router → service → repository).

I'm a full stack developer (Node.js / TypeScript) moving into AI engineering. This project
rebuilds a Node.js API I know in Python, to learn Python's ecosystem properly, without copying.

## Status

- [x] Project setup (uv, Python 3.13, Git)
- [x] PostgreSQL running in Docker
- [x] Typed settings loaded from `.env` (`core/config.py`)
- [ ] Database engine and sessions (`core/db.py`)
- [ ] Domain errors (`core/errors.py`)
- [ ] User table model (`users/models.py`)
- [ ] API schemas (`users/schemas.py`)
- [ ] Repository layer (`users/repository.py`)
- [ ] Service layer (`users/service.py`)
- [ ] Routes (`users/router.py`)
- [ ] App entry point and error handlers (`main.py`)
- [ ] Tests (pytest)
- [ ] Ruff clean

## Tech stack

| Purpose | Tool |
| --- | --- |
| Web framework | FastAPI |
| Validation | Pydantic v2 |
| ORM | SQLModel (SQLAlchemy + Pydantic) |
| Database | PostgreSQL 17 (Docker) |
| DB driver | psycopg 3 |
| Settings | pydantic-settings |
| Package manager | uv |
| Lint / format | Ruff |
| Tests | pytest |

## Architecture

```
router (HTTP)  →  service (business rules)  →  repository (database)
```

- **router**: HTTP only. Parses the request, calls the service, returns the response.
- **service**: business rules (e.g. unique email). Raises domain errors and knows nothing about HTTP.
- **repository**: the only layer that talks to the database.
- **core/**: shared setup: settings, database session, domain errors.

```
crud-users-fastapi/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py      # typed settings from .env
│   │   ├── db.py          # engine + session dependency
│   │   └── errors.py      # domain exceptions
│   └── users/
│       ├── models.py      # database table (SQLModel, table=True)
│       ├── schemas.py     # API input/output shapes
│       ├── repository.py
│       ├── service.py
│       └── router.py
├── tests/
├── .env.example
└── pyproject.toml
```

## Getting started

### 1. Start PostgreSQL

```bash
docker run -d --name users-pg \
  -e POSTGRES_USER=app -e POSTGRES_PASSWORD=app -e POSTGRES_DB=users_db \
  -p 5432:5432 -v users-pg-data:/var/lib/postgresql/data \
  postgres:17
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Configure environment

```bash
cp .env.example .env
```

| Variable | Required | Example |
| --- | --- | --- |
| `DATABASE_URL` | yes | `postgresql+psycopg://app:app@localhost:5432/users_db` |
| `DEBUG` | no | `true` |

The app refuses to start if `DATABASE_URL` is missing or isn't a valid PostgreSQL URL.

### 4. Check the settings load

```bash
uv run python -c "from app.core.config import settings; print(settings)"
```

## Node.js vs Python: what I learned

| Concept | Node.js | Python (this project) |
| --- | --- | --- |
| Package manager | npm / pnpm | uv |
| Environment variables | `dotenv` + `process.env` (always strings) | `pydantic-settings`: typed and validated at startup |
| Postgres driver | `pg` | `psycopg` 3 |
| Database model | Prisma `schema.prisma` | SQLModel class with `table=True` |
| Request/response validation | Zod / DTOs | Pydantic models (`schemas.py`) |

**Lessons so far:**

- **An empty string is a valid `str`.** `DATABASE_URL=` passed validation as `''`, and the app
  would only have failed at the first query. Typing the field as `PostgresDsn` makes a bad URL
  fail at startup, close to the real cause.
- **Real environment variables override `.env`.** A stale `export` in the shell wins over the file.
- **The connection string doesn't create anything.** The user, password and database are created
  by the Postgres container on first start; the URL just has to match them.