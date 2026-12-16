"""Where your job-agent files live, and your personal settings.

Your data lives in a folder of its own (default: ~/job-agent), separate from the skill's code:
  profile/settings.yaml       your goals, contact line, education, location, notes
  profile/master_profile.md   everything true about you (tailoring only uses this)
  config/                     companies to watch, filters, company limits
  data/                       jobs, your decisions, daily logs, tailored applications
Set JOB_AGENT_HOME to use a different folder.
"""
import os
from functools import lru_cache
from pathlib import Path

import yaml

HOME = Path(os.environ.get("JOB_AGENT_HOME") or Path.home() / "job-agent").expanduser()
CODE = Path(__file__).resolve().parent.parent      # the skill folder
ROOT = HOME                                         # older modules use ROOT for the data folder


@lru_cache
def settings():
    p = HOME / "profile/settings.yaml"
    if not p.exists():
        raise SystemExit(f"No profile yet at {p}. Run setup first: python -m agent.setup init")
    s = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    if (s.get("name") or "").strip() == "Jordan Lee":
        raise SystemExit(f"{p} still has the example person (Jordan Lee). Fill in your own details first.")
    return s
