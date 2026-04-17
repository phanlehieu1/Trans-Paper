import os
import logging
from typing import Optional
from openai import OpenAI

# Configure basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class Translator:
    """
    Translator module for translating English text to Vietnamese using the Anthropic API
    (or OpenAI compatible proxy).
    """

    DEFAULT_BASE_URL = "http://localhost:20128/v1"
    DEFAULT_MODEL = "minimax-m2.5"

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize the translator.

        Args:
            api_key: The API key (if not provided, will try to use OPENAI_API_KEY environment variable, or a dummy one)
            base_url: The API base URL (defaults to http://localhost:20128/v1)
            model: The model to use (defaults to minimax-m2.5)
        """
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "dummy-key-for-local-proxy")
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL", self.DEFAULT_BASE_URL)
        self.model = model or os.environ.get("TRANSLATOR_MODEL", self.DEFAULT_MODEL)

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )

    def _get_system_prompt(self) -> str:
        """
        Get the system prompt for translation, emphasizing the preservation of LaTeX placeholders.
        """
        return (
            "You are a professional translator specializing in translating scientific academic papers "
            "from English to Vietnamese. Your task is to accurately translate the provided text "
            "while strictly adhering to the following rules:\n\n"
            "1. PRESERVE ALL PLACEHOLDERS EXACTLY AS THEY ARE: The text contains LaTeX placeholders "
            "such as [[MATH_1]], [[MATH_2]], [[CMD_1]], [[CITE_1]], etc. You MUST NOT translate, modify, "
            "or drop any of these placeholders. They must appear in the final translated text in the exact "
            "same format and structural position.\n"
            "2. Ensure the translation sounds natural in Vietnamese, using standard academic terminology.\n"
            "3. Do not add any additional explanations or conversational filler. Output ONLY the translated text."
        )

    def translate(self, text: str) -> str:
        """
        Translate English text to Vietnamese.

        Args:
            text: The English text containing placeholders to translate.

        Returns:
            The translated Vietnamese text with placeholders preserved.
        """
        if not text.strip():
            return ""

        logger.debug(f"Translating text (length {len(text)})")

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": text}
                ],
                temperature=0.3, # Low temperature for accurate, consistent translation
            )

            translated_text = response.choices[0].message.content
            return translated_text.strip()

        except Exception as e:
            logger.error(f"Translation failed: {str(e)}")
            raise Exception(f"Failed to translate text: {str(e)}")
