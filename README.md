# Ebcom Ledger

A lightweight and modular **ledger system** built with [FastAPI](https://fastapi.tiangolo.com/), designed for clean architecture, async performance, and ease of integration.  
The project demonstrates practical concepts from **ONION Architecture**, **DDD**, and **CQRS**, while keeping things simple enough for real-world use.

---

## Features

- **Async-first stack** using FastAPI + SQLAlchemy 2.0 + asyncpg  
- **Onion architecture** (layer separation between api, application, domain and repositories)  
- **JWT-based authentication** with access & refresh tokens  
- **Idempotent operations** with Redis + SQL fallback  
- **Prometheus metrics** for request latency and success/failure rates  
- **Alembic migrations** for clean schema evolution  
- **Fully containerized** with Docker & Docker Compose  
- **Seeding support** for initializing demo users and accounts  

---
## Docker

#### although seed db automatically

``` 
docker compose up --build
```
---

## API Documentation
Once running, you can explore the API via Swagger UI:

Docs: http://localhost:8000/docs

ReDoc: http://localhost:8000/redoc

---

## API Endpoints

### Authentication

- POST /v1/admin/register
- POST /v1/register 
- POST /v1/login
- POST /v1/refresh

### Account Management

- POST /v1/accounts/deposit
- POST /v1/accounts/withdraw
- POST /v1/accounts/transfer
- POST /v1/accounts/reserve
- POST /v1/accounts/release
- GET  /v1/accounts/balance

### Ledger Management (Admin)

- GET /v1/ledger
- GET /v1/reconciliation
- GET /v1/reconciliation/detailed
- GET /v1/reconciliation/user/{user_id}


## Metrics & Monitoring

#### Structured logging with Structlog
#### Request tracing for debugging
#### Prometheus-compatible metrics are exposed at:

http://localhost:8000/metrics



---

## Hybrid Caching System

- **Redis:** Fast path for reads and writes

- **SQL:** Fallback and transactional operations

- **Automatic:** Seamless switching between layers

___

## Security Features

- **JWT** authentication with refresh tokens

- **bcrypt** password hashing

- **Idempotency key** validation

 - **Role-based** access control (Admin/User)

- Input validation with **Pydantic**

___

## Development

### Run locally (without Docker)

```
poetry install
poetry run uvicorn src.ebcom.main:app --reload --host 0.0.0.0 --port 8000

```
---

## Project Structure & Design Notes

- The project follows **onion architecture** principles:

- **Domain:** Core business models and rules

- **Application:** Use cases and business logic

- **Adapters**: External implementations (DB, Cache)

- **API:** Web interface and serialization

- **Core logic** is independent from frameworks.

- **Async layers** ensure non-blocking I/O for all DB and Redis operations.

- **Middleware layer** collects metrics without interfering with business logic.

___

## Code Style

#### Type hints throughout

#### Black code formatting

#### Async/await patterns

#### Comprehensive docstrings
___

## Idempotency

#### All financial transactions are protected with Idempotency-Key header:

``` bash
headers = {
    "Authorization": "Bearer <token>",
    "idempotency-key": "unique-key-123"
}
```

## Run tests

#### with 80% coverage

```
pytest --cov --cov-report=term-missing
```
---

## Seed Database

```
poetry run scripts/seed_db.py  
```

#### then this users and admin have added to db:

```bash

[
  {
    "user_name": "admin",
    "hashed_password": "admin123",
    "email": "admin@example.com",
    "phone": "0911222222222",
    "role": "admin"
  },
  {
    "user_name": "alice",
    "hashed_password": "user123",
    "email": "alice@example.com",
    "phone": "0935123456789",
    "role": "user"
  },
  {
    "user_name": "bob",
    "hashed_password": "user123",
    "email": "bob@example.com",
    "phone": "0912111111111",
    "role": "user"
  }
]
```


___

## Database migrations

```
poetry run alembic revision --autogenerate -m "your message"
poetry run alembic upgrade head
```

---

## Environment Variables

| Variable               | Description                       | Example         |
| ---------------------- |-----------------------------------|-----------------|
| `APP_ENV`              | Application environment           | `"dev"`         |
| `APP_NAME`             | Application name                  | `"SamuraiTasks"` |
| `APP_DEBUG`            | Enables debug mode                | `True`          |
| `APP_HOST`             | Host address for FastAPI server   | `"0.0.0.0"`     |
| `APP_PORT`             | Port number for API service       | `8000`          |
| `POSTGRES_DB`          | PostgreSQL database name          | `"samurai"`     |
| `POSTGRES_USER`        | PostgreSQL username               | `"postgres"`    |
| `POSTGRES_PASSWORD`    | PostgreSQL password               | `"postgres"`    |
| `POSTGRES_HOST`        | Hostname of PostgreSQL service    | `"postgres"`    |
| `POSTGRES_PORT`        | Port for PostgreSQL               | `5432`          |
| `REDIS_HOST`           | Redis hostname                    | `"redis"`       |
| `REDIS_PORT`           | Redis port                        | `6379`          |
| `REDIS_DB`             | Redis database index              | `0`             |
| `IDEMPOTENCY_TTL_SECONDS`            | ttl for cache                     | 3600            |
| `SECRET_KEY`          | jwt secret key                    | change-me       |
| `ACCESS_TOKEN_EXPIRE_MINUTES`       | access token limit                | 60              |
| `REFRESH_TOKEN_EXPIRE_MINUTES`        | refresh token limit               | 2800            |
| `LOG_LEVEL`            | Application log level             | `INFO`          |


___


## Tech Stack

| Layer            | Technology             |
| ---------------- | ---------------------- |
| API              | FastAPI                |
| ORM              | SQLAlchemy 2.0 (async) |
| DB               | PostgreSQL             |
| Cache            | Redis                  |
| Metrics          | Prometheus             |
| Packaging        | Poetry                 |
| Migrations       | Alembic                |
| Testing          | Pytest                 |
| Containerization | Docker, Docker Compose |


___




### Author
Salar Rezaei >
Software engineer | Python, Django, FastAPI | 武士道

- LinkedIn: [salar-rezaei](https://www.linkedin.com/in/salar-rezaei/)
- Email: salarrezaei26@gmail.com