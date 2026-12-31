from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass
class AppSettings:
    project_root: Path = PROJECT_ROOT
    data_dir: Path = PROJECT_ROOT / "data"
    logs_dir: Path = PROJECT_ROOT / "logs"
    database_path: Path = PROJECT_ROOT / "data" / "jarvis.db"
    ai_provider: str = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    authorized_workspace: Path | None = None
    request_timeout: int = 60

    def __post_init__(self) -> None:
        self.ai_provider = self.ai_provider.strip().lower()
        self.openai_api_key = self.openai_api_key.strip()
        self.openai_model = self.openai_model.strip()
        self.ollama_base_url = self.ollama_base_url.strip().rstrip("/")
        self.ollama_model = self.ollama_model.strip()

        if self.ai_provider not in {"openai", "ollama"}:
            raise ValueError(
                "Unsupported AI provider. Choose 'openai' or 'ollama'."
            )

        if not isinstance(self.request_timeout, int) or self.request_timeout <= 0:
            raise ValueError("The AI request timeout must be a positive integer.")

        if self.ollama_base_url:
            parsed_url = urlparse(self.ollama_base_url)
            if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
                raise ValueError(
                    "Invalid Ollama URL. Use a URL such as http://localhost:11434."
                )

        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)


def _read_user_settings() -> dict[str, Any]:
    path = PROJECT_ROOT / "data" / "settings.json"

    if not path.exists():
        return {}

    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}

    except (OSError, json.JSONDecodeError):
        return {}


def load_settings() -> AppSettings:
    saved = _read_user_settings()

    workspace_value = (
        os.getenv("JARVIS_WORKSPACE")
        or saved.get("authorized_workspace")
    )

    workspace = (
        Path(workspace_value).expanduser().resolve()
        if isinstance(workspace_value, str) and workspace_value.strip()
        else None
    )

    provider = (
        os.getenv("JARVIS_AI_PROVIDER")
        or saved.get("ai_provider", "openai")
    )

    if not isinstance(provider, str):
        provider = "openai"

    provider = provider.strip().lower()

    if provider not in {"openai", "ollama"}:
        provider = "openai"

    openai_model = (
        os.getenv("OPENAI_MODEL")
        or saved.get("openai_model", "gpt-4o-mini")
    )

    ollama_url = (
        os.getenv("OLLAMA_BASE_URL")
        or saved.get("ollama_base_url", "http://localhost:11434")
    )

    ollama_model = (
        os.getenv("OLLAMA_MODEL")
        or saved.get("ollama_model", "llama3.2")
    )

    return AppSettings(
        ai_provider=provider,
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_model=openai_model if isinstance(openai_model, str) else "gpt-4o-mini",
        ollama_base_url=ollama_url if isinstance(ollama_url, str) else "http://localhost:11434",
        ollama_model=ollama_model if isinstance(ollama_model, str) else "llama3.2",
        authorized_workspace=workspace,
    )


def save_user_settings(values: dict[str, Any]) -> None:
    path = PROJECT_ROOT / "data" / "settings.json"
    current = _read_user_settings()
    current.update(values)

    path.write_text(
        json.dumps(current, indent=2),
        encoding="utf-8",
    )
