# Todo List

A minimal todo app with a FastAPI API, a static HTML/CSS/JavaScript frontend, and PostgreSQL storage. The backend supports a local PostgreSQL URL or the Google Cloud SQL Python Connector.

## Run locally with Docker Compose

```sh
cp .env.example .env
docker compose up --build
```

Open [http://localhost](http://localhost). The API is available at [http://localhost:8080](http://localhost:8080), with interactive docs at `/docs`. The database table is created automatically when the backend starts.

The credentials in `.env.example` are development-only examples. `.env` is not part of the repository and is not copied into either image. Change the sample values for local use if needed.

Stop the containers with `docker compose down`; add `-v` if you also want to remove the local database volume.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/todos` | List todos |
| `POST` | `/todos` | Create `{ "title": "...", "done": false }` |
| `PATCH` | `/todos/{todo_id}` | Update `title` and/or `done` |
| `DELETE` | `/todos/{todo_id}` | Delete a todo |
| `GET` | `/healthz` | Liveness check |
| `GET` | `/readyz` | Readiness check, including a database query |

## Configuration

### Standard PostgreSQL URL

Set `DATABASE_URL` to a SQLAlchemy-compatible PostgreSQL URL, for example:

```text
postgresql+psycopg://USER:PASSWORD@HOST:5432/DB_NAME
```

The URL is intended for local Docker/dev use or environments where a direct database connection is appropriate. URL-encode special characters in credentials.

### Cloud SQL Connector

When `INSTANCE_CONNECTION_NAME` is set, the backend uses `cloud-sql-python-connector[pg8000]` and SQLAlchemy instead of `DATABASE_URL`. Supply:

| Variable | Purpose |
| --- | --- |
| `INSTANCE_CONNECTION_NAME` | Cloud SQL instance connection name (`project:region:instance`) |
| `DB_USER` | PostgreSQL user |
| `DB_PASS` | PostgreSQL password; inject from a Kubernetes Secret |
| `DB_NAME` | Database name |
| `PRIVATE_IP` | Optional; set to `true` to use the instance's private IP. Defaults to public IP. |
| `CORS_ORIGINS` | Optional comma-separated browser origins allowed to call the API |

For GKE, provide these values through the workload's environment and Kubernetes Secrets (or your chosen secret manager integration), not a checked-in file or container image. Use Workload Identity with a Google service account that has the Cloud SQL Client role. Configure network access for the selected public/private IP mode. Set `CORS_ORIGINS` to the frontend's deployed origin.

The frontend accepts `API_BASE_URL` as a runtime environment variable. It should be the browser-reachable backend base URL, such as `https://api.example.com`; it is rendered into `config.js` when the container starts and is not a secret. The frontend image listens on port `80`; the backend listens on port `8080`. Configure Kubernetes Services, Ingress, and probes accordingly (`/healthz` for liveness, `/readyz` for readiness).

## Build images individually

```sh
docker build -t todo-backend ./backend
docker build -t todo-frontend ./frontend
```
