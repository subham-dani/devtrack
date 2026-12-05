import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import TestCase

from . import views


class DevTrackApiTests(TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        root = Path(self.tempdir.name)
        self.reporters_file = root / "reporters.json"
        self.issues_file = root / "issues.json"
        self.reporters_file.write_text("[]", encoding="utf-8")
        self.issues_file.write_text("[]", encoding="utf-8")
        self.file_patches = [
            patch.object(views, "REPORTERS_FILE", self.reporters_file),
            patch.object(views, "ISSUES_FILE", self.issues_file),
        ]
        for active_patch in self.file_patches:
            active_patch.start()
            self.addCleanup(active_patch.stop)
        self.addCleanup(self.tempdir.cleanup)

    def post_json(self, url, data):
        return self.client.post(url, data=json.dumps(data), content_type="application/json")

    def create_reporter(self):
        return self.post_json("/api/reporters/", {
            "id": 1,
            "name": "Ada Lovelace",
            "email": "ada@example.com",
            "team": "backend",
        })

    def test_create_and_list_reporter(self):
        response = self.create_reporter()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.client.get("/api/reporters/").json()[0]["name"], "Ada Lovelace")

    def test_reject_invalid_reporter(self):
        response = self.post_json("/api/reporters/", {
            "id": 1, "name": "", "email": "bad", "team": "backend"
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"error": "Name cannot be empty"})

    def test_create_critical_issue_and_filter(self):
        self.assertEqual(self.create_reporter().status_code, 201)
        response = self.post_json("/api/issues/", {
            "id": 1,
            "title": "Login button not working on mobile",
            "description": "Users on iOS 17 cannot tap the login button",
            "status": "open",
            "priority": "critical",
            "reporter_id": 1,
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["message"], "[URGENT] Login button not working on mobile — needs immediate attention")
        self.assertEqual(len(self.client.get("/api/issues/?status=open").json()), 1)

    def test_issue_requires_existing_reporter(self):
        response = self.post_json("/api/issues/", {
            "id": 1, "title": "Example", "description": "", "status": "open",
            "priority": "medium", "reporter_id": 99,
        })
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"error": "Reporter not found"})

    def test_issue_by_missing_id_returns_404(self):
        response = self.client.get("/api/issues/?id=123")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"error": "Issue not found"})
