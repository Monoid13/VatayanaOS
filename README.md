# Vatayana

Ubuntu that looks and works like Windows. It's built on **Kubuntu 26.04 LTS**, with its own icons, wallpaper and settings.

![The Vatayana desktop](docs/desktop.png)

> **It has only been tested in virtual machines, not on a real computer.** Copy your important files somewhere else before installing.

## Install

You need a 64-bit Intel or AMD computer, 4 GB of memory (8 is better), a 25 GB disk and an 8 GB USB stick.

1. From the [latest release](https://github.com/Monoid13/VatayanaOS/releases/latest), download every **.part** file and the **join** file into one folder.
2. On Windows, double-click **join-on-windows.bat**. On Linux or a Mac, run `sh join-on-linux-or-mac.sh`.
3. Write the .iso file to the USB stick with [balenaEtcher](https://etcher.balena.io/).
4. Start the computer from the stick, look around, then press **Install**.

To keep Windows too, first read [Windows and Vatayana together](overlay/usr/share/vatayana/manual.md#windows-and-vatayana-together).

**Everything else is in the manual**, also in the Start menu: [English](overlay/usr/share/vatayana/manual.md) · [Deutsch](overlay/usr/share/vatayana/manual.de.md) · [Español](overlay/usr/share/vatayana/manual.es.md) · [Français](overlay/usr/share/vatayana/manual.fr.md) · [简体中文](overlay/usr/share/vatayana/manual.zh_CN.md)

## What you get

- **The look:** Start menu, taskbar, snapping, three layouts, light and dark, and the same keys as Windows.
- **Office:** Microsoft 365 on the web, LibreOffice, and OneDrive as a folder.
- **Windows programs:** double-click an `.exe` or `.msi` file. Many work, not all.
- **Tools:** snipping, screen recording, copying text from pictures, a full calculator, backups and restore points.
- **Signing in:** password, PIN or fingerprint, and an encrypted disk if you want one.
- **Languages:** five ready to use, over 130 more to add, with Chinese, Japanese and Korean typing.
- **Apps:** thousands in the App Store.
- **No games, adverts or pop-ups.**

![The Start menu](docs/start-menu.png)

![Dark mode](docs/night.png)

## Good to know

- **Microsoft 365** needs the internet and a Microsoft account. Microsoft makes no desktop Office for Linux.
- **Office on this computer** runs the desktop version in a hidden Windows. It needs Windows 11 Pro and Office licences, 8 GB of memory and 60 GB of space.
- **Only tried with stand-ins:** Windows on the same computer, OneDrive, Office on this computer, and fingerprint readers.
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

## For developers

[AGENTS.md](AGENTS.md) explains the folders, testing and debugging. Translations are in `po/`.

### Building the ISO

You need Docker and 30 GB of space.

```bash
docker build -t vatayana-builder .
```

```bash
docker run --rm --cap-add SYS_ADMIN --security-opt apparmor=unconfined -v "$PWD":/vatayana vatayana-builder
```

To run the tests without building it:

```bash
tools/test-docker.sh
```

### Publishing an update

1. Raise the number in `overlay/usr/share/vatayana/version`.
2. On GitHub, open **Actions, Build and release, Run workflow**, and approve it when asked.

### The signing key

Needed once, before the first release. On Windows, in **PowerShell**:

1. Make the key. Press Enter twice when it asks for a passphrase.

   ```
   ssh-keygen -t ed25519 -C vatayana-updates -f "$HOME\vatayana-update-key"
   ```

2. Copy the public half, and save it on GitHub as `overlay/usr/share/vatayana/update-key.pub`.

   ```
   "vatayana " + (Get-Content "$HOME\vatayana-update-key.pub") | Set-Clipboard
   ```

3. In **Settings, Environments**, make one named `release`. Add yourself under **Required reviewers**, leave **Prevent self-review** off, and allow only the branch `main`.
4. Copy the private half, and paste it there as a secret named `UPDATE_SIGNING_KEY`. **Never show it to anyone.**

   ```
   Get-Content -Raw "$HOME\vatayana-update-key" | Set-Clipboard
   ```

5. Move the file `vatayana-update-key` to a USB stick, and clear the clipboard with **Windows+V, Clear all**. Without this key, nobody's computer can get another update.

**To change the key,** add the new public half as a second line in `update-key.pub`, and publish updates with the old key for some months. Then put the new key in the secret and remove the old line. If the old key was stolen, do this within days.

## Credits

[Kubuntu](https://kubuntu.org), [KDE Plasma](https://kde.org/plasma-desktop/), [Wine](https://www.winehq.org), [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) icons, [Inter](https://rsms.me/inter/), [rclone](https://rclone.org), [WinApps](https://github.com/winapps-org/winapps) and [dockur/windows](https://github.com/dockur/windows).

Vatayana isn't connected with Canonical, KDE or Microsoft. "Windows" and "Microsoft 365" are Microsoft's trademarks.
