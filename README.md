# Vatayana

**Vatayana** (वातायन, Sanskrit for "window": literally "the way the wind comes in") is Ubuntu set up to feel as familiar as possible to someone used to Windows. It's built on **Kubuntu 24.04 LTS**, which is Ubuntu with the KDE Plasma desktop, and changes how the desktop looks and behaves. Everything underneath is standard Kubuntu, so updates, apps and the installer all work as normal.

Vatayana copies the *layout and habits* of Windows, not Microsoft's name, logos or artwork. Its Start icon and wallpaper are original.

![The Vatayana desktop: a taskbar along the bottom with the Start button and pinned apps in the middle, and desktop icons for Recycle Bin, This Computer and My Files](docs/desktop.png)

![The Start menu, opened with the Windows-logo key: pinned apps as tiles, a search box, app categories, and Sleep, Restart and Shut Down](docs/start-menu.png)

![The file manager, opened with Windows-logo key + E, showing the home folder with its path as editable text](docs/file-manager.png)

*Screenshots from the live ISO, booted in QEMU.*

## What's different from Kubuntu

| | Vatayana |
|---|---|
| **Taskbar** | Along the bottom. The Start button and your apps sit in the middle; the system tray, clock (with the date) and a "show desktop" strip are on the right |
| **Start menu** | Opens with the Windows-logo key. Pinned apps as tiles, with "All apps" as a list and a search box |
| **Pinned apps** | File manager, web browser, text editor, terminal and Settings |
| **Windows** | Minimise, maximise and close buttons on the right, in that order. Double-click a title bar to maximise. Drag a window to an edge to snap it |
| **Alt+Tab** | Shows big previews of every open window |
| **Clicking** | Double-click to open files and folders |
| **Desktop** | "This Computer", "My Files" and "Recycle Bin" icons |
| **File manager** | The address bar shows the folder path as text you can type in |
| **Look** | A light theme, a blue wallpaper of soft ribbons of light, the same wallpaper on the lock screen |
| **Name** | "Vatayana" in the boot menu and in System Settings → About this System |

### Keyboard shortcuts

The Windows-logo key is called **Meta** in KDE.

| Keys | Does |
|---|---|
| Meta | Open the Start menu |
| Meta+E | Open the file manager |
| Meta+D | Show the desktop |
| Meta+L | Lock the screen |
| Meta+R | The Run box (type a program's name) |
| Meta+I | Settings |
| Meta+↑ / Meta+↓ | Maximise / minimise the window |
| Meta+← / Meta+→ | Snap the window to the left / right half of the screen |
| Meta+Shift+S | Screenshot of an area you choose |
| Ctrl+Shift+Esc | System Monitor (like Task Manager) |
| Alt+Tab | Switch between windows |

### Not changed (yet)

- The **welcome screen** before the live desktop ("Try Kubuntu" / "Install Kubuntu"), the **installer** and the **"Install Kubuntu" desktop icon** still say Kubuntu. They come from separate Kubuntu programs, and an installed system won't show them again.
- The **apps** are KDE's: Dolphin as the file manager, Kate for text, Konsole as the terminal, Firefox as the browser. No Microsoft apps are included, and nothing extra is installed, so the ISO is the same size as Kubuntu's.

## Building the ISO

You need [Docker](https://www.docker.com/), about **25 GB** of free space, and an internet connection (the build downloads the official Kubuntu ISO, about 5.5 GB, and checks it's genuine).

```bash
docker build -t vatayana-builder .
```

```bash
docker run --rm -v "$PWD":/vatayana vatayana-builder
```

When it's done, you'll have `vatayana-24.04-amd64.iso` in this folder. A second build reuses the downloaded Kubuntu ISO, kept in `work/`.

On Ubuntu or Debian you can also run it directly, as root, after installing `curl`, `squashfs-tools` and `xorriso`:

```bash
sudo ./build.sh
```

## Trying it

- **In a virtual machine** (VirtualBox, GNOME Boxes, virt-manager...): make a new machine with at least 4 GB of memory and boot it from the ISO.
- **On a real computer:** write the ISO to a USB stick (at least 8 GB) with a tool like [balenaEtcher](https://etcher.balena.io/) or Ubuntu's Startup Disk Creator, then start the computer from the stick.

Choose **Try or Install Vatayana**. You'll get the live desktop, and the installer is on it if you want to keep it. A computer installed this way keeps the Vatayana layout, because it's built into the system's defaults.

To check a build without a screen, `tools/test-boot.sh` boots the ISO in QEMU and saves a screenshot every minute:

```bash
tools/test-boot.sh vatayana-24.04-amd64.iso shots 20
```

## How it works

`build.sh` doesn't rebuild Ubuntu from scratch. It takes the official Kubuntu ISO and changes only what it needs to:

1. **Download and check** the Kubuntu ISO against its published checksum.
2. **Unpack** the system inside it (`casper/filesystem.squashfs`, about 8 GB unpacked).
3. **Copy in** everything in `overlay/`:
   - `usr/share/plasma/look-and-feel/org.vatayana.desktop/`: a Plasma *look-and-feel* package. Its layout script builds the taskbar, Start menu and desktop the first time someone logs in.
   - `etc/xdg/`: system-wide defaults for windows, clicking, the theme, the file manager and the lock screen. Kubuntu keeps its own defaults in a folder read *after* `/etc/xdg`, so these win one setting at a time, and Kubuntu's other choices stay.
   - `etc/skel/`: what every new user starts with, namely the keyboard shortcuts and desktop icons.
   - The wallpaper, drawn by `tools/make-wallpaper.py`, and the Start icon.
4. **Pack the system up** again, and update the ISO's checksums and boot menu.
5. **Make the new ISO** with `xorriso`, copying Kubuntu's boot setup exactly, so it starts on both older (BIOS) and newer (UEFI) computers.

## Changing it

- **The taskbar and desktop:** `overlay/usr/share/plasma/look-and-feel/org.vatayana.desktop/contents/layouts/org.kde.plasma.desktop-layout.js`. For example, take out the first `panelspacer` line to move the Start button to the left, as in older versions of Windows.
- **Pinned apps:** the `launchers` list in the same file.
- **Shortcuts:** `overlay/etc/skel/.config/kglobalshortcutsrc`.
- **The wallpaper:** `python3 tools/make-wallpaper.py overlay/usr/share/wallpapers/Vatayana/contents/images/1920x1080.jpg` (edit the colours at the top of the script).

Then build again.

## Credits

Built on [Kubuntu](https://kubuntu.org) and [KDE Plasma](https://kde.org/plasma-desktop/). Vatayana is not made by, or connected with, Canonical, KDE or Microsoft. "Windows" is a trademark of Microsoft, mentioned here only to describe the kind of desktop Vatayana aims to feel like.
