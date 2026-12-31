import tempfile
import unittest
from pathlib import Path

from automation.permission_manager import PermissionManager
from coding.code_editor import CodeEditor
from coding.code_reader import CodeReader
from coding.workspace_manager import WorkspaceManager


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name) / "workspace"
        self.root.mkdir()
        (self.root / "main.py").write_text("print('hello')\n", encoding="utf-8")
        self.permissions = PermissionManager(self.root)
        self.workspace = WorkspaceManager(self.permissions)
        self.reader = CodeReader(self.permissions)
        self.editor = CodeEditor(self.permissions)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_reads_authorized_source_file(self):
        self.assertIn("hello", self.reader.read("main.py"))
        self.assertEqual(len(self.workspace.list_files()), 1)

    def test_rejects_path_outside_workspace(self):
        with self.assertRaises(PermissionError):
            self.permissions.validate_path("../outside.txt")

    def test_proposal_does_not_write_until_approved(self):
        proposal = self.editor.propose("main.py", "print('updated')\n")
        self.assertIn("updated", proposal.diff)
        self.assertIn("hello", (self.root / "main.py").read_text(encoding="utf-8"))
        self.editor.apply_approved(proposal)
        self.assertIn("updated", (self.root / "main.py").read_text(encoding="utf-8"))

    def test_stale_proposal_is_rejected(self):
        proposal = self.editor.propose("main.py", "print('updated')\n")
        (self.root / "main.py").write_text("print('changed elsewhere')\n", encoding="utf-8")
        with self.assertRaises(RuntimeError):
            self.editor.apply_approved(proposal)


if __name__ == "__main__":
    unittest.main()
