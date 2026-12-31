from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit,
    QMessageBox, QVBoxLayout,
)

from config.settings import save_user_settings


class SettingsWindow(QDialog):
    def __init__(self, settings, ai_manager, parent=None) -> None:
        super().__init__(parent)
        self.settings = settings
        self.ai_manager = ai_manager
        self.setWindowTitle("JARVIS Settings")
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.provider = QComboBox()
        self.provider.addItems(["openai", "ollama"])
        self.provider.setCurrentText(settings.ai_provider)
        form.addRow("AI provider", self.provider)
        self.openai_model = QLineEdit(settings.openai_model)
        form.addRow("OpenAI model", self.openai_model)
        self.ollama_url = QLineEdit(settings.ollama_base_url)
        form.addRow("Ollama server URL", self.ollama_url)
        self.ollama_model = QLineEdit(settings.ollama_model)
        form.addRow("Ollama model", self.ollama_model)
        layout.addLayout(form)
        api_status = "Configured" if settings.openai_api_key else "Not configured"
        note = QLabel(
            f"OpenAI API key: {api_status}. Set OPENAI_API_KEY in your local .env file.\n"
            "API keys are not stored in the settings screen or settings.json. Environment variables take priority on startup."
        )
        note.setWordWrap(True)
        note.setObjectName("Muted")
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def save(self) -> None:
        provider = self.provider.currentText()
        openai_model = self.openai_model.text().strip()
        ollama_url = self.ollama_url.text().strip().rstrip("/")
        ollama_model = self.ollama_model.text().strip()
        if not openai_model or not ollama_url or not ollama_model:
            QMessageBox.warning(self, "Settings", "Model names and the Ollama server URL cannot be empty.")
            return
        self.settings.ai_provider = provider
        self.settings.openai_model = openai_model
        self.settings.ollama_base_url = ollama_url
        self.settings.ollama_model = ollama_model
        save_user_settings({
            "ai_provider": provider,
            "openai_model": openai_model,
            "ollama_base_url": ollama_url,
            "ollama_model": ollama_model,
        })
        self.ai_manager.refresh()
        self.accept()
