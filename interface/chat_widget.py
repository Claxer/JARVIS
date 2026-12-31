from __future__ import annotations

import html
import logging

from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QTextBrowser,
    QVBoxLayout, QWidget, QInputDialog,
)

from core.assistant import AssistantService
from core.conversation_manager import ConversationManager
from voice.voice_manager import VoiceManager

logger = logging.getLogger(__name__)


class ChatWorker(QThread):
    reply_ready = Signal(str, int)

    def __init__(self, assistant: AssistantService, message: str, conversation_id: int | None) -> None:
        super().__init__()
        self.assistant = assistant
        self.message = message
        self.conversation_id = conversation_id

    def run(self) -> None:
        answer, conversation_id = self.assistant.process_message(self.message, self.conversation_id)
        self.reply_ready.emit(answer, conversation_id)


class VoiceInputWorker(QThread):
    recognized = Signal(str)
    failed = Signal(str)

    def __init__(self, voice: VoiceManager) -> None:
        super().__init__()
        self.voice = voice

    def run(self) -> None:
        try:
            self.recognized.emit(self.voice.listen())
        except Exception as error:
            self.failed.emit(str(error))


class SpeechOutputWorker(QThread):
    failed = Signal(str)

    def __init__(self, voice: VoiceManager, text: str) -> None:
        super().__init__()
        self.voice = voice
        self.text = text

    def run(self) -> None:
        try:
            self.voice.speak(self.text)
        except Exception as error:
            self.failed.emit(str(error))


