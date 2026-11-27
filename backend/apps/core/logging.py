"""Structured logging helpers."""
import json
import logging


class JsonLogFormatter(logging.Formatter):
    """Render log records as one JSON object per line for log aggregators."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            'level': record.levelname,
            'logger': record.name,
            'time': self.formatTime(record, self.datefmt),
            'message': record.getMessage(),
            'module': record.module,
            'process': record.process,
            'thread': record.threadName,
        }
        if record.exc_info:
            payload['exception'] = self.formatException(record.exc_info)
        if record.stack_info:
            payload['stack'] = self.formatStack(record.stack_info)
        return json.dumps(payload, ensure_ascii=False)
