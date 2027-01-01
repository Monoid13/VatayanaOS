![VatayanaOS. Vatayana (वातायन) is Sanskrit for "window"](overlay/etc/calamares/branding/vatayana/welcome.png)

**Looks and works like Windows. Free, private, and without adverts.** It's built on Ubuntu (Kubuntu 26.04 LTS), and made for ordinary PCs, also ones that Windows 11 refuses.

![The Vatayana desktop](docs/desktop.png)

> **So far it has only been tested on pretend computers, not on a real one.** Copy your important files somewhere else before installing.

## Recommended system requirements

| | Recommended | Minimum |
|---|---|---|
| **Processor** | 64-bit Intel or AMD, 4 cores | 64-bit Intel or AMD |
| **Memory** | 8 GB | 4 GB |
| **Free disk space** | 100 GB, on an SSD | 25 GB |
| **USB stick**, to install from | 8 GB | 8 GB |

With less than 5 GB of memory, some effects switch off by themselves to keep it quick.

## Install

**Keeping Windows?** Read [Windows and Vatayana together](overlay/usr/share/vatayana/manual.md#windows-and-vatayana-together) first.

1. Open the [latest release](https://github.com/Monoid13/VatayanaOS/releases/latest).
2. Download every **.part** file and the **join** file into one folder.
3. Double-click **join-on-windows.bat**.
4. Write the new .iso file to the stick with [balenaEtcher](https://etcher.balena.io/). This erases the stick.
5. Start the computer from the stick.
6. In **Welcome**, press **Install**.

- **On Linux or a Mac,** run `sh join-on-linux-or-mac.sh` for step 3.
- **Want Word, Excel and Outlook?** Tick **Windows and Office** while installing.
- **Stuck?** See [each step in full](overlay/usr/share/vatayana/manual.md#installing-it).

**Everything else is in the manual**, also in the Start menu: [English](overlay/usr/share/vatayana/manual.md) · [Deutsch](overlay/usr/share/vatayana/manual.de.md) · [Español](overlay/usr/share/vatayana/manual.es.md) · [Français](overlay/usr/share/vatayana/manual.fr.md) · [简体中文](overlay/usr/share/vatayana/manual.zh_CN.md)

**Did your Windows PIN stop working?** The 2.0 USB stick may have caused it. Sign in with your password, set the PIN again, and use the new stick from now on. [The manual says how](overlay/usr/share/vatayana/manual.md#if-something-goes-wrong).

## What you get

| | |
|---|---|
| **Feels like Windows** | A Start menu with all your apps, a taskbar, snapping windows, and the keys you know. Three layouts to choose from |
| **A look of its own** | A sea that moves, dark blue and gold by day, and a night version |
| **Your documents** | LibreOffice opens and saves Word, Excel and PowerPoint files. Microsoft 365 on the web is one click away |
| **Windows programs** | Double-click an `.exe` or `.msi` file. Many work, not all |
| **Safe from the start** | The firewall is on, and updates install by themselves. Password, PIN or fingerprint, and an encrypted disk if you want one |
| **A way back** | Backups, restore points, and undoing an update |
| **A calculator that can do maths** | Graphs, 3D, algebra with steps, statistics and units, all without the internet |
| **Your language** | English, German, Spanish, French and Chinese, and over 130 more to add |
| **Beside Windows** | A start-up menu to choose Vatayana OS or Windows |
| **More apps** | Thousands in the App Store, from Flatpak or Snap |

![The Start menu](docs/start-menu.png)

![Dark mode](docs/night.png)

## The apps

![The app icons with their names, in light and dark mode](docs/icons.png)

| App | What it's for |
|---|---|
| **Firefox** | Web pages and PDF files |
| **Files** | Your folders and drives |
| **Settings** | Everything you can change, in one place |
| **App Store** | Get apps from Flatpak or Snap, and remove them |
| **LibreOffice Writer, Calc, Impress** (LO in the picture) | Writing, tables, presentations |
| **Word, Excel, PowerPoint, Outlook** | Microsoft 365 on the web. Only if you ticked **Windows and Office** |
| **Photos, Videos, Music** | Look, watch, listen |
| **Calculator, Clock** | From sums to university maths; alarms and timers |
| **Notes** | Sheets with formulas, sums and pictures, and every sign of mathematics in the bar above. Exports to Excel, PNG and JPEG |
| **Snipping Tool** | Take a picture of the screen, or record it |
| **Text Editor** | Write plain notes |
| **Network** | Wi-Fi, and help when the internet doesn't work |
| **Task Manager** | See what's running, and stop it |
| **Terminal** | Type commands |
| **Welcome** | First steps, and choosing the look |
| **Backup, Updates** | Copy your files to a drive; get the newest version |

## Good to know

- **Microsoft 365** needs the internet and a Microsoft account. Microsoft makes no Office for Linux. With Windows 11 Pro and Office licences, 8 GB of memory and 60 GB of space, the desktop version can run in a hidden Windows.
- **Too slow?** The sea keeps still on battery. To stop it for good, go to **Settings > Appearance & Style > Graphics effects**.
- **Privacy:** nothing is sent to the makers of Vatayana. Every five minutes the computer asks Ubuntu's server for an empty page, to notice Wi-Fi sign-in pages. To stop that:

  ```bash
  printf '[connectivity]\nenabled=false\n' | sudo tee /etc/NetworkManager/conf.d/90-no-check.conf && sudo nmcli general reload conf
  ```

- **Only tried with stand-ins:** Windows on the same computer, OneDrive, Office in a hidden Windows, and fingerprint readers.
- **What has been tested, and what hasn't,** is in [TESTING.md](TESTING.md). If you need a computer you can depend on today, choose Zorin OS.

## Updates

Security fixes, your apps and Vatayana's own parts update by themselves every day. Other fixes for the system wait for you. To get them now, open **Updates** and press **Update now**.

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
