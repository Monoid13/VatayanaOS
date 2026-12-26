#!/usr/bin/env python3
"""The firewall: home and public networks, with real packets between pretend computers.

  sudo python3 tools/test-firewall.py [<test>]      pretend cables on this computer (needs ufw, iptables and ip). It changes nothing
                                                    outside. Without IPv6 in the kernel, those parts are left out
  sudo python3 tools/test-firewall.py machine <iso> [<folder> [<test>,<test>...]]
                                                    all of it in the ISO's own system, with its NetworkManager, a pretend router and
                                                    pretend Wi-Fi (needs QEMU, xorriso and mksquashfs; about 45 minutes)
"""
import contextlib
import ctypes
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
OVERLAY = ROOT / "overlay"
HELPER = OVERLAY / "usr/libexec/vatayana/firewall"
KDE = Path("/usr/lib/x86_64-linux-gnu/libexec/kde_ufw_plugin_helper.py")
HOME, CAFE = "7ead572e-6687-38d4-ac5a-92395d878a7b", "11111111-2222-3333-4444-555555555555"
CABLE = "99999999-2222-3333-4444-555555555555"
SIX = os.path.exists("/proc/sys/net/ipv6")
FAMILIES = (4, 6) if SIX else (4,)
sys.dont_write_bytecode = True


def sh(command, check=True):
    done = subprocess.run(["sh", "-c", command], capture_output=True, text=True)
    if check and done.returncode:
        raise AssertionError(f"{command}\n{done.stdout}{done.stderr}")
    return done.stdout


def load(path, name):
    module = module_from_spec(spec_from_loader(name, SourceFileLoader(name, str(path))))
    module.__loader__.exec_module(module)
    return module


def inside(space, work, *args):
    """Does something in another pretend computer. A socket made there stays there."""
    answer = []

    def go():
        try:
            with open(f"/run/netns/{space}") as file:
                if ctypes.CDLL(None, use_errno=True).setns(file.fileno(), 0x40000000):
                    raise OSError(ctypes.get_errno(), "setns")
            answer.append(work(*args))
        except BaseException as problem:
            answer.append(problem)
    thread = threading.Thread(target=go)
    thread.start()
    thread.join()
    if isinstance(answer[0], BaseException):
        raise answer[0]
    return answer[0]


