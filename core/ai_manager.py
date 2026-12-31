from __future__ import annotations

from ai.providers.base_provider import BaseProvider
from ai.providers.ollama_provider import OllamaProvider
from ai.providers.openai_provider import OpenAIProvider
from config.settings import AppSettings


class AIManager:
    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings
        self._provider: BaseProvider | None = None
        self.refresh()

    def refresh(self) -> None:
        if self.settings.ai_provider == "ollama":
            self._provider = OllamaProvider(self.settings)
        else:
            self._provider = OpenAIProvider(self.settings)

    def generate(self, messages: list[dict[str, str]]) -> str:
        if self._provider is None:
            raise RuntimeError("No AI provider is configured.")
        return self._provider.generate(messages)

    def status(self) -> str:
        return self._provider.status() if self._provider else "No provider configured"
