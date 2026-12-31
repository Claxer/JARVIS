from __future__ import annotations

from urllib.parse import urlparse

import requests

from ai.providers.base_provider import (
    AIProviderError,
    BaseProvider,
    ProviderConfigurationError,
    ProviderConnectionError,
    ProviderResponseError,
)
from config.settings import AppSettings


class OllamaProvider(BaseProvider):
    """Connects JARVIS to a locally running Ollama server."""

    def __init__(self, settings: AppSettings) -> None:
        self.base_url = settings.ollama_base_url.strip().rstrip("/")
        self.model = settings.ollama_model.strip()
        self.timeout = settings.request_timeout

    def generate(self, messages: list[dict[str, str]]) -> str:
        if not self.base_url:
            raise ProviderConfigurationError(
                "Configure the Ollama server URL in JARVIS Settings."
            )

        if not self.model:
            raise ProviderConfigurationError(
                "Configure an Ollama model in JARVIS Settings."
            )

        if not messages:
            raise ProviderConfigurationError(
                "Cannot generate a response from an empty conversation."
            )

        parsed_url = urlparse(self.base_url)

        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            raise ProviderConfigurationError(
                "The Ollama server URL is invalid. "
                "Use a URL such as http://localhost:11434."
            )

        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                },
                timeout=self.timeout,
            )

        except requests.Timeout as error:
            raise ProviderConnectionError(
                "Ollama did not respond before the request timed out. "
                "The model may be loading or the server may be busy."
            ) from error

        except requests.ConnectionError as error:
            raise ProviderConnectionError(
                "Cannot reach Ollama. Start the Ollama application "
                "and confirm its local server is running."
            ) from error

        except requests.RequestException as error:
            raise ProviderConnectionError(
                f"An error occurred while communicating with Ollama: {error}"
            ) from error

        if response.status_code >= 400:
            raise AIProviderError(
                f"Ollama request failed ({response.status_code}): "
                f"{response.text[:300]}"
            )

        try:
            data = response.json()
            message = data.get("message", {})
            content = message.get("content", "")

            if not isinstance(content, str) or not content.strip():
                raise ProviderResponseError(
                    "Ollama returned an empty response. "
                    "Check that the selected model is installed and available."
                )

            return content.strip()

        except (ValueError, AttributeError, TypeError, KeyError) as error:
            raise ProviderResponseError(
                "Ollama returned an unexpected response format."
            ) from error

    def status(self) -> str:
        if not self.base_url:
            return "Ollama · server URL required"

        if not self.model:
            return "Ollama · model not configured"

        return f"Ollama · {self.model}"
