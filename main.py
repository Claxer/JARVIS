from __future__ import annotations

import logging
import sys

from config.logging_config import configure_logging
from config.settings import load_settings


def main() -> int:
    settings = load_settings()
    configure_logging(settings)
    logger = logging.getLogger("jarvis")
    try:
        from PySide6.QtWidgets import QApplication
        from interface.main_window import MainWindow
    except ImportError as error:
        logger.exception("A required desktop dependency is missing.")
        print("JARVIS could not start because a required dependency is missing.")
        print("Activate your virtual environment and run: pip install -r requirements.txt")
        print(f"Details: {error}")
        return 1

    app = QApplication(sys.argv)
    app.setApplicationName("JARVIS")
    app.setOrganizationName("JARVIS Personal")
    window = MainWindow(settings)
    window.show()
    logger.info("JARVIS desktop application started.")
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