@unittest.skipUnless(os.environ.get("FIREWALL_ROOM"), "needs the administrator, ufw, iptables and ip")
class Packets(unittest.TestCase):
    """This computer has a Wi-Fi (wlp1s0) and a cable (enp2s0). "near" is in the same Wi-Fi, and its router. "far" is behind that,
    on the internet. "wire" is at the other end of the cable."""
    MINE = {("wlp1s0", 4): "192.168.7.50", ("wlp1s0", 6): "fd00:7::50", ("enp2s0", 4): "192.168.8.50", ("enp2s0", 6): "fd00:8::50"}

    @classmethod
    def setUpClass(cls):
        cls.top = Path(tempfile.mkdtemp())
        cls.bin = cls.top / "bin"
        cls.bin.mkdir()
        # Answers as NetworkManager 1.54 does.
        (cls.bin / "nmcli").write_text(f"""#!/bin/sh
cd {cls.top}
[ ! -e broken ] || exit 8
case "$*" in
    "-t -f UUID,TYPE,DEVICE,STATE connection show --active") cat active ;;
    "-e no -g "*" connection show uuid "*) cat "$8.$4" 2>/dev/null || echo ;;
    *) echo "nmcli: $*" >> asked-wrongly; exit 2 ;;
esac
""")
        (cls.bin / "systemctl").write_text(f'#!/bin/sh\necho "$*" >> {cls.top}/systemctl\n')
        for file in cls.bin.iterdir():
            file.chmod(0o755)
        text = HELPER.read_text()
        assert text.count('"/usr/sbin:/usr/bin:/sbin:/bin"') == 1
        cls.helper = cls.top / "firewall"
        cls.helper.write_text(text.replace('"/usr/sbin:/usr/bin:/sbin:/bin"', f'"{cls.bin}:/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin"'))
        sh("ip link set lo up; for n in near far wire; do ip netns add $n; ip -n $n link set lo up; done")
        sh("""ip link add wlp1s0 type veth peer name eth0 netns near; ip link add enp2s0 type veth peer name eth0 netns wire
              ip -n near link add net type veth peer name eth0 netns far
              ip -n near link set eth0 address 02:00:00:00:00:01; ip -n wire link set eth0 address 02:00:00:00:00:02
              ip link set wlp1s0 up; ip link set enp2s0 up; ip -n near link set eth0 up; ip -n near link set dev net up
              ip -n far link set eth0 up; ip -n wire link set eth0 up
              ip addr add 192.168.7.50/24 brd + dev wlp1s0; ip addr add 192.168.8.50/24 brd + dev enp2s0
              ip -n near addr add 192.168.7.1/24 brd + dev eth0; ip -n near addr add 10.9.9.1/24 dev net; ip -n far addr add 10.9.9.2/24 dev eth0
              ip -n wire addr add 192.168.8.1/24 brd + dev eth0; ip -n far route add default via 10.9.9.1; ip -n near route add 255.255.255.255 dev eth0
              ip route add default via 192.168.7.1 dev wlp1s0; ip route add default via 192.168.8.1 dev enp2s0 metric 500
              ip netns exec near sysctl -qw net.ipv4.ip_forward=1""")
        if SIX:
            sh("""ip netns exec near sysctl -qw net.ipv6.conf.all.forwarding=1
                  ip addr add fd00:7::50/64 dev wlp1s0 nodad; ip addr add fd00:8::50/64 dev enp2s0 nodad
                  ip -n near addr add fd00:7::1/64 dev eth0 nodad; ip -n near addr add fd00:9::1/64 dev net nodad
                  ip -n far addr add fd00:9::2/64 dev eth0 nodad; ip -n wire addr add fd00:8::1/64 dev eth0 nodad
                  ip -n far route add default via fd00:9::1; ip -6 route add default via fd00:7::1 dev wlp1s0
                  ip -6 route add default via fd00:8::1 dev enp2s0 metric 2000""")
            time.sleep(2.5)                     # until the addresses that start with fe80 are ready
        shutil.copytree("/etc/ufw", cls.top / "ufw")

    def setUp(self):
        sh("ufw --force disable", check=False)
        sh(f"cp -a {self.top}/ufw/. /etc/ufw/; rm -rf /var/lib/vatayana/* /run/vatayana-firewall.*")
        for file in ("broken", "asked-wrongly", "systemctl", *(x.name for x in self.top.glob("*-*.*"))):
            (self.top / file).unlink(missing_ok=True)
        sh("ufw --force enable")
        self.connected((HOME, "wlp1s0", "wpa-psk"), (CABLE, "enp2s0", None))

    def tearDown(self):
        self.assertFalse((self.top / "asked-wrongly").exists())

    def connected(self, *which, name="Somewhere"):
        lines = ["lo-uuid:loopback:lo:activated"]
        for uuid, device, safe in which:
            lines.append(f"{uuid}:{'802-3-ethernet' if device.startswith('en') else '802-11-wireless'}:{device}:activated")
            (self.top / f"{uuid}.connection.id").write_text(name + "\n")
            (self.top / f"{uuid}.802-11-wireless-security.key-mgmt").write_text((safe or "") + "\n")
        (self.top / "active").write_text("\n".join(lines) + "\n")

    def run_it(self, *task, code=0):
        done = subprocess.run([sys.executable, "-I", self.helper, *(task or ["apply"])], capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stderr

    def now(self):
        return json.loads(Path("/run/vatayana-firewall.json").read_text())

    # Questions to the network

    def reaches(self, space, port, family=4, kind="tcp", device="wlp1s0", back=0, to=None):
        """Does a message from there arrive?"""
        style = socket.AF_INET if family == 4 else socket.AF_INET6
        how = socket.SOCK_STREAM if kind == "tcp" else socket.SOCK_DGRAM
        with socket.socket(style, how) as here, inside(space, socket.socket, style, how) as there:
            here.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if family == 6:
                here.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
            there.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            there.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            here.bind(("", port))
            here.settimeout(.35)
            there.settimeout(.35)
            if back:
                there.bind(("", back))
            to = to or self.MINE[device, family]
            try:
                if kind == "tcp":
                    here.listen()
                    there.connect((to, port))
                else:
                    there.sendto(b"hello", (to, port))
                    here.recv(9)
                return True
            except TimeoutError:
                return False

    def ping(self, space, family=4, device="wlp1s0"):
        return " 1 received" in sh(f"ip netns exec {space} ping -c 1 -W 0.4 {self.MINE[device, family]}", check=False)

    def each(self):
        return FAMILIES

    # The tests

    def test_public_until_someone_says_otherwise(self):
        self.run_it("phone")
        self.run_it("open", "tcp", "8080")
        for family in self.each():
            for space in ("near", "far"):
                self.assertFalse(self.reaches(space, 1716, family))
                self.assertFalse(self.reaches(space, 1716, family, "udp"))
                self.assertFalse(self.reaches(space, 8080, family))
                self.assertFalse(self.reaches(space, 45000, family, "udp", back=3702))
                self.assertFalse(self.ping(space, family))
        self.assertFalse(self.reaches("near", 1716, kind="udp", to="255.255.255.255"))

    def test_at_home(self):
        self.run_it("phone", HOME)
        self.run_it("open", "tcp", "8080")
        self.run_it("open", "udp", "8081")
        self.assertTrue(self.reaches("near", 1716, kind="udp", to="255.255.255.255"))       # how a phone looks for computers
        for family in self.each():
            for port, kind in ((1714, "tcp"), (1764, "tcp"), (1716, "udp"), (8080, "tcp"), (8081, "udp")):
                self.assertTrue(self.reaches("near", port, family, kind), (port, kind))
                self.assertFalse(self.reaches("far", port, family, kind), (port, kind))      # only from the same network
                self.assertFalse(self.reaches("wire", port, family, kind, "enp2s0"), (port, kind))       # the cable isn't home
            for port, kind in ((1713, "tcp"), (1765, "tcp"), (8080, "udp"), (8081, "tcp"), (22, "tcp")):
                self.assertFalse(self.reaches("near", port, family, kind), (port, kind))
            self.assertTrue(self.ping("near", family))
            self.assertFalse(self.ping("wire", family, "enp2s0"))
        self.run_it("close", "tcp", "8080")
        self.run_it("no-phone")
        self.assertFalse(self.reaches("near", 8080))
        self.assertFalse(self.reaches("near", 1716))
        self.assertTrue(self.reaches("near", 8081, kind="udp"))
        self.run_it("phone")
        self.assertTrue(self.reaches("near", 1716))
        self.run_it("public", HOME)
        self.assertFalse(self.reaches("near", 1716))
        self.assertFalse(self.ping("near"))

    def test_answers_to_a_search(self):
        """As Files looks for Windows computers: a call to everyone, and each answers from the port it was called on."""
        def search(family, answerer, port=3702):
            style = socket.AF_INET if family == 4 else socket.AF_INET6
            with socket.socket(style, socket.SOCK_DGRAM) as files, inside(answerer, socket.socket, style, socket.SOCK_DGRAM) as windows:
                files.settimeout(.35)
                windows.settimeout(1)
                if family == 4:
                    files.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton("192.168.7.50"))
                    windows.bind(("", port))
                    windows.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton("239.255.255.250") + socket.inet_aton("192.168.7.1"))
                    files.sendto(b"who is there?", ("239.255.255.250", port))
                else:
                    number = inside(answerer, socket.if_nametoindex, "eth0")
                    windows.bind(("", port))
                    windows.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_JOIN_GROUP, socket.inet_pton(socket.AF_INET6, "ff02::c") + number.to_bytes(4, sys.byteorder))
                    files.sendto(b"who is there?", ("ff02::c", port, 0, socket.if_nametoindex("wlp1s0")))
                _call, who = windows.recvfrom(99)
                windows.sendto(b"me", who)
                try:
                    return files.recv(9) == b"me"
                except TimeoutError:
                    return False
        self.run_it()
        for family in self.each():
            self.assertFalse(search(family, "near"))
        self.run_it("home", HOME)
        for family in self.each():
            self.assertTrue(search(family, "near"))
            self.assertTrue(search(family, "near", 1900))
            for port in (22, 3389, 8080):               # never a way to a service: those have lower numbers
                self.assertFalse(self.reaches("near", port, family, "udp", back=3702))
            self.assertFalse(self.reaches("near", 45000, family, "udp", back=3703))
            self.assertFalse(self.reaches("near", 45000, family, "tcp", back=3702))
            self.assertFalse(self.reaches("far", 45000, family, "udp", back=3702))

    def test_nobody_is_cut_off(self):
        """What this computer asks for itself works on every network, also while the rules change."""
        for home in (False, True):
            self.run_it("home" if home else "public", HOME)
            for family in self.each():
                style, to = (socket.AF_INET, "10.9.9.2") if family == 4 else (socket.AF_INET6, "fd00:9::2")
                with inside("far", lambda to=to, style=style: socket.create_server((to, 443), family=style)) as website:
                    with socket.create_connection((to, 443), timeout=2) as line, website.accept()[0] as other:
                        for n in range(3):
                            other.sendall(b"page %d" % n)
                            self.assertEqual(line.recv(99), b"page %d" % n)
                            self.run_it()
                with inside("far", socket.socket, style, socket.SOCK_DGRAM) as names, socket.socket(style, socket.SOCK_DGRAM) as line:
                    names.bind(("", 53))
                    names.settimeout(1)
                    line.settimeout(1)
                    line.sendto(b"where is it?", (to, 53))
                    names.sendto(b"there", names.recvfrom(99)[1])
                    self.assertEqual(line.recv(99), b"there")
                self.assertIn(" 1 received", sh(f"ping -c 1 -W 1 {to}", check=False))
                self.assertTrue(self.reaches_itself(family))

    def reaches_itself(self, family):
        style, to = (socket.AF_INET, "127.0.0.1") if family == 4 else (socket.AF_INET6, "::1")
        with socket.create_server((to, 0), family=style) as server, socket.create_connection(server.getsockname()[:2], timeout=1):
            return True

    def test_the_network_itself_still_works(self):
        """Finding neighbours, addresses from the router, and printers that announce themselves."""
        self.run_it()
        self.assertTrue(self.reaches("near", 68, kind="udp", back=67))
        self.multicast("224.0.0.251", 5353)
        if SIX:
            sh("ip -6 neigh flush all; ip -n near -6 neigh flush all")
            sh("ping -c 1 -W 2 fd00:7::1")
            self.assertFalse(self.ping("near", 6))
            self.assertIn("lladdr", sh("ip -n near -6 neigh show fd00:7::50"))
            rules = sh("ip6tables -S vatayana-first")
            self.assertEqual(set(re.findall(r"-p (\S+)", rules)), {"ipv6-icmp"})
            self.assertEqual(set(re.findall(r"--icmpv6-type (\S+)", rules)), {"128"})       # "packet too big" and the others get in

    def hears(self, space, device, message, family=4):
        """What someone in the network gets of a message that this computer sends to everyone (mDNS)."""
        style, mine = (socket.AF_INET, self.MINE[device, 4]) if family == 4 else (socket.AF_INET6, None)
        with socket.socket(style, socket.SOCK_DGRAM) as here, inside(space, socket.socket, style, socket.SOCK_DGRAM) as there:
            here.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            there.settimeout(.35)
            if family == 4:
                there.bind(("", 5353))
                there.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton("224.0.0.251") +
                                 socket.inet_aton("192.168.7.1" if space == "near" else "192.168.8.1"))
                here.bind(("", 5353))
                here.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(mine))
                to = ("224.0.0.251", 5353)
            else:
                there.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
                here.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
                there.bind(("", 5353))
                number = inside(space, socket.if_nametoindex, "eth0")
                there.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_JOIN_GROUP, socket.inet_pton(socket.AF_INET6, "ff02::fb") + number.to_bytes(4, sys.byteorder))
                here.bind(("", 5353))
                to = ("ff02::fb", 5353, 0, socket.if_nametoindex(device))
            with contextlib.suppress(PermissionError):          # what the firewall says to a program whose message it drops
                here.sendto(message, to)
            try:
                return there.recv(999) == message
            except TimeoutError:
                return False

    def test_its_name_is_only_told_at_home(self):
        name = b"\x09my-laptop\x05local\0"
        address = b"\0\x01\x80\x01\0\0\0\x78\0\x04\xc0\xa8\x07\x32"
        ask = struct.pack(">6H", 0, 0, 1, 0, 0, 0) + b"\x04_ipp\x04_tcp\x05local\0\0\x0c\0\x01"
        knows = struct.pack(">6H", 0, 0, 1, 1, 0, 0) + ask[12:] + name + address         # "who prints? I know of this one already"
        tell = struct.pack(">6H", 0, 0x8400, 0, 1, 0, 0) + name + address
        taken = struct.pack(">6H", 0, 0, 1, 0, 1, 0) + name + b"\0\xff\0\x01" + name + address
        self.run_it()
        for home in (False, True, False):
            self.run_it("home" if home else "public", HOME)
            for family in self.each():
                for message, everywhere in ((ask, True), (knows, True), (tell, False), (taken, False)):
                    self.assertEqual(self.hears("near", "wlp1s0", message, family), home or everywhere, (home, family, message))
                    self.assertEqual(self.hears("wire", "enp2s0", message, family), everywhere, (family, message))
        self.assertEqual(sh("iptables -S OUTPUT").count("vatayana-quiet"), 1)
        self.run_it("off")
        self.assertTrue(self.hears("near", "wlp1s0", tell))
        self.assertNotIn("vatayana", sh("iptables-save"))

    def multicast(self, group, port):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as here, inside("near", socket.socket, socket.AF_INET, socket.SOCK_DGRAM) as there:
            here.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            here.bind(("", port))
            here.settimeout(1)
            here.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton(group) + socket.inet_aton("192.168.7.50"))
            there.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton("192.168.7.1"))
            there.sendto(b"I print", (group, port))
            self.assertEqual(here.recv(9), b"I print")

    def test_rules_by_hand_win(self):
        sh("ufw allow 2222/tcp; ufw deny from 192.168.7.1 to any port 8080 proto tcp")
        if SIX:
            sh("ufw deny from fd00:7::1 to any port 8080 proto tcp")
        self.run_it()
        for family in self.each():
            self.assertTrue(self.reaches("near", 2222, family))         # also on a public network
            self.assertTrue(self.reaches("far", 2222, family))
        self.run_it("home", HOME)
        self.run_it("open", "tcp", "8080")
        self.run_it("open", "tcp", "8090")
        for family in self.each():
            self.assertFalse(self.reaches("near", 8080, family))
            self.assertTrue(self.reaches("near", 8090, family))
        known = {x["text"]: x["number"] for x in self.now()["rules"]}
        self.assertIn("allow 2222/tcp", known)
        self.run_it("forget", str(known["allow 2222/tcp"]))
        self.assertFalse(self.reaches("near", 2222))
        self.assertNotIn("2222", sh("ufw show added; cat /etc/ufw/user.rules /etc/ufw/user6.rules"))
        self.assertEqual(len(self.now()["rules"]), len(known) - 1)
        self.run_it("forget", "12345")                                  # gone already

    def test_every_kind_of_rule_can_be_taken_away(self):
        for rule in ("allow KDEConnect", "allow in on wlp1s0 to any port 80 proto tcp", "limit 22/tcp", "allow from 10.0.0.0/8 to any port 22 proto tcp comment 'my <b> comment'",
                     "route allow in on enp2s0 out on wlp1s0", "allow 6000:6007/tcp", "deny out 25", "allow log 99/udp"):
            with self.subTest(rule=rule):
                sh("ufw " + rule)
                self.run_it()
                one, = self.now()["rules"]
                self.run_it("forget", str(one["number"]))
                self.assertEqual(self.now()["rules"], [])
                self.assertNotIn("### tuple", sh("cat /etc/ufw/user.rules /etc/ufw/user6.rules"))

    def order(self, six=False):
        return [line.split()[-1] for line in sh(f"{'ip6tables' if six else 'iptables'} -S INPUT").splitlines()[1:]]

    def test_ufw_switched_off_and_on(self):
        self.run_it("phone", HOME)
        for family in self.each():
            six = "6" if family == 6 else ""
            order = self.order(family == 6)
            self.assertEqual(order[0], "vatayana-first")
            self.assertEqual(order[order.index(f"ufw{six}-before-input") + 1], "vatayana-then")
        sh("ufw reload")
        self.run_it()                           # systemd does this: see vatayana-firewall.path
        self.assertTrue(self.reaches("near", 1716))
        self.assertFalse(self.reaches("near", 22))
        self.run_it("off")
        self.assertFalse(self.now()["on"])
        self.assertNotIn("vatayana", sh("iptables -S; ip6tables -S"))
        self.assertTrue(self.reaches("near", 22))
        self.assertTrue(self.ping("wire", device="enp2s0"))
        self.run_it("on")
        self.assertTrue(self.now()["on"])
        self.assertEqual((self.top / "systemctl").read_text(), "enable ufw.service\n")      # KDE's window takes that out
        self.assertTrue(self.reaches("near", 1716))
        self.assertFalse(self.reaches("near", 22))
        for _again in range(3):
            self.run_it()
        self.assertEqual(self.order().count("vatayana-first"), 1)
        self.assertEqual(self.order().count("vatayana-then"), 1)
        # Something else put itself first, and somebody moved ours to the end.
        sh("iptables -I INPUT 1 -p tcp --dport 7 -j DROP; iptables -D INPUT -j vatayana-then; iptables -A INPUT -j vatayana-then")
        self.run_it()
        order = self.order()
        self.assertEqual((order[0], order[order.index("ufw-before-input") + 1]), ("vatayana-first", "vatayana-then"))
        self.assertTrue(self.reaches("near", 1716))

    def test_switched_on_but_not_started(self):
        """After a start without ufw.service: nothing is told that isn't so."""
        sh("ufw disable; sed -i s/^ENABLED=.*/ENABLED=yes/ /etc/ufw/ufw.conf; iptables -F; iptables -X; ip6tables -F; ip6tables -X")
        self.run_it()
        self.assertFalse(self.now()["on"])
        self.assertNotIn("vatayana", sh("iptables -S"))

    @unittest.skipUnless(KDE.exists(), "needs KDE's window for the firewall")
    def test_kdes_window(self):
        """What it asks its own helper for, taken from its source."""
        self.run_it("phone", HOME)

        def kde(*args):
            done = subprocess.run([KDE, *args], capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stderr), (0, ""), args)
            self.run_it()
            return done.stdout
        self.assertIn('<status enabled="true" />', kde("--status", "--defaults", "--list", "--modules"))
        kde('--add=<rule action="allow" direction="in" dport="8080" protocol="tcp"/>')
        kde('--add=<rule action="allow" direction="in" dapp="CUPS"/>')
        self.assertTrue(self.reaches("wire", 8080, device="enp2s0"))
        self.assertIn('dapp="CUPS"', kde("--status", "--list"))
        kde('--update=<rule position="1" action="deny" direction="in" dport="8080" protocol="tcp"/>')
        self.assertFalse(self.reaches("wire", 8080, device="enp2s0"))
        kde("--move=1:2")
        for policy in ("reject", "deny"):
            kde(f'--setDefaults=<defaults incoming="{policy}"/>')
            self.assertTrue(self.reaches("near", 1716))
        kde('--setDefaults=<defaults outgoing="allow"/>')
        kde("--remove=1")                       # one kind of address, as KDE's window lists them
        for rule in self.now()["rules"]:        # our page takes away whatever is left of it
            self.run_it("forget", str(rule["number"]))
        kde("--setEnabled=false")
        self.assertEqual((self.now()["on"], self.now()["rules"]), (False, []))
        kde("--setEnabled=true")
        self.assertTrue(self.now()["on"])
        self.assertTrue(self.reaches("near", 1716))

    def test_another_network(self):
        self.run_it("phone", HOME)
        self.assertTrue(self.reaches("near", 1716))
        self.connected((CAFE, "wlp1s0", "wpa-psk"))             # the same Wi-Fi chip, in a café
        self.run_it()
        self.assertFalse(self.reaches("near", 1716))
        self.assertFalse(self.ping("near"))
        self.connected()                                        # none
        self.run_it()
        self.assertEqual(self.now()["networks"], [])
        self.assertFalse(self.reaches("near", 1716))
        self.connected((HOME, "wlp1s0", "sae"))
        self.run_it()
        self.assertTrue(self.reaches("near", 1716))

    def test_a_cable_somewhere_else(self):
        """The same cable profile is used everywhere: the router tells the places apart."""
        def router(mac):
            sh(f"ip -n wire link set eth0 down; ip -n wire link set eth0 address {mac}; ip -n wire link set eth0 up; ip neigh flush dev enp2s0")
            if SIX:
                sh("ip -n wire addr replace fd00:8::1/64 dev eth0 nodad; ip -6 neigh flush dev enp2s0")
            self.run_it()
            return next(x for x in self.now()["networks"] if x["device"] == "enp2s0")
        try:
            self.assertFalse(router("02:00:00:00:00:02")["home"])
            self.run_it("phone", CABLE)
            for family in self.each():
                self.assertTrue(self.reaches("wire", 1716, family, device="enp2s0"))
                self.assertFalse(self.reaches("near", 1716, family))
            self.assertFalse(router("02:00:00:00:00:99")["home"])
            self.assertFalse(self.reaches("wire", 1716, device="enp2s0"))
            self.run_it("home", CABLE)                          # at the parents'
            self.assertTrue(router("02:00:00:00:00:02")["home"])
            self.assertTrue(router("02:00:00:00:00:99")["home"])
            self.run_it("public", CABLE)                        # only this place
            self.assertTrue(router("02:00:00:00:00:02")["home"])
            self.assertFalse(router("02:00:00:00:00:99")["home"])
            sh("ip route del default dev enp2s0" + ("; ip -6 route del default dev enp2s0" if SIX else ""))
            self.assertEqual(router("02:00:00:00:00:02")["why"], "router")
            self.run_it("home", CABLE, code=3)
        finally:
            sh("ip route replace default via 192.168.8.1 dev enp2s0 metric 500")
            if SIX:
                sh("ip -6 route replace default via fd00:8::1 dev enp2s0 metric 2000")
            router("02:00:00:00:00:02")

    def test_networks_that_cannot_be_home(self):
        for safe, why in (("", "open"), ("none", "open"), ("owe", "open"), ("wpa-eap", "company"), ("ieee8021x", "company"),
                          ("wpa-eap-suite-b-192", "company"), ("wpa-psk", ""), ("sae", "")):
            with self.subTest(safe=safe):
                sh("rm -f /var/lib/vatayana/firewall.json")
                self.connected((HOME, "wlp1s0", safe))
                self.run_it("phone", HOME, code=3 if why else 0)
                one, = self.now()["networks"]
                self.assertEqual((one["why"], one["home"]), (why, not why))
                self.assertEqual(self.reaches("near", 1716), not why)
        # Someone said home once, and now there's no password any more.
        self.connected((HOME, "wlp1s0", ""))
        self.run_it()
        self.assertFalse(self.reaches("near", 1716))
        # A cable that asks who you are.
        self.connected((CABLE, "enp2s0", None))
        (self.top / f"{CABLE}.802-1x.eap").write_text("peap\n")
        self.run_it("home", CABLE, code=3)

    def test_a_name_with_anything_in_it(self):
        """A network's name comes from a stranger."""
        evil = f"x; touch {self.top}/hacked `touch {self.top}/hacked` $(touch {self.top}/hacked)\n{HOME}:802-11-wireless:wlp1s0:activated\n802-11-wireless-security.key-mgmt:wpa-psk <b>"
        self.run_it("phone", HOME)
        self.connected((CAFE, "wlp1s0", ""), name=evil)
        self.run_it()
        one, = self.now()["networks"]
        self.assertEqual((one["name"], one["why"], one["home"]), (" ".join(evil.split()), "open", False))
        self.assertFalse((self.top / "hacked").exists())
        self.assertFalse(self.reaches("near", 1716))
        for device in ("wl+", "+", "wlp1s0 -j ACCEPT", "a" * 16, ""):
            (self.top / "active").write_text(f"{HOME}:802-11-wireless:{device}:activated\n")
            self.run_it()
            self.assertEqual(self.now()["networks"], [])

    def test_whatever_goes_wrong_means_public(self):
        self.run_it("phone", HOME)
        good = Path("/var/lib/vatayana/firewall.json").read_text()
        for odd in ("", "{", "[]", "null", '"home"', "{}", '{"home": {}}', '{"home": [], "ports": []}', '{"home": {"%s": 5}, "ports": []}' % HOME, "\0" * 99,
                    '{"home": {"%s": []}, "ports": [["tcp", "22 -j ACCEPT"], 5]}' % HOME, "{" * 100000):
            with self.subTest(odd=odd[:60]):
                Path("/var/lib/vatayana/firewall.json").write_text(odd)
                self.run_it()
                self.assertFalse(self.reaches("near", 1716))
        Path("/var/lib/vatayana/firewall.json").write_text(good.replace('"ports": []', '"ports": [["tcp", "22 -j ACCEPT"], ["tcp", 0], ["tcp", true], ["x", 5], ["udp", 99]]'))
        self.run_it()
        self.assertEqual(self.now()["ports"], [["udp", 99]])
        Path("/var/lib/vatayana/firewall.json").write_text(good)
        self.run_it()
        self.assertTrue(self.reaches("near", 1716))
        (self.top / "broken").touch()                           # NetworkManager doesn't answer
        self.run_it()
        self.assertFalse(self.reaches("near", 1716))
        (self.top / "broken").unlink()
        self.run_it()
        self.assertTrue(self.reaches("near", 1716))
        # A rule that iptables refuses: nothing half done, and home isn't left open.
        text = self.helper.read_text()
        try:
            self.helper.write_text(text.replace("-m multiport --sports 1900,3702", "-m multiport --sports 1900,x"))
            self.run_it(code=1)
        finally:
            self.helper.write_text(text)
        self.assertEqual((self.now()["on"], self.now()["good"]), (True, False))
        self.assertFalse(self.reaches("near", 1716))
        self.assertFalse(self.ping("near"))

    def test_odd_questions(self):
        self.run_it()
        before = sh("iptables -S; ip6tables -S; cat /etc/ufw/*.rules; ls /var/lib/vatayana")
        for task in (["help"], ["home"], ["home", "x"], ["home", HOME.upper()], ["home", HOME + "\n"], ["home", HOME, HOME], ["home", "../" + HOME], ["home", "--help"],
                     ["open", "tcp"], ["open", "tcp", "0"], ["open", "tcp", "65536"], ["open", "tcp", "08"], ["open", "tcp", "80\n"], ["open", "tcp", "80:90"],
                     ["open", "icmp", "8"], ["open", "tcp", "٨٠"], ["open", "tcp", "-1"], ["forget"], ["forget", "-1"], ["forget", "1; reboot"], ["forget", "9" * 11],
                     ["on", "now"], ["off", "--force"], ["apply", "x"], ["phone", "x"], ["phone", HOME, HOME], ["no-phone", "x"], ["", ""], ["-h"]):
            with self.subTest(task=task):
                self.run_it(*task, code=2)
        self.run_it("home", CAFE, code=3)                       # not connected to that one
        self.assertEqual(sh("iptables -S; ip6tables -S; cat /etc/ufw/*.rules; ls /var/lib/vatayana"), before)

    def test_phones_from_vatayana_2_0(self):
        """They were let in on every network. Now only at home, and an undone update starts from the beginning."""
        sh("ufw allow KDEConnect; mkdir -p /var/lib/vatayana; touch /var/lib/vatayana/phone-let-in")
        self.assertTrue(self.reaches("far", 1716))
        self.run_it()
        self.assertEqual(sorted(x.name for x in Path("/var/lib/vatayana").iterdir()), ["phones-at-home"])
        self.assertEqual((self.now()["rules"], self.now()["phone"]), ([], True))
        self.assertFalse(self.reaches("near", 1716))
        self.run_it("home", HOME)
        self.assertTrue(self.reaches("near", 1716))
        sh("ufw allow KDEConnect")                              # by hand, on purpose
        self.run_it()
        self.assertTrue(self.reaches("wire", 1716, device="enp2s0"))

    def test_the_log(self):
        """Who's kept out is written down, but not the chatter, and never without end."""
        if "FIREWALL_LOG" not in os.environ:
            self.skipTest("the kernel only writes this down for the real computer, unless it's told to")
        self.run_it()
        Path("/dev/kmsg").write_text("the log begins\n")
        for family in FAMILIES:
            self.assertFalse(self.reaches("near", 4321, family))
        self.assertFalse(self.reaches("near", 1716, kind="udp", to="255.255.255.255"))
        with inside("near", socket.socket, socket.AF_INET, socket.SOCK_DGRAM) as there:
            there.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            there.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton("192.168.7.1"))
            for n in range(300):
                there.sendto(b"x", ("239.1.2.3", 5000))
                there.sendto(b"x", ("192.168.7.255", 5001))
                there.sendto(b"x", (self.MINE["wlp1s0", 4], 6000 + n))
        time.sleep(1)
        lines = [line for line in sh("dmesg").rsplit("the log begins", 1)[1].splitlines() if "[VATAYANA BLOCK]" in line]
        self.assertEqual(len([line for line in lines if "DPT=4321" in line]), len(FAMILIES))
        self.assertTrue(any("DPT=1716" in line for line in lines))
        self.assertFalse(any("DPT=5000" in line or "DPT=5001" in line for line in lines))
        self.assertLess(len(lines), 24)

    def test_two_at_once(self):
        jobs = [subprocess.Popen([sys.executable, "-I", self.helper, *task]) for task in (["phone", HOME], ["open", "tcp", "8080"], ["open", "tcp", "8081"], ["apply"], ["open", "udp", "8082"])]
        self.assertEqual([job.wait(60) for job in jobs], [0] * 5)
        self.assertEqual(sorted(map(tuple, self.now()["ports"])), [("tcp", 8080), ("tcp", 8081), ("udp", 8082)])
        self.assertTrue(self.reaches("near", 1716) and self.reaches("near", 8080))


