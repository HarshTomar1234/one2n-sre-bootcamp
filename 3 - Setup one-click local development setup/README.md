# Exercise 3: one-command local development setup

This exercise runs the [student REST API](<../1%20-%20Create%20a%20simple%20REST%20API%20Webserver/>) and PostgreSQL with Docker Compose. From this directory, `make run` creates local configuration, waits for PostgreSQL, builds the API image, applies Alembic migrations, and starts the API. The API is at `http://127.0.0.1:8001` by default.

## Prerequisites

- macOS with Homebrew, or Ubuntu, for the optional tool installer. Other systems can install Docker, the Compose plugin, Make, and curl using their package manager.
- Docker Engine/Desktop with `docker compose` (Compose v2 or newer), GNU Make, and curl. On macOS, open Docker Desktop and wait until `docker info` works.
- No host PostgreSQL or Python installation is required for this exercise. The API image and DB run in containers.

Check your setup with `make doctor`. If tools are missing, inspect and run `bash scripts/install_tools.sh`. It installs missing tools on macOS with Homebrew or Ubuntu with Docker's official apt repository. The installer is **explicit** because package installation may prompt for administrator access; `make run` never installs host tools. On macOS it opens Docker Desktop, which can take time to start. On Ubuntu, follow the printed Docker post-install instructions if your user lacks daemon access.

## One-command start

```bash
cd "3 - Setup one-click local development setup"
make run
make smoke
make ps
```

`make run` creates `.env` from `.env.example` only when it is missing. `.env` is ignored by Git. The example password is for a local laptop; change it before using a shared machine. Compose uses this file to set PostgreSQL credentials, API port, and log level. The DB is reachable from the API over the Compose network as `db:5432`; its port is not published to the host.

Open `http://127.0.0.1:8001/docs` or try:

```bash
curl -i http://127.0.0.1:8001/healthcheck
curl -i -X POST http://127.0.0.1:8001/api/v1/students \
  -H 'Content-Type: application/json' \
  -d '{"name":"Compose Demo","email":"compose.demo@example.com","age":27}'
curl -i http://127.0.0.1:8001/api/v1/students
```

Use a different email for a second POST. `make down` stops and removes the containers and network but retains the PostgreSQL named volume, so `make run` again keeps the data. **Do not use `docker compose down --volumes` for a persistence demonstration**: it deletes the database volume.

## What each target does

| Target           | Action                                                                                                                  |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `make setup`   | Create `.env` from the example if needed; never overwrite existing settings.                                          |
| `make doctor`  | Check that the Docker CLI, Compose, and Docker Engine work.                                                             |
| `make db`      | Start PostgreSQL and wait for its healthcheck.                                                                          |
| `make build`   | Build `one2n-student-api:1.3.0` from this exercise's Dockerfile and the Exercise 1 source.                            |
| `make migrate` | Start DB, build the image, and run `flask db upgrade` in a short-lived Compose container. Safe to rerun.              |
| `make run`     | Start DB, build image, run migrations, then start the API and wait for its healthcheck. This is the normal entry point. |
| `make smoke`   | Call `/healthcheck` and `/api/v1/students` on the running API.                                                      |
| `make ps`      | Show running Compose services and their status. The one-off migration container is removed after success.               |
| `make logs`    | Follow API and DB logs; Ctrl+C stops following, not the containers.                                                     |
| `make down`    | Stop and remove Compose containers and network while retaining DB data.                                                 |

To demonstrate the individual steps, run `make setup`, `make doctor`, `make db`, `make build`, `make migrate`, `make run`, then `make smoke`. `make run` repeats safe steps so a new teammate only needs that one command.

### Makefile syntax to recognise

`target: prerequisites` declares a command and what must run first; the indented lines are shell commands. `.PHONY` says these names are actions, not output files. `$(COMPOSE)` inserts the `COMPOSE` variable, whose `?=` assignment allows an override. `@` hides the command text while keeping its output. The `$$` in the smoke target passes a literal `$` to the shell because Make normally interprets `$` itself. This Makefile keeps the `run` steps in one recipe so their order is explicit even if someone uses `make -j`.

