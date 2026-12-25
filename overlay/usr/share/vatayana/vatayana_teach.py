"""What Teach a key and its helper share: which keys may be taught, and what they can become. No Qt in here.

A key has a number inside the kernel (113 is mute), and most have another one in KDE (0x1000071).
"""
import re
from pathlib import Path

FILE = "/etc/udev/hwdb.d/99-vatayana-taught-keys.hwdb"
BINS = ("/etc/udev/hwdb.bin", "/usr/lib/udev/hwdb.bin")      # what systemd-hwdb makes of it
HEAD = "# Keys taught in Settings, under Keyboard. Vatayana writes this file: change it there, not here.\n"
MOST = 40

# Special keys. Every other key is an ordinary one: it's never named, shown or changed.
SPECIAL = {code for first, last in (
    (113, 115), (120, 120), (128, 142), (144, 178), (181, 194), (200, 221), (223, 239), (241, 254), (352, 433), (436, 463),
    (466, 484), (528, 541), (560, 703)) for code in range(first, last + 1)} - {356}
NOTHING = (0, 240)                          # the kernel has no idea what the key is for
POWER = (116, 356)
FN = (143, 464, 465, 485)                   # some laptops tell of the Fn key itself. ThinkPads call it "wake up"
F_KEYS = (*range(59, 69), 87, 88)
HELD = {29: "ctrl", 97: "ctrl", 42: "shift", 54: "shift", 56: "alt", 100: "alt", 125: "meta", 126: "meta"}

# What a key can become for the whole computer: {systemd's name: the kernel's number}
BECOMES = {"mute": 113, "volumedown": 114, "volumeup": 115, "calc": 140, "sleep": 142, "screenlock": 152, "print": 210, "brightnessdown": 224,
           "brightnessup": 225, "switchvideomode": 227, "kbdillumtoggle": 228, "unknown": 240, "rfkill": 247, "micmute": 248, "touchpad_toggle": 530,
           "f14": 184, "f15": 185, "f16": 186, "f17": 187, "f18": 188, "prog3": 202, "prog4": 203}
# These do nothing by themselves. A person's own shortcut gives them something to do.
SPARE = ("f14", "f15", "f16", "f17", "f18", "prog3", "prog4")

# {the kernel's number: KDE's}, as KWin 6.6 sees them. A key that isn't here can't have a shortcut in KDE.
QT = {
       113: 0x1000071, 114: 0x1000070, 115: 0x1000072, 120: 0x10000ac, 128: 0x1020001, 129: 0x1000124, 131: 0x1000123, 133: 0x10000cf, 134: 0x1000121,
       135: 0x10000e2, 136: 0x1000122, 137: 0x10000d0, 138: 0x1000058, 139: 0x10000dc, 140: 0x10000cb, 142: 0x1020004, 144: 0x10000d5, 145: 0x10000eb,
       147: 0x10000f5, 148: 0x10000a3, 149: 0x10000a4, 150: 0x10000bb, 151: 0x10000d2, 152: 0x10000ba, 153: 0x10000e7, 154: 0x10000ef, 155: 0x10000a0,
       156: 0x1000091, 157: 0x10000a1, 158: 0x1000061, 159: 0x1000062, 161: 0x10000b9, 162: 0x10000b9, 163: 0x1000083, 164: 0x1000080, 165: 0x1000082,
       166: 0x1000081, 167: 0x1000084, 168: 0x10000c5, 169: 0x10000e3, 171: 0x10000f1, 172: 0x1000090, 173: 0x10000e6, 174: 0x10000ce, 181: 0x1000120,
       182: 0x1000124, 183: 0x10000f1, 184: 0x10000a7, 185: 0x10000a8, 186: 0x10000a9, 187: 0x10000aa, 188: 0x10000ab, 190: 0x1000113, 191: 0x1000110,
       192: 0x1000111, 193: 0x1000112, 200: 0x1000080, 201: 0x1000085, 202: 0x10000a5, 203: 0x10000a6, 204: 0x10000ad, 205: 0x100010c, 206: 0x10000ce,
       207: 0x1000080, 208: 0x1000102, 210: 0x1000009, 212: 0x10000fa, 215: 0x10000a0, 216: 0x10000f9, 217: 0x1000092, 218: 0x10000d7, 219: 0x10000c3,
       220: 0x10000d6, 221: 0x10000be, 223: 0x1020001, 224: 0x10000b3, 225: 0x10000b2, 226: 0x10000a1, 227: 0x10000d1, 228: 0x10000b4, 229: 0x10000b6,
       230: 0x10000b5, 231: 0x10000eb, 232: 0x10000e5, 233: 0x10000fb, 234: 0x10000ea, 235: 0x10000d3, 236: 0x10000fe, 237: 0x10000ff, 238: 0x1000100,
       239: 0x1000101, 248: 0x1000113, 353: 0x1010000, 355: 0x100000b, 357: 0x10000e1, 359: 0x1000107, 364: 0x1000091, 370: 0x1000105, 374: 0x100011f,
       383: 0x10000ca, 393: 0x10000f3, 396: 0x10000bc, 397: 0x10000e4, 398: 0x1000114, 399: 0x1000115, 400: 0x1000116, 401: 0x1000117, 410: 0x1000104,
       417: 0x10000d6, 418: 0x10000f6, 419: 0x10000f7, 421: 0x10000f4, 423: 0x10000d4, 427: 0x10000df, 430: 0x10000f9, 433: 0x10000d9, 530: 0x1000110,
       531: 0x1000111, 532: 0x1000112, 649: 0x10000c2}

ENTRY = re.compile(r"# key ([0-9a-f]{1,8}), was (\d{1,3}), on: ([ -~]{0,60})\n"
                   r"(evdev:(?:atkbd|input|name):[ -~]{1,400})\n KEYBOARD_KEY_([0-9a-f]{1,8})=!?([a-z0-9_]{1,20})\n")


def radios(name):
    """True if the kernel listens for Wi-Fi and Bluetooth keys on this keyboard ("event3"). It decides that when it finds the keyboard,
    before it knows of a taught key, so on most built-in keyboards such a key would do nothing. KDE does nothing with it either."""
    try:
        lines = re.findall(r"^H: Handlers=(.*)$", Path("/proc/bus/input/devices").read_text(errors="replace"), re.M)
    except OSError:
        return False
    return any({name, "rfkill"} <= set(x.split()) for x in lines)


def read(text):
    """The keys in our file: [{"scan", "was", "on", "match", "name"}]. None if someone else has changed it."""
    if not text:
        return []
    if not text.startswith(HEAD):
        return None
    found, place = [], len(HEAD)
    while place < len(text):
        block = ENTRY.match(text, place + 1) if text[place] == "\n" else None
        if not block or block[1] != block[5] or block[6] not in BECOMES:
            return None
        found.append({"scan": int(block[1], 16), "was": int(block[2]), "on": block[3], "match": block[4], "name": block[6]})
        place = block.end()
    return found
