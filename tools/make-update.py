#!/usr/bin/python3
"""Lists Vatayana's own files in a finished system, and packs them up as an update.

  tools/make-update.py list <system folder>            write the list the updater compares with
  tools/make-update.py pack <system folder> <folder>   make vatayana-update-<Ubuntu version>.json and the update itself

build.sh runs both. Attach the two files to a GitHub release, and computers with an older Vatayana
fetch them within a day.
"""
import hashlib
import json
import re
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
MANIFEST = "usr/share/vatayana/manifest"
# Made while building, so not in overlay/
MADE = ["usr/local/share/applications/*.desktop", "etc/xdg/kcm-about-distrorc", "etc/default/earlyoom",
        "usr/share/locale/*/LC_MESSAGES/vatayana.mo", "usr/share/sddm/themes/vatayana/Words.js"]
# Belongs to the installer or to one computer
SKIP = ("etc/calamares/", "etc/skel/")


def files(system):
    names = {str(f.relative_to(HERE / "overlay")) for f in (HERE / "overlay").rglob("*") if f.is_file()}
    for pattern in MADE:
        names |= {str(f.relative_to(system)) for f in system.glob(pattern)}
    return sorted(n for n in names if n != MANIFEST and not n.startswith(SKIP))


def main():
    system = Path(sys.argv[2])
    if sys.argv[1] == "list":
        (system / MANIFEST).write_text("".join(
            f"{hashlib.sha256((system / n).read_bytes()).hexdigest()}  {n}\n" for n in files(system)))
        (system / MANIFEST).chmod(0o644)
        return
    out = Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    version = (system / "usr/share/vatayana/version").read_text().strip()
    ubuntu = re.search(r'^VERSION_ID="?([0-9.]+)', (system / "usr/lib/os-release").read_text(), re.M)[1]
    package = out / f"vatayana-update-{version}-for-{ubuntu}.tar.xz"

    def plain(entry):
        entry.uid = entry.gid = entry.mtime = 0
        entry.uname = entry.gname = "root"
        return entry
    with tarfile.open(package, "w:xz") as tar:
        for name in [*files(system), MANIFEST]:
            tar.add(system / name, name, recursive=False, filter=plain)
    (out / f"vatayana-update-{ubuntu}.json").write_text(json.dumps(
        {"version": version, "file": package.name, "sha256": hashlib.sha256(package.read_bytes()).hexdigest()}, indent=1) + "\n")


main()
