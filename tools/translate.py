#!/usr/bin/python3
"""Puts Vatayana's translations in place.

  tools/translate.py words                 list every English text that people can see
  tools/translate.py check                 fail if a language in po/ lacks any of them, or a manual isn't in step
  tools/translate.py install <system>      put the translations into an unpacked system (build.sh does this)

To add a language, copy a file in po/, translate it, and add its packages to overlay/usr/share/vatayana/packages.
"""
import ast
import json
import re
import struct
import sys
from pathlib import Path
from xml.sax.saxutils import escape, unescape

HERE = Path(__file__).resolve().parent.parent
OVERLAY = HERE / "overlay"
APPS = ["welcome", "app-store", "network", "copy-text", "local-office", "onedrive", "sign-in", "updates", "manual", "restart-windows", "languages", "backup", "encryption", "from-windows", "calculator", "teach-key", "email", "graphics", "notes"]
CALLS = {"_", "link", "heading", "words", "action", "tell", "say", "emit", "Card", "step", "Problem", "kind", "unit", "counted", "result", "said", "chain", "begin", "Table", "card", "nothing"}
TABLES = {"LAYOUTS", "KEYS", "STEPS", "MODES", "ACCENTS", "LICENCES", "TEXTS", "WHERE", "ABOUT", "TOOLS", "COLOURS", "LINES", "WIDTHS", "FITS", "KEYS_", "KEYS_SPACE", "KNOWN", "SERVICES", "SPEEDS"}
RETURNS = {"checks", "wrong", "diagnose", "connections", "in_words"}


# The installer's own words that we say more plainly. Each is (where it's used, its own text, ours).
CHOICE = " What would you like to do?<br/>You will be able to review and confirm your choices before any change is made to the storage device."
ENCRYPT = ("To protect your files from thieves, tick “Encrypt this computer”. You then type a disk password at every start. If "
           "you lose it, nobody can get your files back.")
INSTALLER = (
    ("EncryptWidget", "En&crypt system", ("Encrypt this computer",)),
    ("EncryptWidget", "Passphrase", ("Disk password",)),
    ("EncryptWidget", "Confirm passphrase", ("Disk password again",)),
    ("EncryptWidget", "Please enter the same passphrase in both boxes.", ("Type the same disk password in both boxes.",)),
    ("ChoicePage", "This storage device does not seem to have an operating system on it." + CHOICE,
     ("This drive looks empty.", "Choose below. Nothing is changed until you confirm it.", ENCRYPT)),
    ("ChoicePage", "This storage device has %1 on it." + CHOICE,
     ("%1 is on this drive.", "Choose below. Nothing is changed until you confirm it.", ENCRYPT)),
    ("ChoicePage", "This storage device already has an operating system on it." + CHOICE,
     ("This drive already has a system on it.", "Choose below. Nothing is changed until you confirm it.", ENCRYPT)),
    ("ChoicePage", "This storage device has multiple operating systems on it." + CHOICE,
     ("This drive has several systems on it.", "Choose below. Nothing is changed until you confirm it.", ENCRYPT)),
    # Shown for an encrypted system without its own /boot, which GRUB can't open. build.sh sets the rule.
    ("PartitionViewStep", "Filesystem conflicts found", ("This wouldn't start",)),
    ("PartitionViewStep", "The chosen manual partitioning layout does not comply with the filesystem restrictions set by the distro. "
     "The following issues were found:", ("Go back and change this first:",)),
    ("PartitionViewStep", "The %1 directory uses filesystem %2, but the %3 directory must use one of the following filesystems: %4.",
     ("%1 uses %2, and the computer can't start from that. Make a separate partition for %3, without encryption, with one of these: %4.",)),
    ("PartitionViewStep", "You can continue without setting up filesystems properly, but your system may fail to start.",
     ("If you go on without it, this computer won't start.",)),
)


