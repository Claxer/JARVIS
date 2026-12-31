from __future__ import annotations

import logging

from ai.providers.base_provider import BaseProvider
from ai.providers.ollama_provider import OllamaProvider
from ai.providers.openai_provider import OpenAIProvider
from config.settings import AppSettings

logger = logging.getLogger(__name__)


class AIManager:
    """Manages the active AI provider used by JARVIS."""

    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings
        self._provider: BaseProvider | None = None
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the active provider using the current settings."""
        provider_name = self.settings.ai_provider.strip().lower()

        if provider_name == "openai":
            provider: BaseProvider = OpenAIProvider(self.settings)

        elif provider_name == "ollama":
            provider = OllamaProvider(self.settings)

        else:
            raise ValueError(
                f"Unsupported AI provider: {provider_name}. "
                "Choose either 'openai' or 'ollama'."
            )

        self._provider = provider
        logger.info("Active AI provider changed to %s.", provider_name)

    def generate(self, messages: list[dict[str, str]]) -> str:
        """Generate a response using the currently selected provider."""
        if self._provider is None:
            raise RuntimeError("No AI provider is configured.")

        return self._provider.generate(messages)

    def status(self) -> str:
        """Return the active provider's human-readable status."""
        if self._provider is None:
            return "No provider configured"

        return self._provider.status()

    @property
    def provider_name(self) -> str:
        """Return the name of the active provider."""
        return self.settings.ai_provider
