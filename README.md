# Users API: FastAPI + PostgreSQL

A CRUD API for users, built while moving from Node.js to Python. The goal wasn't only to make it
work, but to build it the way a production service is built: clean layers, typed settings,
proper HTTP errors, tests against a real database, and a linter that runs clean.

**Stack:** Python 3.13 · FastAPI · SQLModel · PostgreSQL 17 (Docker) · Pydantic v2 ·
pydantic-settings · uv · pytest · Ruff

---

## Table of contents

1. [Quick start](#quick-start)
2. [Endpoints](#endpoints)
3. [Architecture](#architecture)
4. [Project structure](#project-structure)
5. [How it was built, step by step](#how-it-was-built-step-by-step)
6. [Running tests](#running-tests)
7. [Code quality](#code-quality)
8. [Troubleshooting](#troubleshooting)
9. [Node.js vs Python: what I learned](#nodejs-vs-python-what-i-learned)
10. [Lessons learned](#lessons-learned)
11. [Next steps](#next-steps)

---

## Quick start

### 1. Start PostgreSQL

```bash
docker run -d --name users-pg \
  -e POSTGRES_USER=app -e POSTGRES_PASSWORD=app -e POSTGRES_DB=users_db \
  -p 5432:5432 -v users-pg-data:/var/lib/postgresql/data \
  postgres:17
```

Make the container start again by itself after a reboot (run once):

```bash
docker update --restart unless-stopped users-pg
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Configure the environment

```bash
cp .env.example .env
```

| Variable | Required | Example |
| --- | --- | --- |
| `DATABASE_URL` | yes | `postgresql+psycopg://app:app@localhost:5432/users_db` |
| `DEBUG` | no | `true` (prints SQL queries to the terminal) |

The app refuses to start if `DATABASE_URL` is missing or isn't a valid PostgreSQL URL.

### 4. Run the app

```bash
uv run fastapi dev app/main.py
```

Open the interactive docs at `http://127.0.0.1:8000/docs`.

Tables are created automatically at startup.

---

## Endpoints

| Method | Path | Description | Success | Errors |
| --- | --- | --- | --- | --- |
| POST | `/users/` | Create a user | 201 | 409 email taken, 422 invalid input |
| GET | `/users/?offset=0&limit=10` | List users, paginated (`limit` max 100) | 200 | 422 limit too high |
| GET | `/users/{user_id}` | Get one user | 200 | 404 not found |
| PATCH | `/users/{user_id}` | Update only the fields sent | 200 | 404, 409 email taken, 422 |
| DELETE | `/users/{user_id}` | Delete a user | 204, no body | 404 |

Errors always come back in the same shape:

```json
{ "detail": "email already registered" }
```

---

## Architecture

Every request goes through three layers. Dependencies point one way only:

```
router (HTTP)  →  service (business rules)  →  repository (database)
```

| Layer | Its one job | Knows about | Never does |
| --- | --- | --- | --- |
| **Router** | Takes the request, calls the service, sends the response | HTTP: paths, status codes | Business rules or SQL |
| **Service** | Applies the rules: "no duplicate emails", "user must exist" | The repository, domain errors | HTTP status codes |
| **Repository** | Reads and writes the database | The session and the table models | Decide anything |

Two kinds of models, kept apart on purpose:

- **Models** (`models.py`, SQLModel with `table=True`) describe how data is **stored**.
- **Schemas** (`schemas.py`, Pydantic) describe what the API **accepts and returns**.
  `UserCreate` checks input, `UserUpdate` allows partial updates, `UserRead` filters output.

Changing a table doesn't silently change the API, and the other way round.

**Why split the service and the repository?** Each file has one reason to change. Switching
databases only touches the repository. A new business rule only touches the service. It also
makes testing easier.

---

## Project structure

```
crud-users-fastapi/
├── app/
│   ├── __init__.py
│   ├── main.py            # creates the app, lifespan, error handlers, includes routers
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py      # Settings: typed, validated environment variables
│   │   ├── db.py          # engine + get_session dependency
│   │   └── errors.py      # NotFoundError, ConflictError (plain Python, no HTTP)
│   └── users/             # one folder per feature
│       ├── __init__.py
│       ├── models.py      # User table
│       ├── schemas.py     # UserCreate, UserUpdate, UserRead
│       ├── repository.py  # UserRepository: database access only
│       ├── service.py     # UserService: business rules
│       └── router.py      # endpoints + dependency wiring
├── tests/
│   ├── __init__.py
│   ├── conftest.py        # test database + client fixtures
│   └── test_users.py
├── .env.example
├── pyproject.toml         # dependencies, Ruff and pytest config
└── README.md
```

Folders are grouped **by feature** (`users/`), not by layer (`routers/`, `services/`). Adding a
feature means adding one folder.

`__init__.py` files are empty on purpose: they mark each folder as a Python package, so imports
like `from app.users.service import UserService` work reliably.

---

## How it was built, step by step

### Step 1: Settings (`core/config.py`)

Environment variables are loaded with `pydantic-settings` into a typed `Settings` class.

- `database_url` is typed as `PostgresDsn`, not `str`, so a missing or broken URL fails **at
  startup**, close to the real cause, instead of at the first query.
- Real environment variables override `.env`, so a stale `export` in the shell wins.

### Step 2: Database session (`core/db.py`)

```python
engine = create_engine(str(settings.database_url), echo=settings.debug)


def get_session():
    with Session(engine) as session:
        yield session
```

- **One engine** for the whole app, created once at startup.
- **One session per request.** FastAPI runs `get_session` up to `yield`, hands the session to
  the endpoint, then comes back after the response.
- `yield` is the pause button; the `with` block is what actually closes the session.
- `echo=True` prints SQL to the terminal. Useful for learning, off in production.

### Step 3: Domain errors (`core/errors.py`)

Two plain exceptions, `NotFoundError` and `ConflictError`. They know nothing about HTTP. The
service raises them; `main.py` turns them into 404 and 409 (see step 8).

### Step 4: The table model (`users/models.py`)

The `User` table: `id`, `email` (unique), `first_name`, `middle_name`, `last_name`, `gender`
(enum) and roles. This is the equivalent of a Prisma schema.

New users get the normal user role by default. Roles are **not** in the update schema: otherwise
any user could send a PATCH and make themselves admin.

### Step 5: Schemas (`users/schemas.py`)

- **`UserCreate`** checks input. `id` and roles aren't in it, so a client can't set them.
  Invalid input (like a bad email) is rejected with **422** before any of my code runs.
- **`UserRead`** is the bouncer on the way out: only its fields reach the client.
- **`UserUpdate`** has every field optional, so PATCH can change just one:

```python
class UserUpdate(BaseModel):
    email: EmailStr | None = None
    first_name: str | None = Field(default=None, min_length=1, max_length=255)
    ...
```

### Step 6: Repository (`users/repository.py`)

`UserRepository` takes the session in its constructor and exposes small, boring methods:
`get_by_id`, `get_by_email`, `list`, `add`, `delete`. It's the only code that touches the
database.

### Step 7: Service (`users/service.py`)

`UserService` takes a repository in its constructor and holds the rules:

- **create:** refuse a duplicate email (`ConflictError`).
- **get:** raise `NotFoundError` if the user doesn't exist.
- **update:** apply only the fields the client sent, and refuse an email another user owns.

```python
changes = data.model_dump(exclude_unset=True)
for field, value in changes.items():
    setattr(user, field, value)
```

`exclude_unset=True` keeps only the fields actually sent. Without it, missing fields would
arrive as `None` and wipe real values.

- **delete:** fetch the user first (404 if missing), then remove it.

### Step 8: Router and error handlers (`users/router.py`, `main.py`)

Dependencies are wired once with `Annotated`:

```python
SessionDep = Annotated[Session, Depends(get_session)]


def get_user_service(session: SessionDep) -> UserService:
    return UserService(UserRepository(session))


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
```

For each request FastAPI builds the chain: session → repository → service, and hands the
service to the endpoint. Endpoints stay one line long:

```python
@router.post("/", response_model=UserRead, status_code=201)
def create_user(data: UserCreate, service: UserServiceDep) -> UserRead:
    return service.create(data)
```

FastAPI works out where each argument comes from: `user_id` from the path, a Pydantic model from
the JSON body, simple types like `offset` from the query string, `Annotated[..., Depends(...)]`
from the dependency system.

In `main.py`, the router is plugged in with `app.include_router(...)`, and two handlers translate
domain errors into HTTP:

```python
@app.exception_handler(NotFoundError)
def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ConflictError)
def conflict_handler(request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})
```

Without them, a duplicate email returned a **500**.

### Step 9: Tests (`tests/`)

See [Running tests](#running-tests).

### Step 10: Ruff

See [Code quality](#code-quality).

---

## Running tests

Tests run against a **separate Postgres database**, `users_test`, so real data is never touched.
Create it once:

```bash
docker exec -it users-pg psql -U app -d users_db -c "CREATE DATABASE users_test"
```

Then:

```bash
uv run pytest -v
```

### How the test setup works (`tests/conftest.py`)

- The `session` fixture connects to `users_test`, runs `drop_all` then `create_all`, so **every
  test starts with empty tables**.
- The `client` fixture swaps the real database for the test one with
  `app.dependency_overrides[get_session]`. The router, service and repository don't change at
  all. That's the layered design paying off.
- `TestClient` (built on `httpx`) sends requests straight into the app, no server needed.

### What's covered

| Test | Checks |
| --- | --- |
| `test_create_user` | 201, the email comes back, an `id` was assigned |
| `test_create_user_duplicate_email` | 409 on a second user with the same email |
| `test_create_user_invalid_email` | 422 when the email isn't an email |
| `test_get_user_not_found` | 404 for an unknown id |
| `test_update_user_partial` | PATCH with one field changes it and leaves the others alone |
| `test_delete_user` | 204, then the user really is gone (404) |
| `test_list_users_respects_limit` | `?limit=2` returns 2 users |

**409 vs 422:** a 422 means the request itself is broken (the schema rejects it). A 409 means the
request is valid but clashes with existing data (a business rule rejects it). They test
different layers.

---

## Code quality

```bash
uv run ruff check . --fix   # lint and fix what's safe to fix
uv run ruff format .        # format, like Prettier
```

Configured in `pyproject.toml`:

```toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM"]
```

| Rule set | Catches |
| --- | --- |
| `E`, `F` | Basic errors, unused imports and variables |
| `I` | Unsorted imports |
| `B` | Common bug patterns |
| `UP` | Outdated syntax, e.g. `List[...]` instead of `list[...]` |
| `SIM` | Code that can be simpler, e.g. nested `if`s |

---

## Troubleshooting

Real problems hit while building this, and how they were fixed.

### `ModuleNotFoundError: No module named 'config'`

Imports are resolved from the project root, not from the file's own folder. Always use the full
path:

```python
from app.core.config import settings   # not: from config import settings
```

### `AttributeError: 'str' object has no attribute 'copy'`

`tags` on a router must be a list:

```python
router = APIRouter(prefix="/users", tags=["users"])   # not: tags="users"
```

### `Connection refused` on port 5432

The Postgres container isn't running (for example after a reboot):

```bash
docker start users-pg
docker ps            # users-pg should show "Up"
```

### `server closed the connection unexpectedly`, with Postgres running

Postgres was healthy and the database worked from inside the container, but every connection
from the laptop was cut, even to the container's own IP. Turning on `log_connections` showed the
connection never reached Postgres.

**Cause:** a VPN (Hiddify) in TUN/VPN mode with **Strict Route** on, which forces all traffic,
including local traffic, into the tunnel.

**Fix:** in Hiddify → Config Options, turn **Strict Route off** and **Bypass LAN on**, then
reconnect.

How it was narrowed down, for next time:

```bash
sudo ss -ltnp | grep 5432                     # who is listening on the port?
docker exec -it users-pg psql -U app -d users_db -c "select 1"   # does the DB work inside?
uv run python -c "import psycopg; print(psycopg.connect('postgresql://app:app@127.0.0.1:5432/users_db').execute('select 1').fetchone())"
```

### `FastAPIError: Invalid args for response field ... UserService`

FastAPI thought `service` was request data. An endpoint used the plain `UserService` type instead
of `UserServiceDep`, so the `Depends` was missing.

### `CompileError` on the roles column in tests

The first test setup used in-memory SQLite, which can't create a Postgres `ARRAY` column. Fixed
by testing on Postgres (`users_test`).

### `collected 0 items` from pytest

pytest only finds files named `test_*.py` and functions named `test_*`. Check the names, and that
the file is saved.

---

## Node.js vs Python: what I learned

| Concept | Node.js | Python (this project) |
| --- | --- | --- |
| Package manager | npm / pnpm | uv |
| Environment variables | `dotenv` + `process.env` (always strings) | `pydantic-settings`: typed, validated at startup |
| Postgres driver | `pg` | `psycopg` 3 |
| Database model | Prisma `schema.prisma` | SQLModel class with `table=True` |
| Request/response validation | Zod / DTOs | Pydantic models (`schemas.py`) |
| Router | `express.Router()` | `APIRouter(prefix=..., tags=[...])` |
| Registering a router | `app.use(router)` | `app.include_router(router)` |
| Path parameter | `/users/:id` | `/users/{user_id}` |
| Dependency injection | manual / a DI container | `Depends(...)` with `Annotated` |
| Middleware-style error mapping | error-handling middleware | `@app.exception_handler(...)` |
| Testing | Jest + supertest | pytest + `TestClient` |
| `expect(x).toBe(y)` | Jest | `assert x == y` |
| Lint / format | ESLint / Prettier | Ruff (both) |
| Object spread | `{...user, email}` | `{**user, "email": ...}` |
| Destructuring loop | `for (const [k, v] of Object.entries(o))` | `for k, v in o.items()` |
| Arrow function | `() => session` | `lambda: session` |

---

## Lessons learned

- **An empty string is a valid `str`.** `DATABASE_URL=` passed validation as `''`. Typing the
  field as `PostgresDsn` makes a bad URL fail at startup.
- **Real environment variables override `.env`.** A stale `export` in the shell wins over the file.
- **The connection string doesn't create anything.** The Postgres container creates the user,
  password and database on first start; the URL just has to match.
- **`| None` doesn't make a Pydantic field optional; a default does.** My `UserUpdate` had
  `email: EmailStr | None` with no default, so PATCH required every field. A test caught it.
- **Test on the database you ship.** SQLite couldn't create my Postgres `ARRAY` column, and a
  different database can hide real bugs. The tests run on a separate Postgres database.
- **Tests catch what clicking misses.** The list endpoint accepted `offset` and `limit` but never
  passed them to the service. Manual testing didn't notice; a paging test now does.
- **A test you've never seen fail hasn't proven anything.** Break the expected value once, watch
  it go red, then put it back.
- **Linters can flag framework patterns.** Ruff's B008 flags `Depends()` in default values.
  Switching to `Annotated` dependencies fixed it and removed repetition.
- **Read the logs from both sides.** When a connection fails, check whether it ever reached the
  server. That's what pointed to the VPN instead of the code.

---

## Next steps

- [ ] Reject explicit `null` for required columns in PATCH (e.g. `"first_name": null`), with a test
- [ ] A separate, protected way to promote a user to admin
- [ ] Database migrations with Alembic instead of `create_all` at startup
- [ ] Run tests and Ruff on every push with GitHub Actions
- [ ] Add an LLM-powered endpoint on top of this structure