# Vatayana: guide for debugging

Vatayana is Kubuntu 26.04 LTS made to look and work like Windows: Plasma 6.6, Qt 6, Wayland only, SDDM. It isn't a new kernel or distribution. `build.sh` takes the official Kubuntu ISO, updates it, adds what's in this repository and packs a new ISO.

Goal: reliable for daily use, and as close to Windows as possible. **No junk features:** no "PC care", games, chat or distractions.

## Where things are

| Path | What it is |
|---|---|
| `overlay/` | Copied onto the system as it is. `overlay/etc/xdg/kwinrc` becomes `/etc/xdg/kwinrc` |
| `overlay/usr/bin/vatayana-*` | Vatayana's own apps (Python with PyQt6, or sh) |
| `overlay/usr/share/vatayana/vatayana_ui.py` | What those apps share: `action`, `start`, `meanwhile`, `_` for translations |
| `overlay/usr/share/vatayana/vatayana_world.py` | The look of those apps: a painting of the taskbar's world fills the window, and words stand on frosted glass. A page's first `heading` stands on the sky |
| `overlay/usr/share/vatayana/vatayana_colours.py` | Every colour of those apps, by day and at night. After changing one, run `python3 tools/test-colours.py`: it measures whether everything can still be read |
| `overlay/usr/share/vatayana/vatayana_controls.py` | Their buttons, switches, ticks and boxes. One button on a page is the main one: `main=True` |
| `overlay/usr/share/vatayana/vatayana_graph.py`, `vatayana_space.py`, `vatayana_algebra.py`, `vatayana_functions.py`, `vatayana_steps.py`, `vatayana_kept.py`, `vatayana_sentences.py`, `vatayana_units.py`, `vatayana_change.py`, `vatayana_tests.py`, `vatayana_shapes.py`, `vatayana_matter.py`, `vatayana_everyday.py` | What the calculator works out for graphs, 3D graphs, algebra, questions about curves, steps and kept values, how it reads sentences, units, differential equations and sequences, statistical tests, geometry, chemistry, money and dates, all without a window. After a change, run `tools/test-graph.py`, `test-space.py`, `test-algebra.py`, `test-questions.py`, `test-subjects.py`, `test-steps.py` and `test-calculator.py` |
| `overlay/usr/share/vatayana/vatayana_notes.py`, `vatayana_written.py`, `vatayana_sheet.py`, `vatayana_ribbon.py`, `vatayana_notes_out.py` | Notes: its sums and files (without a window), how a cell is drawn, the table, the bar of signs, and the exports. After a change, run `tools/test-notes.py` |
| `overlay/usr/libexec/vatayana/` | Helpers. Many run as the administrator |
| `overlay/usr/share/vatayana/packages` | Extra software to install |
| `overlay/usr/share/vatayana/own-apps` | The built-in apps that `libexec/vatayana/update-own-apps` updates every day |
| `overlay/usr/share/vatayana/lighter/` | Lighter settings for slower computers. `vatayana-lighter.sh` in `overlay/etc/xdg/plasma-workspace/env/` chooses among them |
| `overlay/usr/share/plasma/` | Start menu (`plasmoids`), lock screen (`shells`), the three layouts (`look-and-feel`) |
| `overlay/usr/share/sddm/themes/vatayana/` | Sign-in screen |
| `tools/settings-pages/` | Shows eight of Vatayana's windows as pages inside Settings. After changing a page's name, description or translation, run `make.py` there again |
| `overlay/usr/share/konsole/` | The Terminal's colours, tabs and font |
| `overlay/etc/pam.d/` | Password, PIN and fingerprint. **A mistake here can lock people out** |
| `customise.sh` | Runs inside the unpacked system during the build |
| `po/` | German, Spanish, French and Simplified Chinese |
| `tools/` | Checks, drawing tools, and `vm.py`, which drives a virtual machine |