## Why the order matters

```text
PostgreSQL starts → pg_isready passes → Alembic migrations finish → API starts → /healthcheck passes
```

The [Compose file](compose.yaml) defines `db`, `migrate`, and `api`. `migrate` waits for a healthy DB; `api` depends on a healthy DB and a successfully completed migration job. `make run` issues these actions explicitly in that order. The API container uses the Dockerfile's Gunicorn command; the separate migration service runs `flask db upgrade`. Alembic records applied revisions in `alembic_version`, so rerunning migrations does not recreate existing tables. The exercise calls these "DML migrations"; creating or changing tables is **DDL**. DML means changing rows, such as INSERT or UPDATE.

The Exercise 1 model and migrations work against both SQLite and PostgreSQL through SQLAlchemy. This exercise's image adds the `psycopg` PostgreSQL driver. It is separate from Exercise 2's SQLite image and volume. The API uses `DATABASE_URL=postgresql+psycopg://...@db:5432/...` inside Compose; `localhost` inside the API container would refer to the API container itself.

## Config and inspection

Edit `.env` before running to change `API_PORT`, `LOG_LEVEL`, or local DB credentials. Use URL-safe characters for the password because Compose places it in the SQLAlchemy URL. Changing PostgreSQL credentials after its volume has initialized does **not** change the existing database account; keep the same credentials for that volume. Do not commit `.env` or post `docker compose config` output publicly because it includes credentials.

```bash
docker compose ps -a
docker compose exec db psql -U student_api -d students -c 'SELECT version_num FROM alembic_version;'
docker compose exec db psql -U student_api -d students -c 'SELECT id, name, email FROM students;'
docker compose exec api python -c 'import os; print(os.environ["LOG_LEVEL"])'
make logs
make down
```

If port 8001 is occupied, set `API_PORT=8002` in `.env` and rerun `make run`; `make smoke` uses the port reported by Compose. If `make run` fails, use `make ps` and `docker compose logs db migrate api`. The `compose.yaml` file can also be checked without starting containers with `docker compose config --quiet` after `make setup`.

## Demo all three exercises, in order

Run these from a fresh terminal at the repository root. Stop each API before starting another on port 8000. Exercise 3 defaults to host port 8001 and uses its own PostgreSQL volume.

### Exercise 1: host Python and SQLite

```bash
python3.11 -m venv .venv311
source .venv311/bin/activate
cd "1 - Create a simple REST API Webserver"
make install
make migrate
make test
make run
```

Leave the server running and use a second terminal for `curl http://127.0.0.1:8000/healthcheck` and `curl http://127.0.0.1:8000/api/v1/students`. Open `/docs` to demonstrate POST, PUT, and DELETE. Press Ctrl+C in the server terminal when finished. If `.venv311` already exists, activate it instead of creating it again. Host Python is needed only for Exercise 1.

### Exercise 2: single image and SQLite volume

```bash
cd "../2 - Containerise REST API"
make build
make run
make smoke
make size
make stop
```

Exercise 2's volume survives `make stop`. It contains data separate from the host SQLite DB and Exercise 3's PostgreSQL DB. If the container name already exists, run `make stop` before `make run`.

### Exercise 3: API and PostgreSQL with Compose

```bash
cd "../3 - Setup one-click local development setup"
make run
make smoke
make ps
docker compose exec db psql -U student_api -d students -c 'SELECT version_num FROM alembic_version;'
make down
```

The first run may take time to download the pinned Python and PostgreSQL images. Subsequent builds normally reuse cached layers. Run `make run` again to demonstrate that migrations are safe to repeat and the DB data persists.

## Reading

- [One2N Exercise 3](https://one2n.io/sre-bootcamp/sre-bootcamp-exercises/3-setup-one-click-local-development-setup)
- [Compose startup order and healthchecks](https://docs.docker.com/compose/how-tos/startup-order/)
- [Compose environment variables](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/)
- [GNU Make manual](https://www.gnu.org/software/make/manual/)
