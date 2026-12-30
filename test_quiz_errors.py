import io
import unittest
import urllib.error
from unittest.mock import patch

from quiz import QuizError, generate_quiz


class QuizErrorTests(unittest.TestCase):
    def test_http_categories(self):
        cases = [(401, "", "authentication"), (404, "model_not_found", "model_access"),
                 (429, "insufficient_quota", "quota"), (429, "rate_limit_exceeded", "rate_limit"),
                 (500, "", "service")]
        for status, code, expected in cases:
            with self.subTest(status=status, code=code):
                body = ('{"error":{"code":"' + code + '"}}').encode()
                error = urllib.error.HTTPError("https://api.openai.com", status, "", {}, io.BytesIO(body))
                with patch("urllib.request.urlopen", side_effect=error):
                    with self.assertRaisesRegex(QuizError, expected):
                        generate_quiz("Notes", "English", "test")

    def test_connection_error(self):
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
            with self.assertRaisesRegex(QuizError, "connection"):
                generate_quiz("Notes", "English", "test")


if __name__ == "__main__":
    unittest.main()
