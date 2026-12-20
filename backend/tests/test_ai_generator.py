import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import httpx
from fastapi import HTTPException
from google.genai._gaos.lib.compat_errors import NotFoundError
from httpx import ConnectError

from app.services.ai_generator import AI_UNAVAILABLE_DETAIL, generate_quiz_questions


class AiGeneratorTests(unittest.TestCase):
    def test_interactions_api_uses_stateless_structured_output(self) -> None:
        questions = [
            {
                "question_text": f"Generated question {index + 1}?",
                "options": [f"option-{index}-{choice}" for choice in range(4)],
                "correct_option_index": 1,
                "explanation": "A short explanation.",
                "topic": "Numbers",
            }
            for index in range(10)
        ]
        client = Mock()
        client.interactions.create.return_value = SimpleNamespace(
            output_text=json.dumps({"questions": questions})
        )

        with (
            patch("app.core.config.settings.gemini_api_key", "test-api-key"),
            patch("app.core.config.settings.gemini_model", "gemini-test-model"),
            patch("google.genai.Client", return_value=client) as client_factory,
        ):
            result = generate_quiz_questions(5, "Mathematics", 10)

        self.assertEqual(len(result), 10)
        self.assertEqual(result[0]["correct_option_index"], 1)
        client_factory.assert_called_once()
        call = client.interactions.create.call_args.kwargs
        self.assertEqual(call["model"], "gemini-test-model")
        self.assertFalse(call["store"])
        self.assertEqual(call["response_format"]["mime_type"], "application/json")
        question_schema = call["response_format"]["schema"]["$defs"]["GeneratedQuestion"]
        self.assertEqual(question_schema["properties"]["options"]["minItems"], 4)
        self.assertEqual(question_schema["properties"]["options"]["maxItems"], 4)
        client.close.assert_called_once()

    def test_missing_api_key_returns_clear_service_unavailable(self) -> None:
        with patch("app.core.config.settings.gemini_api_key", None):
            with self.assertRaises(HTTPException) as raised:
                generate_quiz_questions(5, "Mathematics", 10)

        self.assertEqual(raised.exception.status_code, 503)
        self.assertEqual(raised.exception.detail, AI_UNAVAILABLE_DETAIL)

    def test_provider_connection_error_returns_service_unavailable(self) -> None:
        client = Mock()
        client.interactions.create.side_effect = ConnectError("provider offline")
        with (
            patch("app.core.config.settings.gemini_api_key", "test-api-key"),
            patch("google.genai.Client", return_value=client),
        ):
            with self.assertRaises(HTTPException) as raised:
                generate_quiz_questions(5, "Mathematics", 10)

        self.assertEqual(raised.exception.status_code, 503)
        self.assertEqual(raised.exception.detail, AI_UNAVAILABLE_DETAIL)
        client.close.assert_called_once()

    def test_interactions_model_not_found_returns_actionable_service_error(self) -> None:
        request = httpx.Request("POST", "https://example.invalid/interactions")
        response = httpx.Response(404, request=request)
        client = Mock()
        client.interactions.create.side_effect = NotFoundError(
            "model not found",
            response=response,
            body={"error": "not found"},
        )
        with (
            patch("app.core.config.settings.gemini_api_key", "test-api-key"),
            patch("google.genai.Client", return_value=client),
            self.assertLogs("app.services.ai_generator", level="WARNING") as logs,
        ):
            with self.assertRaises(HTTPException) as raised:
                generate_quiz_questions(5, "Mathematics", 10)

        self.assertEqual(raised.exception.status_code, 503)
        self.assertIn("GEMINI_MODEL", raised.exception.detail)
        self.assertIn("NotFoundError", logs.output[0])
        self.assertIn("status_code=404", logs.output[0])
        client.close.assert_called_once()

    def test_quiz_generator_rejects_fewer_than_ten_questions(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            generate_quiz_questions(5, "Mathematics", 9)

        self.assertEqual(raised.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
