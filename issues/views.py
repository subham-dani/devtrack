import json
import os
import tempfile
import threading
from pathlib import Path

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import CriticalIssue, Issue, LowPriorityIssue, Reporter

REPORTERS_FILE = Path(settings.BASE_DIR) / "reporters.json"
ISSUES_FILE = Path(settings.BASE_DIR) / "issues.json"
_FILE_LOCK = threading.Lock()


def _read_records(path):
    try:
        with open(path, "r", encoding="utf-8") as file:
            records = json.load(file)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        raise ValueError(f"Storage file {Path(path).name} contains invalid JSON")
    if not isinstance(records, list):
        raise ValueError(f"Storage file {Path(path).name} must contain a JSON list")
    return records


def _write_records(path, records):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_path = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(records, file, indent=2, ensure_ascii=False)
            file.write("\n")
        os.replace(temp_path, path)
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def _json_body(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("Request body must be valid JSON")
    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object")
    return data


def _required(data, key):
    if key not in data:
        raise ValueError(f"Missing required field: {key}")
    return data[key]


def _integer(value, field):
    if isinstance(value, bool):
        raise ValueError(f"{field} must be an integer")
    try:
        converted = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be an integer")
    if isinstance(value, float) and not value.is_integer():
        raise ValueError(f"{field} must be an integer")
    return converted


def _error(message, status):
    return JsonResponse({"error": message}, status=status)


def _read_error(exc):
    return _error(str(exc), 500)


@csrf_exempt
def reporters(request):
    if request.method == "GET":
        try:
            records = _read_records(REPORTERS_FILE)
        except ValueError as exc:
            return _read_error(exc)
        reporter_id = request.GET.get("id")
        if reporter_id is not None:
            try:
                reporter_id = _integer(reporter_id, "id")
            except ValueError as exc:
                return _error(str(exc), 400)
            for reporter in records:
                if reporter.get("id") == reporter_id:
                    return JsonResponse(reporter, status=200)
            return _error("Reporter not found", 404)
        return JsonResponse(records, safe=False, status=200)

    if request.method == "POST":
        try:
            data = _json_body(request)
            reporter = Reporter(
                id=_integer(_required(data, "id"), "id"),
                name=_required(data, "name"),
                email=_required(data, "email"),
                team=_required(data, "team"),
            )
            reporter.validate()
        except ValueError as exc:
            return _error(str(exc), 400)
        with _FILE_LOCK:
            try:
                records = _read_records(REPORTERS_FILE)
                if any(record.get("id") == reporter.id for record in records):
                    return _error("Reporter with this ID already exists", 409)
                records.append(reporter.to_dict())
                _write_records(REPORTERS_FILE, records)
            except ValueError as exc:
                return _read_error(exc)
        return JsonResponse(reporter.to_dict(), status=201)

    response = _error("Method not allowed", 405)
    response["Allow"] = "GET, POST"
    return response


@csrf_exempt
def issues(request):
    if request.method == "GET":
        try:
            records = _read_records(ISSUES_FILE)
        except ValueError as exc:
            return _read_error(exc)
        issue_id = request.GET.get("id")
        if issue_id is not None:
            try:
                issue_id = _integer(issue_id, "id")
            except ValueError as exc:
                return _error(str(exc), 400)
            for issue in records:
                if issue.get("id") == issue_id:
                    return JsonResponse(issue, status=200)
            return _error("Issue not found", 404)
        status = request.GET.get("status")
        if status is not None:
            if status not in Issue.STATUSES:
                return _error("Status must be one of: open, in_progress, resolved, closed", 400)
            records = [issue for issue in records if issue.get("status") == status]
        return JsonResponse(records, safe=False, status=200)

    if request.method == "POST":
        try:
            data = _json_body(request)
            priority = _required(data, "priority")
            issue_class = {
                "critical": CriticalIssue,
                "low": LowPriorityIssue,
            }.get(priority, Issue)
            issue = issue_class(
                id=_integer(_required(data, "id"), "id"),
                title=_required(data, "title"),
                description=data.get("description", ""),
                status=_required(data, "status"),
                priority=priority,
                reporter_id=_integer(_required(data, "reporter_id"), "reporter_id"),
            )
            issue.validate()
        except ValueError as exc:
            return _error(str(exc), 400)
        with _FILE_LOCK:
            try:
                reporter_records = _read_records(REPORTERS_FILE)
                if not any(record.get("id") == issue.reporter_id for record in reporter_records):
                    return _error("Reporter not found", 404)
                records = _read_records(ISSUES_FILE)
                if any(record.get("id") == issue.id for record in records):
                    return _error("Issue with this ID already exists", 409)
                response_data = issue.to_dict()
                response_data["message"] = issue.describe()
                records.append(response_data)
                _write_records(ISSUES_FILE, records)
            except ValueError as exc:
                return _read_error(exc)
        return JsonResponse(response_data, status=201)

    response = _error("Method not allowed", 405)
    response["Allow"] = "GET, POST"
    return response