Some files are made by tools, so change the tool, not its output: icons (`make-icons.py`), taskbar and window frames (`make-theme.py`), wallpaper (`make-wallpaper.py`), start-up ring (`make-spinner.py`), the window logo and the installer's pictures (`make-mark.py`), the moving sea's tile of waves (`make-waves.py`), the picture on the taskbar (`make-taskbar.cpp`, then `make-theme.py`) the ten paintings behind the apps (`make-scenes.py`, which also evens out the ones for behind words), the Terminal's background (`make-terminal.py`), the installed system's start-up menu (`make-start-menu.py`). The moving sea itself is `sea.frag` in `overlay/usr/share/plasma/wallpapers`; its first lines say how to turn it into `sea.frag.qsb`.

## Quick checks, without a build

```bash
python3 tools/translate.py check
```

```bash
for f in build.sh customise.sh tools/*.sh; do sh -n "$f" || echo "$f"; done
```

Check one Python app with `python3 -m py_compile <file>`, then delete the `__pycache__` folder it leaves: everything in `overlay/` ends up in the ISO.

## Build

As root, on Ubuntu or Debian, with about 30 GB free (the README has the Docker way):

```bash
WORK=/path/to/work OUT=/path/to/vatayana.iso ./build.sh
```

It needs `overlay/usr/share/vatayana/update-key.pub` (README, "The signing key"). For a test build, put a throwaway key there and don't commit it.

It runs `tools/check-system.sh` and stops on any `FAIL`. `KEEP=1` keeps the unpacked system in `$WORK/root`, so it can be checked again:

```bash
tools/check-system.sh /path/to/work/root
```

## Try it in a virtual machine

`tools/vm.py` needs QEMU; its first lines list every command. `<folder>` holds that machine's disks and sockets.

```bash
python3 tools/vm.py start vatayana.iso /tmp/vm uefi console disk
```

```bash
python3 tools/vm.py run /tmp/vm 'systemctl --failed; journalctl -b -p err --no-pager | tail -30'
```

```bash
python3 tools/vm.py shot /tmp/vm screen.png
```

- `tools/measure.sh`, run inside as the administrator, shows how quick and how quiet a system is. Compare an old and a new ISO with it.
- `start none <folder> uefi console` starts what was installed to the pretend disk.
- `run` is the administrator. For something in a person's desktop, use their session: `sudo -u <name> XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus <command>`.
- `run` gives up after 50 seconds; the `LIMIT` environment variable changes that. A command that takes longer keeps the console busy.
- For swipes, run `tools/pretend-touchpad.py` inside the machine, for example `pretend-touchpad.py 3 up 3 down`.
- Never start two machines in one folder.
- To try a small change, copy the file to the same place in the running machine. Sign out and in for desktop settings.

## Where to look

| Problem | Look at |
|---|---|
| Desktop, taskbar, Start menu | `journalctl --user -b \| grep -iE 'plasmashell\|kwin\|qml'` |
| Sign-in or lock screen | `journalctl -b -u sddm`; `journalctl -b \| grep -iE 'pam\|kscreenlocker'` |
| Updating | `journalctl -u vatayana-update -u vatayana-update-everything`; `/run/vatayana-updates` |
| A setting is ignored | `kreadconfig6 --file <file> --group <group> --key <key>`. A person's `~/.config` wins over `/etc/xdg` |
| Wrong app opens a file | `xdg-mime query default <type>`; `overlay/etc/xdg/mimeapps.list` |
| Something can't connect to this computer | `cat /run/vatayana-firewall.json`; `sudo iptables -S`; `journalctl -k -g BLOCK`; `journalctl -u vatayana-firewall` |
| Installer | `/root/.cache/calamares/session.log` in the live system |

## Things that have gone wrong before

