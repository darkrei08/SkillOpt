"""Read approved project-scoped Engram chunks as ephemeral optimizer context."""
from __future__ import annotations

import gzip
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
    """Read bounded Markdown/JSON/JSONL chunks (including .gz) without following symlinks or writing."""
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
        name_lower = path.name.lower()
        is_gz = name_lower.endswith(".gz")
        base_name = name_lower[:-3] if is_gz else name_lower
        base_suffix = Path(base_name).suffix.lower()
        if base_suffix not in {".md", ".markdown", ".json", ".jsonl"}:
            continue
        try:
            if is_gz:
                with gzip.open(path, "rt", encoding="utf-8") as f:
                    raw = f.read()
            else:
                raw = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        if base_suffix == ".json":
            try:
                raw = _text(json.loads(raw))
            except (ValueError, TypeError):
                continue
        elif base_suffix == ".jsonl":
            try:
                lines = [json.loads(line) for line in raw.splitlines() if line.strip()]
                raw = "\n".join(_text(item) for item in lines if _text(item))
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
