from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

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
    conversation_history_limit: int = 20

    def __post_init__(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        if isinstance(self.conversation_history_limit, bool) or not isinstance(
            self.conversation_history_limit, int
        ):
            self.conversation_history_limit = 20

        self.conversation_history_limit = max(
            1, min(self.conversation_history_limit, 100)
        )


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

    workspace_value = os.getenv("JARVIS_WORKSPACE") or saved.get("authorized_workspace")
    workspace = Path(workspace_value).expanduser().resolve() if workspace_value else None

    provider = os.getenv(
        "JARVIS_AI_PROVIDER", saved.get("ai_provider", "openai")
    ).lower().strip()

    if provider not in {"openai", "ollama"}:
        provider = "openai"

    try:
        history_limit = int(saved.get("conversation_history_limit", 20))
    except (TypeError, ValueError):
        history_limit = 20

    return AppSettings(
        ai_provider=provider,
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_model=os.getenv(
            "OPENAI_MODEL", saved.get("openai_model", "gpt-4o-mini")
        ).strip(),
        ollama_base_url=os.getenv(
            "OLLAMA_BASE_URL", saved.get("ollama_base_url", "http://localhost:11434")
        ).rstrip("/"),
        ollama_model=os.getenv(
            "OLLAMA_MODEL", saved.get("ollama_model", "llama3.2")
        ).strip(),
        authorized_workspace=workspace,
        conversation_history_limit=history_limit,
    )


def save_user_settings(values: dict[str, Any]) -> None:
    path = PROJECT_ROOT / "data" / "settings.json"
    current = _read_user_settings()
    current.update(values)
    path.write_text(json.dumps(current, indent=2), encoding="utf-8")
