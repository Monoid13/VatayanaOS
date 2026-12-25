# Vatayana

**Vatayana** is Ubuntu set up to feel familiar to anyone who has used Windows. It's built on **Kubuntu 26.04 LTS**, which is Ubuntu with the KDE Plasma 6 desktop.

It copies the *layout and habits* of Windows, not Microsoft's name, logos or artwork. Its mark and wallpaper are original.

![The Vatayana desktop](docs/desktop.png)

## Download

Get it from the [Releases page](https://github.com/Monoid13/VatayanaOS/releases/latest), if there's a release there yet. It's cut into parts, because GitHub's limit is 2 GB per file:

1. Download every file whose name has **.part** in it, and the **join** file for your computer, into one folder.
2. On Windows, double-click **join-on-windows.bat**. On Linux or a Mac, run `sh join-on-linux-or-mac.sh`. It puts the parts together and checks them. If Windows blocks the .bat file, the release page has two commands that do the same.
3. [Write the .iso file to a USB stick, or start it in a virtual machine](#trying-it).

You can also [build it yourself](#building-the-iso).

**[Read the manual](overlay/usr/share/vatayana/manual.md)** ([Deutsch](overlay/usr/share/vatayana/manual.de.md), [Español](overlay/usr/share/vatayana/manual.es.md), [Français](overlay/usr/share/vatayana/manual.fr.md), [简体中文](overlay/usr/share/vatayana/manual.zh_CN.md)) for installing it, using it every day and fixing common problems. It's also in the Start menu, and works without the internet.

## What you get

- **A desktop that looks the part.** Thin title bars with rounded corners, a frosted taskbar, and a Start menu with search, pinned apps, all apps and recent files. The sign-in and lock screens show the time over the sea, then ask for your password or PIN.
- **Three layouts, one click apart.** *Modern* (Start and apps in the middle), *Classic* (Start on the left, named windows) and *Dock* (a bar on top, apps in a dock).
- **Light or dark**, with eight accent colours that apply everywhere at once. In dark, the golden sea turns to moonlight. A night light makes colours warmer after sunset.
- **Its own icons and plain names.** A matching set of original app icons, and apps called what they do: *Files*, *Calculator*, *Text Editor*, *App Store*. Searching for the old names, like "Dolphin", still works.
- **A Welcome app** that opens the first time, for choosing the look, setting up apps, connecting a phone and checking safety.
- **Microsoft 365** in the Start menu. [See below](#microsoft-365) for what does and doesn't work.
- **Windows programs:** double-click an `.exe` or `.msi` file. It runs through Wine, after a warning. Many programs work, but not all. If it's the installer for something like Zoom, Spotify or Chrome, Vatayana offers the version made for this system instead.
- **Beside Windows, or instead of it.** Keep Windows on the same computer and choose at each start. [See below](#windows-and-vatayana-on-one-computer).
- **Snipping Tool**: Print Screen or Windows+Shift+S, drag a box, and paste. Snips are also kept in Pictures → Screenshots. It records the screen too, with Windows+Shift+R. **Copy Text** (Windows+Shift+T) picks the words out of any picture or video.
- **No games, adverts or pop-ups.** Kubuntu's games and chat app are left out, and so are requests for donations, tips of the day and sponsored links in Firefox. Firefox sends no usage data either.
- **Everyday tools:** Network (which also finds out why the internet isn't working), Clock, Camera, Disk Space, Colour Picker, and an on-screen keyboard that works with a mouse or a touchscreen.
- **A full calculator**, laid out like Windows': standard, scientific, graphs, programmer, dates, and converters for units and currencies, with a history and a memory.
- **Restore points:** make one before a change to the system, and go back to it if something goes wrong.
- **Backups:** plug in an external drive, say yes once, and your files are copied whenever it's plugged in. Older versions are kept.
- **Encryption:** one tick while installing. Later you can change the disk password and make a recovery key. On an SSD, someone who has the disk could see how much of it is in use, but not what's on it.
- **Files from Windows:** copies someone's folders and bookmarks from a Windows drive, which is only read.
- **A PIN or a fingerprint** instead of your password when you sign in or unlock the screen. [See below](#pin-and-fingerprint).
- **Languages, as on Windows:** five are ready to use (English, Simplified Chinese with Pinyin, Spanish, French and German), and more than 130 more can be added in **Languages**: typing, the words on the screen, spelling, and Copy Text. Windows+Space goes from one to the next. [See below](#languages).
- **An app store** with Ubuntu's apps and thousands more from Flathub, ready to use.
- **Documents that just open.** LibreOffice has a tabbed toolbar like Word's, saves as Word, Excel and PowerPoint files by default, and fonts with the same measurements as Calibri and Cambria keep their pages looking right.
- **Printers and spelling, ready to use.** Drivers for most printers and a British English spelling checker are already installed.
- **Looks after itself.** Apps from Flathub, and [Vatayana's own parts](#updates), update themselves every day. If memory runs out, the greediest program is closed instead of the whole computer freezing.
- **Light on slower computers.** Little runs in the background. With less than 5 GB of memory, menus and windows open in half the time and nothing is see-through, unless you choose otherwise in Settings.
- **Safer from the start:** see [Security](#security).

### What it needs

| | At least | Better |
|---|---|---|
| **Processor** | 64-bit, Intel or AMD | Two cores or more |
| **Memory** | 4 GB, for a few browser tabs and a document | 8 GB |
| **Disk** | 25 GB | An SSD. It also works on a hard disk, but starting up and opening apps takes much longer |

These are careful guesses from virtual machines: it hasn't been tried on an old computer yet. The installer also accepts 2 GB of memory, but that's too little for today's websites.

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
| **Office on this computer** | The full desktop Word, Excel, PowerPoint and Outlook, offline, with macros | Windows 11 Pro and Microsoft 365 licences, 8 GB of memory (16 is better), 60 GB free, a computer with virtualisation switched on, and an administrator's account |

### OneDrive in Files

Open **OneDrive in Files** from the Start menu and sign in on Microsoft's page. You get a OneDrive folder that any app can use. Files are fetched when you open them, and changes are sent within a few seconds. [rclone](https://rclone.org) does the work.

- **It hasn't been tested with a real OneDrive account yet**, only with a stand-in for it.
- You need the internet. Files you used lately stay on the computer, but this isn't a full offline copy.
- Microsoft's pass to your files is kept in a file that only your account can read. Programs you run could read it too.
- Some work and school accounts don't allow it.

### Office on this computer

Desktop Office only runs on Windows, so Vatayana runs a real Windows hidden in the background, and shows each Office app in an ordinary window. It uses [WinApps](https://github.com/winapps-org/winapps) and [dockur/windows](https://github.com/dockur/windows). Open the Welcome app, then **Office**, then **Office on this computer**. It checks your computer, sends you to Microsoft's page for the Windows file, and does the rest by itself in about an hour.

Good to know:

- **It hasn't been tested with a real Windows yet.** The setup, the launcher and opening files were tested with a stand-in, because the test machine can't run Windows. The first run on a real computer may turn up problems.
- Windows comes only from the file you download from Microsoft. Office comes from Microsoft too, and its signature is checked before it runs.
- Windows sees Documents, Desktop, Downloads and OneDrive, and a USB drive when you open a file from it. Anything running in that Windows can read and change those. It doesn't see the rest of your home folder, where programs keep passwords and settings.
- Only one account on a computer can set it up. Setting it up asks for your password. Windows starts when you first open an Office app after starting the computer, and asks for your password again. It keeps running, and keeps some of the memory, until you choose **Turn Windows off** or shut down. A helper that can do nothing else starts it: your account doesn't get to use Docker, which would let any program take over the whole computer.
- The password of that Windows is kept in a file that only your account can read. It only opens that Windows, and only from this computer.
- Other computers can't connect to that Windows.
- If something goes wrong, **Save a report** puts everything a helper needs in one text file, without passwords or documents.
- To undo it, open **Office on this computer** again and choose **Remove**. Docker and FreeRDP stay installed.

## Windows and Vatayana on one computer

You can keep Windows and choose which one to use at each start. **Copy your important files somewhere else first**, then follow [Windows and Vatayana together](overlay/usr/share/vatayana/manual.md#windows-and-vatayana-together) in the manual: a few steps in Windows, then the installer.

- A menu at each start offers both, and starts Vatayana after 10 seconds.
- **Restart into Windows** is in Vatayana's Start menu, except on some older computers.
- Your Windows files are in **Files**, under **Devices**.
- Vatayana sets the computer's clock the way Windows does, so neither shows the wrong time after the other.
- If Windows is installed or its drive is plugged in later, Vatayana notices at the next start.

## PIN and fingerprint

Open **Sign-in options** from the Start menu.

- **A PIN** is 4 to 12 digits. It only works on this computer, and only for signing in and unlocking. Changing the system still needs your password. After 5 wrong tries the PIN stops for an hour, and after 10 in a row it's off until you set it again. It's stored scrambled, where only the administrator can read it. Like any short PIN, it could be worked out by someone who takes the disk out of the computer, unless you chose to encrypt the disk when you installed.
- **A fingerprint** works with [readers that Linux supports](https://fprint.freedesktop.org/supported-devices.html). On the lock screen, just touch the reader. On the sign-in screen, first press Enter without typing anything. **It has been tested only with a pretend fingerprint reader.**
- Your password always works.
- After signing in either way, the computer may ask for your password once, to open your saved passwords.

## Languages

Open **Languages** from the Start menu or Settings to add one and to choose what to install of it, or to have the whole desktop in it. Chinese (Pinyin, Zhuyin, Cangjie, Quick, Jyutping), Japanese, Korean and Vietnamese are typed with Fcitx, and the others with a keyboard layout. Which packages belong to a language comes from Ubuntu's own list.

Vatayana's own few apps are in English, Simplified Chinese, Spanish, French and German. In any other language they stay in English, while KDE, Files, Firefox and LibreOffice change. KDE itself isn't translated into every language: **Languages** says so. The manual is in the same five languages.

The translations haven't been checked by people who speak these languages every day. Corrections are welcome: each language is one file in `po/`. To translate Vatayana's own apps into another one, copy a file there, translate it, and add its packages to `overlay/usr/share/vatayana/packages`.

## Updates

Ubuntu's security fixes and your apps update every day. So do Vatayana's own parts (the Start menu, looks, apps and settings), from this project's Releases page. On a laptop, security fixes and apps wait until it's plugged in. To get everything right away, open **Updates** from the Start menu and press **Update now**.

- Settings files you've changed yourself are left alone.
- `sudo vatayana-update --undo` goes back to the version before. The one you went back from isn't installed again, but the next one is. To take it after all: `sudo vatayana-update --again`.
- `sudo systemctl disable --now vatayana-update.timer` switches it off.
- An update runs as the administrator, so it's only installed if it's signed with this project's own key. Someone who changes the files on the Releases page can't get anything installed. Someone who takes over the whole GitHub account still could, by using the button that signs. You're trusting that account, just as you did when you downloaded the ISO.

### Publishing an update

Raise the number in `overlay/usr/share/vatayana/version`. Then, on GitHub, open **Actions, Build and release, Run workflow**, and approve it when GitHub asks. It builds the ISO, signs the update, and puts both on the Releases page.

Once, before the first time, make the key. On Windows 11:

1. Open **PowerShell** from the Start menu, paste this line, and press Enter. When it asks for a passphrase, press Enter twice: GitHub couldn't type one in.

   ```
   ssh-keygen -t ed25519 -C vatayana-updates -f "$HOME\vatayana-update-key"
   ```

2. Copy the public half, which anyone may see:

   ```
   "vatayana " + (Get-Content "$HOME\vatayana-update-key.pub") | Set-Clipboard
   ```

   On GitHub, choose **Add file, Create new file**. Name it `overlay/usr/share/vatayana/update-key.pub`, paste, and commit it to `main`.
3. On GitHub, open **Settings, Environments, New environment**, and name it `release`. Tick **Required reviewers** and add yourself. Leave **Prevent self-review** off. Under **Deployment branches and tags**, choose **Selected branches and tags** and add `main`. Save.
4. Copy the private half, which nobody else may ever see:

   ```
   Get-Content -Raw "$HOME\vatayana-update-key" | Set-Clipboard
   ```

   On the same page, under **Environment secrets**, add a secret named `UPDATE_SIGNING_KEY` and paste.
5. Copy the file `vatayana-update-key` from your user folder to a USB stick, and keep that somewhere safe. Then delete the file from the computer, and copy something else so the key isn't on the clipboard. If clipboard history is on, clear it with **Windows+V, Clear all**. GitHub never shows a secret again, and without the key nobody's computer can get another update.

**To change the key,** make a new one and add its public half as a second line to `update-key.pub`. Keep the old secret for some months of updates, so that every computer gets the new line. Then put the new private half in the secret, and take the old line out. A computer that missed all those months has to be installed again. If the old key was stolen, do it in days instead: publish one update with both lines, and the next with only the new one.

## Security

Compared with the Kubuntu ISO it starts from, Vatayana:

- **installs every available update** while the ISO is being built, including the kernel. When this was written, that was 494 packages;
- **turns the firewall on**, so nothing can connect in uninvited (your phone can, once you've pressed **Connect your phone** in Welcome);
- **turns off `cups-browsed`**, which listens to the network for printers and has had serious security holes. Modern printers are found without it;
- **switches a protection of Ubuntu's back on** that Kubuntu's installer leaves off by mistake: a program can't become a pretend administrator to look for holes in the kernel;
- **checks a signature** on updates of its own parts, before anything in them is opened;
- **limits Microsoft's download source to Edge alone**, so it can't replace any other part of the system;
- **checks itself:** `tools/check-system.sh` looks for wrongly owned files, private keys left in the image, a shared machine identity and other mistakes, and stops the build if it finds any.

**About every five minutes, while it's connected, the computer asks a server of Ubuntu for an empty page:** `http://connectivity-check.ubuntu.com/`. Ubuntu itself does the same. That's how it notices that the Wi-Fi of a hotel or café wants you to sign in first, and can show you the page. The server sees your internet address and the time, as any website does, and may guess that it's a computer with Ubuntu or something made from it. It gets nothing else about you. It also happens on connections with a data limit, but takes less than 1 MB a day. To switch it off:

```bash
printf '[connectivity]\nenabled=false\n' | sudo tee /etc/NetworkManager/conf.d/90-no-check.conf
sudo nmcli general reload conf
```

Without it, open any page that starts with `http://` in such a place, and the sign-in page should appear.

An ISO gets out of date from the day it's made. Installed computers fetch security updates by themselves, including Edge's if you added it, and building the ISO again picks up everything new.

## Testing before a build

Run `tools/test-docker.sh` from Linux with Docker. It builds two test images and mounts this checkout read-only. The containers run offline once the images are built. They check the updater, its signatures, rollback, what Office on this computer may see, package dependencies, adding and removing languages, desktop apps in five languages, and packing and joining a small test ISO.

The test ISO contains only the overlay. Booting, installing and testing hardware still need the full ISO. For a boot test in a virtual machine, see `tools/test-boot.sh`.

## Building the ISO

You need [Docker](https://www.docker.com/), about **30 GB** of free space, and an internet connection.

```bash
docker build -t vatayana-builder .
```

```bash
docker run --rm --cap-add SYS_ADMIN --security-opt apparmor=unconfined -v "$PWD":/vatayana vatayana-builder
```

The extra options let the build install software *inside* the unpacked system. You get `vatayana-26.04-amd64.iso` in this folder. Downloads are kept in `work/`, so building again is quicker.

## Trying it

- **In a virtual machine** (VirtualBox, GNOME Boxes, virt-manager): give it at least 4 GB of memory and boot it from the ISO.
- **On a real computer:** write the ISO to a USB stick of 8 GB or more with a tool like [balenaEtcher](https://etcher.balena.io/), then start the computer from it.

It goes straight to the desktop, where the Welcome app has an **Install** button. **Back up first** if there's anything on the computer you want to keep.

## What has been tested

Everything so far was tested in virtual machines and test desktops, not on real computers.

| | |
|---|---|
| **Works on an installed system** | Installing to an empty disk, and next to a Windows disk without changing a file on it; starting either one; signing in with a password, PIN or on-screen keyboard; the lock screen; updating Vatayana, undoing an update, and updates cut off half-way; going back to a restore point; snips; the Start menu, layouts, dark mode, Copy Text and clipboard history |
| **Works with a pretend device** | Wi-Fi (joining, a wrong password, sharing), Bluetooth, a network printer, a fingerprint reader, sound, and going to sleep and waking up |
| **Tested with a stand-in only** | Windows on the same computer, OneDrive in Files, Office on this computer |
| **Not tested yet** | Any real computer, with its own graphics card, battery and other parts; signing in to Microsoft 365 |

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
| Windows+Ctrl+D | New desktop |
| Windows+Ctrl+arrows | Next desktop |
| Windows+Ctrl+F4 | Close this desktop |
| Windows+Home | Put away all other windows |
| Windows+A | Quick settings |
| Windows+N | Notifications |
| Windows+X | What a right-click on Start shows |
| Windows+T | To the taskbar |
| Windows+Plus or Minus | Magnifier |
| Windows+U | Accessibility |
| Windows+Pause | About this computer |
| Windows+V | Clipboard history |
| Windows+P | Second screen |
| Windows+. | Emoji |
| Ctrl+Shift+Esc | System Monitor |
| Print Screen | Picture of part of the screen |
| Windows+Print Screen | Picture of the whole screen |
| Alt+Print Screen | Picture of one window |
| Windows+Shift+R | Record part of the screen |
| Windows+Shift+T | Copy text from the screen |
| Windows+Space | Next language to type in |
| Windows+Ctrl+O | On-screen keyboard |

## What's in this folder

| | |
|---|---|
| `build.sh` | Downloads Kubuntu, unpacks it, changes it, checks it, and makes the new ISO |
| `customise.sh` | Runs inside the system: updates, extra software, security settings |
| `overlay/` | Files copied into the system: layouts, the Welcome app, launchers, pictures, settings |
| `po/` | The translations |
| `.github/workflows/release.yml` | The button that builds the ISO on GitHub and publishes it |
| `tools/translate.py` | Finds every visible text, checks that it's translated, and puts the translations in place |
| `tools/make-update.py`, `tools/make-release.sh` | Pack the update, and cut the ISO into parts |
| `tools/check-system.sh` | The checks described under Security |
| `tools/vm.py` | Starts an ISO in QEMU, runs commands inside it and takes screenshots |
| `tools/make-icons.py`, `tools/make-spinner.py` | Draw the icon set, and the turning ring that shows while the computer starts |
| `tools/make-theme.py` | Draws the taskbar, window frames and colours |
| `tools/make-wallpaper.py` | Renders the golden sea wallpaper |

## Credits

Built on [Kubuntu](https://kubuntu.org), [KDE Plasma](https://kde.org/plasma-desktop/), [Wine](https://www.winehq.org), the [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) icons (for everything Vatayana doesn't draw itself) and the [Inter](https://rsms.me/inter/) font. Vatayana isn't made by, or connected with, Canonical, KDE or Microsoft. "Windows" and "Microsoft 365" are trademarks of Microsoft, used here only to describe what Vatayana feels like and works with.
