"""Create your job-agent folder and check everything works.

    python -m agent.setup init     make ~/job-agent with profile templates and dashboard shortcuts
    python -m agent.setup check    report what's ready and what's missing
"""
import shutil
import stat
import sys
from pathlib import Path

from agent.settings import CODE, HOME


def init():
    for d in ("profile", "config", "data/tailored", "data/questions", "data/runs"):
        (HOME / d).mkdir(parents=True, exist_ok=True)
    made = []
    for src, dst in (("settings.yaml", "profile/settings.yaml"), ("master_profile.md", "profile/master_profile.md"),
                     ("company_rules.yaml", "config/company_rules.yaml")):
        target = HOME / dst
        if not target.exists():
            shutil.copy(CODE / "templates" / src, target)
            made.append(dst)
    py = Path(sys.executable)
    bat = HOME / "start-dashboard.bat"
    bat.write_text(f'@echo off\r\nREM Double-click to open your job dashboard.\r\ncd /d "{CODE}"\r\n'
                   f'"{py}" -m agent.dashboard\r\npause\r\n', encoding="utf-8")
    cmd = HOME / "start-dashboard.command"
    cmd.write_text(f'#!/bin/bash\n# Double-click to open your job dashboard.\ncd "{CODE}"\n"{py}" -m agent.dashboard\n',
                   encoding="utf-8")
    cmd.chmod(cmd.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"Your job-agent folder: {HOME}")
    print("Created: " + (", ".join(made) if made else "nothing new (already set up)"))
    print(f"Dashboard shortcut: {bat if sys.platform.startswith('win') else cmd}")


def check():
    ok = True
    def line(good, text):
        nonlocal ok
        ok &= good
        print(("OK    " if good else "TODO  ") + text)
    try:
        import yaml, pydantic  # noqa: F401
        line(True, "Python packages installed")
    except ImportError:
        line(False, f"Install packages: {sys.executable} -m pip install -r {CODE / 'requirements.txt'}")
    s = HOME / "profile/settings.yaml"
    try:
        import yaml
        name = (yaml.safe_load(s.read_text(encoding="utf-8")) or {}).get("name", "") if s.exists() else ""
    except Exception:
        name = ""
    line(bool(name) and name.strip() != "Jordan Lee", f"Settings filled in ({s})")
    m = HOME / "profile/master_profile.md"
    line(m.exists() and "# Master profile: Jordan Lee" not in m.read_text(encoding="utf-8"),
         f"Master profile filled in ({m})")
    line((HOME / "config/search.yaml").exists(), "Search filters written (config/search.yaml)")
    line((HOME / "config/companies.yaml").exists(), "Company job boards found (config/companies.yaml)")
    from agent.render import _browser
    b = _browser()
    try:
        import playwright  # noqa: F401
        b = b or "Playwright"
    except ImportError:
        pass
    line(bool(b), f"PDF maker: {b}" if b else "No Chrome/Edge found: resumes will be saved as HTML (print to PDF)")
    print("\nReady." if ok else "\nSome steps left.")


if __name__ == "__main__":
    {"init": init, "check": check}[(sys.argv[1:] or ["check"])[0]]()