class Page(unittest.TestCase):
    """The page in Network, without a window."""

    @classmethod
    def setUpClass(cls):
        def pretend(name, **has):
            module = types.ModuleType(name)
            module.__dict__.update(has, __getattr__=lambda what: type(what, (), {}))
            return module
        parts = {name: pretend(name) for name in ("PyQt6", "PyQt6.QtCore", "PyQt6.QtGui", "PyQt6.QtWidgets")}
        parts["vatayana_ui"] = pretend("vatayana_ui", _=lambda text: text)
        with patch.dict(sys.modules, parts):
            cls.page = load(OVERLAY / "usr/share/vatayana/vatayana_firewall.py", "vatayana_firewall_test")

    @staticmethod
    def line(who="192.168.1.9", port=4000, kind="TCP", back=50000, prefix="UFW", to="192.168.1.2", mac="02:00:00:00:00:01:02", flags="SYN", number=1, out=""):
        return (f"[{prefix} BLOCK] IN=wlp1s0 OUT={out} MAC={mac} SRC={who} DST={to} LEN=60 TOS=0x00 PREC=0x00 TTL=64 ID={number} DF PROTO={kind} SPT={back} DPT={port} "
                + (f"WINDOW=64240 RES=0x00 {flags} URGP=0 " if kind == "TCP" else "LEN=40 "))

    def test_who_was_kept_out(self):
        line, found = self.line, self.page.kept_out
        self.assertEqual(found([(5, line()), (9, line(number=2)), (7, line(number=3))]), [("192.168.1.9", "tcp", 4000, 3, 9)])
        # Both chains wrote down the same one.
        self.assertEqual(found([(5, line()), (5, line(prefix="VATAYANA")), (6, line(prefix="VATAYANA", number=2))]), [("192.168.1.9", "tcp", 4000, 2, 6)])
        self.assertEqual(found([(1, line(port=1714)), (2, line(port=1764, number=2))]), [("192.168.1.9", "tcp", 1716, 2, 2)])
        everyone = "ff:ff:ff:ff:ff:ff:02"
        self.assertEqual(len(found([(1, line(port=1716, kind="UDP", back=1716, mac=everyone, to="255.255.255.255"))])), 1)
        self.assertEqual(found([(1, line(who="fe80:0000:0000:0000:0000:0000:0000:0001", to="fe80::2"))])[0][0], "fe80::1")
        for chatter in (line(to="224.0.0.251", kind="UDP"), line(to="ff02::fb", who="fe80::1", kind="UDP"), line(mac=everyone, to="192.168.1.255", kind="UDP"),
                        line(kind="UDP", back=53), line(kind="UDP", back=443), line(kind="UDP", back=3702), line(kind="UDP", port=5353), line(kind="UDP", port=137),
                        line(flags="ACK"), line(flags="ACK SYN"), line(flags="RST"), line(out="eth0"), line(kind="2"), line(who="127.0.0.1")):
            self.assertEqual(found([(1, chatter)]), [], chatter)

    def test_odd_lines(self):
        for odd in ("", "[UFW BLOCK] ", "[UFW BLOCK] SRC=x DST=y PROTO=TCP SPT=1 DPT=2 SYN ", self.line(who="1.2.3"), self.line(port="<b>"), self.line(port=""), self.line() * 0,
                    "[UFW ALLOW] " + self.line()[12:], "x " + self.line(), "[UFW BLOCK] SRC=1.2.3.4", "[UFW BLOCK] = == SRC= DST="):
            self.assertEqual(self.page.kept_out([(1, odd)]), [], odd)

    def test_the_state(self):
        with tempfile.TemporaryDirectory() as top:
            file = Path(top, "now")
            with patch.object(self.page, "NOW", str(file)):
                self.assertIsNone(self.page.now())
                for odd in ("", "[]", "{}", "5", '{"on": true}', "\0"):
                    file.write_text(odd)
                    self.assertIsNone(self.page.now())
                whole = {"on": True, "good": True, "networks": [], "phone": False, "ports": [], "rules": []}
                file.write_text(json.dumps(whole))
                self.assertEqual(self.page.now(), whole)

    def test_reading_the_diary(self):
        entry = json.dumps({"MESSAGE": self.line(), "__REALTIME_TIMESTAMP": "5000000"})
        said = "\n".join((entry, "not json", json.dumps({"MESSAGE": [255, 1], "__REALTIME_TIMESTAMP": "1"}), json.dumps({"MESSAGE": "x"}), "5"))
        with patch.object(subprocess, "run", return_value=types.SimpleNamespace(stdout=said)):
            self.assertEqual(self.page.log(), [(5.0, self.line())])
        for more, wanted in ((b"", None), (b"Linux version 7\n", [])):
            with patch.object(subprocess, "run", side_effect=[types.SimpleNamespace(stdout=""), types.SimpleNamespace(stdout=more)]):
                self.assertEqual(self.page.log(), wanted)

    def test_the_names(self):
        self.assertEqual(self.page.service("tcp", 1740), "Phones (KDE Connect)")
        self.assertEqual(self.page.service("tcp", 3389), "Remote Desktop")
        self.assertEqual(self.page.service("udp", 3389), "Port 3389 (UDP)")


