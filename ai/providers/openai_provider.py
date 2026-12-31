from __future__ import annotations

import requests

from ai.providers.base_provider import BaseProvider, ProviderConfigurationError, AIProviderError
from config.settings import AppSettings


class OpenAIProvider(BaseProvider):
    def __init__(self, settings: AppSettings) -> None:
        self.api_key = settings.openai_api_key
        self.model = settings.openai_model
        self.timeout = settings.request_timeout
        self.endpoint = "https://api.openai.com/v1/chat/completions"

    def generate(self, messages: list[dict[str, str]]) -> str:
        if not self.api_key:
            raise ProviderConfigurationError(
                "OpenAI is selected, but OPENAI_API_KEY is not configured in your .env file."
            )
        try:
            response = requests.post(
                self.endpoint,
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={"model": self.model, "messages": messages, "temperature": 0.7},
                timeout=self.timeout,
            )
            if response.status_code >= 400:
                detail = response.json().get("error", {}).get("message", response.text[:300])
                raise AIProviderError(f"OpenAI request failed ({response.status_code}): {detail}")
            data = response.json()
            content = data["choices"][0]["message"].get("content")
            if not isinstance(content, str) or not content.strip():
                raise AIProviderError("OpenAI returned an empty response.")
            return content.strip()
        except requests.RequestException as error:
            raise AIProviderError(f"Could not connect to OpenAI: {error}") from error
        except (KeyError, ValueError, TypeError) as error:
            raise AIProviderError("OpenAI returned an unexpected response format.") from error

    def status(self) -> str:
        return f"OpenAI · {self.model}" if self.api_key else "OpenAI · API key required"
