# Vatayana manual

How to install Vatayana, use it every day, and fix the common problems. In Vatayana, it's also in the Start menu: search for **Manual**.

## Installing it

1. Put the Vatayana file (.iso) on a USB stick of 8 GB or more, using [balenaEtcher](https://etcher.balena.io/) on any computer. This erases the stick.
2. Put the stick in the computer you want to use, and restart it. If it starts the old system instead, restart and press the key for the boot menu. It's usually F12, F9, F8 or Esc, and often shown for a moment on the screen. Then choose the USB stick.
3. Choose **Try or Install Vatayana**. You get a working desktop without changing anything on the computer, so check that the Wi-Fi, sound and touchpad work.
4. **Copy anything you want to keep to another disk first.** Then open **Install Vatayana** from the Welcome app.
5. Answer the questions. **Erase disk** replaces everything on that disk. To keep Windows, read **Windows and Vatayana together** below first. Tick **Encrypt this computer** on a laptop: see **Encryption** below.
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

1. Copy your important files to another disk. Changing the size of a disk's parts is usually fine, but not always. Make sure you know your Windows password too, not only the PIN.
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
- If Windows says that your PIN isn't available, sign in with your password. Then set the PIN up again: **Settings → Accounts → Sign-in options**. This can happen after installing, and when Secure Boot is switched on or off. Never clear the TPM for it: that deletes other keys as well.
- With two Windows on one disk, choose Windows in the menu. Windows then asks which of the two.

**If Windows' drive stays encrypted:**

- Make room with Windows' **Disk Management**, as above. Vatayana can't change the size of an encrypted drive. In the installer, never choose the part called **BitLocker**: that deletes Windows.
- Start Windows from Vatayana's menu, with **Restart into Windows**, or from the computer's own boot menu. If it asks for the recovery key each time you use Vatayana's menu, use one of the others.

**If the computer starts Windows without asking,** often after a big Windows update:

1. Open the computer's boot menu (F12, F9, F8 or Esc) and choose **ubuntu**: that's Vatayana. If it isn't there, choose the line with the name of the disk.
2. To make it stay, open **Welcome** in Vatayana, choose **Apps**, and press **Bring it back**. Or put **ubuntu** first in the computer's firmware settings.
3. On an Acer, press F2 while it starts. Under **Main**, turn on **F12 Boot Menu**. Some Acers only keep **ubuntu** after you've set a supervisor password, and then chosen `EFI/ubuntu/shimx64.efi` under **Security → Select an UEFI file as trusted**.

**If the installer doesn't show the computer's disk:**

- The computer may hide it with Intel RST, also called RAID or Optane. Don't just switch it to AHCI: Windows then often doesn't start any more. Save the recovery key, and read [what Ubuntu says about RST](https://documentation.ubuntu.com/desktop/en/latest/reference/intel-rst-during-ubuntu-installation/) first.
- If the firmware settings say **VMD**, leave it on. Vatayana can use disks behind it.

## Where is it?

What you know from Windows, and where to find it here. **Welcome → Where is it?** has a longer list with buttons and a search.

| In Windows | Here |
|---|---|
| Control Panel | **Settings** (Windows+I) |
| Task Manager | **Task Manager** (Ctrl+Shift+Esc, or right-click Start) |
| File Explorer, This PC | **Files** (Windows+E) |
| C: and D: | There are no drive letters. Other disks and USB sticks are on the left in **Files** |
| Recycle Bin | On the desktop, and on the left in **Files** |
| Add or remove programs | **App Store**, under **Installed** |
| Windows Update | **Updates** |
| Windows Security | **Welcome → Safety** |
| Device Manager | **Drivers**. What's inside the computer is in **System Information** |
| Disk Management | **Disks** |
| Disk Cleanup | **Disk Space** |
| System Restore | **Restore Points** |
| Notepad | **Text Editor** |
| Paint | **Paint** |
| Print Screen | The same key |
| Ctrl+Alt+Del | The same keys: restart, shut down or sign out there |
| Command Prompt, PowerShell | **Terminal**, with other commands than Windows |

## How do I...?

| To | Do this |
|---|---|
| Sign a PDF | Double-click it, and it opens in Firefox. Press **Add signature** at the top, draw or type your name, put it in its place, and save the file |
| Scan a page | Switch the scanner on, open **Scanner**, press **Scan**, and save it as a PDF or a picture |
| Use a projector or a second screen | Connect it, press Windows+P, and choose |
| Connect Bluetooth headphones | Hold the headphones' button until their light blinks. Then click the Bluetooth sign on the taskbar, and add them as a new device |
| Change the time zone | Right-click the clock on the taskbar, open the settings for date and time, and choose the time zone |
| Lend the laptop to someone | Open **Settings → Users**, and add a user of the type **Standard**. Then sign out. They get a desktop of their own, and can't open your files or change the system |
| Make a new desktop | Press Windows+Tab, and click the plus sign at the top. Windows+Ctrl+Left and Right go from one to the next |

## The desktop

- **Start menu:** press the Windows key, and type to search for apps, settings and files.
- **Pin an app:** right-click it in the Start menu.
- **Right-click Start** for Task Manager, Settings, Files and a few more.
- **Snap windows side by side:** drag one to the edge of the screen, or press Windows+Left or Windows+Right. The free side then shows your other windows: click one to put it there.
- **Three fingers on a touchpad:** swipe up to see all windows, and down to go back or show the desktop.
- **More than one desktop:** press the button beside Start, or Windows+Tab, and then **+** at the top. Three fingers left or right go from one desktop to the next, and they're still there after a restart.
- **Take a picture of the screen:** press Print Screen and drag a box. It's ready to paste, and also saved in **Pictures → Screenshots**. The same app, **Snipping Tool**, records the screen. Recordings are saved in **Videos → Screencasts** as WebM. If a program such as PowerPoint wants MP4, choose it in Snipping Tool's settings, under **Video Saving**.
- **Write a quick note:** open **Text Editor**.
- **Calculate:** open **Calculator**, or press the keyboard's calculator key. The button at the top left leads to scientific sums, graphs, programmer's numbers, dates, units and currencies. In **Standard**, each step is worked out right away, as in Windows, so 2 + 3 × 4 gives 20. In **Scientific**, × goes before +, and it gives 14. **Graphing** draws curves, equations, areas and points, with sliders for letters such as a, and tables with a curve through their points. **3D graphing** draws curves in space and surfaces: drag to turn them, and choose **Details** to see more about the chosen line. **Algebra** solves equations and works with derivatives, integrals, matrices, statistics, sets and more, without the internet: point at a symbol to see an example, and choose **Show steps** to see how an answer comes about. With `a := 5` or `f(x) := x² + 1` it keeps a value or a function, and the Up key brings earlier questions back. Questions in plain words work too, such as “area between x² and x + 2”, and so does LaTeX. **Algebra** also knows units and constants, such as `60 mph in km/h`, sequences, statistical tests, triangles and other shapes, chemical equations, loans and dates: the keys under **More** show how. Exchange rates come from the European Central Bank, only when you open **Currency**.
- **Type without a keyboard:** open **On-Screen Keyboard**. It works with a mouse or a touchscreen, and there's a button for it on the sign-in and lock screens too.
- **Type in Chinese, Japanese or another language:** see **Languages** below.
- **Change the look:** open **Welcome** and choose **Look**. There are three layouts, light and dark, and eight colours. With two screens or more, **Taskbar on every screen** is there too.
- **Stop or allow moving water, animations and see-through menus:** open **Settings → Appearance & Style → Graphics effects**. The water keeps still on battery, unless you choose otherwise there.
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
| Windows+S, or Windows+Q | Search |
| Windows+L | Lock the screen |
| Windows+D | Show the desktop |
| Windows+Up, Down, Left or Right | Snap the window, make it big, or put it away |
| Windows+Ctrl+D | New desktop |
| Windows+Ctrl+Left, or Right | Next desktop |
| Windows+Ctrl+F4 | Close this desktop. Its windows go to the one beside it |
| Windows+Home | Put away all other windows, and bring them back |
| Windows+A | Quick settings behind the small arrow: screens, printers, USB drives and more |
| Windows+N | Notifications |
| Windows+X | What a right-click on Start shows |
| Windows+T | To the taskbar. The arrows go on from there |
| Windows+Plus, or Minus | Magnifier. Windows+Esc ends it |
| Windows+U | Accessibility |
| Windows+Pause | About this computer |
| Windows+V | Things you copied earlier |
| Print Screen, or Windows+Shift+S | Picture of part of the screen |
| Windows+Shift+R | Record part of the screen; the same keys stop it |
| Windows+Shift+T | Copy text out of a picture or video. Tables stay tables, and QR codes are read too |
| Windows+. | Emoji |
| Windows+Space | Next language to type in |
| Windows+Ctrl+O | On-screen keyboard |
| Ctrl+Shift+Esc | See what's running, and close what's stuck |

## Files

- **Files** is where your documents, pictures and downloads are. Your own folders are under **Home**.
- **USB sticks** appear on the left when you plug them in. Press the eject button beside the name before you pull one out. When a copy says it's finished, the last bit may still be on its way.
- **Deleted files** go to the Recycle Bin. Right-click a file there to put it back.
- **OneDrive:** open **OneDrive in Files** from the Start menu and sign in. You get a OneDrive folder that any app can use. The same app says whether all your changes have been sent, and how much room is used.

### Your files from Windows

- If Windows is on this computer, or you've plugged in its disk, open **Files from Windows** from the Start menu. It copies the documents, pictures, music, videos, desktop, downloads and bookmarks of the person you choose. The Windows drive is only read, and nothing you have here is replaced. If there's already another file of the same name, both stay. You see what's in each folder and how big it is, and tick what you want.
- Files that OneDrive looks after can't be opened from here. Get them with **OneDrive in Files**.
- A drive locked with BitLocker or device encryption can't be read. Switch that off in Windows first, or copy your files to a USB drive there.
- **Bookmarks** arrive as a file in Documents. In Firefox, press Ctrl+Shift+O, then **Import and Backup**, and **Import Bookmarks from HTML**. Passwords aren't copied: sign in to your browser's account, or type them again.

### Other computers in your home

- The firewall lets printers on the same network be found.
- Windows computers appear under **Network** in Files once you've told Vatayana that this is your own network. Until then, every network counts as public, and the firewall keeps them out and doesn't tell them this computer's name. Open **Network**, then **Firewall**, and press **It's my home**. There you also see what was kept out, and can let it in at home. To open a shared folder, press Ctrl+L in **Files** and type `smb://` and the other computer's address, like `smb://192.168.1.20`. In Windows, `ipconfig` in the Command Prompt shows it as the IPv4 address.

## Getting apps

- **App Store:** search for the app you want, then press Install. Start here. Spotify, Zoom, VLC and thousands more are in it. It shows the apps from Flathub (Flatpak) and Snap. In **Welcome → Apps** you can choose only one of them. For just once, right-click the App Store's icon.
- **Windows programs (.exe and .msi):** double-click the file. Many work, but not all. Games with anti-cheat, and programs that need their own drivers, usually don't. If there's a version made for this system, Vatayana offers that first.
- **Files for Linux:** a website may offer several. Look in the App Store first: apps from there update themselves. If you need a file, take the one that ends in **.deb**. Double-click it, and the App Store installs it. A file that ends in **.AppImage** isn't installed: double-click it, and the app runs. Only open files from websites you trust.
- **Remove an app** in the App Store, under **Installed**. Windows programs are removed in **Welcome → Apps**, next to **Windows programs**.

## Word, Excel and PowerPoint

Open **Welcome** and choose **Office** to compare the choices.

- **LibreOffice** is already installed. It opens and saves Office files, without the internet.
- **Word**, **Excel**, **PowerPoint** and **Outlook** in the Start menu open Microsoft's own web versions. You need the internet and a Microsoft account. They only show if you ticked **Windows and Office** while installing. To show or hide them later, open **Welcome → Office**.
- Click an e-mail address and a new message starts, in Thunderbird if it's installed. To use Outlook or Gmail instead, open **E-mail links** from the Start menu.
- If a program closes by itself, a message says so. If the memory was full, close tabs and programs you don't need before you open it again.
- **Office on this computer** sets up the full desktop Office inside a hidden Windows. It needs your own Windows 11 Pro and Microsoft 365 licences, and a fairly strong computer. Only an administrator's account can set it up. Once that's done, you can put other programs you've installed in that Windows on the Start menu too, and choose how much memory it gets.

## Signing in

- **PIN:** open **Sign-in options**. The PIN works for signing in and unlocking. Changing the system still needs your password.
- **Fingerprint:** if the computer has a reader that works on Linux, add a finger there too. On the lock screen, just touch the reader. If it doesn't react, press a key first. On the sign-in screen, press Enter without typing anything, then touch the reader.
- **Your password always works**, also after too many wrong PINs.

### If you've forgotten your password

You can set a new one while the computer starts. This part is partly in English.

1. Switch on, and keep tapping F4 (or hold Shift) until a menu appears. Choose the line that starts with **Advanced options**, and then the first line with **recovery mode**. An encrypted disk then asks for its own password.
2. In the next menu, choose **vatayana-password**. Say yes to writing on the disk, and choose your name.
3. Type the new password twice, using only letters without accents, and digits. Then let the computer restart.

- **Your files stay as they are.** A PIN or a finger still works too. If someone else may know the PIN, change it in **Sign-in options**.
- **Passwords that KDE saved still need the old password.** If you don't remember it, they're lost. To stop the question for it, open **Files**, press Ctrl+H, and delete the folder `.local/share/kwalletd` in your own folder. Then restart.
- **Anyone who has the computer in their hands can do this too**, or read the disk in other ways. Only encrypting the disk prevents that: see **Encryption** below.

## On a laptop

- **Closing the lid** puts it to sleep, plugged in or not. With another screen connected, it stays on. To wake it, you need your PIN, finger or password.
- **When the battery runs low,** there's a message at 10%. At 5% a second one counts down a minute, and then the laptop sleeps. That keeps your work only for a few hours, because sleeping uses a little power too. So save it, and plug in soon.
- **To see how full the battery is** all the time, right-click the battery on the taskbar and choose **Show Battery Percentage on Icon When Not Fully Charged**.
- **To stop charging at 80%,** which is kinder to the battery, open **Settings → Power Management → Configure Advanced Settings** and look for **Charge Limit**. It's only there if this system can do it with your laptop. With an Acer it can't yet: Acer's own app in Windows can.
- **Online through a phone?** Open **Updates**, and press **Switch on** beside **Online through a phone, or with a data limit?** Then nothing is downloaded by itself on that connection. Many Android phones are recognised without it, but iPhones aren't.

## Your phone

Your phone and this computer can work together through **KDE Connect**, a free app without an account.

1. Install **KDE Connect** on the phone, from Google Play or Apple's App Store.
2. Connect the phone to the same Wi-Fi as this computer.
3. Here, open **Welcome** and press **Connect** beside **Connect your phone**. The first time, it asks whether this is your own network, and for your password, to let phones through the firewall.
4. Choose the phone in the list and ask it to pair. Accept on the phone, if both show the same code.

- **With Android:** see and answer notifications and text messages here, send files both ways, share what you copied, use the phone as a touchpad, and pause the music when it rings.
- **With an iPhone:** send files, photos and what you copied, and use it as a touchpad. It only works while KDE Connect is open on the iPhone. Apple doesn't let it pass on notifications or messages.
- **Only at home.** On every other network, the firewall keeps phones out, and Wi-Fi in cafés, hotels and universities usually keeps devices apart as well. Never accept a phone you don't know.
- **If the phone isn't found,** check that it isn't using mobile data, a VPN or the Wi-Fi for guests. In **Network**, under **Firewall**, this network must be set to home.

## Updates

Vatayana updates itself:

- **Security fixes** install every day.
- **Apps** from the App Store update every day.
- **Vatayana's own parts** (the Start menu, looks and apps like this one) are checked every day.

They wait while a laptop runs on its battery, or while the connection has a data limit, such as a phone's. **Updates** then says so. After a week they install on the battery too, if it's at least 40% full. With a data limit, they wait for a month at most.

Other fixes for the system wait for you. Once a week, a message says so if there are any. Press **Open Updates** in it, and then **Update now**.

To get everything right away, open **Updates** from the Start menu and press **Update now**. If it asks for a restart afterwards, save your work and restart when it suits you. **Update history**, further down there, shows what was updated and when.

This version of Vatayana gets security fixes until **April 2029**. It doesn't offer to move to the next Ubuntu by itself, because that could break it.

## Keeping your things safe

- **Restore Points** holds copies of the *system*, to go back to if a change goes wrong. If the disk has 100 GB or more and plenty of room, Vatayana saves one every week and keeps the last two. If the disk fills up, it takes them away again. Make one yourself before any big change. They don't cover your own files.
- **Your own files** need a backup too. Plug in an external drive of 64 GB or more, and Vatayana asks once whether to use it. Later, open **Backup** from the Start menu. From then on, your files are copied whenever that drive is plugged in, at most once a day. Older versions are kept, and what else is on the drive stays. Hidden files, OneDrive and apps' own data aren't copied.
- **To get files back,** open **Backup** with the drive plugged in, and press **Get files back**. That works on another computer with Vatayana too. Search for its name, or look through the folders of an earlier day. Pick a version, look at it, and press **Bring it back**.
- The backup itself isn't encrypted. Keep the drive somewhere safe, and not always plugged in.
- Get apps from the App Store. Be careful with anything else that asks for your password.

### Encryption

An encrypted computer asks for a **disk password** at every start. Without it, nobody can read what's on the disk, not even in another computer. It doesn't protect the computer while it's on.

- **It's switched on while installing:** tick **Encrypt this computer**. Vatayana can't encrypt a computer that's already in use. To do it later, back up your files, install again with the box ticked, and get your files back.
- **Nobody can help if the disk password is lost.** So open **Encryption** from the Start menu after installing, and make a **recovery key**: 48 digits that open the disk too. Write them down, print them or save them to a USB drive, and don't keep them with the computer. A new recovery key replaces the old one.
- **To change the disk password,** open **Encryption** too. It isn't the password you sign in with.
- At the start-up question, the keyboard has the layout you chose while installing. Use only letters without accents, digits and signs.
- **If you divide the disk by hand,** make a separate partition of 4 GB for `/boot`, as ext4 and not encrypted, and only then an encrypted one for `/`. The other ways of installing do that by themselves. The start-up files on `/boot` can be read, but nothing of yours is there.
- **To encrypt only some files,** open **Encryption** and make a **locked folder**. It opens with a password of its own.

## When something goes wrong

| Problem | Try this |
|---|---|
| **The internet doesn't work** | Open **Network**. It says what's wrong and how to fix it. To find out what makes it slow, open **Measure the connection** there. **Share this Wi-Fi** shows its password, and a code for a phone's camera. |
| **An app is stuck** | Press Ctrl+Shift+Esc, click the app, then **Quit Application**. |
| **The desktop or taskbar is gone** | Wait a minute. If it doesn't come back, press Ctrl+Alt+Delete, sign out and sign in again. If it's still gone, press Windows+R, open **Welcome to Vatayana**, choose **Look** and click your layout. That builds a new taskbar. |
| **Everything is frozen** | Wait a minute. Then hold the power button for ten seconds, and start again. What you had saved is still there. |
| **An app closed by itself** | The memory may have been full. Use fewer apps or browser tabs at the same time. |
| **The disk is almost full** | Open **Disk Space** to see what takes the room. Empty the Recycle Bin, and remove apps you don't use. |
| **The screen is black or garbled with the USB stick** | Start from it again and choose **Vatayana (safe graphics)**. |
| **The Wi-Fi of a café or hotel doesn't work** | It may want you to sign in on a page first. Press the button in the message about it, or open **Network** and press **Open the sign-in page**. |
| **No Wi-Fi at all** | Connect a cable, or share your phone's internet over USB. Then open **Drivers** from the Start menu, and install what it suggests. |
| **The computer is slow** | In **Settings**, search for **Animations** and make them faster. Then search for **Desktop Effects** and switch off **Blur**. With less than 5 GB of memory, both are done by themselves. Use fewer browser tabs at the same time. If the computer still has a hard disk, an SSD in its place helps the most. |
| **An NVIDIA graphics card is slow** | Open **Drivers** from the Start menu, and choose the recommended NVIDIA driver. |
| **Some letters type numbers** | On a small laptop, they double as a number pad. Press Num Lock, often together with Fn. To keep it off, open **Settings → Keyboard → NumLock on startup** and choose **Turn off**. |
| **A special key on a laptop does nothing** | Try it together with Fn first. If that doesn't help, open **Settings → Keyboard → Teach a key**, press the key when it says so, and choose what it should do. If nothing arrives from the key, it says that too, and what else to try. |
| **No sound** | Click the speaker on the taskbar and choose another output. |
| **The printer isn't found** | Switch it on and connect it to the same Wi-Fi. Then open **Settings**, search for **Printers**, and press **Add Printer**. |
| **An update broke something** | Open **Restore Points** and go back to one from before. If Vatayana's own parts are the problem, open **Updates** and press **Go back**. That version won't come back by itself, but the next one will be installed as usual. To get it back after all, open **Updates** again and press **Install**. |
| **It doesn't start, or the screen stays black** | See below. |

### If it doesn't start any more

Try these one after the other:

1. **Start again.** Hold the power button for ten seconds, then switch on. After a power cut, checking the disk can take some minutes.
2. **Use the version from before the last update.** Switch on, and keep tapping F4 (or hold Shift) until a menu appears. Choose the line that starts with **Advanced options**, and then the second version number, without "recovery mode". If that works, use it until an update puts things right.
3. **Start with simple graphics.** In the same menu, choose a line with **recovery mode**, and then **resume**. If you get the desktop, open **Drivers** from the Start menu and choose another graphics driver.
4. **Go back to a restore point.** Start from the USB stick, open **Restore Points**, choose this computer's disk, and then a point. An encrypted disk asks for its password.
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
