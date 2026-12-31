from __future__ import annotations

from abc import ABC, abstractmethod


class AIProviderError(RuntimeError):
    """Raised when an AI provider cannot complete a request."""


class ProviderConfigurationError(AIProviderError):
    """Raised when an AI provider is incorrectly configured."""


class ProviderConnectionError(AIProviderError):
    """Raised when an AI provider cannot be reached."""


class ProviderResponseError(AIProviderError):
    """Raised when an AI provider returns an invalid response."""


class BaseProvider(ABC):
    """Common interface implemented by all JARVIS AI providers."""

    @abstractmethod
    def generate(self, messages: list[dict[str, str]]) -> str:
        """Generate a response from a conversation message list."""
        raise NotImplementedError

    @abstractmethod
    def status(self) -> str:
        """Return a human-readable provider configuration status."""
        raise NotImplementedError