class ChatWidget(QWidget):
    def __init__(self, assistant: AssistantService, conversations: ConversationManager) -> None:
        super().__init__()
        self.assistant = assistant
        self.conversations = conversations
        self.voice = VoiceManager()
        self.conversation_id: int | None = None
        self.chat_worker: ChatWorker | None = None
        self.voice_worker: VoiceInputWorker | None = None
        self.speech_worker: SpeechOutputWorker | None = None
        self.last_answer = ""
        self.requests_blocked = False
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        heading = QHBoxLayout()
        title = QLabel("Conversation")
        title.setObjectName("SectionTitle")
        heading.addWidget(title)
        heading.addStretch()
        self.history_button = QPushButton("History")
        self.history_button.clicked.connect(self.show_history)
        heading.addWidget(self.history_button)
        self.new_button = QPushButton("New chat")
        self.new_button.clicked.connect(self.new_conversation)
        heading.addWidget(self.new_button)
        layout.addLayout(heading)

        self.transcript = QTextBrowser()
        self.transcript.setOpenExternalLinks(True)
        self.transcript.setPlaceholderText("JARVIS conversation will appear here.")
        layout.addWidget(self.transcript, 1)

        self.status_label = QLabel("Ready. Type a message or use the microphone.")
        self.status_label.setObjectName("Muted")
        layout.addWidget(self.status_label)

        controls = QHBoxLayout()
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Message JARVIS...")
        self.message_input.returnPressed.connect(self.send_message)
        controls.addWidget(self.message_input, 1)
        self.mic_button = QPushButton("Listen")
        self.mic_button.clicked.connect(self.start_listening)
        controls.addWidget(self.mic_button)
        self.send_button = QPushButton("Send")
        self.send_button.setObjectName("Primary")
        self.send_button.clicked.connect(self.send_message)
        controls.addWidget(self.send_button)
        layout.addLayout(controls)

        self.speak_button = QPushButton("Speak last response")
        self.speak_button.clicked.connect(self.speak_last_answer)
        self.speak_button.setEnabled(False)
        layout.addWidget(self.speak_button, alignment=Qt.AlignmentFlag.AlignRight)

    def _append_message(self, role: str, content: str) -> None:
        color = "#5eddf5" if role == "JARVIS" else "#a9c8ff"
        safe = html.escape(content).replace("\n", "<br>")
        self.transcript.append(
            f'<p style="margin:12px 0 4px 0;color:{color};font-weight:600">{role}</p>'
            f'<div style="color:#e8edf5;line-height:1.5">{safe}</div>'
        )

    def set_emergency_stop(self, active: bool) -> None:
        self.requests_blocked = active
        self.message_input.setEnabled(not active)
        self.send_button.setEnabled(not active)
        self.mic_button.setEnabled(not active)
        self.status_label.setText("Emergency stop active. Resume JARVIS to send another request." if active else "Ready.")

    def send_message(self) -> None:
        message = self.message_input.text().strip()
        if self.requests_blocked or not message or (self.chat_worker and self.chat_worker.isRunning()):
            return
        self.assistant.reset_stop()
        self._append_message("YOU", message)
        self.message_input.clear()
        self.message_input.setEnabled(False)
        self.send_button.setEnabled(False)
        self.status_label.setText("JARVIS is processing...")
        self.chat_worker = ChatWorker(self.assistant, message, self.conversation_id)
        self.chat_worker.reply_ready.connect(self._on_reply)
        self.chat_worker.finished.connect(self._on_worker_finished)
        self.chat_worker.start()

    def _on_reply(self, answer: str, conversation_id: int) -> None:
        self.conversation_id = conversation_id or self.conversation_id
        self.last_answer = answer
        self._append_message("JARVIS", answer)
        self.speak_button.setEnabled(bool(answer))
        self.status_label.setText(
            "Emergency stop active. Resume JARVIS to send another request."
            if self.requests_blocked else "Ready."
        )

    def _on_worker_finished(self) -> None:
        self.message_input.setEnabled(not self.requests_blocked)
        self.send_button.setEnabled(not self.requests_blocked)
        self.mic_button.setEnabled(not self.requests_blocked)
        if not self.requests_blocked:
            self.message_input.setFocus()

    def start_listening(self) -> None:
        if self.voice_worker and self.voice_worker.isRunning():
            return
        self.mic_button.setEnabled(False)
        self.status_label.setText("Listening... speak clearly.")
        self.voice_worker = VoiceInputWorker(self.voice)
        self.voice_worker.recognized.connect(self._on_voice_text)
        self.voice_worker.failed.connect(self._on_voice_error)
        self.voice_worker.finished.connect(lambda: self.mic_button.setEnabled(True))
        self.voice_worker.start()

    def _on_voice_text(self, text: str) -> None:
        self.message_input.setText(text)
        self.status_label.setText("Speech recognized. Sending message...")
        self.send_message()

    def _on_voice_error(self, error: str) -> None:
        self.status_label.setText("Voice input unavailable.")
        QMessageBox.warning(self, "Voice input", error)

    def speak_last_answer(self) -> None:
        if not self.last_answer:
            return
        if self.speech_worker and self.speech_worker.isRunning():
            QMessageBox.information(self, "Voice output", "JARVIS is already speaking.")
            return
        self.status_label.setText("Speaking...")
        self.speech_worker = SpeechOutputWorker(self.voice, self.last_answer)
        self.speech_worker.failed.connect(lambda message: QMessageBox.warning(self, "Voice output", message))
        self.speech_worker.finished.connect(lambda: self.status_label.setText("Ready."))
        self.speech_worker.start()

    def new_conversation(self) -> None:
        self.conversation_id = None
        self.transcript.clear()
        self.last_answer = ""
        self.speak_button.setEnabled(False)
        self.status_label.setText("Started a new conversation.")

    def show_history(self) -> None:
        items = self.conversations.list_conversations()
        if not items:
            QMessageBox.information(self, "Conversation history", "There are no saved conversations yet.")
            return
        labels = [f"{item['title']}  ·  {item['updated_at']}  ·  #{item['id']}" for item in items]
        selected, accepted = QInputDialog.getItem(self, "Conversation history", "Open a conversation:", labels, 0, False)
        if not accepted:
            return
        index = labels.index(selected)
        chosen = items[index]
        self.conversation_id = int(chosen["id"])
        self.transcript.clear()
        for message in self.conversations.get_messages(self.conversation_id, limit=100):
            if message["role"] == "user":
                self._append_message("YOU", message["content"])
            elif message["role"] == "assistant":
                self._append_message("JARVIS", message["content"])
        self.status_label.setText(f"Loaded conversation #{self.conversation_id}.")
