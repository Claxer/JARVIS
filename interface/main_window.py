from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
    QFrame,
)

from assistant_modules.notes_manager import NotesManager
from assistant_modules.task_manager import TaskManager
from automation.application_manager import ApplicationManager
from automation.computer_manager import ComputerManager
from automation.permission_manager import PermissionManager
from coding.code_editor import CodeEditor
from coding.code_reader import CodeReader
from coding.workspace_manager import WorkspaceManager
from config.settings import AppSettings
from core.ai_manager import AIManager
from core.assistant import AssistantService
from core.conversation_manager import ConversationManager
from core.tool_registry import Tool, ToolRegistry
from interface.chat_widget import ChatWidget
from interface.data_widgets import (
    KnowledgeWidget,
    MemoryWidget,
    NotesWidget,
    TasksWidget,
)
from interface.settings_window import SettingsWindow
from interface.styles import APP_STYLE
from interface.workspace_widget import WorkspaceWidget
from memory.database import Database
from memory.knowledge_manager import KnowledgeManager
from memory.memory_manager import MemoryManager

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    def __init__(self, settings: AppSettings) -> None:
        super().__init__()

        self.settings = settings
        self.setWindowTitle("JARVIS · Personal AI Assistant")
        self.resize(1280, 820)
        self.setMinimumSize(960, 640)
        self.setStyleSheet(APP_STYLE)

        self.emergency_active = False

        self.database = Database(settings.database_path)
        self.memories = MemoryManager(self.database)
        self.knowledge = KnowledgeManager(self.database)
        self.conversations = ConversationManager(self.database)
        self.notes = NotesManager(self.database)
        self.tasks = TaskManager(self.database)

        self.ai_manager = AIManager(settings)

        self.permissions = PermissionManager(
            settings.authorized_workspace
        )
        self.workspace = WorkspaceManager(self.permissions)
        self.code_reader = CodeReader(self.permissions)
        self.code_editor = CodeEditor(self.permissions)

        self.application_manager = ApplicationManager()
        self.computer_manager = ComputerManager(self.permissions)

        self.tools = ToolRegistry()
        self._register_tools()

        self.assistant = AssistantService(
            self.ai_manager,
            self.conversations,
            self.memories,
            self.knowledge,
            self.tools,
            history_limit=settings.conversation_history_limit,
        )

        self._build_ui()

    def _register_tools(self) -> None:
        def record(action: str, handler, **kwargs):
            result = handler(**kwargs)
            self.database.log_activity(
                action,
                str(result)[:500],
            )
            return result

        self.tools.register(
            Tool(
                "open_application",
                "Open one of the approved Windows applications.",
                lambda name: record(
                    "application_opened",
                    self.application_manager.open_application,
                    name=name,
                ),
            )
        )

        self.tools.register(
            Tool(
                "get_system_information",
                "Read basic system information.",
                lambda: record(
                    "system_information_read",
                    self.computer_manager.system_information,
                ),
            )
        )

        self.tools.register(
            Tool(
                "list_workspace_files",
                "List visible items inside the authorized workspace.",
                lambda relative_path=".": record(
                    "workspace_listed",
                    self.computer_manager.list_workspace_files,
                    relative_path=relative_path,
                ),
            )
        )

        self.tools.register(
            Tool(
                "open_workspace_directory",
                "Open a directory inside the authorized workspace.",
                lambda relative_path=".": record(
                    "workspace_directory_opened",
                    self.computer_manager.open_workspace_directory,
                    relative_path=relative_path,
                ),
            )
        )

    def _build_ui(self) -> None:
        root = QWidget()
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(14, 14, 14, 10)
        root_layout.setSpacing(12)

        header = QFrame()
        header.setObjectName("Header")

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 12, 18, 12)

        brand = QLabel("JARVIS")
        brand.setObjectName("Brand")
        header_layout.addWidget(brand)

        descriptor = QLabel("PERSONAL AI DESKTOP ASSISTANT")
        descriptor.setObjectName("Muted")
        header_layout.addWidget(descriptor)

        header_layout.addStretch()

        self.provider_label = QLabel(
            self.ai_manager.status()
        )
        self.provider_label.setObjectName("Muted")
        header_layout.addWidget(self.provider_label)

        self.memory_label = QLabel("● MEMORY ONLINE")
        self.memory_label.setStyleSheet(
            "color: #65d9ad; font-weight: 600; padding: 0 12px;"
        )
        header_layout.addWidget(self.memory_label)

        settings_button = QPushButton("Settings")
        settings_button.clicked.connect(self.open_settings)
        header_layout.addWidget(settings_button)

        self.stop_button = QPushButton("Emergency stop")
        self.stop_button.setObjectName("Danger")
        self.stop_button.clicked.connect(
            self.toggle_emergency_stop
        )
        header_layout.addWidget(self.stop_button)

        root_layout.addWidget(header)

        self.tabs = QTabWidget()

        self.chat_widget = ChatWidget(
            self.assistant,
            self.conversations,
        )
        self.tabs.addTab(
            self.chat_widget,
            "Conversation",
        )

        self.memory_widget = MemoryWidget(self.memories)
        self.tabs.addTab(
            self.memory_widget,
            "Memory",
        )

        self.knowledge_widget = KnowledgeWidget(self.knowledge)
        self.tabs.addTab(
            self.knowledge_widget,
            "Knowledge",
        )

        self.workspace_widget = WorkspaceWidget(
            self.workspace,
            self.code_reader,
            self.code_editor,
            self.settings,
            self.ai_manager,
            self.assistant,
        )
        self.tabs.addTab(
            self.workspace_widget,
            "Workspace",
        )

        self.notes_widget = NotesWidget(self.notes)
        self.tabs.addTab(
            self.notes_widget,
            "Notes",
        )

        self.tasks_widget = TasksWidget(self.tasks)
        self.tabs.addTab(
            self.tasks_widget,
            "Tasks",
        )

        root_layout.addWidget(self.tabs, 1)

        footer = QHBoxLayout()

        footer.addWidget(
            QLabel(
                "Local data stays in this project's data/ folder."
            )
        )

        footer.addStretch()

        security = QLabel(
            "WORKSPACE-RESTRICTED · ACTIONS LOGGED"
        )
        security.setObjectName("Muted")
        footer.addWidget(security)

        root_layout.addLayout(footer)

        self.setCentralWidget(root)

        self.statusBar().showMessage(
            "Ready · No background computer actions are running."
        )

    def open_settings(self) -> None:
        dialog = SettingsWindow(
            self.settings,
            self.ai_manager,
            self,
        )

        if dialog.exec():
            self.provider_label.setText(
                self.ai_manager.status()
            )

            self.statusBar().showMessage(
                "AI provider settings updated.",
                5000,
            )

    def toggle_emergency_stop(self) -> None:
        if not self.emergency_active:
            self.emergency_active = True

            self.assistant.stop()
            self.chat_widget.set_emergency_stop(True)

            self.stop_button.setText("Resume assistant")
            self.stop_button.setObjectName("Primary")

            self.stop_button.style().unpolish(
                self.stop_button
            )
            self.stop_button.style().polish(
                self.stop_button
            )

            self.statusBar().showMessage(
                "Emergency stop active. New requests are blocked."
            )

        else:
            self.emergency_active = False

            self.assistant.reset_stop()
            self.chat_widget.set_emergency_stop(False)

            self.stop_button.setText("Emergency stop")
            self.stop_button.setObjectName("Danger")

            self.stop_button.style().unpolish(
                self.stop_button
            )
            self.stop_button.style().polish(
                self.stop_button
            )

            self.statusBar().showMessage(
                "Assistant resumed."
            )

    def closeEvent(self, event) -> None:
        workers = [
            self.chat_widget.chat_worker,
            self.chat_widget.voice_worker,
            self.chat_widget.speech_worker,
            self.workspace_widget.proposal_worker,
        ]

        active_workers = [
            worker
            for worker in workers
            if worker is not None and worker.isRunning()
        ]

        if active_workers:
            answer = QMessageBox.question(
                self,
                "JARVIS is working",
                (
                    "A background task is still running. "
                    "Stop accepting new work and wait for "
                    "active tasks to finish?"
                ),
            )

            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return

            self.assistant.stop()

            for worker in active_workers:
                worker.wait()

        event.accept()