def is_text(s):
    """Text for people, and not the name of an icon, a file or a key."""
    return bool(re.search(r"[A-Za-z]{2}", s)) and not re.fullmatch(r"[a-z0-9_./:%*-]+", s) and not re.search(
        r"^(org\.|#|\.local|https?:|IP4|GENERAL|O365)|^\S*\+(?!arrows)\S*$|^[A-Z]\w+ScreenShot$", s) and s not in (
        "Windows", "OneDrive", "Vatayana", "Word", "Excel", "Teams", "PowerPoint", "Outlook", "Outlook.com", "Gmail", "LibreOffice", "ONLYOFFICE", "WinApps", "WinApps set up",
        "Microsoft 365", "PIN", "Alt+Tab", "DEVICE,TYPE,STATE", "GENERAL.CONNECTION,IP4", "VT-x", "Print Screen",
        "KDE", "AnimationDurationFactor", "Windows+1, 2, 3…", "Windows+Print Screen", "Alt+Print Screen")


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
        elif isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("NAMES", "TEXTS_"):
            for value in node.value.values:         # what a key of the calculator is called. What's on it stays
                yield from constants(value)
        elif isinstance(node, ast.FunctionDef) and node.name in RETURNS:
            for inside in ast.walk(node):
                if isinstance(inside, (ast.Tuple, ast.Dict)):
                    yield from constants(inside)
        elif isinstance(node, ast.For) and isinstance(node.iter, ast.Tuple):
            yield from constants(node.iter)     # the menu, and the rows of a table


def algebra_words(file):
    """The titles and notes of the calculator's answers."""
    for node in ast.walk(ast.parse(file.read_text())):
        if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) in {"card", "result", "show", "Problem", "many", "roots", "together", "measured", "measured_", "solved", "exactly", "sized"}:
            for part in (*node.args[:3], *(extra.value for extra in node.keywords if extra.arg == "note")):
                if isinstance(part, (ast.Constant, ast.IfExp)):
                    yield from constants(part)
        elif isinstance(node, ast.List) and len(node.elts) == 2 and getattr(node.elts[0], "value", None) == "word":
            yield from constants(node.elts[1])
        elif isinstance(node, ast.For) and isinstance(node.iter, ast.Tuple) or isinstance(node, ast.Assign) and {"note", "title", "kind"} & {getattr(name, "id", "") for target in node.targets for name in ast.walk(target)}:
            yield from (text for text in constants(node.iter if isinstance(node, ast.For) else node.value) if text[:1].isupper())
        elif isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in {"NAMED", "SHAPES"}:           # what the constants and the parts of a shape are called
            yield from (text for part in ast.walk(node.value) for text in (constants(part) if isinstance(part, ast.Constant) else ()) if re.match("[A-Z][a-z]", text))
        elif isinstance(node, ast.FunctionDef) and node.name in {"kind_of", "pattern"}:
            yield from (text for part in ast.walk(node) if isinstance(part, ast.Return) and part.value for text in constants(part.value))


def symbol_words(file):
    """The names of the calculator's symbols, and of their groups. What they type stays."""
    groups = next(node.value for node in ast.walk(ast.parse(file.read_text())) if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "GROUPS")
    for group in groups.elts:
        yield group.elts[0].value
        for node in ast.walk(group):
            if isinstance(node, ast.Tuple) and len(node.elts) == 5 and isinstance(node.elts[3], ast.Constant):
                yield node.elts[3].value
            elif isinstance(node, ast.Tuple) and len(node.elts) == 3 and all(isinstance(part, ast.Constant) for part in node.elts):
                yield node.elts[1].value


def bar_words(file):
    """The names of the groups and keys in the bar of Notes, and what its signs are called. The signs on them stay."""
    lists = {getattr(node.targets[0], "id", ""): node.value for node in ast.walk(ast.parse(file.read_text())) if isinstance(node, ast.Assign)}
    groups = lists["KEYS_NOTES"]
    yield from (words.value for words in lists["SPOKEN"].values)
    for name, parts, _signs in (group.elts for group in groups.elts):
        yield name.value
        yield from (part.elts[0].value for part in parts.elts)


def desktop_files():
    return sorted(f for folder in ("usr/share/applications", "usr/share/vatayana/office", "usr/local/share/templates", "etc/skel/Desktop",
                                 "usr/share/kglobalaccel")
                  for f in (OVERLAY / folder).glob("*.desktop"))


def password_boxes():
    """The files that say what a password box asks."""
    return sorted((OVERLAY / "usr/share/polkit-1/actions").glob("*.policy"))


def file_kinds():
    """What Files calls the kinds of files we add."""
    folder = OVERLAY / "usr/share/mime/packages"
    for name in ("vatayana.xml", "vatayana-notes.xml"):
        if not (folder / name).is_file():
            raise SystemExit(f"Missing file type definition: {folder / name}")
    return sorted(folder.glob("*.xml"))


