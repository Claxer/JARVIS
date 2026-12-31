import unittest

from core.tool_registry import Tool, ToolRegistry


class ToolRegistryTests(unittest.TestCase):
    def test_executes_only_registered_tool(self):
        registry = ToolRegistry()
        registry.register(Tool("get_value", "Return a test value", lambda: "safe"))
        self.assertEqual(registry.execute("get_value"), "safe")
        with self.assertRaises(KeyError):
            registry.execute("run_arbitrary_command")

    def test_requires_approval_for_sensitive_tool(self):
        registry = ToolRegistry()
        registry.register(Tool("write_file", "Write a file", lambda: "written", read_only=False, requires_approval=True))
        with self.assertRaises(PermissionError):
            registry.execute("write_file")
        self.assertEqual(registry.execute("write_file", approved=True), "written")

    def test_rejects_duplicate_and_invalid_names(self):
        registry = ToolRegistry()
        registry.register(Tool("known_tool", "Known tool", lambda: True))
        with self.assertRaises(ValueError):
            registry.register(Tool("known_tool", "Duplicate", lambda: False))
        with self.assertRaises(ValueError):
            registry.register(Tool("not a valid name", "Invalid", lambda: False))


if __name__ == "__main__":
    unittest.main()
