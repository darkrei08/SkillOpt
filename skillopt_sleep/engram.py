"""Read approved project-scoped Engram chunks as ephemeral optimizer context."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from skillopt_sleep.staging import redact_secrets


def _text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return "\n".join(f"{k}: {_text(v)}" for k, v in value.items())
    if isinstance(value, list):
        return "\n".join(_text(item) for item in value)
    return str(value)


def load_engram_context(chunks_dir: str, *, max_chars: int = 12000) -> str:
    """Read bounded Markdown/JSON chunks without following symlinks or writing."""
    if not chunks_dir or max_chars <= 0:
        return ""
    root = Path(os.path.abspath(os.path.expanduser(chunks_dir)))
    if not root.is_dir() or root.is_symlink():
        return ""
    parts: list[str] = []
    used = 0
    for path in sorted(root.rglob("*")):
        if used >= max_chars or not path.is_file() or path.is_symlink():
            continue
        if path.suffix.lower() not in {".md", ".markdown", ".json"}:
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        if path.suffix.lower() == ".json":
            try:
                raw = _text(json.loads(raw))
            except (ValueError, TypeError):
                continue
        text = str(redact_secrets(raw)).strip()
        if not text:
            continue
        remaining = max_chars - used
        chunk = text[:remaining]
        parts.append(f"### Engram: {path.relative_to(root)}\n{chunk}")
        used += len(chunk)
    return "\n\n".join(parts)
