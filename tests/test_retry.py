import unittest
from unittest.mock import Mock, patch

from google.genai.errors import APIError
from app.core.retry import invoke_with_retry


def provider_error(code):
    return APIError(
        code,
        {"error": {"message": "Simulated provider error"}}
    )


class TestProviderRetry(unittest.TestCase):

    @patch("app.core.retry.time.sleep")
    def test_success_without_retry(self, sleep):
        model = Mock()
        model.invoke.return_value = "Success"

        result = invoke_with_retry(model, "Question")

        self.assertEqual(result, "Success")
        self.assertEqual(model.invoke.call_count, 1)
        sleep.assert_not_called()

    @patch("app.core.retry.time.sleep")
    def test_recovers_from_503(self, sleep):
        model = Mock()
        model.invoke.side_effect = [
            provider_error(503),
            "Recovered",
        ]

        result = invoke_with_retry(model, "Question")

        self.assertEqual(result, "Recovered")
        self.assertEqual(model.invoke.call_count, 2)
        self.assertEqual(sleep.call_count, 1)

    @patch("app.core.retry.time.sleep")
    def test_retries_exhausted(self, sleep):
        model = Mock()
        model.invoke.side_effect = provider_error(503)

        with self.assertRaises(APIError):
            invoke_with_retry(model, "Question")

        self.assertEqual(model.invoke.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    @patch("app.core.retry.time.sleep")
    def test_invalid_request_not_retried(self, sleep):
        model = Mock()
        model.invoke.side_effect = provider_error(400)

        with self.assertRaises(APIError):
            invoke_with_retry(model, "Question")

        self.assertEqual(model.invoke.call_count, 1)
        sleep.assert_not_called()

    @patch("app.core.retry.time.sleep")
    def test_quota_error_not_retried(self, sleep):
        model = Mock()
        model.invoke.side_effect = provider_error(429)

        with self.assertRaises(APIError):
            invoke_with_retry(model, "Question")

        self.assertEqual(model.invoke.call_count, 1)
        sleep.assert_not_called()

    @patch("app.core.retry.time.sleep")
    @patch("app.core.retry.random.uniform", return_value=0)
    def test_exponential_backoff(self, jitter, sleep):
        model = Mock()
        model.invoke.side_effect = [
            provider_error(503),
            provider_error(503),
            "Recovered",
        ]

        invoke_with_retry(model, "Question")

        delays = [
            call.args[0]
            for call in sleep.call_args_list
        ]

        self.assertEqual(delays, [2.0, 4.0])


if __name__ == "__main__":
    unittest.main()