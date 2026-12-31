"""Structured JSON logging guaranteed to output cleanly even under uvicorn --reload."""

from datetime import datetime, timezone
import json
import logging
import os
import sys


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("request_id", "conversation_id", "user_id", "duration_ms", "path", "method", "status_code"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging() -> None:
    level = os.getenv("LOG_LEVEL", "INFO").upper()

    # Always attach a dedicated stdout handler to the `cargomind` logger namespace
    # so uvicorn --reload cannot suppress application logs via existing root handlers.
    cg_logger = logging.getLogger("cargomind")
    cg_logger.setLevel(level)
    cg_logger.propagate = False

    if not cg_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        handler.setFormatter(JsonFormatter())
        cg_logger.addHandler(handler)