- KWin has room for **one** typing helper: the on-screen keyboard or Fcitx (Chinese). `vatayana-keyboard` and `lock-screen-keyboard` swap them.
- `kwriteconfig6 --notify` can end before its message is sent: 16 of 100 got lost on a busy computer. Where it matters, write first and tell KDE with `busctl --user emit`, as `vatayana_typing.py` does.
- Fcitx would replace all keyboard layouts by its own one. `overlay/etc/xdg/fcitx5/conf` stops that. It writes its profile when it ends, so stop it before changing that file.
- `overlay/etc/xdg/plasma-workspace/env/vatayana-keyboard.sh` is also read by the sign-in screen. Things for a signed-in person only go in `vatayana-typing.sh`.
- KDE shortens an icon's name at each dash inside one icon set before it asks the next set. A general icon can therefore hide better ones; `link-icons` puts that right.
- KDE puts a real computer to sleep after 15 minutes, but never a virtual one. Long jobs must prevent it.
- `vatayana-update` must survive being cut off at any point, keep files a person has edited in `/etc`, and be able to undo itself. A version someone went back from must not come back by itself.
- `update-everything` must receive the stop signal itself, so don't wrap it in another program in its service file.
- The installer makes a Windows drive smaller with `--force`, even while Windows is only asleep. `ntfsresize` in `libexec/vatayana` stands in front of it and refuses.
- Check that a KDE setting exists in the source of the version in use before adding it. Plasma 5 names often do nothing now.
- `Nice` doesn't make a system service give way to the desktop: they're in separate groups that share the processor equally. `updates.slice` does.
- KDE compares a drive's number (UUID) in small letters, but Windows' drives have capital ones. Kup never found the drive until `vatayana-backup` wrote it down in small letters.
- A key is only taken off an encrypted disk after another one has been tried and opens it. `disk-password` does that; don't call `cryptsetup luksKillSlot` elsewhere.
- After changing files in a big icon set, make its `icon-theme.cache` again. Without a good one, GTK apps open much slower.
- The installer's last step copies `/var/log/syslog` and calls the whole installation failed if it isn't there. `customise.sh` makes an empty one, because `rsyslog` is switched off. Before switching a service off, search `/etc/calamares` and `/usr/bin/calamares-logs-helper` for what it makes.
- GRUB can't read an encrypted disk before its password is typed, so the start-up menu uses a copy of its pictures in `/boot` (`start-up-theme`). Without that, an encrypted computer shows the plain text menu.
- `start-up-order` changes the start-up menu while Ubuntu's own parts are still writing to the same file. It must never change the file's length. If something isn't as expected, it leaves Ubuntu's order.
- systemd's `After=` can't be taken away with a drop-in, only with a whole file in `/etc/systemd/system`. That's why `systemd-user-sessions.service` is there: Ubuntu's own made the sign-in screen wait for the network. `check-system.sh` compares the two.
- Start-up files are made in `/etc/initramfs-tools/hooks` last, but what earlier steps asked for is copied only after that. `vatayana-lighter` therefore calls `apply_add_modules` first, or the drivers it takes out would come back.
- Don't give `snapd` a low priority while the computer starts. It then missed its own time limit on a slow computer and was started three times, and Firefox had to wait.
- In a udev rule, `SUBSYSTEMS!="usb"` is true for USB devices too, because one of their parents is always something else. Only `==` works there.
- KDE gives a key to one action only, and drops it without a word from whatever gets it second. Clear a clash in `kglobalshortcutsrc` first. `/etc/skel` only helps new accounts: put the same change in `libexec/vatayana/new-shortcuts`, which goes through KDE's service. Never write that file while someone is signed in.
- KDE can only use keys that Qt has a name for. The Copilot key had none until `vatayana-copilot.sh` made F13 to F24 ordinary keys, and `/etc/xkb` took away what F23 means with Windows and Shift held. A mistake in `/etc/xkb/rules/evdev` leaves everyone without a keyboard, also on the sign-in screen. The kernel itself switches Wi-Fi and Bluetooth off for their keys, so binding them would switch twice.
- To give an app its first shortcut, ask KDE about an empty action of its first (`doRegister`, then `unRegister`), as `introduce` in `vatayana_typing.py` does. Registering `_launch` itself hides what the app's file says, and the key does nothing until the next sign-in.
- A taught key is a rule in `/etc/udev/hwdb.d`. The desktop asks only once which keys a keyboard has, so a new kind of key works after signing out and in.
- Qt 6.10.2 can crash the taskbar on a slow computer while it cleans up memory. `vatayana-qml.sh` prevents it with `QV4_GC_TIMELIMIT=10000`. The often recommended `0` crashes in another place.
- A black desktop for minutes after signing in, with `kwin_wayland` and `plasmashell` both busy: Qt gives up on a picture after 0.1 seconds and takes the window for hidden, and KDE loads the wallpaper from the beginning each time. `QT_WAYLAND_FRAME_CALLBACK_TIMEOUT=2000` cures it: for the desktop everywhere (`plasma-plasmashell.service.d`), and for the sign-in screen, the installer and everything else without a graphics chip (`vatayana-lighter.sh`).
- Ubuntu's AppArmor rules for `notify-send` leave out a message's buttons without a word. `overlay/etc/apparmor.d/local/notify-send` allows them. When a program does less than it should, look for `DENIED` in `journalctl -b`.
- When a service ends, systemd closes everything it started, also in a new session. Start a program from one with `kstart --application <name>`.
- `earlyoom` runs `-N` after a program is gone, when nobody can say which app it was. `memory-full` therefore uses `-P`, just before. It must stay quick: `earlyoom` waits for it, 0.2 seconds at most.
- Qt never shows a QML `Window` whose parent is an `Item` without a window. Give it a `QtObject` as its parent.
- A backup drive is a git repository, and git runs what a repository tells it to. `/usr/local/bin/bup` stops that, so nothing may call `/usr/bin/bup` directly.
- Windows ties its PIN and BitLocker to what the computer's TPM chip has measured: Secure Boot's lists, and whatever started before Windows. So nothing here may change those lists beside a Windows (Ubuntu's `secureboot-db` did, even from the USB stick), and the start-up menu lets the computer start Windows itself (`/etc/grub.d/06_vatayana_windows`). GRUB can't ask for that, so the start-up file does.
- `ExecCondition=` needs a code that isn't in the unit's `SuccessExitStatus=`. Otherwise the service runs all the same.
- X11 tools (`xdotool`, `xrandr`, `xprop`) don't work: it's Wayland only.
- A slow virtual machine loses clicks and keys. Look at a screenshot before calling it a bug.
- The taskbar has two pictures, one per mode: the styles `vatayana` and `vatayana-dark`. Whatever switches between light and dark must switch them as well.
- ufw's rules don't know which network they're in. `libexec/vatayana/firewall` therefore keeps two chains of its own around ufw's in INPUT (and `vatayana-quiet` in OUTPUT, which keeps the computer's name to itself in public): `vatayana-first` only closes, `vatayana-then` only opens, after the rules people made. Never jump into ufw's own chains: it couldn't take them away any more. `ufw reload` switches ufw off and on, and `vatayana-firewall.path` then puts ours back within a second.
- `unattended-upgrade` 2.12 takes no notice of `Package-Whitelist` unless `Package-Whitelist-Strict` is on: with only the first, it also installed a new kernel. `update-own-apps` therefore asks apt what the built-in apps need, and allows exactly that.
- Discover shows updates for whatever it knows. With its `packagekit-backend`, that's also Music, Videos and the rest of the system. So only `libexec/vatayana/app-store` starts it, and says which stores it should know.
- Discover can only search Snap, not list its apps. Asked for a category there, it loads for ever.
- In QML, a `component` inside a file can't use the ids of the rest of that file, and says nothing about it. Give it a file of its own, as `Tiles.qml` in the Start menu.
- KDE's firewall window also disables `ufw.service` when it switches the firewall off. `ufw enable` alone would then only last until the next start.

## Not tried yet

- Any real computer, real Windows beside it, a real phone, or a real Microsoft account.
- The "Build and release" button on GitHub.
- The moving sea on a real graphics chip: how smooth it is, and how much power it takes.
- Any laptop's special keys, and the Copilot key and mic light on real hardware.
- **Teach a key** with a real laptop's special keys.
- On screen: keeping the live system awake, opening `.iso` and `.url` files, letting a phone through the firewall, **New > Word document**, laptop scrolling, and the on-screen keyboard on the lock screen while typing Chinese.

## Rules for changes

- Find the cause before changing anything, and make the smallest change that fixes it. Say what was tried and what was only read.
- Keep comments short and in plain words, like the ones already there.
- Text that people see goes through `_()` and into all four files in `po/`.
- Helpers that run as the administrator take no input they don't check. Never store passwords or PINs as plain text.
- Only original artwork: no Microsoft logos or pictures.
- Don't skip or weaken a check to make it pass.
- Commit messages say what changed, in one plain sentence. **No AI or tool names, co-author lines or "generated by" lines** in commits, pull requests, comments or files.
- Don't push to `main` or publish a release without being asked.
