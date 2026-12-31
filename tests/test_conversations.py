import tempfile
import unittest
from pathlib import Path

from memory.database import Database
from core.conversation_manager import ConversationManager


class ConversationManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "test.db")
        self.manager = ConversationManager(self.database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_conversation(self):
        conversation_id = self.manager.create("Python Project")

        self.assertGreater(conversation_id, 0)

        conversation = self.manager.get_conversation(conversation_id)
        self.assertEqual(conversation["title"], "Python Project")

    def test_add_message_and_generate_title(self):
        conversation_id = self.manager.create()

        message_id = self.manager.add_message(
            conversation_id,
            "user",
            "Help me build a Python application",
        )

        self.assertGreater(message_id, 0)

        conversation = self.manager.get_conversation(conversation_id)
        self.assertEqual(
            conversation["title"],
            "Help me build a Python application",
        )

        self.assertEqual(self.manager.count_messages(conversation_id), 1)

    def test_retrieve_messages_in_chronological_order(self):
        conversation_id = self.manager.create()

        self.manager.add_message(conversation_id, "user", "First")
        self.manager.add_message(conversation_id, "assistant", "Second")
        self.manager.add_message(conversation_id, "user", "Third")

        messages = self.manager.get_messages(conversation_id)

        self.assertEqual(
            [message["content"] for message in messages],
            ["First", "Second", "Third"],
        )

    def test_message_pagination(self):
        conversation_id = self.manager.create()

        first_id = self.manager.add_message(conversation_id, "user", "First")
        self.manager.add_message(conversation_id, "assistant", "Second")
        self.manager.add_message(conversation_id, "user", "Third")

        messages = self.manager.get_messages(
            conversation_id,
            limit=2,
            before_id=first_id + 3,
        )

        self.assertEqual(
            [message["content"] for message in messages],
            ["Second", "Third"],
        )

    def test_rename_conversation(self):
        conversation_id = self.manager.create("Old title")

        result = self.manager.rename(conversation_id, "New title")

        self.assertTrue(result)
        self.assertEqual(
            self.manager.get_conversation(conversation_id)["title"],
            "New title",
        )

    def test_search_conversations_by_message(self):
        first_id = self.manager.create("First")
        second_id = self.manager.create("Second")

        self.manager.add_message(first_id, "user", "Learning Python")
        self.manager.add_message(second_id, "user", "Learning Java")

        results = self.manager.list_conversations(search="Python")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], first_id)

    def test_search_conversations_by_title(self):
        self.manager.create("Python Development")
        self.manager.create("Java Development")

        results = self.manager.list_conversations(search="Python")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Python Development")

    def test_delete_conversation(self):
        conversation_id = self.manager.create("Temporary")

        self.manager.add_message(conversation_id, "user", "Delete this")

        self.assertTrue(self.manager.delete(conversation_id))
        self.assertIsNone(self.manager.get_conversation(conversation_id))
        self.assertEqual(self.manager.count_messages(conversation_id), 0)

    def test_reject_empty_messages(self):
        conversation_id = self.manager.create()

        with self.assertRaises(ValueError):
            self.manager.add_message(conversation_id, "user", "   ")

    def test_reject_invalid_message_roles(self):
        conversation_id = self.manager.create()

        with self.assertRaises(ValueError):
            self.manager.add_message(conversation_id, "admin", "Invalid role")

    def test_reject_invalid_limits(self):
        conversation_id = self.manager.create()

        with self.assertRaises(ValueError):
            self.manager.get_messages(conversation_id, limit=0)

    def test_missing_conversation_can_be_recreated(self):
        conversation_id = self.manager.ensure_conversation(999999)

        self.assertGreater(conversation_id, 0)
        self.assertIsNotNone(self.manager.get_conversation(conversation_id))


if __name__ == "__main__":
    unittest.main()
