"""The Firewall page of Network: home and public networks, what's let in, and who was kept out.

libexec/vatayana/firewall does the work and writes down how things are. This only shows it, and asks for changes with pkexec.
Names of networks and lines of the log come from strangers: they're shown as they are, and nothing else is done with them.
"""
import ipaddress
import json
import re
import subprocess
from collections import Counter
from datetime import datetime

from PyQt6.QtCore import QLocale, Qt, QTimer
from PyQt6.QtWidgets import QMessageBox, QStackedWidget, QVBoxLayout, QWidget

from vatayana_ui import _, Button, action, heading, meanwhile, nothing, page, quiet, replace_page, row, start, words

HELPER = "/usr/libexec/vatayana/firewall"
NOW = "/run/vatayana-firewall.json"
NOT_HOME = 3                                    # what the helper ends with if this network can't be home
PHONES = range(1714, 1765)
SERVICES = {
    ("tcp", 22): "Sign-in from another computer (SSH)", ("tcp", 80): "A website on this computer", ("tcp", 443): "A website on this computer",
    ("tcp", 445): "Shared folders, as in Windows", ("tcp", 631): "A printer shared by this computer", ("tcp", 3389): "Remote Desktop",
    ("tcp", 5900): "Screen sharing (VNC)", ("tcp", 7000): "Showing a screen here (AirPlay)", ("tcp", 25565): "Minecraft",
    ("tcp", 27036): "Steam", ("udp", 27036): "Steam", ("tcp", 53317): "LocalSend", ("udp", 53317): "LocalSend",
    ("tcp", 57621): "Spotify", ("udp", 57621): "Spotify", ("tcp", 22000): "Syncthing", ("udp", 22000): "Syncthing",
}
TEXTS = {
    "home": "Phones and other things you let in can reach this computer here. Windows computers show up in Files, under Network.",
    "inside": "At home, from devices in the same network.",
    "public": "What you let in at home stays out here. If this is your own network, say so. Leave it public in a café, a hotel or a student "
              "residence.",
    "open": "This Wi-Fi has no password, or one that's easy to break, so strangers can be in it. It always stays public.",
    "company": "Everyone at your university or company is in this network, so it always stays public.",
    "router": "There's no router here to know this place by, so it stays public.",
    "mobile": "This is a phone company's network, so it always stays public.",
}


def now():
    """How things are, or None if that can't be seen."""
    try:
        with open(NOW) as file:
            state = json.load(file)
        return state if isinstance(state, dict) and {"on", "good", "networks", "phone", "ports", "rules"} <= state.keys() else None
    except (OSError, ValueError):
        return None


def service(kind, port):
    if port in PHONES:
        return _("Phones (KDE Connect)")
    name = SERVICES.get((kind, port))
    return _(name) if name else _("Port {number}").format(number=f"{port} ({kind.upper()})")


def change(window, *task):
    """Ask the administrator's part for a change. True if it worked."""
    code = meanwhile(window, lambda: subprocess.run(["pkexec", HELPER, *map(str, task)], stdout=subprocess.DEVNULL).returncode)
    if code not in (0, 126, 127):               # 126, 127: no password
        QMessageBox.warning(window, "Vatayana", _("This network can't be a home network.") if code == NOT_HOME else
                            _("The firewall couldn't be changed. Restart the computer and try again."))
    return code == 0


# Who was kept out

