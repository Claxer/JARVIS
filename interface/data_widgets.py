from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QTextEdit, QVBoxLayout, QWidget,
)

from assistant_modules.notes_manager import NotesManager
from assistant_modules.task_manager import TaskManager
from memory.knowledge_manager import KnowledgeManager
from memory.memory_manager import MemoryManager


class MemoryWidget(QWidget):
    def __init__(self, manager: MemoryManager) -> None:
        super().__init__()
        self.manager = manager
        layout = QVBoxLayout(self)
        title = QLabel("Personal memory")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)
        form = QHBoxLayout()
        self.category = QLineEdit("General")
        self.category.setPlaceholderText("Category")
        self.key = QLineEdit()
        self.key.setPlaceholderText("Memory name (e.g. Preferred editor)")
        form.addWidget(self.category, 1)
        form.addWidget(self.key, 2)
        layout.addLayout(form)
        self.value = QTextEdit()
        self.value.setPlaceholderText("Information to remember. Save only useful facts you want to retain.")
        self.value.setMaximumHeight(100)
        layout.addWidget(self.value)
        buttons = QHBoxLayout()
        save = QPushButton("Save memory")
        save.setObjectName("Primary")
        save.clicked.connect(self.save_memory)
        buttons.addWidget(save)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search memories...")
        self.search.textChanged.connect(self.refresh)
        buttons.addWidget(self.search, 1)
        delete = QPushButton("Delete selected")
        delete.clicked.connect(self.delete_selected)
        buttons.addWidget(delete)
        layout.addLayout(buttons)
        self.items = QListWidget()
        layout.addWidget(self.items, 1)
        self.refresh()

    def save_memory(self) -> None:
        try:
            self.manager.save(self.key.text(), self.value.toPlainText(), self.category.text())
            self.key.clear()
            self.value.clear()
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "Save memory", str(error))

    def refresh(self) -> None:
        self.items.clear()
        query = self.search.text().strip()
        items = self.manager.search(query, limit=200) if query else self.manager.list_all()
        for item in items:
            row = QListWidgetItem(f"[{item['category']}] {item['key']}\n{item['value']}")
            row.setData(Qt.ItemDataRole.UserRole, item["id"])
            self.items.addItem(row)

    def delete_selected(self) -> None:
        item = self.items.currentItem()
        if item is None:
            return
        answer = QMessageBox.question(self, "Delete memory", "Permanently delete this saved memory?")
        if answer == QMessageBox.StandardButton.Yes:
            self.manager.delete(int(item.data(Qt.ItemDataRole.UserRole)))
            self.refresh()


class KnowledgeWidget(QWidget):
    def __init__(self, manager: KnowledgeManager) -> None:
        super().__init__()
        self.manager = manager
        layout = QVBoxLayout(self)
        title = QLabel("Knowledge base")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Knowledge title")
        self.category_input = QLineEdit("General")
        self.category_input.setPlaceholderText("Category")
        layout.addWidget(self.title_input)
        layout.addWidget(self.category_input)
        self.content_input = QTextEdit()
        self.content_input.setPlaceholderText("Add information that JARVIS can search and reference in later conversations...")
        layout.addWidget(self.content_input, 1)
        controls = QHBoxLayout()
        add = QPushButton("Save knowledge")
        add.setObjectName("Primary")
        add.clicked.connect(self.add_entry)
        controls.addWidget(add)
        import_button = QPushButton("Import file")
        import_button.clicked.connect(self.import_file)
        controls.addWidget(import_button)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search saved knowledge...")
        self.search.textChanged.connect(self.refresh)
        controls.addWidget(self.search, 1)
        layout.addLayout(controls)
        self.items = QListWidget()
        self.items.itemClicked.connect(self.show_item)
        self.items.setMaximumHeight(180)
        layout.addWidget(self.items)
        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setPlaceholderText("Select a knowledge entry to preview it.")
        self.preview.setMaximumHeight(150)
        layout.addWidget(self.preview)
        self.refresh()

    def add_entry(self) -> None:
        try:
            self.manager.add(self.title_input.text(), self.content_input.toPlainText(), self.category_input.text())
            self.title_input.clear()
            self.content_input.clear()
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "Save knowledge", str(error))

    def import_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import knowledge", "", "Supported files (*.txt *.md *.markdown *.rst *.py *.json *.csv *.pdf)"
        )
        if not path:
            return
        try:
            entry_id = self.manager.import_file(path)
            QMessageBox.information(self, "Knowledge imported", f"Saved file content as knowledge entry #{entry_id}.")
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "Import file", str(error))

    def refresh(self) -> None:
        self.items.clear()
        query = self.search.text().strip()
        items = self.manager.search(query, limit=100) if query else self.manager.list_all()
        for item in items:
            row = QListWidgetItem(f"{item['title']}  ·  {item['category']}")
            row.setData(Qt.ItemDataRole.UserRole, item)
            self.items.addItem(row)

    def show_item(self, item: QListWidgetItem) -> None:
        data = item.data(Qt.ItemDataRole.UserRole)
        self.preview.setPlainText(data["content"])


