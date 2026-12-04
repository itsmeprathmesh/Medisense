"""Foundation tests for the health endpoint."""

import asyncio
import unittest

from app.main import health


class HealthEndpointTests(unittest.TestCase):
    def test_health_response_is_stable_and_marks_prototype(self) -> None:
        response = asyncio.run(health())

        self.assertEqual(response.status, "ok")
        self.assertEqual(response.service, "medisense-api")
        self.assertTrue(response.prototype)


if __name__ == "__main__":
    unittest.main()
