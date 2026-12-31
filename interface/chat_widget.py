from __future__ import annotations

import html
import logging

from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
    QInputDialog,
)

from core.assistant import AssistantService
from core.conversation_manager import ConversationManager
from voice.voice_manager import VoiceManager

logger = logging.getLogger(__name__)


class ChatWorker(QThread):
    reply_ready = Signal(str, int)
    failed = Signal(str)

    def __init__(
        self,
        assistant: AssistantService,
        message: str,
        conversation_id: int | None,
    ) -> None:
        super().__init__()
        self.assistant = assistant
        self.message = message
        self.conversation_id = conversation_id

    def run(self) -> None:
        try:
            answer, conversation_id = self.assistant.process_message(
                self.message,
                self.conversation_id,
            )
            self.reply_ready.emit(answer, conversation_id)
        except Exception:
            logger.exception("Chat worker failed unexpectedly.")
            self.failed.emit(
                "JARVIS encountered an unexpected error while processing your message."
            )


class VoiceInputWorker(QThread):
    recognized = Signal(str)
    failed = Signal(str)

    def __init__(self, voice: VoiceManager) -> None:
        super().__init__()
        self.voice = voice

    def run(self) -> None:
        try:
            recognized_text = self.voice.listen()
            self.recognized.emit(recognized_text)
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
    def __init__(
        self,
        assistant: AssistantService,
        conversations: ConversationManager,
    ) -> None:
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
        self._update_controls()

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
        self.transcript.setPlaceholderText(
            "JARVIS conversation will appear here."
        )
        layout.addWidget(self.transcript, 1)

        self.status_label = QLabel(
            "Ready. Type a message or use the microphone."
        )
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

        layout.addWidget(
            self.speak_button,
            alignment=Qt.AlignmentFlag.AlignRight,
        )

    def _chat_is_running(self) -> bool:
        return (
            self.chat_worker is not None
            and self.chat_worker.isRunning()
        )

    def _voice_is_running(self) -> bool:
        return (
            self.voice_worker is not None
            and self.voice_worker.isRunning()
        )

    def _update_controls(self) -> None:
        chat_running = self._chat_is_running()
        voice_running = self._voice_is_running()

        can_send = not self.requests_blocked and not chat_running
        can_change_conversation = not chat_running and not voice_running

        self.message_input.setEnabled(can_send)
        self.send_button.setEnabled(can_send)
        self.mic_button.setEnabled(
            not self.requests_blocked
            and not chat_running
            and not voice_running
        )

        self.history_button.setEnabled(can_change_conversation)
        self.new_button.setEnabled(can_change_conversation)

    def _append_message(self, role: str, content: str) -> None:
        color = "#5eddf5" if role == "JARVIS" else "#a9c8ff"
        safe_content = html.escape(content).replace("\n", "<br>")

        self.transcript.append(
            f'<p style="margin:12px 0 4px 0;'
            f'color:{color};font-weight:600">{role}</p>'
            f'<div style="color:#e8edf5;line-height:1.5">'
            f'{safe_content}</div>'
        )

    def set_emergency_stop(self, active: bool) -> None:
        self.requests_blocked = active

        if active:
            self.status_label.setText(
                "Emergency stop active. Resume JARVIS to send another request."
            )
        elif not self._chat_is_running():
            self.status_label.setText("Ready.")

        self._update_controls()

    def send_message(self) -> None:
        message = self.message_input.text().strip()

        if (
            self.requests_blocked
            or not message
            or self._chat_is_running()
        ):
            return

        self.assistant.reset_stop()

        self._append_message("YOU", message)
        self.message_input.clear()

        self.status_label.setText("JARVIS is processing...")
        self._update_controls()

        self.chat_worker = ChatWorker(
            self.assistant,
            message,
            self.conversation_id,
        )

        self.chat_worker.reply_ready.connect(self._on_reply)
        self.chat_worker.failed.connect(self._on_worker_error)
        self.chat_worker.finished.connect(self._on_worker_finished)

        self.chat_worker.start()

    def _on_reply(
        self,
        answer: str,
        conversation_id: int,
    ) -> None:
        self.conversation_id = conversation_id or self.conversation_id
        self.last_answer = answer

        self._append_message("JARVIS", answer)
        self.speak_button.setEnabled(bool(answer))

        if self.requests_blocked:
            self.status_label.setText(
                "Emergency stop active. Resume JARVIS to send another request."
            )
        else:
            self.status_label.setText("Ready.")

    def _on_worker_error(self, message: str) -> None:
        self._append_message("JARVIS", message)
        self.status_label.setText("The request could not be completed.")

        QMessageBox.warning(
            self,
            "JARVIS processing error",
            message,
        )

    def _on_worker_finished(self) -> None:
        self._update_controls()

        if not self.requests_blocked:
            self.status_label.setText("Ready.")
            self.message_input.setFocus()

    def start_listening(self) -> None:
        if (
            self.requests_blocked
            or self._chat_is_running()
            or self._voice_is_running()
        ):
            return

        self.status_label.setText("Listening... speak clearly.")
        self._update_controls()

        self.voice_worker = VoiceInputWorker(self.voice)
        self.voice_worker.recognized.connect(self._on_voice_text)
        self.voice_worker.failed.connect(self._on_voice_error)
        self.voice_worker.finished.connect(self._on_voice_finished)

        self.voice_worker.start()

    def _on_voice_text(self, text: str) -> None:
        cleaned_text = text.strip()

        if not cleaned_text:
            self.status_label.setText(
                "No speech was recognized. Please try again."
            )
            return

        self.message_input.setText(cleaned_text)
        self.status_label.setText(
            "Speech recognized. Sending message..."
        )

        self.send_message()

    def _on_voice_error(self, error: str) -> None:
        self.status_label.setText("Voice input unavailable.")

        QMessageBox.warning(
            self,
            "Voice input",
            error,
        )

    def _on_voice_finished(self) -> None:
        self._update_controls()

        if not self._chat_is_running() and not self.requests_blocked:
            self.status_label.setText("Ready.")

    def speak_last_answer(self) -> None:
        if not self.last_answer:
            return

        if (
            self.speech_worker is not None
            and self.speech_worker.isRunning()
        ):
            QMessageBox.information(
                self,
                "Voice output",
                "JARVIS is already speaking.",
            )
            return

        self.status_label.setText("Speaking...")

        self.speech_worker = SpeechOutputWorker(
            self.voice,
            self.last_answer,
        )

        self.speech_worker.failed.connect(
            self._on_speech_error
        )
        self.speech_worker.finished.connect(
            self._on_speech_finished
        )

        self.speech_worker.start()

    def _on_speech_error(self, message: str) -> None:
        QMessageBox.warning(
            self,
            "Voice output",
            message,
        )

    def _on_speech_finished(self) -> None:
        if not self.requests_blocked and not self._chat_is_running():
            self.status_label.setText("Ready.")

    def new_conversation(self) -> None:
        if self._chat_is_running() or self._voice_is_running():
            return

        self.conversation_id = None
        self.transcript.clear()
        self.last_answer = ""

        self.speak_button.setEnabled(False)
        self.status_label.setText("Started a new conversation.")

    def show_history(self) -> None:
        if self._chat_is_running() or self._voice_is_running():
            return

        search_text, accepted = QInputDialog.getText(
            self,
            "Conversation history",
            "Search conversations (leave empty to show all):",
        )

        if not accepted:
            return

        try:
            items = self.conversations.list_conversations(
                limit=200,
                search=search_text.strip() or None,
            )
        except Exception:
            logger.exception("Unable to load conversation history.")
            QMessageBox.warning(
                self,
                "Conversation history",
                "JARVIS couldn't load your conversation history.",
            )
            return

        if not items:
            QMessageBox.information(
                self,
                "Conversation history",
                "No matching conversations were found.",
            )
            return

        labels = [
            (
                f"{item['title']}  ·  "
                f"{item['updated_at']}  ·  "
                f"Messages: {item['message_count']}  ·  "
                f"#{item['id']}"
            )
            for item in items
        ]

        selected, accepted = QInputDialog.getItem(
            self,
            "Conversation history",
            "Select a conversation:",
            labels,
            0,
            False,
        )

        if not accepted:
            return

        selected_index = labels.index(selected)
        chosen = items[selected_index]
        chosen_id = int(chosen["id"])

        actions = [
            "Open conversation",
            "Rename conversation",
            "Delete conversation",
        ]

        action, accepted = QInputDialog.getItem(
            self,
            "Conversation actions",
            f"Selected: {chosen['title']}",
            actions,
            0,
            False,
        )

        if not accepted:
            return

        if action == "Open conversation":
            self._load_conversation(chosen_id)
        elif action == "Rename conversation":
            self._rename_conversation(chosen_id, chosen["title"])
        elif action == "Delete conversation":
            self._delete_conversation(chosen_id)

    def _load_conversation(self, conversation_id: int) -> None:
        try:
            messages = self.conversations.get_messages(
                conversation_id,
                limit=100,
            )
        except Exception:
            logger.exception("Unable to load selected conversation.")
            QMessageBox.warning(
                self,
                "Conversation history",
                "JARVIS couldn't open this conversation.",
            )
            return

        self.conversation_id = conversation_id
        self.transcript.clear()
        self.last_answer = ""

        for message in messages:
            if message["role"] == "user":
                self._append_message("YOU", message["content"])
            elif message["role"] == "assistant":
                self._append_message("JARVIS", message["content"])
                self.last_answer = message["content"]

        self.speak_button.setEnabled(bool(self.last_answer))
        self.status_label.setText(
            f"Loaded conversation #{conversation_id}."
        )

    def _rename_conversation(
        self,
        conversation_id: int,
        current_title: str,
    ) -> None:
        new_title, accepted = QInputDialog.getText(
            self,
            "Rename conversation",
            "Enter a new conversation title:",
            QLineEdit.EchoMode.Normal,
            current_title,
        )

        if not accepted:
            return

        if not new_title.strip():
            QMessageBox.warning(
                self,
                "Rename conversation",
                "The conversation title cannot be empty.",
            )
            return

        try:
            renamed = self.conversations.rename(
                conversation_id,
                new_title,
            )
        except Exception:
            logger.exception("Unable to rename conversation.")
            QMessageBox.warning(
                self,
                "Rename conversation",
                "JARVIS couldn't rename this conversation.",
            )
            return

        if renamed:
            QMessageBox.information(
                self,
                "Conversation history",
                "Conversation renamed successfully.",
            )
        else:
            QMessageBox.warning(
                self,
                "Conversation history",
                "The conversation could not be found.",
            )

    def _delete_conversation(self, conversation_id: int) -> None:
        answer = QMessageBox.question(
            self,
            "Delete conversation",
            "Are you sure you want to permanently delete this conversation and its messages?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            deleted = self.conversations.delete(conversation_id)
        except Exception:
            logger.exception("Unable to delete conversation.")
            QMessageBox.warning(
                self,
                "Delete conversation",
                "JARVIS couldn't delete this conversation.",
            )
            return

        if not deleted:
            QMessageBox.warning(
                self,
                "Delete conversation",
                "The conversation could not be found.",
            )
            return

        if self.conversation_id == conversation_id:
            self.conversation_id = None
            self.transcript.clear()
            self.last_answer = ""
            self.speak_button.setEnabled(False)
            self.status_label.setText(
                "The active conversation was deleted."
            )

        QMessageBox.information(
            self,
            "Conversation history",
            "Conversation deleted successfully.",
        )