class Buttons(unittest.TestCase):
    """The real page and the question in Welcome, with a pretend pkexec."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PyQt6.QtWidgets import QApplication, QLabel, QMessageBox, QPushButton
        except ImportError:
            raise unittest.SkipTest("needs PyQt6")
        cls.app, cls.QLabel, cls.QMessageBox, cls.QPushButton = QApplication.instance() or QApplication([]), QLabel, QMessageBox, QPushButton
        with patch.object(sys, "path", [str(OVERLAY / "usr/share/vatayana"), *sys.path]):
            cls.page = load(OVERLAY / "usr/share/vatayana/vatayana_firewall.py", "vatayana_firewall_buttons")

    def setUp(self):
        self.asked, self.answer = [], 0
        self.state = {"on": True, "good": True, "phone": False, "ports": [["tcp", 8080]], "rules": [{"number": 77, "text": "allow 22/tcp"}, {"number": 78, "text": "deny 23"}],
                      "networks": [{"uuid": HOME, "kind": "Wi-Fi", "device": "wlan0", "home": False, "why": "", "router": None, "name": "<img src=x>"}]}

        def run(command, **_more):
            if command[0] == "pkexec":
                self.asked.append(command[2:])
            return types.SimpleNamespace(returncode=self.answer, stdout="")
        for what in (patch.object(self.page, "now", lambda: self.state), patch.object(self.page.subprocess, "run", run),
                     patch.object(self.page, "log", lambda: [(5, Page.line(port=3389)), (6, Page.line(port=1716, number=2))])):
            what.start()
            self.addCleanup(what.stop)

    def press(self, window, text, number=0):
        [b for b in window.findChildren(self.QPushButton) if b.text() == text and b.isVisibleTo(window)][number].click()

    def test_each_button(self):
        left = []
        window = self.page.Firewall(lambda *_: left.append(1))
        shown = [label.text() for label in window.findChildren(self.QLabel)]
        self.assertIn("<img src=x>: public", shown)
        self.assertFalse(any("23" == text for text in shown))
        for text, number, task in (("It's my home", 0, ["home", HOME]), ("Remove", 0, ["close", "tcp", "8080"]), ("Remove", 1, ["forget", "77"]),
                                   ("Let in at home", 0, ["phone"]), ("Let in at home", 1, ["open", "tcp", "3389"]), ("Turn off", 0, ["off"])):
            self.press(window, text, number)
            self.app.processEvents()
            self.assertEqual(self.asked.pop(), task)
        for change, text, task in (({"on": False}, "Turn on", ["on"]), ({"on": True, "networks": [{**self.state["networks"][0], "home": True}]}, "Make it public", ["public", HOME])):
            self.state = {**self.state, **change}
            window.show_all()
            self.press(window, text)
            self.assertEqual(self.asked.pop(), task)
        self.state = None
        window.show_all()                       # nothing is known
        self.press(window, "Back")
        self.assertEqual(left, [1])

    def ask(self, press):
        """What Welcome does: (may Phone Connect open, the text of the question)"""
        said = []

        def answer(box):
            said.append(box.text())
            self.assertEqual(box.textFormat().name, "PlainText")
            if press is not None:
                next(b for b in box.buttons() if b.text() == press).click()
            return 0
        real = self.QMessageBox.exec
        self.QMessageBox.exec = answer
        try:
            return self.page.phone_at_home(self.window), said
        finally:
            self.QMessageBox.exec = real

    def test_connect_your_phone(self):
        from PyQt6.QtWidgets import QWidget
        self.window = QWidget()
        may, said = self.ask("Leave it public")
        self.assertEqual((may, self.asked, len(said)), (False, [], 1))
        self.assertIn("<img src=x>", said[0])
        self.state["networks"][0]["why"] = "company"
        may, said = self.ask(None)
        self.assertEqual((may, self.asked), (False, []))
        self.assertIn("university", said[0])
        self.state["networks"] = []
        self.assertEqual((self.ask(None)[0], self.asked), (False, []))
        self.state["networks"] = [{"uuid": HOME, "kind": "Wi-Fi", "device": "wlan0", "home": True, "why": "", "router": None, "name": "x"}]
        self.assertEqual((self.ask(None), self.asked.pop()), ((True, []), ["phone"]))
        self.state["phone"] = True
        self.assertEqual((self.ask(None), self.asked), ((True, []), []))
        self.state, self.answer = {**self.state, "phone": False}, 126       # no password
        self.assertEqual(self.ask(None), (False, []))


class Files(unittest.TestCase):
    def test_who_may_and_when(self):
        script = OVERLAY / "usr/lib/NetworkManager/dispatcher.d/50-vatayana-firewall"
        self.assertTrue(os.access(script, os.X_OK) and os.access(HELPER, os.X_OK))      # or NetworkManager ignores it
        self.assertTrue(HELPER.read_text().startswith("#!/usr/bin/python3 -I\n"))
        self.assertIn("vatayana-firewall.service vatayana-firewall.path", (OVERLAY / "usr/libexec/vatayana/switch-on").read_text())
        self.assertIn("systemctl start vatayana-firewall.path", (OVERLAY / "usr/libexec/vatayana/after-update").read_text())
        with tempfile.TemporaryDirectory() as top:
            Path(top, "systemctl").write_text(f'#!/bin/sh\necho "$*" >> {top}/log\n')
            Path(top, "systemctl").chmod(0o755)
            for what in ("up", "down", "dhcp4-change", "dns-change", "hostname", "pre-up", ""):
                subprocess.run(["sh", script, "wlp1s0; reboot", what], env={"PATH": f"{top}:/usr/bin:/bin"}, check=True)
            self.assertEqual(Path(top, "log").read_text(), "restart --no-block vatayana-firewall.service\n" * 4)


@unittest.skipUnless(os.environ.get("FIREWALL_MACHINE"), "needs a whole system: see machine")
class Whole(unittest.TestCase):
    """The ISO's own system, with systemd and NetworkManager. Its Wi-Fi is pretended by the kernel, and so is the router."""
    PASSWORD = "correct horse"

    @classmethod
    def setUpClass(cls):
        cls.top = Path(tempfile.mkdtemp())
        sh("modprobe mac80211_hwsim radios=2; ip netns add place; ip -n place link set lo up; rfkill unblock all", check=False)
        for _wait in range(60):
            if "wlan1" in sh("iw dev"):
                break
            time.sleep(1)
        number = re.search(r"wiphy (\d+)", sh("iw dev wlan1 info"))[1]
        sh(f"iw phy phy{number} set netns name place")
        # And a cable. NetworkManager leaves pretend ones alone unless it's told not to.
        sh("""ip link add enp9s0 type veth peer name eth0 netns place; ip -n place link set eth0 address 02:00:00:00:0a:01; ip -n place link set eth0 up
              ip -n place addr add 192.168.8.1/24 dev eth0; ip -n place addr add fd00:8::1/64 dev eth0 nodad""")
        cls.router = [cls.gives_addresses("eth0", 8)]

    @classmethod
    def gives_addresses(cls, device, number):
        return subprocess.Popen(["ip", "netns", "exec", "place", "dnsmasq", "--keep-in-foreground", "--conf-file=/dev/null", f"--interface={device}", "--bind-interfaces",
                                 "--port=0", "--dhcp-authoritative", f"--dhcp-range=192.168.{number}.50,192.168.{number}.60,1h", f"--dhcp-range=fd00:{number}::,ra-only",
                                 "--enable-ra", f"--pid-file={cls.top}/{device}.pid", f"--dhcp-leasefile={cls.top}/{device}.leases"], stderr=subprocess.DEVNULL)

    def place(self, name, password=None):
        """Another place, with another Wi-Fi."""
        sh("pkill -f place-wifi; sleep 1", check=False)
        safe = f'psk="{password}"\nkey_mgmt=WPA-PSK\nproto=RSN\npairwise=CCMP' if password else "key_mgmt=NONE"
        (self.top / "place-wifi").write_text(f'ctrl_interface={self.top}/control\nnetwork={{\nssid="{name}"\nmode=2\nfrequency=2412\n{safe}\n}}\n')
        self.router.append(subprocess.Popen(["ip", "netns", "exec", "place", "wpa_supplicant", "-i", "wlan1", "-c", str(self.top / "place-wifi")], stdout=subprocess.DEVNULL))
        time.sleep(3)
        sh("""ip -n place addr replace 192.168.7.1/24 dev wlan1; ip -n place addr replace fd00:7::1/64 dev wlan1 nodad""")
        if len(self.router) == 2:
            self.router.append(self.gives_addresses("wlan1", 7))

    def until(self, right, what, wait=120):
        """Nobody tells the firewall: it has to notice by itself."""
        for _again in range(wait * 2):
            try:
                state = json.loads(Path("/run/vatayana-firewall.json").read_text())
                if right(state):
                    return state
            except (OSError, ValueError):
                state = None
            time.sleep(.5)
        self.fail(f"{what}: {state}\n" + sh("nmcli device; nmcli connection; journalctl -b -u vatayana-firewall -u NetworkManager -n 40 --no-pager", check=False))

    def join(self, *command):
        for _again in range(60):
            sh("nmcli device wifi rescan", check=False)
            time.sleep(2)
            if subprocess.run(["nmcli", *command], capture_output=True).returncode == 0:
                return
        self.fail(sh("nmcli device wifi list; journalctl -b -u NetworkManager -n 40 --no-pager", check=False))

    def reaches(self, device, port=1716, family=4):
        address = next(x["local"] for x in json.loads(sh(f"ip -j -{family} addr show dev {device}"))[0]["addr_info"]
                       if family == 4 or x["local"].startswith("fd00"))
        style = socket.AF_INET if family == 4 else socket.AF_INET6
        with contextlib.suppress(OSError), socket.create_server(("", port), family=style), inside("place", socket.socket, style, socket.SOCK_STREAM) as there:
            there.settimeout(.8)
            return there.connect((address, port)) is None
        return False

    def test_a_day_with_a_laptop(self):
        firewall = "/usr/libexec/vatayana/firewall"
        self.until(lambda s: s["on"] and s["good"], "the start")
        self.assertEqual(sh("iptables -S INPUT").splitlines()[1], "-A INPUT -j vatayana-first")
        self.place("My <b>home</b>", self.PASSWORD)
        self.join("device", "wifi", "connect", "My <b>home</b>", "password", self.PASSWORD, "ifname", "wlan0")
        one = self.until(lambda s: s["networks"], "the first Wi-Fi")["networks"][0]
        self.assertEqual((one["kind"], one["home"], one["why"], one["name"], one["device"]), ("Wi-Fi", False, "", "My <b>home</b>", "wlan0"))
        self.assertFalse(self.reaches("wlan0"))
        sh(f"{firewall} phone {one['uuid']}")
        for family in (4, 6):
            for _wait in range(20):                     # the new kind of address comes a little later
                with contextlib.suppress(StopIteration):
                    if self.reaches("wlan0", family=family):
                        break
                time.sleep(1)
            else:
                self.fail(f"no phone over IPv{family}\n" + sh("cat /run/vatayana-firewall.json; ip a; ip -6 r; ip6tables -S", check=False))
        print("== at home: phones get in", flush=True)

        sh("ufw reload; sleep 4")
        self.assertTrue(self.reaches("wlan0"))
        self.assertFalse(self.reaches("wlan0", 22))
        subprocess.run([KDE, "--setEnabled=false"], check=True)
        self.until(lambda s: not s["on"], "switched off in KDE's window")
        self.assertNotIn("vatayana", sh("iptables -S; ip6tables -S"))
        subprocess.run([KDE, "--setEnabled=true"], check=True)
        self.until(lambda s: s["on"], "switched on in KDE's window")
        self.assertTrue(self.reaches("wlan0"))
        print("== KDE's window is noticed", flush=True)

        self.place("Café")
        self.join("device", "wifi", "connect", "Café", "ifname", "wlan0")
        self.until(lambda s: s["networks"] and s["networks"][0]["name"] == "Café" and s["networks"][0]["why"] == "open", "the café")
        self.assertFalse(self.reaches("wlan0"))
        self.assertFalse(self.reaches("wlan0", family=6))
        self.assertEqual(subprocess.run([firewall, "home", json.loads(Path("/run/vatayana-firewall.json").read_text())["networks"][0]["uuid"]]).returncode, 3)
        print("== in the café: nobody gets in", flush=True)

        sh("nmcli device set enp9s0 managed yes; ip link set enp9s0 up")
        both = self.until(lambda s: len(s["networks"]) == 2, "a cable as well")["networks"]
        cable = next(x for x in both if x["kind"] == "Cable")
        self.assertEqual((cable["why"], cable["home"], cable["router"]), ("", False, "02:00:00:00:0a:01"))
        self.assertFalse(self.reaches("enp9s0"))
        sh(f"{firewall} home {cable['uuid']}")
        self.assertTrue(self.reaches("enp9s0"))
        self.assertFalse(self.reaches("wlan0"))
        print("== the cable is home, the Wi-Fi isn't", flush=True)

        # The cable is plugged in somewhere else within a second, so NetworkManager keeps the connection.
        sh("ip -n place link set eth0 down; ip -n place link set eth0 address 02:00:00:00:0b:01; sleep 1; ip -n place link set eth0 up; ip -n place addr replace fd00:8::1/64 dev eth0 nodad")
        self.until(lambda s: any(x["router"] == "02:00:00:00:0b:01" and not x["home"] for x in s["networks"]), "the cable at another router")
        self.assertFalse(self.reaches("enp9s0"))
        print("== the cable at another router: public again", flush=True)

        self.place("My <b>home</b>", self.PASSWORD)
        self.join("connection", "up", "uuid", one["uuid"], "ifname", "wlan0")
        self.until(lambda s: any(x["uuid"] == one["uuid"] and x["home"] for x in s["networks"]), "home again")
        self.assertTrue(self.reaches("wlan0"))
        sh("nmcli device disconnect wlan0")
        self.until(lambda s: all(x["kind"] != "Wi-Fi" for x in s["networks"]), "no Wi-Fi")
        self.assertNotIn("wlan0", sh("iptables -S; ip6tables -S"))
        print("== home again, and gone", flush=True)

        sh("ip netns exec place sh -c 'timeout 1 busybox nc 192.168.8.50 4999; true'", check=False)
        state = sh("systemctl is-failed vatayana-firewall.service vatayana-firewall.path NetworkManager-dispatcher.service", check=False)
        self.assertNotIn("failed", state)
        self.assertIn("auth_admin", sh("pkaction --verbose --action-id org.vatayana.firewall"))
        if sh("journalctl -b -u vatayana-firewall -p warning -q --no-pager"):
            self.fail(sh("journalctl -b -u vatayana-firewall -u ufw -o short-precise --no-pager"))


