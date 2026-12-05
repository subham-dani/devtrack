# DevTrack

A small Django REST-style API for tracking engineering issues and their reporters. It stores records in `reporters.json` and `issues.json` (no database required), and demonstrates OOP validation and inheritance in `issues/models.py`.

## Run locally

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py runserver
```

The API is available at `http://127.0.0.1:8000`. JSON storage files are initialized as empty lists in the repository root. Do not use this file-based storage for a multi-process or production deployment; use a database for that.

Run the automated API tests with:

```bash
python manage.py test
```

## Endpoints

All request and response bodies use JSON.

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/reporters/` | Create a reporter. Required fields: `id`, `name`, `email`, `team`. |
| `GET` | `/api/reporters/` | List reporters. |
| `GET` | `/api/reporters/?id=1` | Fetch one reporter; returns 404 if missing. |
| `POST` | `/api/issues/` | Create an issue. Required fields: `id`, `title`, `status`, `priority`, `reporter_id`; `description` is optional. The reporter must already exist. |
| `GET` | `/api/issues/` | List issues. |
| `GET` | `/api/issues/?id=1` | Fetch one issue; returns 404 if missing. |
| `GET` | `/api/issues/?status=open` | Filter issues by status (`open`, `in_progress`, `resolved`, `closed`). |

Valid priorities are `low`, `medium`, `high`, and `critical`. Critical and low-priority issues return a priority-specific `message`; medium and high use the base `Issue.describe()` implementation. Invalid JSON and validation failures return 400, missing records return 404, and duplicate IDs return 409.

### Example: create a reporter

```http
POST /api/reporters/
Content-Type: application/json

{"id":1,"name":"Ada Lovelace","email":"ada@example.com","team":"backend"}
```

### Example: create a critical issue

```http
POST /api/issues/
Content-Type: application/json

{"id":1,"title":"Login button not working on mobile","description":"Users on iOS 17 cannot tap the login button","status":"open","priority":"critical","reporter_id":1}
```

Expected response: `201 Created`, with `message` set to `[URGENT] Login button not working on mobile — needs immediate attention`.

## Design decision

The project uses JSON files rather than Django ORM models because the assignment explicitly asks for two JSON data stores and focuses on Python OOP. Writes use a temporary file followed by an atomic replace to reduce the chance of corrupting a file if a write is interrupted. The in-process lock prevents concurrent writes from threads in one server process; this does not make JSON-file storage suitable for multiple server processes.

## Postman verification screenshots

The API can be tested in Postman using the examples above. The screenshots below should be captured from actual Postman requests after running the server; no screenshots are included yet because requests cannot be run from this repository authoring environment.

- Add a successful request screenshot (for example, `POST /api/reporters/` returning 201) at `docs/screenshots/postman-success.png`.
- Add a failure screenshot (for example, a reporter with an empty name returning 400) at `docs/screenshots/postman-failure.png`.

Once added, link or embed them here so the README contains the required evidence.

## Thunder Client verification screenshots

![Successful POST](docs/screenshots/Thunder_Clint-Success.png)

![Failed POST](docs/screenshots/Thunder_Clint-Failure.png)

