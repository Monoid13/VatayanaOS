#!/usr/bin/python3
"""Puts Vatayana's translations in place.

  tools/translate.py words                 list every English text that people can see
  tools/translate.py check                 fail if a language in po/ lacks any of them
  tools/translate.py install <system>      put the translations into an unpacked system (build.sh does this)

To add a language, copy a file in po/, translate it, and add its packages to overlay/usr/share/vatayana/packages.
"""
import ast
import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
OVERLAY = HERE / "overlay"
APPS = ["welcome", "network", "copy-text", "local-office", "onedrive", "sign-in", "updates", "manual", "restart-windows", "languages"]
CALLS = {"_", "link", "heading", "words", "action", "tell", "say", "emit", "Card"}
TABLES = {"LAYOUTS", "KEYS", "STEPS", "MODES", "ACCENTS", "LICENCES", "TEXTS"}
RETURNS = {"checks", "diagnose", "connections"}


def is_text(s):
    """Text for people, and not the name of an icon, a file or a key."""
    return bool(re.search(r"[A-Za-z]{2}", s)) and not re.fullmatch(r"[a-z0-9_./:%*-]+", s) and not re.search(
        r"^(org\.|#|\.local|https?:|IP4|GENERAL|O365)|^\S*\+(?!arrows)\S*$|^[A-Z]\w+ScreenShot$", s) and s not in (
        "Windows", "OneDrive", "Vatayana", "Word", "Excel", "Teams", "PowerPoint", "Outlook", "LibreOffice", "ONLYOFFICE", "WinApps", "WinApps set up",
        "Microsoft 365", "PIN", "Alt+Tab", "DEVICE,TYPE,STATE", "GENERAL.CONNECTION,IP4", "VT-x", "Print Screen",
        "Windows+1, 2, 3…", "Windows+Print Screen", "Alt+Print Screen")


def constants(node):
    if isinstance(node, ast.JoinedStr):         # an f-string can't be translated
        return
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node.value
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.Lambda):
            continue
        yield from constants(child)


def python_words(file):
    tree = ast.parse(file.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) in CALLS:
            for part in node.args:
                if not isinstance(part, ast.Call):
                    yield from constants(part)
        elif isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in TABLES:
            yield from constants(node.value)
        elif isinstance(node, ast.FunctionDef) and node.name in RETURNS:
            for inside in ast.walk(node):
                if isinstance(inside, (ast.Tuple, ast.Dict)):
                    yield from constants(inside)
        elif isinstance(node, ast.For) and isinstance(node.iter, ast.Tuple):
            yield from constants(node.iter)     # the menu, and the rows of a table


def desktop_files():
    return sorted(f for folder in ("usr/share/applications", "usr/local/share/templates", "etc/skel/Desktop",
                                 "usr/share/plasma/systemsettings/externalmodules")
                  for f in (OVERLAY / folder).glob("*.desktop"))


def visible(line):
    key, _, value = line.partition("=")
    return value if key in ("Name", "Comment", "GenericName") and value != "" else None


def all_words():
    found = []
    for app in APPS:
        found += python_words(OVERLAY / f"usr/bin/vatayana-{app}")
    found += python_words(OVERLAY / "usr/share/vatayana/vatayana_ui.py")
    found += python_words(OVERLAY / "usr/libexec/vatayana/before-install")
    for script in ("office", "run-exe"):
        found += re.findall(r'\$\((?:t|about) "([^"]+)"\)', (OVERLAY / f"usr/bin/vatayana-{script}").read_text())
    for file in (*(OVERLAY / "usr/share/plasma").rglob("*.qml"), *(OVERLAY / "usr/share/sddm").rglob("*.qml")):
        found += re.findall(r'(?:i18nd\("vatayana", |root\.tr\()"([^"]+)"\)', file.read_text())
    tips = (OVERLAY / "etc/calamares/branding/vatayana/show.qml").read_text().split("tips: [")[1].split("\n    ]")[0]
    found += re.findall(r'"([^"]+)"', tips)
    found += re.findall(r"^(?:    )sys\.exit\(\"([^\"]+)\"\)", (OVERLAY / "usr/libexec/vatayana/set-pin").read_text(), re.M)
    for file in desktop_files():
        found += [visible(x) for x in file.read_text().splitlines() if visible(x)]
    return [w for w in dict.fromkeys(found) if is_text(w)]