START = """
export PATH=/usr/sbin:/usr/bin
mount -t proc proc /proc; mount -t sysfs sysfs /sys; mount -t tmpfs tmpfs /run
modprobe overlay
mkdir -p /run/more /run/t; mount -t squashfs -o ro /dev/vdb /run/more; mount -t tmpfs -o size=700m tmpfs /run/t; mkdir /run/t/up /run/t/work /run/t/root
mount -t overlay overlay -o lowerdir=/run/more/overlay:/,upperdir=/run/t/up,workdir=/run/t/work /run/t/root
cd /run/t/root
mkdir -p test; mount --bind /run/more test
cd etc/systemd/system
for unit in snapd.service snapd.socket snapd.seeded.service snapd.apparmor.service ModemManager.service cups.service cups.path cups.socket whoopsie.path earlyoom.service \\
    unattended-upgrades.service vatayana-update.timer vatayana-app-updates.timer vatayana-restore-point.timer vatayana-windows-beside.service thermald.service \\
    NetworkManager-wait-online.service casper-md5check.service apt-daily.timer apt-daily-upgrade.timer man-db.timer fwupd.service serial-getty@ttyS0.service; do ln -sf /dev/null $unit; done
rm -f *.wants/snap-*.mount
for unit in vatayana-firewall.service vatayana-firewall.path; do ln -sf /usr/lib/systemd/system/$unit multi-user.target.wants/; done
cat > firewall-test.service <<'UNIT'
[Unit]
After=NetworkManager.service ufw.service vatayana-firewall.service dbus.service
[Service]
Environment=PYTHON_COLORS=0
ExecStart=/usr/bin/python3 /test/tools/test-firewall.py inside
StandardOutput=tty
StandardError=tty
TTYPath=/dev/ttyS0
UNIT
ln -s ../firewall-test.service multi-user.target.wants/
cd ../../..
exec chroot . /usr/lib/systemd/systemd
"""


