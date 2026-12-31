import tempfile
import unittest
from pathlib import Path

from memory.database import Database
from memory.memory_manager import MemoryManager
from memory.knowledge_manager import KnowledgeManager
from assistant_modules.notes_manager import NotesManager
from assistant_modules.task_manager import TaskManager


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_memory_persists_and_can_be_searched(self):
        manager = MemoryManager(self.database)
        memory_id = manager.save("Preferred editor", "Visual Studio Code", "Preferences")
        self.assertGreater(memory_id, 0)
        results = manager.search("Visual Studio Code")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["key"], "Preferred editor")

    def test_memory_upsert_updates_existing_record(self):
        manager = MemoryManager(self.database)
        manager.save("Current project", "First version", "Projects")
        manager.save("Current project", "Second version", "Projects")
        results = manager.search("Current project")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["value"], "Second version")

    def test_knowledge_notes_and_tasks(self):
        knowledge = KnowledgeManager(self.database)
        knowledge.add("Python notes", "Functions group reusable code.", "Programming")
        self.assertEqual(len(knowledge.search("reusable code")), 1)
        notes = NotesManager(self.database)
        self.assertGreater(notes.add("Study plan", "Review Python basics."), 0)
        tasks = TaskManager(self.database)
        task_id = tasks.add("Finish JARVIS tests")
        self.assertTrue(tasks.set_completed(task_id, True))
        self.assertEqual(tasks.list_all()[0]["completed"], 1)


if __name__ == "__main__":
    unittest.main()
