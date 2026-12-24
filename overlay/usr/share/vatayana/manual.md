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
5. To start from it, plug it in and choose it in the boot menu, as you did with the USB stick.

## Windows and Vatayana together

You can have both on one computer, and choose at each start.

**First, in Windows:**

1. Copy your important files to another disk. Changing the size of a disk's parts is usually fine, but not always.
2. Check for drive encryption: search Windows' Settings for **Device encryption** or **BitLocker**. If it's on, save the recovery key (from account.microsoft.com/devices/recoverykey) somewhere outside this computer. Then turn it off and wait until it has finished. You can turn it on again afterwards.
3. Turn off Fast Startup: **Control Panel → Power Options → Choose what the power buttons do → Change settings that are currently unavailable**. Untick **Turn on fast startup**. With it on, Windows only half shuts down, and its files can't be changed safely from Vatayana.
4. Make room: right-click Start, open **Disk Management**, right-click **C:** and choose **Shrink Volume**. Free at least 40 GB (40000 MB), or 100 GB if you want to use Vatayana every day. Leave the new space empty.
5. Shut down Windows.

**Then install Vatayana:**

1. Start from the USB stick, and open **Install Vatayana**.
2. On the **Partitions** page, choose **Replace a partition**, and click the empty space in the **Current** bar. Don't choose **Erase disk**: that deletes Windows.
3. Read the **Summary** page before you go on. It should only create new partitions, and not delete any.

**Using both:**

- A menu at each start asks which one you want. After 10 seconds it starts Vatayana.
- In Vatayana, search the Start menu for **Restart into Windows**. Some older computers don't have it: restart, and choose Windows in the menu. In Windows, just restart.
- Your Windows files are in **Files**, under **Devices**. Windows can't open Vatayana's files without extra software.
- Both show the right time. If one doesn't after the clocks change in spring or autumn, let it go online for a minute.
- If the computer starts Windows without asking, often after a big Windows update, open the computer's boot menu (F12, F9, F8 or Esc) and choose **ubuntu**. To make it stay, put **ubuntu** first in the computer's firmware settings.
- If Windows asks for a BitLocker recovery key, use the one you saved.

## The desktop

- **Start menu:** press the Windows key, and type to search for apps, settings and files.
- **Pin an app:** right-click it in the Start menu.
- **Snap windows side by side:** drag one to the edge of the screen, or press Windows+Left or Windows+Right.
- **Take a picture of the screen:** press Print Screen and drag a box. It's ready to paste, and also saved in **Pictures → Screenshots**. The same app, **Snipping Tool**, records the screen.
- **Write a quick note:** open **Text Editor**.
- **Type without a keyboard:** open **On-Screen Keyboard**. It works with a mouse or a touchscreen, and there's a button for it on the sign-in and lock screens too.
- **Change the look:** open **Welcome** and choose **Look**. There are three layouts, light and dark, and eight colours.
- **Right-click** the desktop, the taskbar or a file to see what you can do with it.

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
| Windows+Space | Switch the keyboard language |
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

Start the computer from a USB stick with another system on it (Microsoft's Media Creation Tool makes one for Windows), and let its installer replace Vatayana. Copy your files to another disk first.
