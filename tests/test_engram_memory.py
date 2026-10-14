from pathlib import Path

from skillopt_sleep.engram import load_engram_context


def test_load_engram_context_reads_bounded_project_chunks(tmp_path: Path):
    chunks = tmp_path / ".engram" / "chunks"
    chunks.mkdir(parents=True)
    (chunks / "decision.md").write_text("Use validation gates.", encoding="utf-8")
    (chunks / "memory.json").write_text('{"topic": "routing", "value": "use Pi"}', encoding="utf-8")

    context = load_engram_context(str(chunks), max_chars=1000)

    assert "### Engram: decision.md" in context
    assert "Use validation gates." in context
    assert "topic: routing" in context
    assert "value: use Pi" in context


def test_load_engram_context_ignores_symlinks_and_unconfigured_paths(tmp_path: Path):
    chunks = tmp_path / "chunks"
    chunks.mkdir()
    (chunks / "safe.md").write_text("safe", encoding="utf-8")
    outside = tmp_path / "outside.md"
    outside.write_text("secret", encoding="utf-8")
    (chunks / "link.md").symlink_to(outside)

    assert "secret" not in load_engram_context(str(chunks), max_chars=1000)
    assert load_engram_context("", max_chars=1000) == ""


def test_load_engram_context_redacts_secret_shaped_values(tmp_path: Path):
    chunks = tmp_path / "chunks"
    chunks.mkdir()
    (chunks / "secret.md").write_text(
        "OPENAI_API_KEY=sk-1234567890abcdef\n", encoding="utf-8"
    )

    context = load_engram_context(str(chunks), max_chars=1000)

    assert "sk-1234567890abcdef" not in context
    assert "[REDACTED_OPENAI_KEY]" in context


def test_load_engram_context_is_bounded(tmp_path: Path):
    chunks = tmp_path / "chunks"
    chunks.mkdir()
    (chunks / "large.md").write_text("x" * 100, encoding="utf-8")

    context = load_engram_context(str(chunks), max_chars=20)

    assert len(context) <= 20 + len("### Engram: large.md\n")
