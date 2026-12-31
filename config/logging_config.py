from __future__ import annotations

import logging
import re

from config.settings import AppSettings


class SecretRedactionFilter(logging.Filter):
    _patterns = (
        re.compile(r"(?i)(api[_-]?key\s*[=:]\s*)[^\s,;]+"),
        re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[^\s,;]+"),
    )

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        for pattern in self._patterns:
            message = pattern.sub(r"\1[REDACTED]", message)
        record.msg = message
        record.args = ()
        return True


def configure_logging(settings: AppSettings) -> None:
    root = logging.getLogger()
    if root.handlers:
        return
    root.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    file_handler = logging.FileHandler(settings.logs_dir / "jarvis.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    redaction = SecretRedactionFilter()
    file_handler.addFilter(redaction)
    console_handler.addFilter(redaction)
    root.addHandler(file_handler)
    root.addHandler(console_handler)
