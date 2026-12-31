from __future__ import annotations

import requests

from ai.providers.base_provider import BaseProvider, ProviderConfigurationError, AIProviderError
from config.settings import AppSettings


class OllamaProvider(BaseProvider):
    def __init__(self, settings: AppSettings) -> None:
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model
        self.timeout = settings.request_timeout

    def generate(self, messages: list[dict[str, str]]) -> str:
        if not self.base_url or not self.model:
            raise ProviderConfigurationError("Configure the Ollama server URL and model in Settings.")
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={"model": self.model, "messages": messages, "stream": False},
                timeout=self.timeout,
            )
            if response.status_code >= 400:
                raise AIProviderError(f"Ollama request failed ({response.status_code}): {response.text[:300]}")
            content = response.json().get("message", {}).get("content", "")
            if not isinstance(content, str) or not content.strip():
                raise AIProviderError("Ollama returned an empty response. Check that the model is available.")
            return content.strip()
        except requests.ConnectionError as error:
            raise AIProviderError(
                "Cannot reach Ollama. Start the Ollama application and confirm its local server is running."
            ) from error
        except requests.Timeout as error:
            raise AIProviderError("Ollama did not respond before the request timed out.") from error
        except requests.RequestException as error:
            raise AIProviderError(f"Ollama request failed: {error}") from error
        except (ValueError, TypeError) as error:
            raise AIProviderError("Ollama returned an unexpected response format.") from error

    def status(self) -> str:
        return f"Ollama · {self.model}"
