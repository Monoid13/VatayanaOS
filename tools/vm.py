#!/usr/bin/env python3
"""Drives a Vatayana ISO running in QEMU, for testing without a screen.

  tools/vm.py start <iso> <folder> [uefi] [console] [secure] [disk] [usbdisk] [sound]   boot it (its console and screen are reached through <folder>)
  tools/vm.py start none <folder> [uefi]          start from the pretend disk, after installing to it
  tools/vm.py run  <folder> '<command>'     run a command inside, as the administrator
  tools/vm.py shot <folder> <file.png>      save a picture of the screen
  tools/vm.py key  <folder> <key>...        press keys, such as meta_l or alt-f4
  tools/vm.py type <folder> '<text>'        type some text
  tools/vm.py click <folder> <x> <y> [2]    click there (add 2 for a double click)
  tools/vm.py drag <folder> <x> <y> <x> <y> drag from the first place to the second
  tools/vm.py stop <folder>

"start" boots the ISO's own kernel with one extra setting, which opens an
administrator console on the pretend serial cable. "disk" adds an empty 40 GB pretend disk to install to, and "usbdisk" one plugged
in from outside. "uefi" instead starts from the ISO's boot menu on UEFI firmware, with no console, just as a real computer would.
"secure" is the same with Secure Boot on. "uefi console" uses that firmware but starts the kernel directly, with the console.
"""
import json, os, re, shutil, signal, socket, subprocess, sys, time


def talk(path, data, wait=0.4):
    s = socket.socket(socket.AF_UNIX)
    s.connect(path)
    s.settimeout(wait)
    s.sendall(data)
    got = b""
    try:
        while True:
            piece = s.recv(65536)
            if not piece:
                break
            got += piece
    except TimeoutError:
        pass
    s.close()
    return got.decode(errors="replace")


def monitor(folder, *lines):
    for line in lines:
        talk(f"{folder}/monitor.sock", (line + "\n").encode())


