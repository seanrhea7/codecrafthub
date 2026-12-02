# CodeCraftHub Backend API

CodeCraftHub is a beginner-friendly REST API built with **Python** and **Flask** for tracking coding courses and learning goals. It stores data in a local `courses.json` file (no database or authentication required) and includes CORS support so a separate frontend can connect easily later.

## Project Structure

```text
codecrafthub/
├── app.py             # Flask application, validation helpers, storage helpers, and routes
├── courses.json       # Auto-created local JSON data store (initialized to [])
├── requirements.txt   # Python dependencies (flask, flask-cors)
└── README.md          # Setup and API documentation
```

## Course Schema

Each course stored in `courses.json` has the following fields:

| Field | Type | Rules |
| :--- | :--- | :--- |
| `id` | `integer` | Auto-incrementing starting at `1` (read-only) |
| `name` | `string` | Required, non-empty |
| `description` | `string` | Required, non-empty |
| `target_date` | `string` | Required, valid date in `YYYY-MM-DD` format |
| `status` | `string` | Required, one of `"Not Started"`, `"In Progress"`, or `"Completed"` |
| `created_at` | `string` | Auto-generated UTC ISO-8601 timestamp (`YYYY-MM-DDTHH:MM:SSZ`, read-only) |

## Setup & Running Locally

### 1. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Start the server

```bash
python app.py
```

The API will be available at `http://127.0.0.1:5000`. On startup, `courses.json` is automatically created with `[]` if it does not already exist.

> **Tip:** To enable Flask debug mode during local development, set `FLASK_DEBUG=1` before running `python app.py`.

## API Endpoints

| Method | Endpoint | Description | Success Status | Error Statuses |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/courses` | Create a new course | `201 Created` | `400`, `500` |
| `GET` | `/api/courses` | List all courses (supports optional `?status=` filter) | `200 OK` | `400`, `500` |
| `GET` | `/api/courses/stats` | Get total course count and counts by status | `200 OK` | `500` |
| `GET` | `/api/courses/<id>` | Get a single course by ID | `200 OK` | `404`, `500` |
| `PUT` | `/api/courses/<id>` | Partially or fully update a course (`id` and `created_at` are preserved) | `200 OK` | `400`, `404`, `500` |
| `DELETE` | `/api/courses/<id>` | Delete a course by ID | `200 OK` | `404`, `500` |

All error responses return clean JSON in the format:

```json
{
  "error": "Helpful description of what went wrong."
}
```

## Example `curl` Commands

> **Windows PowerShell users:** Use `curl.exe` instead of `curl` (PowerShell aliases `curl` to `Invoke-WebRequest`), and escape inner quotes or pass JSON via `--data-raw`.

### Create a course
```bash
curl -X POST http://127.0.0.1:5000/api/courses \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Python Fundamentals",
    "description": "Learn Python syntax, data structures, and functions.",
    "target_date": "2026-06-30",
    "status": "In Progress"
  }'
```

### List all courses
```bash
curl http://127.0.0.1:5000/api/courses
```

### Filter courses by status
```bash
curl "http://127.0.0.1:5000/api/courses?status=In%20Progress"
```

### Get course statistics
```bash
curl http://127.0.0.1:5000/api/courses/stats
```

### Get a single course by ID
```bash
curl http://127.0.0.1:5000/api/courses/1
```

### Update a course (partial update)
```bash
curl -X PUT http://127.0.0.1:5000/api/courses/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "Completed"}'
```

### Delete a course
```bash
curl -X DELETE http://127.0.0.1:5000/api/courses/1
```

## Troubleshooting

- **PowerShell `curl` errors:** In Windows PowerShell, `curl` is an alias for `Invoke-WebRequest`. Always call `curl.exe` when running `curl` flags like `-X` and `-H`.
- **PowerShell script execution policy error when activating `venv`:** Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or invoke the venv Python directly via `.\venv\Scripts\python.exe app.py`.
- **Port `5000` already in use:** Stop any other service using port `5000` (on macOS, AirPlay Receiver often uses port 5000) or update the `port` argument in `app.py`.
- **Corrupted `courses.json`:** If `courses.json` was manually edited and contains invalid JSON, the API returns a `500` JSON error. Reset the file contents to `[]` (or delete it so the app recreates it automatically).
- **Frontend CORS issues:** `CORS(app)` is already enabled for all routes so a local frontend (e.g., Vite/React or plain HTML) can call `http://127.0.0.1:5000/api/courses` directly.
