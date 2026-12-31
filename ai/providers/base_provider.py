from __future__ import annotations

from abc import ABC, abstractmethod


class AIProviderError(RuntimeError):
    pass


class ProviderConfigurationError(AIProviderError):
    pass


class BaseProvider(ABC):
    @abstractmethod
    def generate(self, messages: list[dict[str, str]]) -> str:
        raise NotImplementedError

    @abstractmethod
    def status(self) -> str:
        raise NotImplementedError
