# Vatayana manual

How to install Vatayana, use it every day, and fix the common problems. In Vatayana, it's also in the Start menu: search for **Manual**.

## Installing it

1. Put the Vatayana file (.iso) on a USB stick of 8 GB or more, using [balenaEtcher](https://etcher.balena.io/) on any computer. This erases the stick.
2. Put the stick in the computer you want to use, and restart it. If it starts the old system instead, restart and press the key for the boot menu. It's usually F12, F9, F8 or Esc, and often shown for a moment on the screen. Then choose the USB stick.
3. Choose **Try or Install Vatayana**. You get a working desktop without changing anything on the computer, so check that the Wi-Fi, sound and touchpad work.
4. **Copy anything you want to keep to another disk first.** Then open **Install Vatayana** from the Welcome app.
5. Answer the questions. **Erase disk** replaces everything on that disk. To keep Windows, read **Windows and Vatayana together** below first. Tick **Encrypt system** on a laptop, so nobody can read the disk if it's stolen.
6. When it's finished, restart, and take out the stick when it asks.

### Installing it on an external drive

You can put all of Vatayana on an external SSD, and start different computers from it.

1. Use an SSD, not a USB stick: a stick is slow and wears out. It needs at least 32 GB.
2. Safest: unplug the computer's own drive first, if you can. Otherwise be careful with the next two steps.
3. In the installer, choose the external drive at the top of the **Partitions** page. **Erase disk** erases all of it.
4. Check that **Bootloader location**, if it's shown, is the external drive too.
5. To start from it, plug it in and choose it in the boot menu, as you did with the USB stick. Installing doesn't change what the computer itself starts.

## Windows and Vatayana together

You can have both on one computer, and choose at each start.

**First, in Windows:**

1. Copy your important files to another disk. Changing the size of a disk's parts is usually fine, but not always.
2. Check for drive encryption: search Windows' Settings for **Device encryption** or **BitLocker**. If it's on, save the recovery key (from account.microsoft.com/devices/recoverykey) somewhere outside this computer. Then turn it off and wait until it has finished. Most Windows versions let you turn it on again afterwards. You can also leave it on: see below.
3. Turn off Fast Startup: **Control Panel → Power Options → Choose what the power buttons do → Change settings that are currently unavailable**. Untick **Turn on fast startup**. With it on, Windows only half shuts down, and its files can't be changed safely from Vatayana.
4. Make room: right-click Start, open **Disk Management**, right-click **C:** and choose **Shrink Volume**. Free at least 40 GB (40000 MB), or 100 GB if you want to use Vatayana every day. Leave the new space empty.
5. Choose **Shut down**. Don't let Windows sleep or hibernate.

**Then install Vatayana:**

1. Start from the USB stick, and open **Install Vatayana**. If something about Windows needs your attention first, it says so before anything is changed.
2. On the **Partitions** page, choose **Replace a partition**, and click the empty space in the **Current** bar. Don't choose **Erase disk**: that deletes Windows.
3. Read the **Summary** page before you go on. It should only create new partitions, and not delete any. Windows' own small partitions, such as recovery, stay as they are.

**Using both:**

- A menu at each start asks which one you want. After 10 seconds it starts Vatayana.
- In Vatayana, search the Start menu for **Restart into Windows**. Some older computers don't have it: restart, and choose Windows in the menu. In Windows, just restart.
- Your Windows files are in **Files**, under **Devices**. If you can open them but not change them, Windows isn't fully shut down: turn off Fast Startup, as above. Windows can't open Vatayana's files without extra software.
- Both show the right time. If one doesn't after the clocks change in spring or autumn, let it go online for a minute. If you had set Windows itself to world time (UTC), open **Terminal** in Vatayana and run `sudo timedatectl set-local-rtc 0`.
- If Windows asks for a BitLocker recovery key, use the one you saved.
- With two Windows on one disk, choose Windows in the menu. Windows then asks which of the two.

**If Windows' drive stays encrypted:**

- Make room with Windows' **Disk Management**, as above. Vatayana can't change the size of an encrypted drive. In the installer, never choose the part called **BitLocker**: that deletes Windows.
- Start Windows with **Restart into Windows**, or from the computer's own boot menu. If you choose it in Vatayana's menu, Windows notices that something else started first, and can ask for the recovery key each time.

**If the computer starts Windows without asking,** often after a big Windows update:

1. Open the computer's boot menu (F12, F9, F8 or Esc) and choose **ubuntu**: that's Vatayana. If it isn't there, choose the line with the name of the disk.
2. To make it stay, open **Terminal** in Vatayana and run `sudo /usr/libexec/vatayana/windows-beside first`. Or put **ubuntu** first in the computer's firmware settings.
3. On an Acer, press F2 while it starts. Under **Main**, turn on **F12 Boot Menu**. Some Acers only keep **ubuntu** after you've set a supervisor password, and then chosen `EFI/ubuntu/shimx64.efi` under **Security → Select an UEFI file as trusted**.

**If the installer doesn't show the computer's disk:**

- The computer may hide it with Intel RST, also called RAID or Optane. Don't just switch it to AHCI: Windows then often doesn't start any more. Save the recovery key, and read [what Ubuntu says about RST](https://documentation.ubuntu.com/desktop/en/latest/reference/intel-rst-during-ubuntu-installation/) first.
- If the firmware settings say **VMD**, leave it on. Vatayana can use disks behind it.

## The desktop

- **Start menu:** press the Windows key, and type to search for apps, settings and files.
- **Pin an app:** right-click it in the Start menu.
- **Snap windows side by side:** drag one to the edge of the screen, or press Windows+Left or Windows+Right.
- **Take a picture of the screen:** press Print Screen and drag a box. It's ready to paste, and also saved in **Pictures → Screenshots**. The same app, **Snipping Tool**, records the screen.
- **Write a quick note:** open **Text Editor**.
- **Type without a keyboard:** open **On-Screen Keyboard**. It works with a mouse or a touchscreen, and there's a button for it on the sign-in and lock screens too.
- **Type in Chinese, Japanese or another language:** see **Languages** below.
- **Change the look:** open **Welcome** and choose **Look**. There are three layouts, light and dark, and eight colours.
- **Right-click** the desktop, the taskbar or a file to see what you can do with it.

## Languages

Open **Languages** from the Start menu, **Settings → Language & Time → Languages and typing**, or **Welcome → Keyboard → Languages**.

1. Press **Add a language** and search for it, for example "Chinese", "pinyin" or "中文".
2. Tick what you want of it: typing, the words in menus and windows, spelling, reading it with Copy Text. The sizes show what has to be downloaded. You need the internet and your password for that.
3. Press Windows+Space until its name appears, and type. The taskbar shows the language you're in.

| To type | Do this |
|---|---|
| Chinese (simplified) | Type pinyin, such as `nihao`. Space takes the first word, and a number takes another |
| Chinese (traditional) | Taiwan: the Zhuyin keys, Cangjie or Pinyin. Hong Kong: Cangjie, Quick or Jyutping. Choose when you add it |
| Cantonese | Jyutping, such as `neihou` |
| Japanese | Type `nihon`, press Space to choose, and Enter |
| Korean | The keys are placed as on a Korean keyboard |
| Vietnamese | Telex: `tieengs` gives "tiếng" |

- **To have the whole desktop in another language,** press **Use for the desktop** next to it, then sign out and in again. Vatayana's own few apps (Welcome, Updates and so on) speak English, German, Spanish, French and simplified Chinese. In other languages they stay in English.
- **To remove a language,** press **Remove**. What came with Vatayana, or is still needed by another language, stays.
- There's room for four keyboard layouts at once. Chinese, Japanese, Korean and Vietnamese don't count.
- If Firefox was open, restart it to get the new spelling. Windows apps can be typed in after you've signed out and in once.

## Handy keys

| Keys | What they do |
|---|---|
| Windows | Start menu |
| Alt+Tab | Switch windows |
| Windows+E | Files |
| Windows+I | Settings |
| Windows+L | Lock the screen |
| Windows+D | Show the desktop |
| Windows+V | Things you copied earlier |
| Print Screen, or Windows+Shift+S | Picture of part of the screen |
| Windows+Shift+R | Record part of the screen; the same keys stop it |
| Windows+Shift+T | Copy text out of a picture or video |
| Windows+. | Emoji |
| Windows+Space | Next language to type in |
| Windows+Ctrl+O | On-screen keyboard |
| Ctrl+Shift+Esc | See what's running, and close what's stuck |

## Files

- **Files** is where your documents, pictures and downloads are. Your own folders are under **Home**.
- **USB sticks** appear on the left when you plug them in. Press the eject button beside the name before you pull one out.
- **Deleted files** go to the Recycle Bin. Right-click a file there to put it back.
- **OneDrive:** open **OneDrive in Files** from the Start menu and sign in. You get a OneDrive folder that any app can use.

## Getting apps

- **App Store:** search for the app you want, then press Install. Start here. Spotify, Zoom, VLC and thousands more are in it.
- **Windows programs (.exe and .msi):** double-click the file. Many work, but not all. Games with anti-cheat, and programs that need their own drivers, usually don't.
- **Remove an app** in the App Store, under **Installed**.

## Word, Excel and PowerPoint

Open **Welcome** and choose **Office** to compare the choices.

- **LibreOffice** is already installed. It opens and saves Office files, without the internet.
- **Word**, **Excel**, **PowerPoint** and **Outlook** in the Start menu open Microsoft's own web versions. You need the internet and a Microsoft account.
- **Office on this computer** sets up the full desktop Office inside a hidden Windows. It needs your own Windows 11 Pro and Microsoft 365 licences, and a fairly strong computer. Only an administrator's account can set it up.

## Signing in

- **PIN:** open **Sign-in options**. The PIN works for signing in and unlocking. Changing the system still needs your password.
- **Fingerprint:** if the computer has a reader that works on Linux, add a finger there too. On the lock screen, just touch the reader. If it doesn't react, press a key first. On the sign-in screen, press Enter without typing anything, then touch the reader.
- **Your password always works**, also after too many wrong PINs.

## Updates

Vatayana updates itself:

- **Security fixes** install every day.
- **Apps** from the App Store update every day.
- **Vatayana's own parts** (the Start menu, looks and apps like this one) are checked every day.

On a laptop, security fixes and apps wait until it's plugged in.

To get everything right away, open **Updates** from the Start menu and press **Update now**. If it asks for a restart afterwards, save your work and restart when it suits you.

This version of Vatayana gets security fixes until **April 2029**. It doesn't offer to move to the next Ubuntu by itself, because that could break it.

## Keeping your things safe

- **Restore Points** holds copies of the *system*, to go back to if a change goes wrong. If the disk has 100 GB or more and plenty of room, Vatayana saves one every week and keeps the last two. If the disk fills up, it takes them away again. Make one yourself before any big change. They don't cover your own files.
- **Your own files** need a backup too: open **Settings**, search for **Backups**, and choose a USB drive.
- Get apps from the App Store. Be careful with anything else that asks for your password.

## When something goes wrong

| Problem | Try this |
|---|---|
| **The internet doesn't work** | Open **Network**. It says what's wrong and how to fix it. |
| **An app is stuck** | Press Ctrl+Shift+Esc, choose **Applications**, click the app, then **Quit Application**. |
| **The desktop or taskbar is gone** | Wait a minute. If it doesn't come back, press Ctrl+Alt+Delete, sign out and sign in again. If it's still gone, press Windows+R, open **Terminal** and run `mv ~/.config/plasma-org.kde.plasma.desktop-appletsrc ~/old-taskbar`. Then sign out and in: you get a new taskbar. |
| **Everything is frozen** | Wait a minute. Then hold the power button for ten seconds, and start again. What you had saved is still there. |
| **An app closed by itself** | The memory may have been full. Use fewer apps or browser tabs at the same time. |
| **The disk is almost full** | Open **Disk Space** to see what takes the room. Empty the Recycle Bin, and remove apps you don't use. |
| **The screen is black or garbled with the USB stick** | Start from it again and choose **Vatayana (safe graphics)**. |
| **No Wi-Fi at all** | Connect a cable, or share your phone's internet over USB. Then open **Settings**, search for **Driver Manager**, and install what it suggests. |
| **An NVIDIA graphics card is slow** | Open **Settings**, search for **Driver Manager**, and choose the recommended NVIDIA driver. |
| **No sound** | Click the speaker on the taskbar and choose another output. |
| **The printer isn't found** | Switch it on and connect it to the same Wi-Fi. Then open **Settings**, search for **Printers**, and press **Add Printer**. |
| **An update broke something** | Open **Restore Points** and go back to one from before. If Vatayana's own parts are the problem, open **Terminal** and run `sudo vatayana-update --undo`. That version won't come back, but the next one will be installed as usual. To get it back after all, run `sudo vatayana-update --again`. |
| **It doesn't start, or the screen stays black** | See below. |

### If it doesn't start any more

Try these one after the other:

1. **Start again.** Hold the power button for ten seconds, then switch on. After a power cut, checking the disk can take some minutes.
2. **Use the version from before the last update.** Switch on, and keep tapping F4 (or hold Shift) until a menu appears. Choose the line that starts with **Advanced options**, and then the second version number, without "recovery mode". If that works, use it until an update puts things right.
3. **Start with simple graphics.** In the same menu, choose a line with **recovery mode**, and then **resume**. If you get the desktop, search **Settings** for **Driver Manager** and choose another graphics driver.
4. **Go back to a restore point.** Start from the USB stick, open **Restore Points**, choose this computer's disk, and then a point.
5. **Save your files.** The desktop on the USB stick works, so you can copy them to another disk with **Files**.

If that doesn't help, [describe the problem here](https://github.com/Monoid13/VatayanaOS/issues). Say what you did, what happened, and which computer it is.

## Taking Vatayana off again

Copy your files to another disk first.

**If there's no Windows beside it:** start the computer from a USB stick with another system on it (Microsoft's Media Creation Tool makes one for Windows), and let its installer replace Vatayana.

**If you want to keep the Windows beside it,** do this in Windows, in this order:

1. If the drive is encrypted, save the recovery key outside this computer.
2. Search for **cmd**, right-click **Command Prompt** and choose **Run as administrator**. Type `bcdedit /set {fwbootmgr} displayorder {bootmgr} /addfirst` and press Enter. This puts Windows first.
3. Restart. **Only go on if Windows starts by itself, without Vatayana's menu.** On an older computer that uses BIOS, it won't: Windows' own start-up code has to be put back from a Windows USB stick first (`bootrec /fixmbr`).
4. Open the Command Prompt like that again, and run these four lines. They take away Vatayana's start-up files, and put Windows' own back in the place computers try last:
   - `mountvol S: /S`
   - `copy /y S:\EFI\Microsoft\Boot\bootmgfw.efi S:\EFI\Boot\bootx64.efi`
   - `rd /s /q S:\EFI\ubuntu`
   - `mountvol S: /D`
5. Open **Disk Management**. Right-click Vatayana's partition and choose **Delete Volume**. It's the one as big as the room you made, without a letter. Leave the ones called **EFI System Partition** and **Recovery Partition**.
6. Right-click **C:** and choose **Extend Volume** to get the room back.
