"""CodeCraftHub Backend REST API.

A beginner-friendly Flask REST API for tracking personal coding courses.
Data is stored locally in a JSON file (`courses.json`) in the same directory
as this script—no database setup or authentication required.
"""

from datetime import datetime, timezone
import json
import os
import re

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import BadRequest

# ---------------------------------------------------------------------------
# App Configuration & Constants
# ---------------------------------------------------------------------------

app = Flask(__name__)

# Enable Cross-Origin Resource Sharing (CORS) so a separate frontend app
# (for example, running on another port) can make requests to this API.
CORS(app)

# Store courses.json in the same directory as app.py, regardless of where
# the Python command is launched from.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "courses.json")

# Strictly allowed status values for a course.
VALID_STATUSES = ("Not Started", "In Progress", "Completed")

# Fields required when creating a new course and allowed when updating one.
COURSE_FIELDS = ("name", "description", "target_date", "status")

# Strict YYYY-MM-DD pattern (4-digit year, 2-digit month, 2-digit day).
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class StorageError(Exception):
    """Raised when courses.json cannot be read, parsed, or written."""


# ---------------------------------------------------------------------------
# JSON File Storage Helpers
# ---------------------------------------------------------------------------

def ensure_storage_file() -> None:
    """Create courses.json initialized with an empty list if it does not exist."""
    if not os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as file:
                json.dump([], file, indent=2)
        except OSError as exc:
            raise StorageError(f"Failed to initialize storage file: {exc}") from exc


def load_courses() -> list[dict]:
    """Read and return the list of courses from courses.json.

    Ensures the file exists before reading and validates that its contents
    are a JSON array.
    """
    ensure_storage_file()
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise StorageError(f"Failed to parse courses.json: {exc}") from exc
    except OSError as exc:
        raise StorageError(f"Failed to read courses.json: {exc}") from exc

    if not isinstance(data, list):
        raise StorageError("Corrupted storage file: courses.json must contain a JSON array.")

    return data


def save_courses(courses: list[dict]) -> None:
    """Write the full list of courses back to courses.json."""
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as file:
            json.dump(courses, file, indent=2)
    except OSError as exc:
        raise StorageError(f"Failed to write courses.json: {exc}") from exc


def get_next_course_id(courses: list[dict]) -> int:
    """Return the next auto-incrementing integer ID starting at 1."""
    if not courses:
        return 1
    return max(course.get("id", 0) for course in courses) + 1