def read_po(file):
    """{English: translated}"""
    said, now, key = {}, {"msgid": "", "msgstr": ""}, None
    for line in [*file.read_text().splitlines(), 'msgid "end"']:
        start = re.match(r'(msgid|msgstr) (".*")$', line)
        if start:
            if start[1] == "msgid":
                said[now["msgid"]] = now["msgstr"]
                now = {"msgid": "", "msgstr": ""}
            key = start[1]
            now[key] = json.loads(start[2])
        elif line.startswith('"'):
            now[key] += json.loads(line)
    return {k: v for k, v in said.items() if k and v}


def languages():
    return {f.stem: read_po(f) for f in sorted((HERE / "po").glob("*.po"))}


def write_mo(language, said, file):
    """The form that programs read: two tables of (length, place), then the texts."""
    said = {"": f"Language: {language}\nContent-Type: text/plain; charset=UTF-8\n", **said}
    keys = sorted(k.encode() for k in said)
    values = [said[k.decode()].encode() for k in keys]
    place, tables, texts = 28 + 16 * len(keys), b"", b""
    for group in (keys, values):
        for text in group:
            tables += struct.pack("<II", len(text), place + len(texts))
            texts += text + b"\0"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(struct.pack("<7I", 0x950412DE, 0, len(keys), 28, 28 + 8 * len(keys), 0, 0) + tables + texts)
    file.chmod(0o644)


def install(system):
    spoken = languages()
    for language, said in spoken.items():
        write_mo(language, said, system / f"usr/share/locale/{language}/LC_MESSAGES/vatayana.mo")
    for original in desktop_files():            # programs' names and descriptions
        lines = []
        for line in original.read_text().splitlines():
            lines.append(line)
            for language, said in spoken.items():
                if visible(line) in said:
                    lines.append(f"{line.split('=')[0]}[{language}]={said[visible(line)]}")
        (system / original.relative_to(OVERLAY)).write_text("\n".join(lines) + "\n")
    # The sign-in screen and the installer can't use the ordinary files, so they get their own.
    for folder, source in (("usr/share/sddm/themes/vatayana", "Main.qml"), ("etc/calamares/branding/vatayana", "show.qml")):
        text = (OVERLAY / folder / source).read_text()
        table = {lang: {k: v for k, v in said.items() if f'"{k}"' in text} for lang, said in spoken.items()}
        script = system / folder / "Words.js"
        script.write_text(".pragma library\n// Made by tools/translate.py\nvar said = " + json.dumps(table, ensure_ascii=False, indent=1) +
                          ";\nfunction find(text, language) {\n    var words = said[language] || said[language.split(\"_\")[0]] || {};\n"
                          "    return words[text] || text;\n}\n")
        script.chmod(0o644)


def main():
    if sys.argv[1] == "words":
        print(json.dumps(all_words(), ensure_ascii=False, indent=0))
    elif sys.argv[1] == "check":
        bad = False
        for language, said in languages().items():
            missing = [w for w in all_words() if w not in said]
            marks = [w for w in said if set(re.findall(r"\{\w+\}", w)) != set(re.findall(r"\{\w+\}", said[w]))]
            print(f"{language}: {len(said)} translated, {len(missing)} missing, {len(marks)} with wrong {{marks}}")
            for w in missing + marks:
                bad = True
                print("   ", w)
        sys.exit(bad)
    else:
        install(Path(sys.argv[2]))


main()
