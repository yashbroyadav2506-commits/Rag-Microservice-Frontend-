import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core import auth
from app.main import app


class APIAuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = auth.AUTH_DB_PATH
        auth.AUTH_DB_PATH = Path(self.temporary_directory.name) / "users.db"
        self.environment_patch = patch.dict(
            os.environ, {"JWT_SECRET_KEY": "integration-test-secret".ljust(48, "x")}
        )
        self.environment_patch.start()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        auth.AUTH_DB_PATH = self.database_path
        self.environment_patch.stop()
        self.temporary_directory.cleanup()

    def create_account(self):
        response = self.client.post(
            "/register",
            json={"username": "tester", "password": "password-123"},
        )
        self.assertEqual(response.status_code, 201, response.text)
        user = auth.authenticate_user("tester", "password-123")
        self.assertIsNotNone(user)
        return user, {"Authorization": f"Bearer {response.json()['access_token']}"}

    def test_login_alias_returns_access_token(self):
        self.create_account()
        response = self.client.post(
            "/login",
            json={"username": "tester", "password": "password-123"},
        )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["access_token"])

    def test_protected_routes_require_authentication(self):
        response = self.client.post("/query", json={"question": "hello"})
        self.assertEqual(response.status_code, 401)
        repo_response = self.client.post(
            "/ingest_repo",
            json={"repo_url": "https://github.com/example/project"},
        )
        self.assertEqual(repo_response.status_code, 401)

    def test_ingestion_accepts_supported_types_and_uses_authenticated_owner(self):
        user, headers = self.create_account()
        unsupported = self.client.post(
            "/ingest", headers=headers, files={"file": ("notes.exe", b"no")}
        )
        self.assertEqual(unsupported.status_code, 400)

        with patch(
            "app.api.endpoints.process_document",
            side_effect=ValueError("The uploaded document does not contain any text to index."),
        ):
            empty_document = self.client.post(
                "/ingest", headers=headers, files={"file": ("empty.txt", b"")}
            )
        self.assertEqual(empty_document.status_code, 400)

        with patch("app.api.endpoints.process_document", return_value=2) as process:
            response = self.client.post(
                "/ingest", headers=headers, files={"file": ("notes.txt", b"hello")}
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["chunks"], 2)
        self.assertEqual(process.call_args.args[1], user["id"])
        self.assertFalse(Path(process.call_args.args[0]).exists())

    def test_query_is_scoped_to_authenticated_owner(self):
        user, headers = self.create_account()
        with patch(
            "app.api.endpoints.get_answer",
            return_value={"answer": "scoped", "sources": []},
        ) as get_answer:
            response = self.client.post(
                "/query", headers=headers, json={"question": "hello"}
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), {"answer": "scoped", "sources": []})
        self.assertEqual(get_answer.call_args.args, ("hello", user["id"]))

    def test_repo_ingestion_is_queued_for_authenticated_owner(self):
        user, headers = self.create_account()
        repo_url = "https://github.com/example/project"
        with patch("app.api.endpoints.process_github_repo") as process_repo:
            response = self.client.post(
                "/ingest_repo",
                headers=headers,
                json={"repo_url": repo_url},
            )

        self.assertEqual(response.status_code, 202, response.text)
        self.assertEqual(
            response.json(),
            {"message": "Repository indexing started."},
        )
        process_repo.assert_called_once_with(repo_url, user["id"])

    def test_repo_ingestion_validates_repository_url_string(self):
        _, headers = self.create_account()
        response = self.client.post(
            "/ingest_repo",
            headers=headers,
            json={"repo_url": ""},
        )
        self.assertEqual(response.status_code, 422)

    def test_claim_verification_routes_are_removed(self):
        verify_response = self.client.post("/verify", json={"claim": "The claim"})
        followup_response = self.client.post("/followup", json={"question": "Why?"})
        self.assertEqual(verify_response.status_code, 404)
        self.assertEqual(followup_response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
