"""Load profile/settings.yaml (your personal details and preferences)."""
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


@lru_cache
def settings():
    p = ROOT / "profile/settings.yaml"
    if not p.exists():
        raise SystemExit("Missing profile/settings.yaml: copy profile/settings.example.yaml and fill it in.")
    return yaml.safe_load(p.read_text())