def main():
    action, args = sys.argv[1], sys.argv[2:]
    if action == "start":
        iso, folder, uefi = args[0], os.path.abspath(args[1]), "uefi" in args[2:]
        secure = "secure" in args[2:]        # Secure Boot, with Microsoft's keys
        uefi = uefi or secure
        os.makedirs(folder, exist_ok=True)
        command = ["qemu-system-x86_64", "-m", "5120", "-smp", "4", "-vga", "std", "-display", "none",
                   "-nic", "user,model=virtio-net-pci", "-usb", "-device", "usb-tablet",
                   "-monitor", f"unix:{folder}/monitor.sock,server,nowait",
                   "-qmp", f"unix:{folder}/control.sock,server,nowait",
                   "-serial", f"unix:{folder}/console.sock,server,nowait"]
        command += ["-enable-kvm", "-cpu", "host"] if os.access("/dev/kvm", os.W_OK) else ["-accel", "tcg,thread=multi", "-cpu", "Nehalem"]  # newer pretend processors crash graphics
        disk = f"{folder}/disk.qcow2"
        if "disk" in args[2:]:
            subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", disk, "40G"], check=True)
        if os.path.exists(disk):
            command += ["-drive", f"file={disk},if=virtio,cache=unsafe,discard=unmap,detect-zeroes=unmap"]
        outside = f"{folder}/usbdisk.qcow2"
        if "usbdisk" in args[2:]:
            subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", outside, "40G"], check=True)
        if os.path.exists(outside):
            command += ["-device", "qemu-xhci", "-drive", f"file={outside},if=none,id=outside,cache=unsafe",
                        "-device", "usb-storage,drive=outside,removable=off"]
        if "sound" in args[2:]:             # what it plays is kept in sound.wav
            command += ["-audiodev", f"wav,id=sound,path={folder}/sound.wav", "-device", "intel-hda", "-device", "hda-duplex,audiodev=sound"]
        if iso != "none":
            command += ["-cdrom", iso, "-boot", "d"]
        if uefi:
            # The firmware's own memory is kept in the folder, so boot entries survive, as on a real computer.
            memory = f"{folder}/firmware.fd"
            kind = ".ms" if secure else ""
            if not os.path.exists(memory):
                shutil.copy(f"/usr/share/OVMF/OVMF_VARS_4M{kind}.fd", memory)
            # A modern computer: under UEFI, the older pretend one's DVD drive isn't found.
            command += ["-machine", "q35,smm=" + ("on" if secure else "off")]
            if secure:
                command += ["-global", "driver=cfi.pflash01,property=secure,value=on"]
            command += ["-drive", f"if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M{kind}.fd",
                        "-drive", f"if=pflash,format=raw,file={memory}"]
        if iso != "none" and (not uefi or "console" in args[2:]):
            subprocess.run(["xorriso", "-osirrox", "on", "-indev", iso, "-extract", "/casper/vmlinuz", f"{folder}/vmlinuz",
                            "-extract", "/casper/initrd", f"{folder}/initrd"], check=True, capture_output=True)
            command += ["-kernel", f"{folder}/vmlinuz", "-initrd", f"{folder}/initrd",
                        "-append", "systemd.debug_shell=ttyS0 fsck.mode=skip ---"]
        log = open(f"{folder}/qemu.log", "w")
        p = subprocess.Popen(command, stdout=log, stderr=log, start_new_session=True)
        open(f"{folder}/pid", "w").write(str(p.pid))
    elif action == "run":
        folder, command = args
        path, mark = f"{folder}/console.sock", f"END{time.time_ns()}"
        s = socket.socket(socket.AF_UNIX)
        s.connect(path)
        s.settimeout(2)
        s.sendall(f"stty -echo 2>/dev/null; echo; echo BEGIN{mark}; ( {command} ) 2>&1; echo {mark}=$?\n".encode())
        got, end = b"", time.time() + float(os.environ.get("LIMIT", 50))
        while time.time() < end:
            try:
                got += s.recv(65536)
            except TimeoutError:
                pass
            if re.search(rf"\n{mark}=\d+".encode(), got):
                break
        text = got.decode(errors="replace").replace("\r", "")
        found = re.search(rf"\nBEGIN{mark}\n(.*?)\n?{mark}=(\d+)", text, re.S)
        if not found:
            sys.exit("No answer from the system yet.")
        print(re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", found[1]))
        sys.exit(int(found[2]))
    elif action == "shot":
        from PIL import Image
        monitor(args[0], f"screendump {os.path.abspath(args[0])}/screen.ppm")
        time.sleep(0.6)
        Image.open(f"{args[0]}/screen.ppm").save(args[1], optimize=True)
    elif action == "key":
        for key in args[1:]:
            monitor(args[0], f"sendkey {key}")
    elif action == "type":
        names = {" ": "spc", "-": "minus", ".": "dot", "/": "slash", "=": "equal", ",": "comma", ";": "semicolon", "'": "apostrophe",
                 "_": "shift-minus", ":": "shift-semicolon", "@": "shift-2", "|": "shift-backslash", ">": "shift-dot", "\n": "ret"}
        for letter in args[1]:
            monitor(args[0], "sendkey " + names.get(letter, f"shift-{letter.lower()}" if letter.isupper() else letter))
    elif action in ("click", "drag"):
        from PIL import Image
        monitor(args[0], f"screendump {os.path.abspath(args[0])}/screen.ppm")
        time.sleep(0.6)
        w, h = Image.open(f"{args[0]}/screen.ppm").size
        def point(*events):
            q = socket.socket(socket.AF_UNIX)
            q.connect(f"{args[0]}/control.sock")
            f = q.makefile("rw")
            f.readline()
            for m in ({"execute": "qmp_capabilities"}, {"execute": "input-send-event", "arguments": {"events": list(events)}}):
                f.write(json.dumps(m) + "\n")
                f.flush()
                f.readline()
            q.close()
        def button(down):
            point({"type": "btn", "data": {"button": "left", "down": down}})
        def go(x, y):
            point(*({"type": "abs", "data": {"axis": a, "value": int(v * 32767 / size)}} for a, v, size in (("x", x, w), ("y", y, h))))
        x, y, *rest = map(int, args[1:])
        go(x, y)
        time.sleep(0.4)
        if action == "drag":
            button(True)
            for step in range(1, 11):
                time.sleep(0.3)
                go(x + (rest[0] - x) * step / 10, y + (rest[1] - y) * step / 10)
            time.sleep(1)
            button(False)
        else:
            for _ in range(rest[0] if rest else 1):
                for down in (True, False):
                    button(down)
                    time.sleep(0.08)
    elif action == "stop":
        os.kill(int(open(f"{args[0]}/pid").read()), signal.SIGTERM)
    else:
        sys.exit(__doc__)


main()