def within():
    """The computer that machine() starts."""
    good = True
    Path("/proc/sys/net/netfilter/nf_log_all_netns").write_text("1")
    wanted = re.search(r"firewall=(\S+)", Path("/proc/cmdline").read_text())[1].split(",")
    for more, tests in (({"FIREWALL_MACHINE": "1"}, [x for x in wanted if x == "Whole"]), ({"FIREWALL_LOG": "1"}, [x for x in wanted if x != "Whole"])):
        if tests:
            good = subprocess.run([sys.executable, __file__, "-v", *tests], env={**os.environ, "PATH": "/usr/sbin:/usr/bin:/sbin:/bin", **more}).returncode == 0 and good
    print("RESULT", "good" if good else "bad", flush=True)
    Path("/proc/sysrq-trigger").write_text("o")
    time.sleep(60)


def machine(iso, folder=None, only="Whole,Packets,Page,Buttons,Files"):
    folder = tempfile.mkdtemp(prefix="firewall-", dir=folder)
    places = subprocess.run(["xorriso", "-indev", iso, "-find", "/casper", "-type", "f", "-exec", "report_lba"], capture_output=True, text=True).stdout
    found = {}
    for start, size, name in re.findall(r"lba:\s*\d+ ,\s*(\d+) ,\s*\d+ ,\s*(\d+) , '(.*?)'", places):
        found.setdefault(name, (int(start) * 2048, int(size)))      # a file over 4 GB has several lines, and is in one piece
    start, size = found["/casper/vmlinuz"]
    with open(iso, "rb") as file:
        file.seek(start)
        Path(folder, "vmlinuz").write_bytes(file.read(size))
    Path(folder, "start").write_text(START)
    subprocess.run(["mksquashfs", str(OVERLAY), str(ROOT / "tools"), f"{folder}/start", f"{folder}/more", "-quiet", "-no-progress", "-all-root", "-processors", "1"],
                   check=True, stdout=subprocess.DEVNULL)
    start, size = found["/casper/filesystem.squashfs"]
    fast = ["-enable-kvm", "-cpu", "host"] if os.access("/dev/kvm", os.W_OK) else ["-cpu", "Nehalem"]
    first = "mkdir -p /run/x; mount -t tmpfs t /run; mkdir /run/x; mount -t squashfs /dev/vdb /run/x; . /run/x/start"
    job = subprocess.Popen(["nice", "qemu-system-x86_64", *fast, "-m", "2000", "-smp", "1", "-display", "none", "-vga", "none", "-nic", "none", "-no-reboot",
                            "-monitor", "none", "-serial", "stdio", "-kernel", f"{folder}/vmlinuz",
                            "-append", f'console=ttyS0 quiet panic=1 firewall={only} systemd.unit=multi-user.target systemd.show_status=no root=/dev/vda rootfstype=squashfs ro init=/bin/sh -- -c "{first}"',
                            "-blockdev", f"driver=raw,node-name=system,read-only=on,offset={start},size={size},file.driver=file,file.filename={os.path.abspath(iso)}",
                            "-device", "virtio-blk-pci,drive=system", "-drive", f"file={folder}/more,format=raw,if=virtio,readonly=on"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    clock = threading.Timer(3000, job.kill)
    clock.start()
    said = ""
    for line in job.stdout:
        said += line.decode(errors="replace")
        print(line.decode(errors="replace").rstrip(), flush=True)
    job.wait()
    clock.cancel()
    shutil.rmtree(folder)
    sys.exit(0 if "RESULT good" in said else 1)


def pretend_room():
    """Everything below happens in a network and with files of its own."""
    if os.geteuid() or "FIREWALL_MACHINE" in os.environ or os.environ.get("FIREWALL_ROOM") or not all(map(shutil.which, ("ufw", "iptables", "ip", "unshare"))):
        return
    os.environ["FIREWALL_ROOM"] = "1"
    os.execvp("unshare", ["unshare", "-m", "-n", "sh", "-c", """set -e
        ufw=$(mktemp -d); cp -a /etc/ufw/. "$ufw"; mkdir -p /var/lib/vatayana
        for place in /run /var/lib/vatayana /etc/ufw; do mount -t tmpfs tmpfs $place; done
        cp -a "$ufw/." /etc/ufw/; rm -r "$ufw"; mount -t sysfs sysfs /sys 2>/dev/null || true
        exec "$@" """, "sh", sys.executable, *sys.argv])


if __name__ == "__main__":
    if sys.argv[1:2] == ["machine"]:
        machine(*sys.argv[2:])
    elif sys.argv[1:] == ["inside"]:
        within()
    else:
        pretend_room()
        unittest.main()
