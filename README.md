# Vatayana

**Vatayana** (वातायन, Sanskrit for "window": literally "the way the wind comes in") is Ubuntu set up to feel familiar to anyone who has used Windows. It's built on **Kubuntu 24.04 LTS**, which is Ubuntu with the KDE Plasma desktop.

It copies the *layout and habits* of Windows, not Microsoft's name, logos or artwork. Its mark and wallpaper are original.

![The Vatayana desktop](docs/desktop.png)

## What you get

- **A desktop that looks the part.** Thin title bars with rounded corners, a frosted taskbar, and a Start menu with search, pinned apps, all apps and recent files. The sign-in screen shows the time over the sea, then asks for your password.
- **Three layouts, one click apart.** *Modern* (Start and apps in the middle), *Classic* (Start on the left, named windows) and *Dock* (a bar on top, apps in a dock).
- **Light or dark**, with eight accent colours that apply everywhere at once. In dark, the golden sea turns to moonlight. A night light makes colours warmer after sunset.
- **Its own icons and plain names.** A matching set of original app icons, and apps called what they do: *Files*, *Calculator*, *Photos*, *App Store*. Searching for the old names, like "Dolphin", still works.
- **A Welcome app** that opens the first time, for choosing the look, setting up apps, connecting a phone and checking safety.
- **Microsoft 365** in the Start menu. [See below](#microsoft-365) for what does and doesn't work.
- **Windows programs:** double-click an `.exe` or `.msi` file. It runs through Wine, after a warning. Many programs work, but not all. If it's the installer for something like Zoom, Spotify or Chrome, Vatayana offers the version made for this system instead.
- **Snipping Tool**: Print Screen or Windows+Shift+S, drag a box, and paste. **Copy Text** (Windows+Shift+T) picks the words out of any picture or video.
- **Everyday tools:** Network (which also finds out why the internet isn't working), Clock, Screen Recorder, Camera, Disk Space, Colour Picker and an on-screen keyboard.
- **Restore points**, to go back if an update or a change to the system goes wrong, and scheduled backups of your own files.
- **An app store** with Ubuntu's apps and thousands more from Flathub, ready to use.
- **Documents that just open.** LibreOffice has a tabbed toolbar like Word's, saves as Word, Excel and PowerPoint files by default, and fonts with the same measurements as Calibri and Cambria keep their pages looking right.
- **Printers and spelling, ready to use.** Drivers for most printers and a British English spelling checker are already installed.
- **Looks after itself.** Apps from Flathub update themselves every day. If memory runs out, the greediest program is closed instead of the whole computer freezing. If the wallpaper and icons don't appear after signing in, which can happen on a slow computer, the desktop is restarted for you, usually within a minute or two.
- **Safer from the start:** see [Security](#security).

![The Start menu](docs/start-menu.png)

![The sign-in screen](docs/sign-in.png)

![Choosing a layout, light or dark, and a colour](docs/look.png)

![The desktop in dark mode, with the sea by moonlight](docs/night.png)

![LibreOffice Writer, with its tabbed toolbar](docs/writer.png)

## Microsoft 365

Microsoft doesn't make desktop Office for Linux, and the desktop version of Microsoft 365 doesn't run reliably through Wine. What works is **Microsoft's own web versions** of Word, Excel, PowerPoint, Outlook, OneDrive and Teams. They need a Microsoft account and an internet connection.

The first time you open one, Vatayana offers to install **Microsoft Edge**, which shows each app in its own window. Edge isn't included in the ISO: it's downloaded from Microsoft, checked against Microsoft's signature, and under Microsoft's licence. You can say no and use Firefox.

The Welcome app's **Office** page puts every option in one place:

| | Good for | Needs |
|---|---|---|
| **Microsoft 365** web apps | The real Word, Excel, PowerPoint, Outlook, OneDrive and Teams | Internet and a Microsoft account (a free one covers Word, Excel and PowerPoint) |
| **LibreOffice** (installed) | Working offline | Nothing |
| **ONLYOFFICE** (app store) | Looking and working the most like Microsoft Office, offline | A free download |
| **Office on this computer** | The full desktop Word, Excel, PowerPoint and Outlook, offline, with macros | Windows 11 Pro and Microsoft 365 licences, 8 GB of memory (16 is better), 60 GB free, and a computer with virtualisation switched on |

### Office on this computer

Desktop Office only runs on Windows, so Vatayana runs a real Windows hidden in the background, and shows each Office app in an ordinary window. It uses [WinApps](https://github.com/winapps-org/winapps) and [dockur/windows](https://github.com/dockur/windows). Open the Welcome app, then **Office**, then **Office on this computer**. It checks your computer, sends you to Microsoft's page for the Windows file, and does the rest by itself in about an hour.

Good to know:

- **It hasn't been tested with a real Windows yet.** The setup, the launcher and opening files were tested with a stand-in, because the test machine can't run Windows. The first run on a real computer may turn up problems.
- Windows comes only from the file you download from Microsoft. Office comes from Microsoft too, and its signature is checked before it runs.
- Office can open files in your home folder and on USB drives. That means anything running in that Windows can too.
- Your account is allowed to use Docker, so programs you run could change the system without asking for your password. Skip this option if that worries you.
- Other computers can't connect to that Windows.
- To undo it, open **Office on this computer** again and choose **Remove**. Docker and FreeRDP stay installed.

## Security

Compared with the Kubuntu ISO it starts from, Vatayana:

- **installs every available update** while the ISO is being built, including the kernel. When this was written, that was 369 packages, 295 of them security updates;
- **turns the firewall on**, so nothing can connect in uninvited;
- **turns off `cups-browsed`**, which listens to the network for printers and has had serious security holes. Modern printers are found without it;
- **limits Microsoft's download source to Edge alone**, so it can't replace any other part of the system;
- **checks itself:** `tools/check-system.sh` looks for wrongly owned files, private keys left in the image, a shared machine identity and other mistakes, and stops the build if it finds any.

An ISO gets out of date from the day it's made. Installed computers fetch security updates by themselves, including Edge's if you added it, and building the ISO again picks up everything new.

## Building the ISO

You need [Docker](https://www.docker.com/), about **30 GB** of free space, and an internet connection.

```bash
docker build -t vatayana-builder .
```

```bash
docker run --rm --cap-add SYS_ADMIN --security-opt apparmor=unconfined -v "$PWD":/vatayana vatayana-builder
```

The extra options let the build install software *inside* the unpacked system. You get `vatayana-24.04-amd64.iso` in this folder. Downloads are kept in `work/`, so building again is quicker.

## Trying it

- **In a virtual machine** (VirtualBox, GNOME Boxes, virt-manager): give it at least 4 GB of memory and boot it from the ISO.
- **On a real computer:** write the ISO to a USB stick of 8 GB or more with a tool like [balenaEtcher](https://etcher.balena.io/), then start the computer from it.

It goes straight to the desktop, where the Welcome app has an **Install** button. **Back up first** if there's anything on the computer you want to keep.

## What has been tested

Everything so far was tested in virtual machines and test desktops, not on real computers.

| | |
|---|---|
| **Works** | Starting from the ISO on old-style (BIOS) and modern (UEFI) firmware, the Start menu, layouts, dark mode, Snipping Tool, Copy Text, clipboard history and LibreOffice |
| **Tested on an earlier build only** | Installing to a disk, then starting from it and signing in |
| **Not tested yet** | Real Wi-Fi, Bluetooth, printers, graphics cards, sleep and Secure Boot; signing in to Microsoft 365; Office on this computer with a real Windows; going back to a restore point |

## How it compares with Zorin OS

Zorin OS has the same idea, and has had since 2009. It has a company behind it, support, an upgrade path between versions, and testing on a great many real computers. Vatayana has none of those: it's a personal project that has only been tested in virtual machines. **If you need a computer you can depend on, choose Zorin.** Choose Vatayana if you like how it looks and works, and want to be able to see, change and rebuild every part of it.

## Handy keys

| Keys | Does |
|---|---|
| Windows | Start menu |
| Alt+Tab | Switch windows |
| Windows+E | Files |
| Windows+Tab | See all windows |
| Windows+I | Settings |
| Windows+1, 2, 3… | Open that app on the taskbar |
| Windows+R | Run |
| Windows+arrows | Snap the window |
| Windows+L | Lock |
| Windows+D or M | Show the desktop |
| Windows+V | Clipboard history |
| Windows+P | Second screen |
| Windows+. | Emoji |
| Ctrl+Shift+Esc | System Monitor |
| Print Screen | Picture of part of the screen |
| Windows+Print Screen | Picture of the whole screen |
| Alt+Print Screen | Picture of one window |
| Windows+Shift+T | Copy text from the screen |
| Windows+Space | Next keyboard language |
| Windows+Ctrl+O | On-screen keyboard |

## What's in this folder

| | |
|---|---|
| `build.sh` | Downloads Kubuntu, unpacks it, changes it, checks it, and makes the new ISO |
| `customise.sh` | Runs inside the system: updates, extra software, security settings |
| `overlay/` | Files copied into the system: layouts, the Welcome app, launchers, pictures, settings |
| `tools/check-system.sh` | The checks described under Security |
| `tools/vm.py` | Starts an ISO in QEMU, runs commands inside it and takes screenshots |
| `tools/make-icons.py` | Draws the icon set |
| `tools/make-theme.py` | Draws the taskbar, window frames and colours |
| `tools/make-wallpaper.py` | Renders the golden sea wallpaper |

## Credits

Built on [Kubuntu](https://kubuntu.org), [KDE Plasma](https://kde.org/plasma-desktop/), [Wine](https://www.winehq.org), the [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) icons (for everything Vatayana doesn't draw itself) and the [Inter](https://rsms.me/inter/) font. Vatayana isn't made by, or connected with, Canonical, KDE or Microsoft. "Windows" and "Microsoft 365" are trademarks of Microsoft, used here only to describe what Vatayana feels like and works with.
