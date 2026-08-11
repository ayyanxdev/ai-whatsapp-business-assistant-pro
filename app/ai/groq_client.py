"""
Groq AI Client
AI WhatsApp Business Assistant Pro
"""

import logging
import os
from typing import Optional

from groq import Groq
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class GroqClient:
    """
    Central Groq API client.

    Reads configuration directly from environment variables,
    so this module does not depend on a missing settings.py file.
    """

    def __init__(self) -> None:
        self.api_key: Optional[str] = os.getenv("GROQ_API_KEY")

        self.model: str = os.getenv(
            "GROQ_MODEL",
            "llama-3.3-70b-versatile",
        )

        self.client: Optional[Groq] = None

        if self.api_key:
            try:
                self.client = Groq(
                    api_key=self.api_key
                )

                logger.info(
                    "Groq client initialized successfully."
                )

            except Exception as exc:
                logger.exception(
                    "Failed to initialize Groq client: %s",
                    exc,
                )

                self.client = None

        else:
            logger.warning(
                "GROQ_API_KEY not found. "
                "Groq AI is running in fallback mode."
            )

    # ========================================================
    # STATUS
    # ========================================================

    def is_available(self) -> bool:
        """
        Check whether Groq is configured and available.
        """

        return self.client is not None

    # ========================================================
    # CHAT COMPLETION
    # ========================================================

    def generate_response(
        self,
        messages: list[dict],
        temperature: float = 0.3,
        max_tokens: int = 500,
    ) -> str:
        """
        Send conversation messages to Groq and return
        the generated assistant response.
        """

        if not self.client:

            return (
                "Thanks for your message! "
                "Our AI assistant is currently being configured. "
                "Please try again shortly."
            )

        try:

            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            if not response.choices:

                logger.warning(
                    "Groq returned no choices."
                )

                return (
                    "I'm sorry, I couldn't generate a response "
                    "right now."
                )

            content = response.choices[0].message.content

            if not content:

                logger.warning(
                    "Groq returned an empty response."
                )

                return (
                    "I'm sorry, I couldn't generate a response "
                    "right now."
                )

            return content.strip()

        except Exception as exc:

            logger.exception(
                "Groq API request failed: %s",
                exc,
            )

            return (
                "I'm sorry, I'm having trouble processing "
                "your request right now. Please try again "
                "in a moment."
            )


# ============================================================
# GLOBAL CLIENT
# ============================================================

groq_client = GroqClient()


# ============================================================
# CONVENIENCE FUNCTION
# ============================================================

def generate_ai_response(
    messages: list[dict],
    temperature: float = 0.3,
    max_tokens: int = 500,
) -> str:
    """
    Convenience function for the conversation service.
    """

    return groq_client.generate_response(
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )


# ============================================================
# SIMPLE TEST
# ============================================================

if __name__ == "__main__":

    print(
        "GROQ CLIENT IMPORTED SUCCESSFULLY"
    )

    print(
        "AVAILABLE =",
        groq_client.is_available()
    )

    print(
        "MODEL =",
        groq_client.model
    )