#!/bin/sh
# Measures how quick and how quiet a started system is. Run it inside, as the administrator, a few minutes after
# signing in and with no apps open. It opens and closes the main apps to time them.
#
#   measure.sh          about a minute
#   measure.sh quiet    without opening any apps
#
# APPS_TIME=300 gives the apps more than the usual 35 seconds together: an emulated computer needs that.
exec python3 -I /dev/fd/3 "$@" 3<<'PYTHON'
import glob, os, pwd, re, signal, subprocess, sys, tempfile, time

WATCH = 20                              # seconds of doing nothing
APPS = [("Files", "dolphin --new-window"), ("Settings", "systemsettings"), ("Text Editor", "kwrite"), ("Terminal", "konsole"),
        ("Welcome", "vatayana-welcome"), ("Updates", "vatayana-updates"), ("Remote Desktop", "remmina"),
        ("Firefox", "/snap/bin/firefox --new-instance about:blank"), ("Word documents", "libreoffice --writer --nologo --norestore"),
        ("App Store", "plasma-discover")]


def read(path):
    try:
        with open(path, errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def ask(command, **more):
    return subprocess.run(command, shell=True, capture_output=True, text=True, **more).stdout.strip()


def title(text):
    print(f"\n== {text}", flush=True)


def top(rows, count, unit=""):
    for number, name in sorted(rows, reverse=True)[:count]:
        if number > 0:
            print(f"{number:10.1f}{unit}  {name}")


def look():
    """What every program has done so far: {(number, when it began): (name, processor, wake-ups, written)}"""
    all_ = {}
    for folder in glob.glob("/proc/[0-9]*"):
        stat = read(folder + "/stat")
        if not stat:
            continue
        name, rest = stat[stat.index("(") + 1:stat.rindex(")")], stat[stat.rindex(")") + 2:].split()
        command = read(folder + "/cmdline").replace("\0", " ").strip()
        if name.startswith(("python", "sh")) and command:
            name = " ".join(os.path.basename(x) for x in command.split()[:3])
        wakes = sum(int(n) for t in glob.glob(folder + "/task/*/status") for n in re.findall(r"^voluntary_ctxt_switches:\s*(\d+)", read(t), re.M))
        written = re.search(r"^write_bytes: (\d+)", read(folder + "/io"), re.M)
        all_[int(folder[6:]), rest[19]] = (name, int(rest[11]) + int(rest[12]), wakes, int(written[1]) if written else 0)
    return all_


def disks():
    """Megabytes written to real disks"""
    real = set(ask("lsblk -dnpo KNAME,TYPE | awk '$2 == \"disk\" && $1 !~ /zram/ { sub(\"/dev/\", \"\", $1); print $1 }'").split())
    return sum(int(line.split()[9]) for line in read("/proc/diskstats").splitlines() if line.split()[2] in real) * 512 / 1e6


def session():
    """The settings of whoever is signed in, for opening apps on their desktop"""
    for number in ask("pgrep -x plasmashell").split():
        person = pwd.getpwuid(os.stat(f"/proc/{number}").st_uid)
        settings = dict(x.split("=", 1) for x in read(f"/proc/{number}/environ").split("\0") if "=" in x)
        if settings:
            return person, settings
    return None, None


def seconds_to_window(command, person, settings, longest):
    """How long until an app's window has something in it. The app itself tells, in Wayland's own messages."""
    with tempfile.TemporaryFile() as out:
        began = time.monotonic()
        as_them = {} if os.getuid() else {"user": person.pw_uid, "group": person.pw_gid, "extra_groups": os.getgrouplist(person.pw_name, person.pw_gid)}
        app = subprocess.Popen(command.split(), env=settings | {"WAYLAND_DEBUG": "client"}, stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                               cwd="/", start_new_session=True, **as_them)
        answer, said, at, window = None, b"", 0, False
        while answer is None and time.monotonic() - began < longest:
            time.sleep(.01)
            piece = os.pread(out.fileno(), 1 << 24, at)
            at, said = at + len(piece), said + piece
            if not window and b"get_toplevel(" in said:
                window, said = True, said[said.index(b"get_toplevel("):]
            if window and re.search(rb"\.attach\(wl_buffer", said):
                answer = f"{time.monotonic() - began:6.2f} s"
            elif app.poll() is not None:
                answer = "   ended by itself (is it open already?)"
            said = said[-40:]
        for how in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(app.pid, how)
            except ProcessLookupError:
                break
            time.sleep(.7)
        app.wait()
    return answer or f"   no window after {longest:.0f} s"


title("Starting")
print(ask("systemd-analyze 2>&1"))
print("\nTook longest (many of these run side by side):\n" + ask("systemd-analyze blame --no-pager | head -12"))
print("\nWhat the sign-in screen waited for:\n" + ask("systemd-analyze critical-chain --no-pager display-manager.service | tail -n +4"))

person, settings = session()
theirs = f"sudo -u {person.pw_name} XDG_RUNTIME_DIR=/run/user/{person.pw_uid} " if person else ""
title("Failed")
print(ask("systemctl --failed --no-legend --plain") or "nothing in the system")
if person:
    print(ask(theirs + "systemctl --user --failed --no-legend --plain") or "nothing in the desktop")

title("Memory")
print(ask("free -m"))
print(ask("swapon --show; zramctl") or "no swap", "\nswappiness", read("/proc/sys/vm/swappiness").strip())
print("\nBiggest, with their share of what several programs use together:")
sizes = {}
for file in glob.glob("/proc/[0-9]*/smaps_rollup"):
    size = re.search(r"^Pss:\s+(\d+)", read(file), re.M)
    if size:
        name = read(os.path.dirname(file) + "/comm").strip()
        sizes[name] = sizes.get(name, 0) + int(size[1]) / 1024
top([(v, k) for k, v in sizes.items()], 15, " MB")
print(f"{sum(sizes.values()):10.1f} MB  all programs")
programs = [f for f in glob.glob("/proc/[0-9]*") if read(f + "/cmdline")]
print(f"\nPrograms running: {len(programs)}")

title(f"Doing nothing for {WATCH} seconds")
first, wrote, busy = look(), disks(), [int(x) for x in read("/proc/stat").split("\n")[0].split()[1:9]]
time.sleep(WATCH)
last, wrote, busy_ = look(), disks() - wrote, [int(x) for x in read("/proc/stat").split("\n")[0].split()[1:9]]
spent = [b - a for a, b in zip(busy, busy_)]
print(f"Processor in use: {100 * (1 - (spent[3] + spent[4]) / sum(spent)):.1f}%   Written to disk: {wrote:.1f} MB")
changes = [(last[k][0], *(b - a for a, b in zip(first[k][1:], last[k][1:]))) for k in last if k in first and k[0] != os.getpid()]
print("Processor time, in milliseconds per second:")
top([(ticks * 1000 / os.sysconf("SC_CLK_TCK") / WATCH, name) for name, ticks, _, _ in changes], 8)
print("Woke up, times per second:")
top([(wakes / WATCH, name) for name, _, wakes, _ in changes], 10)
print("Wrote, in kilobytes:")
top([(written / 1000, name) for name, _, _, written in changes], 8)

if "quiet" not in sys.argv:
    title("Time to an app's first window: from the disk, then from memory")
    if not person:
        sys.exit("Nobody is signed in, so no apps were opened.")
    stop = time.monotonic() + float(os.environ.get("APPS_TIME", 35))
    for name, command in APPS:
        if not ask(f"command -v {command.split()[0]}"):
            continue
        times = []
        for cold in (True, False):
            left = stop - time.monotonic()
            if left < 2:
                times.append("   no time left")
                break
            if cold and not os.getuid():
                os.sync()
                with open("/proc/sys/vm/drop_caches", "w") as f:
                    f.write("3")
            times.append(seconds_to_window(command, person, settings, left))
        print(f"{name:16s}" + " ".join(times), flush=True)
PYTHON
