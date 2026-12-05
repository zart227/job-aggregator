from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "search.yaml"


def config_path_for_profile(profile: str | None) -> Path:
    if not profile:
        return DEFAULT_CONFIG_PATH
    profile_path = PROJECT_ROOT / "config" / "profiles" / f"{profile}.yaml"
    if profile_path.is_file():
        return profile_path
    return DEFAULT_CONFIG_PATH


@lru_cache(maxsize=8)
def load_config(path: str | Path | None = None) -> dict[str, Any]:
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with cfg_path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_output_dir(
    config: dict[str, Any],
    output_dir: str | Path | None = None,
    profile: str | None = None,
) -> Path:
    base = Path(output_dir or config.get("digest", {}).get("output_dir", "data/digests"))
    if profile:
        base = base / profile
    return base


def enabled_categories(config: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    config = config or load_config()
    cats = config.get("technology_categories") or {}
    return {k: v for k, v in cats.items() if v.get("enabled", True)}


def enabled_source_names(config: dict[str, Any] | None = None) -> list[str]:
    config = config or load_config()
    sources = config.get("sources") or {}
    return [name for name, meta in sources.items() if meta.get("enabled", True)]