def visible(line):
    key, _, value = line.partition("=")
    return value if key in ("Name", "Comment", "GenericName") and value != "" else None


def all_words():
    found = []
    for app in APPS:
        found += python_words(OVERLAY / f"usr/bin/vatayana-{app}")
    found += python_words(OVERLAY / "usr/share/vatayana/vatayana_ui.py")
    found += python_words(OVERLAY / "usr/share/vatayana/vatayana_versions.py")
    found += python_words(OVERLAY / "usr/share/vatayana/vatayana_measure.py")
    found += python_words(OVERLAY / "usr/share/vatayana/vatayana_reading.py")
    for part in ("calculator", "keys", "ask", "graph", "graphing", "plot", "space", "spaceview", "steps"):              # the calculator's
        found += python_words(OVERLAY / f"usr/share/vatayana/vatayana_{part}.py")
    found += [word for name in ("algebra", "symbols", "kept", "functions", "units", "change", "tests", "shapes", "matter", "everyday") for word in algebra_words(OVERLAY / f"usr/share/vatayana/vatayana_{name}.py")]
    found += symbol_words(OVERLAY / "usr/share/vatayana/vatayana_ask.py")
    found += [word for name in ("sheet", "ribbon") for word in python_words(OVERLAY / f"usr/share/vatayana/vatayana_{name}.py")]
    found += bar_words(OVERLAY / "usr/share/vatayana/vatayana_ribbon.py")
    found += python_words(OVERLAY / "usr/libexec/vatayana/algebra")
    found += python_words(OVERLAY / "usr/share/vatayana/vatayana_settings.py")
    found += python_words(OVERLAY / "usr/share/vatayana/vatayana_firewall.py")
    for helper in ("before-install", "closed-unexpectedly"):
        found += python_words(OVERLAY / f"usr/libexec/vatayana/{helper}")
    for script in ("office", "run-exe", "open-link"):
        found += re.findall(r'\$\((?:t|about) "([^"]+)"\)', (OVERLAY / f"usr/bin/vatayana-{script}").read_text())
    for helper in ("tell-updates", "app-store"):
        found += re.findall(r'\$\(t "([^"]+)"\)', (OVERLAY / f"usr/libexec/vatayana/{helper}").read_text())
    found += re.findall(r'\$\(say "([^"]+)"\)', (OVERLAY / "usr/share/initramfs-tools/hooks/vatayana-disk-password").read_text())
    found += re.findall(r'\bsay "([^"]+)"', (OVERLAY / "usr/lib/recovery-mode/options/vatayana-password").read_text())
    for file in (*(OVERLAY / "usr/share/plasma").rglob("*.qml"), *(OVERLAY / "usr/share/sddm").rglob("*.qml"),
                 *(OVERLAY / "usr/share/kwin").rglob("*.qml")):
        found += re.findall(r'(?:i18nd\("vatayana", |root\.tr\()"([^"]+)"\)', file.read_text())
    tips = (OVERLAY / "etc/calamares/branding/vatayana/show.qml").read_text().split("tips: [")[1].split("\n    ]")[0]
    found += re.findall(r'"([^"]+)"', tips)
    found += [part for _where, _text, parts in INSTALLER for part in parts]
    found += re.findall(r"^(?:    )sys\.exit\(\"([^\"]+)\"\)", (OVERLAY / "usr/libexec/vatayana/set-pin").read_text(), re.M)
    for file in (*desktop_files(), *sorted((Path(__file__).parent / "settings-pages").glob("*.desktop"))):
        found += [visible(x) for x in file.read_text().splitlines() if visible(x)]
    for file in (*password_boxes(), *file_kinds()):
        found += [unescape(w) for _tag, w in re.findall(r"<(message|comment)>(.*?)</\1>", file.read_text())]
    inside = ["and", "or", "if", "otherwise", "vector", "height", "undefined"]              # words inside a formula
    return [w for w in dict.fromkeys(found) if is_text(w)] + inside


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


