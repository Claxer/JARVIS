from __future__ import annotations

import requests

from ai.providers.base_provider import (
    AIProviderError,
    BaseProvider,
    ProviderConfigurationError,
    ProviderConnectionError,
    ProviderResponseError,
)
from config.settings import AppSettings


class OpenAIProvider(BaseProvider):
    """Connects JARVIS to the OpenAI Chat Completions API."""

    def __init__(self, settings: AppSettings) -> None:
        self.api_key = settings.openai_api_key.strip()
        self.model = settings.openai_model.strip()
        self.timeout = settings.request_timeout
        self.endpoint = "https://api.openai.com/v1/chat/completions"

    def generate(self, messages: list[dict[str, str]]) -> str:
        if not self.api_key:
            raise ProviderConfigurationError(
                "OpenAI is selected, but OPENAI_API_KEY is not configured. "
                "Add your API key to the local .env file."
            )

        if not self.model:
            raise ProviderConfigurationError(
                "The OpenAI model name cannot be empty. "
                "Configure OPENAI_MODEL in your .env file."
            )

        if not messages:
            raise ProviderConfigurationError(
                "Cannot generate a response from an empty conversation."
            )

        try:
            response = requests.post(
                self.endpoint,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": 0.7,
                },
                timeout=self.timeout,
            )

        except requests.Timeout as error:
            raise ProviderConnectionError(
                "OpenAI did not respond before the request timed out. "
                "Check your connection or increase the request timeout."
            ) from error

        except requests.ConnectionError as error:
            raise ProviderConnectionError(
                "Could not connect to OpenAI. Check your internet connection."
            ) from error

        except requests.RequestException as error:
            raise ProviderConnectionError(
                f"An error occurred while communicating with OpenAI: {error}"
            ) from error

        if response.status_code >= 400:
            try:
                error_data = response.json()
                detail = error_data.get("error", {}).get(
                    "message",
                    "No additional information was provided.",
                )
            except (ValueError, AttributeError):
                detail = response.text[:300] or "No additional information was provided."

            raise AIProviderError(
                f"OpenAI request failed ({response.status_code}): {detail}"
            )

        try:
            data = response.json()
            choices = data.get("choices")

            if not isinstance(choices, list) or not choices:
                raise ProviderResponseError(
                    "OpenAI returned a response without any choices."
                )

            message = choices[0].get("message", {})
            content = message.get("content")

            if not isinstance(content, str) or not content.strip():
                raise ProviderResponseError(
                    "OpenAI returned an empty or invalid response."
                )

            return content.strip()

        except (ValueError, AttributeError, TypeError, KeyError) as error:
            raise ProviderResponseError(
                "OpenAI returned an unexpected response format."
            ) from error

    def status(self) -> str:
        if not self.api_key:
            return "OpenAI · API key required"

        if not self.model:
            return "OpenAI · model not configured"

        return f"OpenAI · {self.model}"
