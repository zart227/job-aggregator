from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "search.yaml"


@lru_cache(maxsize=4)
def load_config(path: str | Path | None = None) -> dict[str, Any]:
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with cfg_path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def enabled_categories(config: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    config = config or load_config()
    cats = config.get("technology_categories") or {}
    return {k: v for k, v in cats.items() if v.get("enabled", True)}


def enabled_source_names(config: dict[str, Any] | None = None) -> list[str]:
    config = config or load_config()
    sources = config.get("sources") or {}
    return [name for name, meta in sources.items() if meta.get("enabled", True)]