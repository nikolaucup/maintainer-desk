"""Optional JSON config: default repo and stale threshold."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Config:
    """Settings a maintainer repeats on every run."""

    repo: str | None = None
    stale_days: int = 30


def load_config(path: str | None) -> Config:
    """Load config from ``path``; a missing path means defaults."""
    if not path:
        return Config()
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("config file must contain a JSON object")
    stale = data.get("stale_days", 30)
    return Config(repo=data.get("repo"), stale_days=int(stale))
