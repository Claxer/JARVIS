from __future__ import annotations

import unittest

from ai.providers.base_provider import AIProviderError
from core.assistant import AssistantService


class FakeAIManager:
    def __init__(self, response="Test AI response", error=None, on_generate=None):
        self.response = response
        self.error = error
        self.on_generate = on_generate
        self.calls = []

    def generate(self, messages):
        self.calls.append(messages)

        if self.on_generate:
            self.on_generate()

        if self.error:
            raise self.error

        return self.response


class FakeConversations:
    def __init__(self):
        self.messages = []
        self.next_id = 1

    def ensure_conversation(self, conversation_id=None):
        return conversation_id or self.next_id

    def add_message(self, conversation_id, role, content):
        self.messages.append({
            "id": len(self.messages) + 1,
            "role": role,
            "content": content,
        })

    def get_messages(self, conversation_id, limit=30):
        return self.messages[-limit:]


class FakeMemories:
    def __init__(self, items=None):
        self.items = items or []

    def search(self, query, limit=5):
        return self.items[:limit]

    def list_all(self, limit=5):
        return self.items[:limit]


class FakeKnowledge:
    def __init__(self, items=None):
        self.items = items or []

    def search(self, query, limit=4):
        return self.items[:limit]

    def list_all(self, limit=3):
        return self.items[:limit]


class FakeTools:
    def __init__(self):
        self.calls = []

    def execute(self, tool_name, **kwargs):
        self.calls.append((tool_name, kwargs))

        if tool_name == "open_application":
            return f"Opened {kwargs['name']}"

        if tool_name == "get_system_information":
            return {
                "operating_system": "Windows 11",
                "processor": "Test CPU",
            }

        if tool_name == "list_workspace_files":
            return [
                {"name": "main.py", "is_directory": False},
                {"name": "data", "is_directory": True},
            ]

        raise ValueError(f"Unexpected tool: {tool_name}")


class AssistantServiceTests(unittest.TestCase):
    def setUp(self):
        self.ai = FakeAIManager()
        self.conversations = FakeConversations()
        self.memories = FakeMemories()
        self.knowledge = FakeKnowledge()
        self.tools = FakeTools()

        self.assistant = AssistantService(
            ai_manager=self.ai,
            conversations=self.conversations,
            memories=self.memories,
            knowledge=self.knowledge,
            tools=self.tools,
        )

    def test_process_normal_message(self):
        answer, conversation_id = self.assistant.process_message(
            "Hello JARVIS"
        )

        self.assertEqual(answer, "Test AI response")
        self.assertEqual(conversation_id, 1)
        self.assertEqual(len(self.ai.calls), 1)
        self.assertEqual(
            self.conversations.messages[-1]["role"],
            "assistant",
        )

    def test_reject_empty_message(self):
        with self.assertRaises(ValueError):
            self.assistant.process_message("   ")

        self.assertEqual(len(self.ai.calls), 0)

    def test_reject_non_string_message(self):
        with self.assertRaises(ValueError):
            self.assistant.process_message(None)

        self.assertEqual(len(self.ai.calls), 0)

    def test_reject_message_exceeding_limit(self):
        message = "A" * (self.assistant.MAX_MESSAGE_LENGTH + 1)

        with self.assertRaises(ValueError):
            self.assistant.process_message(message)

        self.assertEqual(len(self.ai.calls), 0)

    def test_emergency_stop_blocks_new_request(self):
        self.assistant.stop()

        answer, conversation_id = self.assistant.process_message(
            "Hello JARVIS"
        )

        self.assertIn("Emergency stop is active", answer)
        self.assertEqual(conversation_id, 0)
        self.assertEqual(len(self.ai.calls), 0)

    def test_emergency_stop_interrupts_finished_provider_request(self):
        self.ai.on_generate = self.assistant.stop

        answer, conversation_id = self.assistant.process_message(
            "Hello JARVIS"
        )

        self.assertIn("interrupted", answer.lower())
        self.assertEqual(conversation_id, 1)
        self.assertEqual(
            self.conversations.messages[-1]["content"],
            answer,
        )

    def test_provider_error_returns_readable_message(self):
        self.ai.error = AIProviderError("Test provider failure")

        answer, conversation_id = self.assistant.process_message(
            "Hello JARVIS"
        )

        self.assertEqual(answer, "Test provider failure")
        self.assertEqual(conversation_id, 1)

    def test_unexpected_error_returns_generic_message(self):
        self.ai.error = RuntimeError("Internal test details")

        answer, conversation_id = self.assistant.process_message(
            "Hello JARVIS"
        )

        self.assertIn("unexpected internal error", answer.lower())
        self.assertNotIn("Internal test details", answer)
        self.assertEqual(conversation_id, 1)

    def test_open_application_uses_registered_tool(self):
        answer, _ = self.assistant.process_message(
            "Open Notepad"
        )

        self.assertEqual(answer, "Opened notepad")
        self.assertEqual(
            self.tools.calls,
            [("open_application", {"name": "notepad"})],
        )
        self.assertEqual(len(self.ai.calls), 0)

    def test_system_information_uses_registered_tool(self):
        answer, _ = self.assistant.process_message(
            "Show system information"
        )

        self.assertIn("Windows 11", answer)
        self.assertIn("Test CPU", answer)
        self.assertEqual(len(self.ai.calls), 0)

    def test_workspace_files_use_registered_tool(self):
        answer, _ = self.assistant.process_message(
            "List workspace files"
        )

        self.assertIn("main.py", answer)
        self.assertIn("[Folder] data", answer)
        self.assertEqual(len(self.ai.calls), 0)

    def test_history_limit_is_configurable(self):
        assistant = AssistantService(
            self.ai,
            self.conversations,
            self.memories,
            self.knowledge,
            self.tools,
            history_limit=5,
        )

        self.assertEqual(assistant.history_limit, 5)

    def test_history_limit_is_capped(self):
        assistant = AssistantService(
            self.ai,
            self.conversations,
            self.memories,
            self.knowledge,
            self.tools,
            history_limit=500,
        )

        self.assertEqual(assistant.history_limit, 100)

    def test_invalid_history_limit_uses_default(self):
        assistant = AssistantService(
            self.ai,
            self.conversations,
            self.memories,
            self.knowledge,
            self.tools,
            history_limit=True,
        )

        self.assertEqual(
            assistant.history_limit,
            assistant.DEFAULT_HISTORY_LIMIT,
        )

    def test_memory_and_knowledge_are_added_to_context(self):
        self.memories.items = [{
            "category": "preference",
            "key": "editor",
            "value": "Visual Studio Code",
        }]

        self.knowledge.items = [{
            "title": "Project Notes",
            "category": "documentation",
            "content": "JARVIS is a personal AI assistant.",
        }]

        self.assistant.process_message("Tell me about my project")

        context = self.ai.calls[0]
        system_message = context[0]["content"]

        self.assertIn("Visual Studio Code", system_message)
        self.assertIn("JARVIS is a personal AI assistant", system_message)

    def test_reset_stop_allows_new_requests(self):
        self.assistant.stop()
        self.assistant.reset_stop()

        answer, _ = self.assistant.process_message("Hello JARVIS")

        self.assertEqual(answer, "Test AI response")
        self.assertEqual(len(self.ai.calls), 1)


if __name__ == "__main__":
    unittest.main()
