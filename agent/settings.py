"""Load profile/settings.yaml (your personal details and preferences)."""
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


@lru_cache
def settings():
    p = ROOT / "profile/settings.yaml"
    if not p.exists():
        raise SystemExit("Missing profile/settings.yaml (see the README, step 3).")
    s = yaml.safe_load(p.read_text())
    if (s.get("name") or "").strip() == "Jordan Lee":
        raise SystemExit("profile/settings.yaml still has the example person (Jordan Lee). "
                         "Fill in your own details first (see the README, step 3).")
    return s