def utc_now_iso() -> str:
    """Return the current UTC timestamp in YYYY-MM-DDTHH:MM:SSZ format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------------
# Request Parsing & Validation Helpers
# ---------------------------------------------------------------------------

def parse_json_body() -> tuple[dict | None, str | None]:
    """Safely parse the incoming request body as a JSON object.

    Returns a (data, error_message) tuple. If parsing fails or the payload is
    missing/not a JSON object, data is None and error_message explains why.
    """
    if not request.data or not request.data.strip():
        return None, "Request body is missing or empty. Please send valid JSON."

    try:
        payload = request.get_json(force=True)
    except (BadRequest, ValueError):
        return None, "Malformed JSON in request body."

    if not isinstance(payload, dict):
        return None, "JSON request body must be a JSON object."

    return payload, None


def validate_non_empty_string(value: object, field_name: str) -> tuple[str | None, str | None]:
    """Verify that a field value is a non-empty string and return it trimmed."""
    if not isinstance(value, str) or not value.strip():
        return None, f"Field '{field_name}' must be a non-empty string."
    return value.strip(), None


def validate_target_date(value: object) -> tuple[str | None, str | None]:
    """Verify that target_date is a real calendar date in YYYY-MM-DD format."""
    if not isinstance(value, str) or not DATE_PATTERN.match(value):
        return None, "Field 'target_date' must be a string in YYYY-MM-DD format."

    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return None, "Field 'target_date' is not a valid calendar date."

    return value, None


def validate_status(value: object) -> tuple[str | None, str | None]:
    """Verify that status is strictly one of the allowed status strings."""
    if not isinstance(value, str) or value not in VALID_STATUSES:
        allowed = ", ".join(f"'{s}'" for s in VALID_STATUSES)
        return None, f"Field 'status' must be one of: {allowed}."
    return value, None


def validate_course_fields(
    payload: dict, *, require_all: bool
) -> tuple[dict | None, str | None]:
    """Validate course fields for creation (require_all=True) or update (require_all=False)."""
    cleaned: dict = {}

    # For POST requests, make sure all required fields are present.
    if require_all:
        missing = [field for field in COURSE_FIELDS if field not in payload]
        if missing:
            return None, f"Missing required field(s): {', '.join(missing)}."

    # Validate each recognized field that is present in the payload.
    if "name" in payload:
        val, err = validate_non_empty_string(payload["name"], "name")
        if err:
            return None, err
        cleaned["name"] = val

    if "description" in payload:
        val, err = validate_non_empty_string(payload["description"], "description")
        if err:
            return None, err
        cleaned["description"] = val

    if "target_date" in payload:
        val, err = validate_target_date(payload["target_date"])
        if err:
            return None, err
        cleaned["target_date"] = val

    if "status" in payload:
        val, err = validate_status(payload["status"])
        if err:
            return None, err
        cleaned["status"] = val

    # For PUT requests, require at least one updatable field.
    if not require_all and not cleaned:
        allowed_fields = ", ".join(COURSE_FIELDS)
        return None, f"Provide at least one updatable field: {allowed_fields}."

    return cleaned, None


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------

@app.errorhandler(StorageError)
def handle_storage_error(exc: StorageError):
    """Return a clean 500 JSON response for file I/O or JSON parsing failures."""
    return jsonify({"error": str(exc)}), 500


@app.errorhandler(404)
def handle_not_found(_exc):
    """Return a clean 404 JSON response for unknown routes."""
    return jsonify({"error": "Endpoint not found."}), 404


@app.errorhandler(405)
def handle_method_not_allowed(_exc):
    """Return a clean 405 JSON response for unsupported HTTP methods."""
    return jsonify({"error": "Method not allowed for this endpoint."}), 405


@app.errorhandler(500)
def handle_internal_error(_exc):
    """Fallback 500 JSON error handler for unexpected server errors."""
    return jsonify({"error": "An unexpected internal server error occurred."}), 500


# ---------------------------------------------------------------------------
# REST API Routes
# ---------------------------------------------------------------------------

@app.route("/api/courses", methods=["POST"])
def create_course():
    """Create a new course and persist it to courses.json."""
    payload, err = parse_json_body()
    if err:
        return jsonify({"error": err}), 400

    cleaned, err = validate_course_fields(payload, require_all=True)
    if err:
        return jsonify({"error": err}), 400

    courses = load_courses()
    new_course = {
        "id": get_next_course_id(courses),
        "name": cleaned["name"],
        "description": cleaned["description"],
        "target_date": cleaned["target_date"],
        "status": cleaned["status"],
        "created_at": utc_now_iso(),
    }
    courses.append(new_course)
    save_courses(courses)

    return jsonify(new_course), 201


@app.route("/api/courses", methods=["GET"])
def list_courses():
    """Return all courses, with optional ?status= query filtering."""
    courses = load_courses()
    status_filter = request.args.get("status")

    if status_filter is not None:
        _, err = validate_status(status_filter)
        if err:
            return jsonify({"error": err}), 400
        courses = [course for course in courses if course.get("status") == status_filter]

    return jsonify(courses), 200


@app.route("/api/courses/stats", methods=["GET"])
def get_course_stats():
    """Return total course count and a breakdown of courses by status."""
    courses = load_courses()

    # Start every valid status at 0 so all three statuses are always returned.
    by_status = {status: 0 for status in VALID_STATUSES}
    for course in courses:
        status = course.get("status")
        if status in by_status:
            by_status[status] += 1

    return jsonify(
        {
            "total_courses": len(courses),
            "by_status": by_status,
        }
    ), 200


@app.route("/api/courses/<int:course_id>", methods=["GET"])
def get_course(course_id: int):
    """Return a single course by its integer ID."""
    courses = load_courses()
    course = next((item for item in courses if item.get("id") == course_id), None)

    if course is None:
        return jsonify({"error": f"Course with ID {course_id} not found."}), 404

    return jsonify(course), 200


@app.route("/api/courses/<int:course_id>", methods=["PUT"])
def update_course(course_id: int):
    """Update one or more fields on an existing course without changing id or created_at."""
    payload, err = parse_json_body()
    if err:
        return jsonify({"error": err}), 400

    courses = load_courses()
    course = next((item for item in courses if item.get("id") == course_id), None)

    if course is None:
        return jsonify({"error": f"Course with ID {course_id} not found."}), 404

    cleaned, err = validate_course_fields(payload, require_all=False)
    if err:
        return jsonify({"error": err}), 400

    # Apply only validated updatable fields; id and created_at remain untouched.
    course.update(cleaned)
    save_courses(courses)

    return jsonify(course), 200


@app.route("/api/courses/<int:course_id>", methods=["DELETE"])
def delete_course(course_id: int):
    """Delete a course by its integer ID."""
    courses = load_courses()
    index = next(
        (idx for idx, item in enumerate(courses) if item.get("id") == course_id),
        None,
    )

    if index is None:
        return jsonify({"error": f"Course with ID {course_id} not found."}), 404

    deleted_course = courses.pop(index)
    save_courses(courses)

    return jsonify(
        {
            "message": f"Course with ID {course_id} deleted successfully.",
            "deleted_course": deleted_course,
        }
    ), 200


# Initialize courses.json on startup when the module is loaded.
ensure_storage_file()


if __name__ == "__main__":
    ensure_storage_file()
    debug_mode = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="127.0.0.1", port=5000, debug=debug_mode)
