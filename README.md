![VatayanaOS. Vatayana (वातायन) is Sanskrit for "window"](overlay/etc/calamares/branding/vatayana/welcome.png)

Ubuntu that looks and works like Windows. It's built on **Kubuntu 26.04 LTS**, with a golden, magical look of its own.

![The Vatayana desktop](docs/desktop.png)

> **It has only been tested in virtual machines, not on a real computer.** Copy your important files somewhere else before installing.

## Install

You need a 64-bit Intel or AMD computer, 4 GB of memory (8 is better), a 25 GB disk and an 8 GB USB stick.

1. From the [latest release](https://github.com/Monoid13/VatayanaOS/releases/latest), download every **.part** file and the **join** file into one folder.
2. On Windows, double-click **join-on-windows.bat**. On Linux or a Mac, run `sh join-on-linux-or-mac.sh`.
3. Write the .iso file to the USB stick with [balenaEtcher](https://etcher.balena.io/).
4. Start the computer from the stick, look around, then press **Install**. For Word, Excel and Outlook, tick **Windows and Office** on the way.

To keep Windows too, first read [Windows and Vatayana together](overlay/usr/share/vatayana/manual.md#windows-and-vatayana-together).

**Everything else is in the manual**, also in the Start menu: [English](overlay/usr/share/vatayana/manual.md) · [Deutsch](overlay/usr/share/vatayana/manual.de.md) · [Español](overlay/usr/share/vatayana/manual.es.md) · [Français](overlay/usr/share/vatayana/manual.fr.md) · [简体中文](overlay/usr/share/vatayana/manual.zh_CN.md)

## What you get

- **Works like Windows:** Start menu, taskbar, snapping, three layouts, and the same keys.
- **A look of its own:** a sea that moves, a painted world on the taskbar, and a night version of it all for dark mode. Too much for your computer? Switch it off in **Settings > Appearance & Style > Graphics effects**.
- **One place for settings:** updates, backup, languages, sign-in, encryption and network are all in Settings.
- **Office:** Microsoft 365 on the web, LibreOffice, and OneDrive as a folder.
- **Windows programs:** double-click an `.exe` or `.msi` file. Many work, not all.
- **Tools:** snipping, screen recording, copying text from pictures, a full calculator, backups and restore points.
- **Signing in:** password, PIN or fingerprint, and an encrypted disk if you want one.
- **Languages:** five ready to use, over 130 more to add, with Chinese, Japanese and Korean typing.
- **Apps:** thousands in the App Store.
- **No games, adverts or pop-ups.**

![The Start menu](docs/start-menu.png)

![Dark mode](docs/night.png)

## The apps

Dark blue and gold in light mode, golden and white in dark mode.

![The app icons with their names, in light and dark mode](docs/icons.png)

| App | What it's for |
|---|---|
| **Firefox** | Web pages |
| **Word, Excel, PowerPoint** | Microsoft 365 on the web: writing, tables, presentations. Only if you want them |
| **Outlook** | E-mail |
| **LibreOffice Writer, Calc, Impress** (LO in the picture) | The same three jobs, free and without the internet |
| **App Store** | Install and remove apps |
| **Files** | Your folders and drives |
| **Settings** | Everything you can change |
| **Photos, Videos, Music** | Look, watch, listen |
| **Calculator, Clock** | Calculate; alarms and timers |
| **Snipping Tool** | Take a picture of the screen |
| **PDF Reader, Text Editor** | Read PDF files; write plain notes |
| **Network** | Wi-Fi, and help when the internet doesn't work |
| **Task Manager** | See what's running, and stop it |
| **Terminal** | Type commands |
| **Welcome** | Choose the look, and first steps |
| **All windows** | The button beside Start: every open window at once |

## Good to know

- **Microsoft 365** needs the internet and a Microsoft account. Microsoft makes no desktop Office for Linux.
- **Office on this computer** runs the desktop version in a hidden Windows. It needs Windows 11 Pro and Office licences, 8 GB of memory and 60 GB of space.
- **Only tried with stand-ins:** Windows on the same computer, OneDrive, Office on this computer, and fingerprint readers.
- **The moving sea** hasn't been tried on a real graphics chip yet. It keeps still on battery.
- **Privacy:** every five minutes the computer asks Ubuntu's server for an empty page, to notice Wi-Fi sign-in pages. To stop that:

  ```bash
  printf '[connectivity]\nenabled=false\n' | sudo tee /etc/NetworkManager/conf.d/90-no-check.conf && sudo nmcli general reload conf
  ```

- The firewall is on, and updates of Vatayana's own parts must carry this project's signature.
- [TESTING.md](TESTING.md) lists what has and hasn't been tested. If you need a computer you can depend on, choose Zorin OS.

## Updates

They install by themselves every day. To get them now, open **Updates** and press **Update now**.

Go back to the version before:

```bash
sudo vatayana-update --undo
```

Take that version after all:

```bash
sudo vatayana-update --again
```

## Credits

[Kubuntu](https://kubuntu.org), [KDE Plasma](https://kde.org/plasma-desktop/), [Wine](https://www.winehq.org), [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) icons, [Inter](https://rsms.me/inter/), [rclone](https://rclone.org), [WinApps](https://github.com/winapps-org/winapps) and [dockur/windows](https://github.com/dockur/windows).

Vatayana isn't connected with Canonical, KDE or Microsoft. "Windows" and "Microsoft 365" are Microsoft's trademarks.
