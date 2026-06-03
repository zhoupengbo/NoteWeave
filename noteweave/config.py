from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class NoteWeaveConfig:
    exclude: list[str] = field(default_factory=list)
    max_todos: int = 0
    min_words: int = 0
    fail_on_orphans: bool = False
    fail_on_quality_issues: bool = False


def load_config(root: str | Path, config_path: str | Path | None = None) -> NoteWeaveConfig:
    path = Path(config_path).expanduser() if config_path else Path(root).expanduser() / "noteweave.toml"
    if not path.exists():
        return NoteWeaveConfig()

    try:
        import tomllib
    except ModuleNotFoundError:
        data = _parse_simple_toml(path.read_text(encoding="utf-8"))
    else:
        data = tomllib.loads(path.read_text(encoding="utf-8"))

    tool = data.get("tool", {})
    section: dict[str, Any] = tool.get("noteweave", data.get("noteweave", {}))
    return NoteWeaveConfig(
        exclude=list(section.get("exclude", [])),
        max_todos=int(section.get("max_todos", 0)),
        min_words=int(section.get("min_words", 0)),
        fail_on_orphans=bool(section.get("fail_on_orphans", False)),
        fail_on_quality_issues=bool(section.get("fail_on_quality_issues", False)),
    )


def _parse_simple_toml(text: str) -> dict[str, Any]:
    data: dict[str, Any] = {}
    section: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].split(".")
            cursor = data
            for part in section:
                cursor = cursor.setdefault(part, {})
            continue
        if "=" not in line:
            continue
        key, raw_value = [part.strip() for part in line.split("=", 1)]
        cursor = data
        for part in section:
            cursor = cursor.setdefault(part, {})
        cursor[key] = _parse_value(raw_value)
    return data


def _parse_value(raw_value: str) -> Any:
    value = raw_value.split("#", 1)[0].strip()
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if value.startswith("[") and value.endswith("]"):
        items = value[1:-1].strip()
        if not items:
            return []
        return [_strip_quotes(item.strip()) for item in items.split(",")]
    if value.isdigit():
        return int(value)
    return _strip_quotes(value)


def _strip_quotes(value: str) -> str:
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        return value[1:-1]
    return value