class NotesWidget(QWidget):
    def __init__(self, manager: NotesManager) -> None:
        super().__init__()
        self.manager = manager
        layout = QVBoxLayout(self)
        title = QLabel("Notes")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Note title")
        layout.addWidget(self.title_input)
        self.content_input = QTextEdit()
        self.content_input.setPlaceholderText("Write a note...")
        layout.addWidget(self.content_input, 1)
        buttons = QHBoxLayout()
        add = QPushButton("Save note")
        add.setObjectName("Primary")
        add.clicked.connect(self.add_note)
        buttons.addWidget(add)
        delete = QPushButton("Delete selected")
        delete.clicked.connect(self.delete_note)
        buttons.addWidget(delete)
        layout.addLayout(buttons)
        self.items = QListWidget()
        self.items.itemClicked.connect(self.load_note)
        layout.addWidget(self.items)
        self.refresh()

    def add_note(self) -> None:
        try:
            self.manager.add(self.title_input.text(), self.content_input.toPlainText())
            self.title_input.clear()
            self.content_input.clear()
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "Save note", str(error))

    def refresh(self) -> None:
        self.items.clear()
        for note in self.manager.list_all():
            item = QListWidgetItem(note["title"])
            item.setData(Qt.ItemDataRole.UserRole, note)
            self.items.addItem(item)

    def load_note(self, item: QListWidgetItem) -> None:
        note = item.data(Qt.ItemDataRole.UserRole)
        self.title_input.setText(note["title"])
        self.content_input.setPlainText(note["content"])

    def delete_note(self) -> None:
        item = self.items.currentItem()
        if item is None:
            return
        note = item.data(Qt.ItemDataRole.UserRole)
        if QMessageBox.question(self, "Delete note", f"Delete '{note['title']}'?") == QMessageBox.StandardButton.Yes:
            self.manager.delete(int(note["id"]))
            self.refresh()
            self.title_input.clear()
            self.content_input.clear()


class TasksWidget(QWidget):
    def __init__(self, manager: TaskManager) -> None:
        super().__init__()
        self.manager = manager
        self._loading = False
        layout = QVBoxLayout(self)
        title = QLabel("Tasks")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)
        controls = QHBoxLayout()
        self.task_input = QLineEdit()
        self.task_input.setPlaceholderText("Add a task...")
        self.task_input.returnPressed.connect(self.add_task)
        controls.addWidget(self.task_input, 1)
        add = QPushButton("Add task")
        add.setObjectName("Primary")
        add.clicked.connect(self.add_task)
        controls.addWidget(add)
        delete = QPushButton("Delete selected")
        delete.clicked.connect(self.delete_task)
        controls.addWidget(delete)
        layout.addLayout(controls)
        self.items = QListWidget()
        self.items.itemChanged.connect(self.toggle_task)
        layout.addWidget(self.items, 1)
        self.refresh()

    def add_task(self) -> None:
        try:
            self.manager.add(self.task_input.text())
            self.task_input.clear()
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "Add task", str(error))

    def refresh(self) -> None:
        self._loading = True
        self.items.clear()
        for task in self.manager.list_all():
            item = QListWidgetItem(task["title"])
            item.setData(Qt.ItemDataRole.UserRole, task["id"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            item.setCheckState(Qt.CheckState.Checked if task["completed"] else Qt.CheckState.Unchecked)
            self.items.addItem(item)
        self._loading = False

    def toggle_task(self, item: QListWidgetItem) -> None:
        if not self._loading:
            self.manager.set_completed(int(item.data(Qt.ItemDataRole.UserRole)), item.checkState() == Qt.CheckState.Checked)

    def delete_task(self) -> None:
        item = self.items.currentItem()
        if item is not None:
            self.manager.delete(int(item.data(Qt.ItemDataRole.UserRole)))
            self.refresh()
