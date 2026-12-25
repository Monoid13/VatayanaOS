"""What Languages, next-language and install-language share: the list of languages, and what can be typed now.

Languages with letters are typed with KDE's keyboard layouts (~/.config/kxkbrc). The others are typed with Fcitx,
which gets the one place KDE has for a typing helper. No Qt in here: next-language has to be quick.
"""
import json
import os
import re
import subprocess
import time
import unicodedata
from pathlib import Path

LIST = Path("/usr/share/vatayana/languages")
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
PROFILE = CONFIG / "fcitx5/profile"
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp")
FCITX = "/usr/share/applications/fcitx5-wayland-launcher.desktop"
CONTROL = ("org.fcitx.Fcitx5", "/controller", "org.fcitx.Fcitx.Controller1")
LAYOUTS = ("org.kde.keyboard", "/Layouts", "org.kde.KeyboardLayouts")
BY_PLACE = ("hangul", "chewing", "cangjie3", "quick-classic")       # these go by the place of a key, not its letter
MOST = 4            # keyboards a layout list can have: a limit of XKB's, and of KDE's Settings


class Language:
    def __init__(self, line):
        first, *others = line.split(" | ")
        code, locale, keyboard, *rest = first.split(None, 5)
        self.code = code
        self.locale = re.sub(r"^([^@]+)", r"\1.UTF-8", locale)          # sr_RS@latin -> sr_RS.UTF-8@latin, as KDE writes it
        layout, _, variant = keyboard.partition(":")
        self.keyboard = (layout, variant)
        # The ways to type it with Fcitx: {name: (package, what it's called)}. The first one is the usual one.
        self.ways = {name: (package, shown) for name, package, shown in (x.split(None, 2) for x in others)}
        if rest:
            self.ways = {rest[0]: (rest[1], rest[2]), **self.ways}
        self.engine = next(iter(self.ways), "")


def table():
    lines = LIST.read_text(encoding="utf-8").splitlines()
    return {x.code: x for x in (Language(line) for line in lines if line.strip() and not line.startswith("#"))}


def bus(target, method, *args):
    """Ask a program in this session. Gives back its answer as plain values, or None if it isn't there."""
    done = subprocess.run(["busctl", "--user", "--json=short", "--timeout=3", "--auto-start=no", "call", *target, method, *map(str, args)],
                          capture_output=True, text=True)
    if done.returncode:
        return None
    try:
        return json.loads(done.stdout)["data"] if done.stdout.strip() else []
    except (ValueError, KeyError):
        return []


def read(file, group, key):
    return subprocess.run(["kreadconfig6", "--file", file, "--group", group, "--key", key], capture_output=True, text=True).stdout.strip()


def write(file, group, key, value):
    subprocess.run(["kwriteconfig6", "--file", file, "--group", group, "--key", key, *(["--delete"] if value is None else [value])], check=True)


def tell(file, group, *keys):
    """KDE's programs read these keys again. (kwriteconfig6 --notify does it too, but on a busy computer one in six got lost.)"""
    changed = ["a{saay}", "1", group, str(len(keys))]
    for key in keys:
        changed += [str(len(key)), *(str(x) for x in key.encode())]
    subprocess.run(["busctl", "--user", "emit", "/" + file, "org.kde.kconfig.notify", "ConfigChanged", *changed], capture_output=True)


def set_helper(program):
    """KDE's one program for typing. None: the usual one, the on-screen keyboard."""
    write("kwinrc", "Wayland", "InputMethod", program)
    tell("kwinrc", "Wayland", "InputMethod")


# KDE's keyboard layouts

def layouts():
    """[(layout, variant)] in use. Until someone chooses, they're the ones from the installer."""
    chosen, variants = read("kxkbrc", "Layout", "LayoutList"), read("kxkbrc", "Layout", "VariantList")
    if not chosen:
        def system(key):
            done = subprocess.run(["busctl", "--json=short", "--timeout=5", "get-property", "org.freedesktop.locale1",
                                   "/org/freedesktop/locale1", "org.freedesktop.locale1", key], capture_output=True, text=True)
            return json.loads(done.stdout)["data"] if done.returncode == 0 else ""
        chosen, variants = system("X11Layout") or "us", system("X11Variant")
    names, kinds = chosen.split(","), variants.split(",")
    return [(name, kinds[i] if i < len(kinds) else "") for i, name in enumerate(names) if name]


