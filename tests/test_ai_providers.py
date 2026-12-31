from __future__ import annotations

import unittest
from unittest.mock import Mock, patch

import requests

from ai.providers.base_provider import (
    AIProviderError,
    ProviderConfigurationError,
    ProviderConnectionError,
    ProviderResponseError,
)
from ai.providers.openai_provider import OpenAIProvider
from ai.providers.ollama_provider import OllamaProvider
from config.settings import AppSettings
from core.ai_manager import AIManager


class AIProviderTests(unittest.TestCase):

    def setUp(self):
        self.settings = AppSettings(
            openai_api_key="test-api-key",
            openai_model="gpt-4o-mini",
            ollama_base_url="http://localhost:11434",
            ollama_model="llama3.2",
        )

    def mock_response(self, data, status_code=200):
        response = Mock()
        response.status_code = status_code
        response.json.return_value = data
        response.text = ""
        return response

    @patch("ai.providers.openai_provider.requests.post")
    def test_openai_success(self, mock_post):
        mock_post.return_value = self.mock_response({
            "choices": [
                {"message": {"content": "Hello from OpenAI"}}
            ]
        })

        provider = OpenAIProvider(self.settings)
        result = provider.generate([{"role": "user", "content": "Hello"}])

        self.assertEqual(result, "Hello from OpenAI")
        mock_post.assert_called_once()

    def test_openai_missing_api_key(self):
        self.settings.openai_api_key = ""
        provider = OpenAIProvider(self.settings)

        with self.assertRaises(ProviderConfigurationError):
            provider.generate([{"role": "user", "content": "Hello"}])

    def test_openai_empty_messages(self):
        provider = OpenAIProvider(self.settings)

        with self.assertRaises(ProviderConfigurationError):
            provider.generate([])

    @patch("ai.providers.openai_provider.requests.post")
    def test_openai_timeout(self, mock_post):
        mock_post.side_effect = requests.Timeout()

        provider = OpenAIProvider(self.settings)

        with self.assertRaises(ProviderConnectionError):
            provider.generate([{"role": "user", "content": "Hello"}])

    @patch("ai.providers.openai_provider.requests.post")
    def test_openai_invalid_response(self, mock_post):
        mock_post.return_value = self.mock_response({
            "choices": []
        })

        provider = OpenAIProvider(self.settings)

        with self.assertRaises(ProviderResponseError):
            provider.generate([{"role": "user", "content": "Hello"}])

    @patch("ai.providers.ollama_provider.requests.post")
    def test_ollama_success(self, mock_post):
        mock_post.return_value = self.mock_response({
            "message": {"content": "Hello from Ollama"}
        })

        provider = OllamaProvider(self.settings)
        result = provider.generate([{"role": "user", "content": "Hello"}])

        self.assertEqual(result, "Hello from Ollama")
        mock_post.assert_called_once()

    def test_ollama_missing_model(self):
        self.settings.ollama_model = ""
        provider = OllamaProvider(self.settings)

        with self.assertRaises(ProviderConfigurationError):
            provider.generate([{"role": "user", "content": "Hello"}])

    def test_ollama_invalid_url(self):
        self.settings.ollama_base_url = "invalid-url"
        provider = OllamaProvider(self.settings)

        with self.assertRaises(ProviderConfigurationError):
            provider.generate([{"role": "user", "content": "Hello"}])

    @patch("ai.providers.ollama_provider.requests.post")
    def test_ollama_connection_error(self, mock_post):
        mock_post.side_effect = requests.ConnectionError()

        provider = OllamaProvider(self.settings)

        with self.assertRaises(ProviderConnectionError):
            provider.generate([{"role": "user", "content": "Hello"}])

    @patch("ai.providers.ollama_provider.requests.post")
    def test_ollama_invalid_response(self, mock_post):
        mock_post.return_value = self.mock_response({
            "message": {"content": ""}
        })

        provider = OllamaProvider(self.settings)

        with self.assertRaises(ProviderResponseError):
            provider.generate([{"role": "user", "content": "Hello"}])

    def test_ai_manager_provider_switching(self):
        manager = AIManager(self.settings)

        self.assertEqual(manager.provider_name, "openai")

        self.settings.ai_provider = "ollama"
        manager.refresh()

        self.assertEqual(manager.provider_name, "ollama")
        self.assertIn("Ollama", manager.status())


if __name__ == "__main__":
    unittest.main()
