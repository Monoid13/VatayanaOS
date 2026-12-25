#!/usr/bin/env python3
"""Makes the pages that show Vatayana's own windows inside KDE's Settings, one small file each.

  python3 tools/settings-pages/make.py <root>

<root> is an unpacked Vatayana or Kubuntu of the same version, with these packages installed in it, never the one that gets
packed: g++ libkf6kcmutils-dev libpython3-dev pkgconf qt6-base-dev. Run it again after changing page.cpp, or the name,
description or translation of a page. The .desktop files here say where each page is; the smallest weight comes first.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from translate import OVERLAY, languages  # noqa: E402

PLUGINS = "usr/lib/x86_64-linux-gnu/qt6/plugins/plasma/kcms/systemsettings"
BUILD = r"""set -e
cd /tmp/settings-pages
/usr/lib/qt6/libexec/moc -DAPP page.cpp -o page.moc $(pkg-config --cflags-only-I Qt6Widgets) -I/usr/include/KF6/KCoreAddons
g++ -std=c++20 -O2 -fPIC -shared -DQT_PLUGIN -DAPP="\"$1\"" -I. $(pkg-config --cflags Qt6Widgets Qt6Qml python3-embed) \
    -I/usr/include/KF6/KCMUtils -I/usr/include/KF6/KCMUtilsCore -I/usr/include/KF6/KCoreAddons -I/usr/include/KF6/KConfigCore \
    -I/usr/include/KF6/KConfig -I/usr/include/KF6/KCMUtilsQuick page.cpp -o "$2.so" -Wl,--as-needed -Wl,-s \
    -lKF6KCMUtils -lKF6KCMUtilsCore -lKF6CoreAddons $(pkg-config --libs Qt6Widgets python3-embed)
"""


def about(page):
    says = dict(line.split("=", 1) for line in page.read_text().splitlines()[1:])
    plugin, spoken = {"Icon": says["Icon"]}, languages()
    for key, name in (("Name", "Name"), ("Comment", "Description")):
        plugin[name] = says[key]
        plugin.update({f"{name}[{language}]": said[says[key]] for language, said in spoken.items() if says[key] in said})
    return {"KPlugin": plugin, "X-KDE-System-Settings-Parent-Category": says["X-KDE-System-Settings-Parent-Category"],
            "X-KDE-Weight": int(says["X-KDE-Weight"]), "X-KDE-Keywords": says["Keywords"].strip(";").replace(";", ",")}


def main():
    root = Path(sys.argv[1]).resolve()
    room, to = root / "tmp/settings-pages", OVERLAY / PLUGINS
    to.mkdir(parents=True, exist_ok=True)
    for page in sorted(HERE.glob("*.desktop")):
        app = page.stem
        shutil.rmtree(room, ignore_errors=True)
        room.mkdir(parents=True)
        shutil.copy(HERE / "page.cpp", room)
        (room / "page.json").write_text(json.dumps(about(page), ensure_ascii=False))
        name = "vatayana_" + app.replace("-", "_")
        subprocess.run(["chroot", root, "/bin/sh", "-c", BUILD, "sh", app, name], check=True,
                       env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "HOME": "/root"})
        shutil.copyfile(room / (name + ".so"), to / (name + ".so"))
        os.chmod(to / (name + ".so"), 0o644)
        print(name, (to / (name + ".so")).stat().st_size, "bytes")
    shutil.rmtree(room)


main()
