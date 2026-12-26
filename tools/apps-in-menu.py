#!/usr/bin/env python3
"""Prints the apps in the Start menu that don't have one of Vatayana's own icons. Used by check-system.sh.

  python3 -I tools/apps-in-menu.py <folder with the unpacked system> [all]
"""
import sys
from pathlib import Path

root = Path(sys.argv[1])
drawn = {f.stem for f in root.glob("usr/share/icons/Vatayana/scalable/*/*.svg")}
apps = {}
for folder in ("var/lib/snapd/desktop/applications", "usr/share/applications", "usr/local/share/applications"):      # the last one wins
    for file in sorted((root / folder).glob("*.desktop")):
        lines = file.read_text(errors="replace").split("[Desktop Entry]", 1)[-1].split("\n[", 1)[0].splitlines()
        entry = dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))
        shown = ("true" not in (entry.get("NoDisplay", "").strip().lower(), entry.get("Hidden", "").strip().lower())
                 and entry.get("Type", "").strip() == "Application" and "KDE" in (entry.get("OnlyShowIn") or "KDE") and "KDE" not in entry.get("NotShowIn", ""))
        apps[file.name] = (entry.get("Name", ""), entry.get("Icon", "")) if shown else None
for file, app in sorted(apps.items()):
    if app and (app[1] not in drawn or "all" in sys.argv):
        print(f"{app[0]} ({file}: {app[1]})")
