"""Offline regression tests for AutoFlow's parser, syntax checker and API handling.

No API keys or network requests are required.
"""
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from utils import generate_script, parse_subtasks, validate_code


class ValidateCodeTests(unittest.TestCase):
    def test_accepts_python_code(self):
        self.assertEqual(validate_code("print('hello')"), "print('hello')\n")

    def test_accepts_fenced_code(self):
        self.assertEqual(
            validate_code("```python\nprint('hello')\n```"),
            "print('hello')\n",
        )

    def test_rejects_invalid_syntax(self):
        with self.assertRaises(SyntaxError):
            validate_code("def broken(:")

    def test_rejects_unclosed_fence(self):
        with self.assertRaisesRegex(ValueError, "Unclosed"):
            validate_code("```python\nprint('hello')")

    def test_rejects_empty_text(self):
        with self.assertRaises(ValueError):
            validate_code("   ")


class ParseSubtasksTests(unittest.TestCase):
    def test_numbered_and_bulleted_items(self):
        items = "1. Read CSV\n2) Clean rows\n- Summarize\n* Save report"
        self.assertEqual(parse_subtasks(items), [
            "Read CSV", "Clean rows", "Summarize", "Save report"
        ])

    def test_rejects_no_tasks(self):
        with self.assertRaisesRegex(ValueError, "No subtasks"):
            parse_subtasks("No numbered or bulleted list here")


class GenerateScriptTests(unittest.TestCase):
    def test_requires_api_key(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            with self.assertRaisesRegex(ValueError, "OPENAI_API_KEY"):
                generate_script("Say hello")

    @patch("utils.OpenAI")
    def test_returns_model_code(self, mock_client):
        message = SimpleNamespace(content=" print('hello') ")
        response = SimpleNamespace(choices=[
            SimpleNamespace(finish_reason="stop", message=message)
        ])
        mock_client.return_value.chat.completions.create.return_value = response
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-not-real"}):
            result = generate_script("Say hello")
        self.assertEqual(result, "print('hello')")
        self.assertTrue(mock_client.called)

    @patch("utils.OpenAI")
    def test_rejects_truncated_completion(self, mock_client):
        message = SimpleNamespace(content="print('unfinished')")
        mock_client.return_value.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(finish_reason="length", message=message)]
        )
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-not-real"}):
            with self.assertRaisesRegex(ValueError, "truncated"):
                generate_script("Write code")

    @patch("utils.OpenAI")
    def test_rejects_empty_model_response(self, mock_client):
        message = SimpleNamespace(content=" ")
        mock_client.return_value.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(finish_reason="stop", message=message)]
        )
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-not-real"}):
            with self.assertRaisesRegex(ValueError, "empty"):
                generate_script("Write code")


if __name__ == "__main__":
    unittest.main()
