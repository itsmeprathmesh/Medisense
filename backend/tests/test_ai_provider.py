"""OpenAI adapter contract tests with a local fake HTTP response."""

import json
import unittest
from unittest.mock import patch

from app.services.ai_provider import AIProviderError, OpenAIResponsesProvider


class FakeHTTPResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class OpenAIAdapterTests(unittest.TestCase):
    def test_sends_strict_schema_backend_request_and_parses_output(self):
        response = {"status": "completed", "output_text": json.dumps({
            "explanation": "The reference lists these as warning signs.",
            "source_ids": ["source-1"],
        })}
        with patch("app.services.ai_provider.urlopen", return_value=FakeHTTPResponse(response)) as send:
            provider = OpenAIResponsesProvider("synthetic-key", "synthetic-model")
            result = provider.explain(user_report={"description": "sample"}, sources=[{"id": "source-1"}])
        self.assertEqual(result["source_ids"], ["source-1"])
        request = send.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.full_url, "https://api.openai.com/v1/responses")
        self.assertEqual(payload["store"], False)
        self.assertEqual(payload["text"]["format"]["strict"], True)
        self.assertFalse(payload["text"]["format"]["schema"]["additionalProperties"])

    def test_rejects_unprovided_source_ids(self):
        response = {"status": "completed", "output_text": json.dumps({
            "explanation": "A source-grounded sentence.", "source_ids": ["invented-source"],
        })}
        with patch("app.services.ai_provider.urlopen", return_value=FakeHTTPResponse(response)):
            with self.assertRaises(AIProviderError):
                OpenAIResponsesProvider("synthetic-key", "synthetic-model").explain(
                    user_report={}, sources=[{"id": "source-1"}]
                )

    def test_refused_or_incomplete_generation_is_not_used(self):
        with patch("app.services.ai_provider.urlopen", return_value=FakeHTTPResponse({"status": "incomplete"})):
            with self.assertRaises(AIProviderError):
                OpenAIResponsesProvider("synthetic-key", "synthetic-model").explain(
                    user_report={}, sources=[{"id": "source-1"}]
                )


if __name__ == "__main__":
    unittest.main()