def write_qm(language, said, file):
    """Our words for the installer, in Qt's form. For all others it names the installer's own file, which is inside the program."""
    def hashed(text):
        h = 0
        for byte in text.encode():
            h = (h << 4) + byte
            g = h & 0xF0000000
            h = (h ^ g >> 24 if g else h) & ~g
        return h or 1

    def section(tag, data):
        return struct.pack(">BI", tag, len(data)) + data

    messages, places = b"", []
    for where, text, parts in INSTALLER:
        ours = "<br/>".join(said.get(part, part) for part in parts).encode("utf-16-be")
        places.append((hashed(text), len(messages)))
        messages += section(3, ours) + section(6, text.encode()) + section(7, where.encode()) + b"\1"
    rest = f":/lang/calamares_{language}".encode("utf-16-be")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(bytes.fromhex("3cb86418caef9c95cd211cbf60a1bddd") + section(0x96, struct.pack(">I", len(rest)) + rest)
                     + section(0x42, b"".join(struct.pack(">II", *place) for place in sorted(places))) + section(0x69, messages))
    file.chmod(0o644)


def install(system):
    spoken = languages()
    for language, said in spoken.items():
        write_mo(language, said, system / f"usr/share/locale/{language}/LC_MESSAGES/vatayana.mo")
    for language, said in {"en": {}, **spoken}.items():
        write_qm(language, said, system / f"usr/share/calamares/lang/calamares_{language}.qm")
    for original in desktop_files():            # programs' names and descriptions
        lines = []
        for line in original.read_text().splitlines():
            lines.append(line)
            for language, said in spoken.items():
                if visible(line) in said:
                    lines.append(f"{line.split('=')[0]}[{language}]={said[visible(line)]}")
        (system / original.relative_to(OVERLAY)).write_text("\n".join(lines) + "\n")
    for original in (*password_boxes(), *file_kinds()):
        def in_every_language(found):
            text = unescape(found[3])
            return "".join([found[0], *(f'{found[1]}<{found[2]} xml:lang="{language}">{escape(said[text])}</{found[2]}>\n'
                                        for language, said in spoken.items() if text in said)])
        (system / original.relative_to(OVERLAY)).write_text(
            re.sub(r"( *)<(message|comment)>(.*?)</\2>\n", in_every_language, original.read_text()))
    # The sign-in screen and the installer can't use the ordinary files, so they get their own.
    for folder, source in (("usr/share/sddm/themes/vatayana", "Main.qml"), ("etc/calamares/branding/vatayana", "show.qml")):
        text = (OVERLAY / folder / source).read_text()
        table = {lang: {k: v for k, v in said.items() if f'"{k}"' in text} for lang, said in spoken.items()}
        script = system / folder / "Words.js"
        script.write_text(".pragma library\n// Made by tools/translate.py\nvar said = " + json.dumps(table, ensure_ascii=False, indent=1) +
                          ";\nfunction find(text, language) {\n    var words = said[language] || said[language.split(\"_\")[0]] || {};\n"
                          "    return words[text] || text;\n}\n")
        script.chmod(0o644)


def shape(manual):
    """What must be the same in every language: headings, steps, rows, paragraphs, links and commands, one for each line."""
    found = []
    for line in manual.splitlines():
        kind = re.match(r"#+ |\d+\. |- |\| ?|(?=\S)", line)
        if kind:
            links = [x.partition("#")[0] for x in re.findall(r"\]\((.*?)\)", line)]
            found.append((kind[0].strip() if "|" not in kind[0] else line.replace("\\|", "").count("|"), links, sorted(re.findall(r"`(.*?)`", line))))
    return found


def manuals():
    """Where a translated manual isn't in step with the English one."""
    folder = OVERLAY / "usr/share/vatayana"
    english = shape((folder / "manual.md").read_text())
    wrong = []
    for language in languages():
        file = folder / f"manual.{language}.md"
        own = shape(file.read_text()) if file.exists() else []
        for i, line in enumerate(english):
            if i >= len(own) or own[i] != line:
                near = [x for x in (folder / "manual.md").read_text().splitlines() if x.strip()][i]
                wrong.append(f"{file.name} isn't in step with manual.md, first at: {near[:70]}")
                break
        else:
            if len(own) != len(english):
                wrong.append(f"{file.name} has more in it than manual.md")
    return wrong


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
        for problem in manuals():
            bad = True
            print(problem)
        sys.exit(bad)
    else:
        install(Path(sys.argv[2]))


if __name__ == "__main__":
    main()
