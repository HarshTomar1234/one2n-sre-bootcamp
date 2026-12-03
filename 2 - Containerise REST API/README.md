# Containerise the Student REST API

This is One2N SRE Bootcamp Exercise 2. It packages the [Exercise 1 Flask API](../1%20-%20Create%20a%20simple%20REST%20API%20Webserver/) as a versioned Docker image. The container runs Gunicorn, applies the existing database migrations at startup, and serves the API on port 8000.

## Prerequisites

- Docker Desktop or another Docker Engine must be installed and running. On macOS, open Docker Desktop and wait until `docker info` succeeds. The Make targets also use `make` and `curl`.
- Run the commands below from this `2 - Containerise REST API` directory. Python and a local virtual environment are not needed to build or run the image.
- Port 8000 must be available, or set another host port with `PORT=8001`.

## Build and run

```bash
make build
make run
make smoke
```

`make build` produces `one2n-student-api:1.2.0`. `make run` starts a detached container named `one2n-student-api`, publishes it only on the host's loopback interface, and attaches the named Docker volume `one2n-student-data` at `/app/instance`. The startup script applies pending Alembic migrations before Gunicorn starts. `make smoke` waits up to 20 seconds for `/healthcheck` and then requests `/api/v1/students`.

Open `http://localhost:8000/docs` for the interactive API documentation. Its Swagger UI assets load from a CDN, so the browser needs internet access; `/openapi.yaml` is served by the container itself. To try a write request:

```bash
curl -i -X POST http://localhost:8000/api/v1/students \
  -H 'Content-Type: application/json' \
  -d '{"name":"Container Demo","email":"container.demo@example.com","age":28}'
```

Use a different email if you repeat the POST because student emails are unique. Inspect logs and stop the container with:

```bash
make logs
# Press Ctrl+C to stop following logs; the container keeps running.
make stop
```

The named volume survives `make stop`, so students remain after `make run` starts a new container. This is a **separate database** from Exercise 1's host-side `instance/students.db`; an empty container database will initially return an empty student list. The volume is for this single-container SQLite exercise, not for multiple API replicas.

## Bring existing host students into the container

If Exercise 1 already has student records, import them **once through the running API**. The host-side tool reads `../1 - Create a simple REST API Webserver/instance/students.db` in read-only mode and sends only emails missing from the container. It does not create another CSV, overwrite the Docker volume, or put student data into the image.

```bash
make preview-host-data
make import-host-data
make smoke
```

The preview reports how many host students are new. Import uses batches of at most 100 and can be repeated: emails already in the container are skipped, leaving those container records unchanged. The `Container Demo` record you created stays in the volume. If the host database lives elsewhere, pass `HOST_DB=/absolute/path/to/students.db`. If you published a different host port, use `PORT=8001` for both import targets.

This transfers `name`, `email`, `age`, and `course` through the API. **IDs and timestamps are generated anew by the container database.** An exact database restore that preserves IDs and timestamps is a different operation and would replace or merge database files; it is not part of this import. The source database remains unchanged. The import target needs host Python 3 and reads the SQLite file directly, so the old Flask server does not have to be running.

## Docker commands without Make

The Make targets expand to commands like these:

```bash
docker build -f Dockerfile --build-arg APP_VERSION=1.2.0 \
  -t one2n-student-api:1.2.0 ..

docker run -d --name one2n-student-api \
  -p 127.0.0.1:8000:8000 \
  --mount type=volume,source=one2n-student-data,target=/app/instance \
  -e DATABASE_URL=sqlite:////app/instance/students.db \
  -e LOG_LEVEL=INFO \
  one2n-student-api:1.2.0

curl -fsS http://localhost:8000/healthcheck
docker logs one2n-student-api
docker rm -f one2n-student-api
```

The final `..` in the build command is the **build context**: the repository root. The Dockerfile needs it to copy application files from the sibling Exercise 1 folder. The root [`.dockerignore`](../.dockerignore) excludes Git history, virtual environments, local configuration, databases, CSV data, tests, and caches from that context.

## Runtime configuration

Pass configuration when starting the container; rebuilding the image is not required.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:////app/instance/students.db` | SQLite database path inside the mounted volume. |
| `LOG_LEVEL` | `INFO` | Minimum application log level. |

For example, run the same image with a different log level and host port:

```bash
make stop
make run LOG_LEVEL=DEBUG PORT=8001
make smoke PORT=8001
docker exec one2n-student-api python -c 'import os; print(os.environ["LOG_LEVEL"])'
```

The last command prints `DEBUG`, proving that Docker injected the value at container start. A different SQLite path can also be supplied with `DATABASE_URL=sqlite:////app/instance/other.db`; that creates a separate database within the same volume. Keep secrets out of the Dockerfile and the image.

## Version tags and image size

The image uses the SemVer tag `1.2.0`, matching the current API contract version. Build another version by overriding `VERSION`:

```bash
make build VERSION=1.2.1
make run VERSION=1.2.1
make size VERSION=1.2.1
```

The Makefile accepts `MAJOR.MINOR.PATCH` tags and does not create a `latest` tag. Bump the tag when releasing a changed image so reviewers and deployments can identify exactly which version they run.

The Dockerfile has two stages:

| Stage | What happens | Included in the final image? |
| --- | --- | --- |
| `build` | Installs only runtime Python dependencies into `/opt/venv`. | Only `/opt/venv` is copied forward. |
| `runtime` | Copies the virtual environment, API code, OpenAPI file, and migrations into a slim Python image. | Yes. |

The runtime stage omits `pytest`, coverage tools, CSV scripts, source-control data, local databases, and package caches. It runs as numeric user `10001:10001`, writes SQLite data only to the mounted volume, and includes a Docker healthcheck. Check the actual footprint and layer history after building:

```bash
make size
docker history one2n-student-api:1.2.0
docker image inspect one2n-student-api:1.2.0 --format '{{.Config.User}}'
```

The last command should print `10001:10001`. Image size shown by `docker image ls` is the local image size; a registry's compressed transfer size can differ.

`requirements-runtime.txt` repeats the four runtime package pins from Exercise 1's `requirements.txt` and leaves out its test tools. Keep those four pins aligned when upgrading dependencies.

## Troubleshooting

- **Cannot connect to the Docker daemon:** start Docker Desktop and check `docker info`.
- **Port 8000 is already in use:** stop the host Flask server or use `make run PORT=8001`, then `make smoke PORT=8001`.
- **Container name is already in use:** run `make stop`, then `make run`.
- **Healthcheck fails:** run `docker logs one2n-student-api` to inspect migration or server errors. The application also returns `503` from `/healthcheck` if its database is unavailable.

For Exercise 1's local Python workflow and CSV import/export commands, see the [API README](../1%20-%20Create%20a%20simple%20REST%20API%20Webserver/README.md).