def kept_out(lines):
    """[(who, tcp or udp, port, how often, when last)], the latest first. lines: (time, what the kernel said).

    What nobody meant for this computer is left out: calls to everyone, and late answers to what it asked itself."""
    seen, last = {"UFW": Counter(), "VATAYANA": Counter()}, {}
    for when, text in lines:
        found = re.match(r"\[(UFW|VATAYANA) BLOCK\] (.*)", text)
        if not found:
            continue
        said = dict(part.split("=", 1) for part in found[2].split() if "=" in part)
        try:
            who, to = ipaddress.ip_address(said["SRC"]), ipaddress.ip_address(said["DST"])
            kind, port, back = said["PROTO"].lower(), int(said["DPT"]), int(said["SPT"])
        except (KeyError, ValueError):
            continue
        phone = port in PHONES
        everyone = to.is_multicast or said.get("MAC", "").startswith("ff:ff:ff:ff:ff:ff")
        if kind not in ("tcp", "udp") or said.get("OUT") or who.is_loopback or everyone and not (phone and kind == "udp"):
            continue
        if kind == "tcp" and ("SYN" not in found[2].split() or "ACK" in found[2].split()):
            continue
        if kind == "udp" and (back < 1024 or back in (1900, 3702, 5353) or port in (67, 68, 137, 138, 1900, 3702, 5353, 5355)):
            continue
        seen[found[1]][(who, kind, port, found[2])] += 1
        last[who, kind, 1716 if phone else port] = max(when, last.get((who, kind, 1716 if phone else port), 0))
    often = Counter()
    for (who, kind, port, _text), times in (seen["UFW"] | seen["VATAYANA"]).items():        # both may have written down the same one
        often[who, kind, 1716 if port in PHONES else port] += times
    return [(str(who), kind, port, often[who, kind, port], when)
            for (who, kind, port), when in sorted(last.items(), key=lambda x: -x[1])]


def log():
    """The kernel's lines about who was kept out since yesterday, or None if this person may not read them."""
    command = ["journalctl", "-q", "_TRANSPORT=kernel", "--since=-1day", "-n", "5000", "-o", "json", "--output-fields=MESSAGE", "-g", r"^\[(UFW|VATAYANA) BLOCK\]"]
    done = subprocess.run(command, capture_output=True, text=True, errors="replace")
    lines = []
    for line in done.stdout.splitlines():
        try:
            entry = json.loads(line)
            if isinstance(entry["MESSAGE"], str):
                lines.append((int(entry["__REALTIME_TIMESTAMP"]) / 1e6, entry["MESSAGE"]))
        except (ValueError, KeyError, TypeError):
            continue
    if not lines and subprocess.run(["journalctl", "-q", "_TRANSPORT=kernel", "-n", "1", "-o", "cat"], capture_output=True).stdout.strip() == b"":
        return None
    return lines


