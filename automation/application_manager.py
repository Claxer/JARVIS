from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


class ApplicationManager:
    """Small allowlist of safe application launch actions; no shell command parsing."""

    ALLOWED_APPS = {"vscode", "explorer", "notepad", "calculator"}

    def open_application(self, name: str) -> str:
        app = name.strip().lower()
        if app not in self.ALLOWED_APPS:
            raise ValueError(f"'{name}' is not in the approved application list.")
        if os.name != "nt":
            raise OSError("Application launching in this initial build is supported on Windows.")
        if app == "explorer":
            os.startfile(str(Path.home()))
        elif app == "notepad":
            subprocess.Popen(["notepad.exe"], close_fds=True)
        elif app == "calculator":
            subprocess.Popen(["calc.exe"], close_fds=True)
        else:
            executable = shutil.which("code")
            if not executable:
                raise FileNotFoundError("VS Code command 'code' was not found. Add it to your Windows PATH.")
            subprocess.Popen([executable], close_fds=True)
        return f"Opened {app}."