def set_layouts(wanted):
    """Written as KDE's Settings does. KWin reads them again when it hears that they've changed."""
    old, names = layouts(), read("kxkbrc", "Layout", "DisplayNames").split(",")
    called = {pair: names[i] for i, pair in enumerate(old) if i < len(names)}
    lists = {"LayoutList": [x for x, _ in wanted], "VariantList": [x for _, x in wanted], "DisplayNames": [called.get(x, "") for x in wanted]}
    for key, values in lists.items():
        # One empty text would be read as a layout without a name.
        write("kxkbrc", "Layout", key, ",".join(values) if values != [""] else None)
    write("kxkbrc", "Layout", "Use", "true")
    tell("kxkbrc", "Layout", *lists, "Use")


def spoken(pair, languages):
    """The language a keyboard is for: ("it", "") -> "it". "" if it's one that isn't in the list."""
    # Several languages share these.
    shared = {"us": "en_US", "gb": "en_GB", "ie": "en_IE", "be": "nl_BE", "ch": "de_CH", "latam": "es_MX", "za": "en_ZA", "nz": "en_NZ", "ara": "ar",
              "fr": "fr", "es": "es", "no": "nb", "in": "hi", "et": "am"}
    if pair[0] in shared and pair[1] in ("", "intl"):
        return shared[pair[0]]
    plain = [x for x in languages.values() if not x.engine]
    return next((x.code for x in plain if x.keyboard == pair), "") or next((x.code for x in plain if x.keyboard == (pair[0], "")), "")


def latin(pair, languages):
    """True if this keyboard types a, b, c. That's so if its language writes its own name with them."""
    import vatayana_names
    code = spoken(pair, languages)
    return not code or unicodedata.name(vatayana_names.name(code, code)[0], "LATIN").startswith("LATIN")


# Fcitx

def read_profile():
    """Fcitx's own file: {section: {key: value}}."""
    found, section = {}, ""
    try:
        lines = PROFILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    for line in lines:
        if re.fullmatch(r"\[.+\]", line):
            section = line[1:-1]
            found[section] = {}
        elif "=" in line and not line.startswith("#") and section:
            key, _, value = line.partition("=")
            found[section][key] = value
    return found


def group_of(profile):
    """The number of the group of languages in use."""
    first = profile.get("GroupOrder", {}).get("0")
    return next((s.split("/")[1] for s, x in profile.items() if re.fullmatch(r"Groups/\d+", s) and x.get("Name") == first), "0")


def items(profile):
    group = group_of(profile)
    numbers = sorted(int(m[1]) for m in (re.fullmatch(rf"Groups/{group}/Items/(\d+)", s) for s in profile) if m)
    return [dict(profile[f"Groups/{group}/Items/{n}"]) for n in numbers]


def engines():
    """What can be typed with Fcitx: ["pinyin", "mozc"]."""
    found = [x.get("Name", "") for x in items(read_profile())]
    if not found and fcitx_runs():          # on a Chinese desktop it starts with its own choice, and writes that down later
        found = [x[0] for x in (bus(CONTROL, "FullInputMethodGroupInfo", "s", "") or [[]] * 5)[4]]
    return [x for x in found if x and not x.startswith("keyboard-")]


def fcitx_runs():
    done = subprocess.run(["busctl", "--user", "status", CONTROL[0]], capture_output=True)
    return done.returncode == 0


def traditional(on):
    """Pinyin with traditional characters. Ctrl+Shift+F changes it while typing. Only while Fcitx isn't running: it writes this file when it ends."""
    file = PROFILE.with_name("conf") / "chttrans.conf"
    text = file.read_text(encoding="utf-8") if file.exists() else ""
    text = re.sub(r"(?m)^(EnabledIM=.*\n|\[EnabledIM\]\n([^\[\n].*\n|\n)*)", "", text)
    if on:
        text += "\n[EnabledIM]\n0=pinyin\n"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")


