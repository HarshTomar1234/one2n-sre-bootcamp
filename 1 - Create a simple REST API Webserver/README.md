# Student REST API

A Flask student CRUD API for the One2N SRE Bootcamp, milestone 1.

## Local setup

Requirements: Python 3.11+ and `make` (or run the commands from the Makefile manually).

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\Activate.ps1
make install
cp .env.example .env
make migrate
make run
```

The API runs at `http://localhost:8000`. The contract is in [`openapi.yaml`](openapi.yaml).
Open `http://localhost:8000/` for the endpoint guide or `http://localhost:8000/docs` for interactive Swagger UI. The running API also serves its contract at `http://localhost:8000/openapi.yaml`. Swagger UI loads its JavaScript and CSS from a versioned CDN, so the browser needs internet access for the interactive page.

To use Postman, import [student-api.postman_collection.json](postman/student-api.postman_collection.json). Start the API, run **List students** or **Create student**, then set the collection's `student_id` variable to an ID returned by the API before running Get, Update, or Delete by ID. Change the sample email before repeating a create request because emails must be unique.

## Endpoints

- `GET /` shows the browser guide; `GET /docs` opens interactive Swagger UI.
- `GET /openapi.yaml` returns the API contract.
- `GET /healthcheck` checks the API and database.
- `GET /api/v1/students` lists students.
- `POST /api/v1/students` creates a student with `name`, `email`, and `age`; `course` is optional.
- `POST /api/v1/students/bulk` creates 1–100 students in one request. Send `{"students":[{"name":"One","email":"bulk.one@example.com","age":28},{"name":"Two","email":"bulk.two@example.com","age":35}]}`. The whole request fails if any record is invalid or has a duplicate email. A 409 response lists emails already in the database.
- `GET /api/v1/students/{id}` gets one student.
- `PUT /api/v1/students/{id}` updates supplied fields.
- `DELETE /api/v1/students/{id}` deletes a student.

## Import and export students with CSV

Keep the API running. In another terminal, from this directory:

```bash
make import-and-export FILE=examples/students.csv
```

On a fresh clone, create the CSV before the command above:

```bash
mkdir -p examples
printf 'name,email,age,course\nAda Example,ada@example.com,28,Physics\n' > examples/students.csv
```

`examples/students.csv` is your one local working CSV; it is ignored by Git because it may contain personal data. The `printf` example overwrites the file, so use it only on a fresh clone.

`import-and-export` imports new rows, then replaces the CSV with all current database records. Exports use `name,email,age,course`; the course value may be blank. The importer also accepts the original three-column CSV. It validates the complete file, ignores repeated emails within it, skips emails already in the API, and sends new records in batches of up to 100. For your own file, use `make import-and-export FILE=/path/to/students.csv`. Run `python -m scripts.import_students examples/students.csv --dry-run` to preview counts without writing. If an API request fails after earlier batches succeeded, those earlier batches remain saved; rerun the importer after resolving the error to skip them.

The database is the source of truth. After changing or deleting a student through the API, run `make sync-students` (or `make export-students`) to refresh the CSV **without importing** its old contents. Both commands replace the target file. `import-and-export` is for newly added CSV rows; using it with a stale CSV after a deletion would re-create the deleted student.

## Add, update, and delete through HTTP

Keep the server running and use a second terminal. Get an ID from `http://localhost:8000/api/v1/students`, then replace `1` below with the ID you want:

```bash
curl -X POST http://localhost:8000/api/v1/students \
  -H 'Content-Type: application/json' \
  -d '{"name":"New Student","email":"new.student@example.com","age":30}'

curl -X PUT http://localhost:8000/api/v1/students/1 \
  -H 'Content-Type: application/json' \
  -d '{"age":29}'

curl -i -X DELETE http://localhost:8000/api/v1/students/1
make export-students FILE=examples/students.csv
```

`POST` adds a record, `PUT` updates supplied fields, and `DELETE` permanently removes the chosen record. The export command refreshes the CSV after these operations.

### Run PUT and DELETE in the browser

Open `http://localhost:8000/docs`. Expand `GET /api/v1/students` and click **Try it out → Execute** to find an ID. Then expand `PUT /api/v1/students/{student_id}`, click **Try it out**, enter the ID and a JSON body such as `{"age":29}`, and click **Execute**. For DELETE, expand its operation, enter the ID, and click **Execute**. The DELETE operation removes that student from the database. Run `make export-students` afterward to refresh the CSV.

## What the Makefile does

`make` runs named commands from the [Makefile](Makefile). A target is a shortcut for its indented command; `?=` gives a default that you can override, for example `make export-students FILE=my-students.csv`. Run these commands from this directory with the virtual environment active.

| Target | Command and purpose |
| --- | --- |
| `make build` | Install dependencies and check Python syntax; Python produces no separate binary for this API. |
| `make install` | Install Python packages from `requirements.txt`. |
| `make migrate` | Apply pending database schema migrations. It does not insert student records. |
| `make run` | Start Flask's local development server on port 8000. |
| `make test` | Run the automated tests. |
| `make lint` | Check Python syntax with `compileall`; it does not check formatting or style. |
| `make migration m="message"` | Generate a new migration after a model change. Review the generated file before applying it. |
| `make import-students` | Read `FILE`, skip emails already stored, and POST new students to the API. |
| `make export-students` | GET every student from the API and replace `FILE` with a CSV snapshot. |
| `make import-and-export` | Run `import-students` first, then `export-students` if import succeeds. Use for new CSV rows. |
| `make sync-students` | Same as `export-students`: refresh CSV from the database only. Safe after PUT or DELETE. |

`FILE` defaults to `examples/students.csv`; `API_URL` defaults to `http://localhost:8000`. After PUT or DELETE, use **sync** or **export**. The CSV is a snapshot; the database is the source of truth.

## Development commands

```bash
make test
make lint
make migration m="describe your schema change"
make migrate
```

Configuration is supplied through environment variables. `DATABASE_URL` defaults to SQLite for local development; production should use a managed or separately operated database. Logs are JSON lines on standard output; `LOG_LEVEL` controls their minimum severity. Create, update, and delete events include a student ID but no email address.

## Migration exercise: add an optional course

The `Student` model now has a nullable `course` column. The generated migration is [`95cb95dc5468_add_course_to_students.py`](migrations/versions/95cb95dc5468_add_course_to_students.py). Its `upgrade()` adds the column; `downgrade()` removes it. Nullability lets existing students remain valid without inventing courses. This migration has already been applied to the local database; do not generate it again.

To inspect the result:

```bash
python -m flask --app app.py db current
python -m flask --app app.py db check
sqlite3 instance/students.db 'PRAGMA table_info(students);'
```

Restart `make run` after changing application code. To set a course for an existing student, choose an ID from `GET /api/v1/students` and send `PUT /api/v1/students/{id}` with `{"course":"Physics"}`. Send `{"course":null}` to clear it. Then run `make sync-students` to refresh the CSV. Future model changes follow the same process: edit the model, run `make migration m="describe change"`, review the generated file, then run `make migrate`.
