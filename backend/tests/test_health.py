"""Foundation tests for the health endpoint."""

import asyncio
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from app import db
from app.main import health


class HealthEndpointTests(unittest.TestCase):
    def test_health_response_is_stable_and_marks_prototype(self) -> None:
        response = asyncio.run(health())

        self.assertEqual(response.status, "ok")
        self.assertEqual(response.service, "medisense-api")
        self.assertTrue(response.prototype)

    def test_vercel_default_database_uses_writable_tmp(self) -> None:
        with patch.dict(os.environ, {"VERCEL": "1"}, clear=True):
            self.assertEqual(db.database_path(), Path("/tmp/medisense.sqlite3"))

    def test_explicit_database_path_overrides_vercel_tmp_default(self) -> None:
        custom_path = Path(__file__).resolve().parent / "custom.sqlite3"
        with patch.dict(os.environ, {"VERCEL": "1", "MEDISENSE_DB_PATH": str(custom_path)}, clear=True):
            self.assertEqual(
                db.database_path(),
                custom_path,
            )

    def test_relative_local_database_path_uses_vercel_tmp(self) -> None:
        with patch.dict(os.environ, {"VERCEL_ENV": "production", "MEDISENSE_DB_PATH": "backend/data/medisense.sqlite3"}, clear=True):
            self.assertEqual(db.database_path(), Path("/tmp/medisense.sqlite3"))


if __name__ == "__main__":
    unittest.main()
