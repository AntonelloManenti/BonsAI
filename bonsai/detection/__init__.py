"""Declarative detection registry for local AI inference engines and agent harnesses."""

from bonsai.detection.detector import (
    STANDALONE_EXTENSIONS,
    detect_builtin_engine_status,
    get_my_pc_snapshot,
)
from bonsai.detection.registry import (
    REGISTRY,
    RegistryEntry,
    get_entries_by_category,
    get_entry,
)

__all__ = [
    "REGISTRY",
    "RegistryEntry",
    "STANDALONE_EXTENSIONS",
    "detect_builtin_engine_status",
    "get_entries_by_category",
    "get_entry",
    "get_my_pc_snapshot",
]