class Firewall(QWidget):
    def __init__(self, back):
        super().__init__()
        self.back, self.state = back, now()
        self.stack = QStackedWidget()
        whole = QVBoxLayout(self)
        whole.setContentsMargins(0, 0, 0, 0)
        whole.addWidget(self.stack)
        self.show_all()
        self.clock = QTimer(self, interval=2000)        # another network, or a change in KDE's window
        self.clock.timeout.connect(self.look)
        self.clock.start()

    def look(self):
        if self.isVisible() and self.isEnabled() and now() != self.state:
            self.show_all()

    def do(self, *task):
        def run(_on=False):
            if change(self.window(), *task):
                self.show_all()
        return run

    def show_all(self):
        self.state = now()
        again, back = Button(_("Look again")), Button(_("Back"))
        again.clicked.connect(self.show_all)
        back.clicked.connect(self.back)
        more = action("vatayana-options", "All the details", "KDE's own window for the firewall. What you allow there is allowed "
                      "on every network.", "Open", lambda: start("systemsettings", "kcm_firewall"))
        replace_page(self.stack, page(heading("Firewall"), *(self.lines() if self.state else [words(
            "Vatayana can't tell what the firewall is doing right now. Restart the computer and look again.")]), more, row(back, again)))

    def lines(self):
        if not self.state["on"]:
            return [action("security-high", "The firewall is off", "Everyone in the same network can try to connect to this computer.", "Turn on", self.do("on"),
                           main=True, state="bad")]
        lines = [action("security-high", "The firewall is on", "Nobody can connect to this computer unless you let them in.", "Turn off", self.do("off"),
                        state="good")]
        lines.append(heading("This network", 13))
        if not self.state["good"]:
            lines.append(words("The rules for this network couldn't be put in place, so it counts as public. Restart the computer."))
        lines += [self.network(one) for one in self.state["networks"]] or [nothing("vatayana-network", "Not connected.")]
        lines += [heading("What's let in", 13), *(self.let_in() or [quiet(words("Nothing."))])]
        return [*lines, heading("Kept out since yesterday", 13), *self.kept_out()]

    def network(self, one):
        icon = "vatayana-home" if one["home"] else "vatayana-network"
        name = (_("{name}: home") if one["home"] else _("{name}: public")).format(name=one["name"] or _(one["kind"]))
        if one["home"]:
            return action(icon, name, TEXTS["home"], "Make it public", self.do("public", one["uuid"]), state="good")
        if one["why"]:
            return action(icon, name, TEXTS.get(one["why"], TEXTS["public"]))
        return action(icon, name, TEXTS["public"], "It's my home", self.do("home", one["uuid"]))

    def let_in(self):
        home, lines = TEXTS["inside"], []
        if self.state["phone"]:
            lines.append(action("kdeconnect", "Phones (KDE Connect)", home, "Remove", self.do("no-phone")))
        for kind, port in self.state["ports"]:
            lines.append(action("vatayana-network", service(kind, port), home, "Remove", self.do("close", kind, port)))
        for rule in self.state["rules"]:
            what = re.fullmatch(r"(?:allow|limit) (?!out )(.+)", rule["text"])
            if what:
                known = re.fullmatch(r"([0-9]+)/(tcp|udp)", what[1])
                name = service(known[2], int(known[1])) if known else _("Phones (KDE Connect)") if what[1] == "KDEConnect" else what[1]
                lines.append(action("vatayana-network", name, "On every network, also public ones.", "Remove", self.do("forget", rule["number"])))
        return lines

    def kept_out(self):
        lines = log()
        if lines is None:
            return [words("Only an administrator of this computer can see this.")]
        found = kept_out(lines)
        if not found:
            return [nothing("security-high", "Nobody has tried to connect.")]
        many = {who for who, count in Counter(x[0] for x in found).items() if count > 4}
        shown, told = [words("If something of yours doesn't connect, look for it here. Only the first tries are written down.")], set()
        for who, kind, port, times, when in found:
            clock = QLocale().toString(datetime.fromtimestamp(when).time(), QLocale.FormatType.ShortFormat)
            if who in many:
                if who not in told:
                    told.add(who)
                    shown.append(action("security-high", _("Many different ports"), _("From {address}, last at {time}. Programs that look for "
                                        "devices do this, and so do people who look for a way in.").format(address=who, time=clock), state="warn"))
                continue
            about = (_("From {address}, once, at {time}.") if times == 1 else _("From {address}, {number} times, last at {time}.")).format(
                address=who, number=times, time=clock)
            there = self.state["phone"] if port in PHONES else [kind, port] in self.state["ports"]
            icon = "kdeconnect" if port in PHONES else "vatayana-network"
            shown.append(action(icon, service(kind, port), about, *(() if there else (
                "Let in at home", self.do("phone") if port in PHONES else self.do("open", kind, port)))))
        return shown[:13]


def phone_at_home(window):
    """For "Connect your phone": is everything set for a phone to reach this computer here? Asks what's missing, and does it."""
    state = now() or {"on": False, "networks": [], "phone": False}
    names = [one for one in state["networks"] if one["kind"] != "Mobile"]
    if not state["on"] or any(one["home"] for one in names):
        return state["phone"] or change(window, "phone")
    own = next((one for one in names if not one["why"]), None)
    if own is None:
        why = f"“{names[0]['name']}”: {_(TEXTS[names[0]['why']])}" if names else _("This computer isn't connected to a network.")
        box = QMessageBox(QMessageBox.Icon.Information, "Vatayana", _("A phone can only reach this computer in a network of your own.") + "\n\n" + why, parent=window)
        box.setTextFormat(Qt.TextFormat.PlainText)          # a stranger may have chosen the name
        box.exec()
        return False
    box = QMessageBox(QMessageBox.Icon.Question, "Vatayana", _("Is “{name}” your own network?").format(name=own["name"] or _(own["kind"])), parent=window)
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setInformativeText(_("It's set to public, so phones can't reach this computer here. Only change that at home, not in a café, a hotel or a "
                             "student residence."))
    yes = box.addButton(_("It's my home"), QMessageBox.ButtonRole.AcceptRole)
    no = box.addButton(_("Leave it public"), QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(no)
    box.setEscapeButton(no)
    box.exec()
    return box.clickedButton() is yes and change(window, "phone", own["uuid"])

