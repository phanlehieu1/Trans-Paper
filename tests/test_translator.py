import unittest
from unittest.mock import patch, MagicMock
from src.translator import Translator

class TestTranslator(unittest.TestCase):
    def setUp(self):
        # Configure the translator with dummy values to ensure we don't hit the real API in tests
        self.api_key = "test-key"
        self.base_url = "http://localhost:20128/v1"
        self.model = "minimax-m2.5"
        self.translator = Translator(api_key=self.api_key, base_url=self.base_url, model=self.model)

    def test_translator_initialization(self):
        self.assertEqual(self.translator.api_key, self.api_key)
        self.assertEqual(self.translator.base_url, self.base_url)
        self.assertEqual(self.translator.model, self.model)
        self.assertIsNotNone(self.translator.client)

    @patch('src.translator.OpenAI')
    def test_translate_empty_text(self, MockOpenAI):
        # Empty string should return empty string without calling the API
        result = self.translator.translate("   ")
        self.assertEqual(result, "")

        # We can test the actual mock to ensure it wasn't called if we patched it directly in the class,
        # but here we're relying on the logic inside `translate` that checks `not text.strip()`

    @patch('src.translator.OpenAI')
    def test_translate_success(self, MockOpenAI):
        # Mocking the client
        mock_client = MagicMock()
        self.translator.client = mock_client

        # Mocking the response structure
        mock_response = MagicMock()
        mock_choice = MagicMock()
        mock_choice.message.content = "Đây là bản dịch tiếng Việt với [[MATH_1]] và [[CMD_1]]."
        mock_response.choices = [mock_choice]

        mock_client.chat.completions.create.return_value = mock_response

        # Test data
        input_text = "This is an English translation with [[MATH_1]] and [[CMD_1]]."

        # Call translate
        result = self.translator.translate(input_text)

        # Assertions
        self.assertEqual(result, "Đây là bản dịch tiếng Việt với [[MATH_1]] và [[CMD_1]].")

        # Check if API was called correctly
        mock_client.chat.completions.create.assert_called_once()

        # Verify the arguments passed to the API
        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        self.assertEqual(call_kwargs['model'], self.model)
        self.assertEqual(call_kwargs['temperature'], 0.3)

        # Verify the messages structure and system prompt content
        messages = call_kwargs['messages']
        self.assertEqual(len(messages), 2)

        # System message assertions
        system_message = messages[0]
        self.assertEqual(system_message['role'], "system")
        self.assertIn("You are a professional translator", system_message['content'])
        self.assertIn("PRESERVE ALL PLACEHOLDERS EXACTLY AS THEY ARE", system_message['content'])
        self.assertIn("[[MATH_1]]", system_message['content'])

        # User message assertions
        user_message = messages[1]
        self.assertEqual(user_message['role'], "user")
        self.assertEqual(user_message['content'], input_text)

    @patch('src.translator.OpenAI')
    def test_translate_failure(self, MockOpenAI):
        # Mocking the client to raise an exception
        mock_client = MagicMock()
        self.translator.client = mock_client
        mock_client.chat.completions.create.side_effect = Exception("API Error")

        input_text = "Translate this."

        with self.assertRaises(Exception) as context:
            self.translator.translate(input_text)

        self.assertIn("Failed to translate text: API Error", str(context.exception))

if __name__ == "__main__":
    unittest.main()
