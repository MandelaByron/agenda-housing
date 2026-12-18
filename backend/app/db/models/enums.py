# app/models/enums.py

from enum import Enum


class ScrapeStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


class SourceType(str, Enum):
    HTML = "html"
    PDF = "pdf"
    MIXED = "mixed"