def set_engines(wanted, languages, pairs, characters=None):
    """Type these with Fcitx from now on. pairs: KDE's layouts, so that the letters typed are the ones on the keys.
    characters: True for traditional ones with Pinyin, False for simplified ones, None leaves it."""
    profile, group = read_profile(), None
    group = group_of(profile)
    old = {x.get("Name"): x for x in items(profile)}
    base = next((x for x in pairs if latin(x, languages)), None)
    default = "-".join(filter(None, base or pairs[0]))
    # Fcitx writes this file itself when it ends, so it has to be gone first. If it's there and KDE's place for a
    # typing helper is given to nobody, it isn't started again.
    set_helper("")
    if fcitx_runs():
        bus(CONTROL, "Exit")
        for _ in range(50):
            if not fcitx_runs():
                break
            time.sleep(.1)
    if characters is not None:
        traditional(characters)
    if not wanted:
        PROFILE.unlink(missing_ok=True)
        set_helper(None)
        return
    if not read("kxkbrc", "Layout", "LayoutList"):
        set_layouts(pairs)                  # until it's written down, KWin has no name for the keyboard, and next-language can't find it
    keys = {}                               # the keyboard each one is typed on
    for name in wanted:
        # Nothing works from Cyrillic or Arabic letters.
        keys[name] = "us" if name in BY_PLACE or base is None else default
    if len(pairs) > 1:
        # KWin tells Fcitx of another layout only after the next key, which would lose the first letter. Fcitx works
        # out the letters by itself if the keyboard isn't the group's own one, so that has to be one that's not used.
        default = next(x for x in (default, *("-".join(filter(None, p)) for p in pairs), "us", "gb", "de") if x not in keys.values())
    entries = [{"Name": "keyboard-" + default, "Layout": ""}]
    entries += [{**old.get(name, {}), "Name": name, "Layout": keys[name]} for name in wanted]
    for section in [s for s in profile if s.startswith(f"Groups/{group}/Items/")]:
        del profile[section]
    top = profile.setdefault(f"Groups/{group}", {"Name": "Default"})
    top.update({"Default Layout": default, "DefaultIM": wanted[-1]})
    order = profile.pop("GroupOrder", {"0": top["Name"]})
    for number, entry in enumerate(entries):
        profile[f"Groups/{group}/Items/{number}"] = entry
    profile["GroupOrder"] = order
    PROFILE.parent.mkdir(parents=True, exist_ok=True)
    new = PROFILE.with_name("profile.new")
    new.write_text("\n".join(f"[{s}]\n" + "".join(f"{k}={v}\n" for k, v in x.items()) for s, x in profile.items()), encoding="utf-8")
    new.replace(PROFILE)
    (RUNTIME / "vatayana-keyboard-borrowed").unlink(missing_ok=True)       # see vatayana-keyboard
    write("kwinrc", "Wayland", "VirtualKeyboardEnabled", "true")
    set_helper(FCITX)
    subprocess.run(["qdbus6", "org.kde.KWin", "/VirtualKeyboard", "org.freedesktop.DBus.Properties.Set",
                    "org.kde.kwin.VirtualKeyboard", "enabled", "true"], capture_output=True)
    # For apps started from now on. vatayana-typing.sh does this at each sign-in.
    subprocess.run(["dbus-update-activation-environment", "--systemd", "XMODIFIERS=@im=fcitx"], capture_output=True)
    # It gives the on-screen keyboard its place back on the lock screen. It stopped at sign-in if there was no Fcitx then.
    if subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", "^/bin/sh /usr/libexec/vatayana/lock-screen-keyboard"], capture_output=True).returncode:
        subprocess.Popen(["/usr/libexec/vatayana/lock-screen-keyboard"], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# KDE's shortcuts

KEYS = ("org.kde.kglobalaccel", "/kglobalaccel", "org.kde.KGlobalAccel")


def introduce(app):
    """An app that never had a shortcut isn't known to KDE yet. It reads the app's file at the first question about it, and this
    one is about nothing: a question about "_launch" itself would take the place of what the file says, until the next sign-in."""
    bus(KEYS, "doRegister", "as", 4, app, "", "", "")
    bus(KEYS, "unRegister", "as", 4, app, "", "", "")


NEXT = "vatayana-next-language.desktop"
META_SPACE = 0x10000000 | 0x20


def set_shortcut():
    """Give Windows+Space to next-language, on an account from before it existed. New ones have it already."""
    known = subprocess.run(["kreadconfig6", "--file", "kglobalshortcutsrc", "--group", "services", "--group", NEXT, "--key", "_launch"],
                           capture_output=True, text=True).stdout.strip()
    if known:                       # also if someone has chosen other keys, or none
        return
    switcher = ["KDE Keyboard Layout Switcher", "Switch to Next Keyboard Layout", "", ""]
    if read("kglobalshortcutsrc", switcher[0], switcher[1]).split(",")[0] in ("", "Meta+Space"):
        bus(KEYS, "setForeignShortcutKeys", "asa(ai)", 4, *switcher, 1, 4, 0, 0, 0, 0)
    introduce(NEXT)
    bus(KEYS, "setForeignShortcutKeys", "asa(ai)", 4, NEXT, "_launch", "", "", 1, 4, META_SPACE, 0, 0, 0)
