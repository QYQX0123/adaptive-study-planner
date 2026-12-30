import io
import json
import unittest
from unittest.mock import patch

from quiz import DEFAULT_MODELS, QuizError, generate_quiz, make_request


class ProviderTests(unittest.TestCase):
    def test_provider_responses(self):
        questions = [{"question": f"Q{n}", "options": ["A", "B", "C", "D"],
                      "answer": 0, "explanation": "A"} for n in range(3)]
        content = json.dumps({"questions": questions})
        responses = {
            "openai": {"output": [{"content": [{"type": "output_text", "text": content}]}]},
            "deepseek": {"choices": [{"message": {"content": content}}]},
            "ollama": {"message": {"content": content}},
            "gemini": {"candidates": [{"content": {"parts": [{"text": content}]}}]},
        }
        for provider, result in responses.items():
            with self.subTest(provider=provider):
                stream = io.BytesIO(json.dumps(result).encode())
                with patch("urllib.request.urlopen", return_value=stream) as call:
                    actual = generate_quiz("Notes", "English", "test-key", DEFAULT_MODELS[provider], provider)
                self.assertEqual(actual, questions)
                request = call.call_args.args[0]
                if provider == "ollama":
                    self.assertNotIn("test-key", str(request.header_items()))
                    self.assertEqual(request.full_url, "http://localhost:11434/api/chat")

    def test_missing_key_and_cloud_model(self):
        with self.assertRaisesRegex(QuizError, "missing_input"):
            generate_quiz("Notes", "English", "", "deepseek-flash", "deepseek")
        with self.assertRaisesRegex(QuizError, "local_model"):
            generate_quiz("Notes", "English", "", "example:cloud", "ollama")


if __name__ == "__main__":
    unittest.main()
