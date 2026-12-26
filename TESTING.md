# Test report

Results count only for the build named here. Mark each line **passed**, **failed**, **simulated** (a stand-in was used) or **not yet**, and say what was seen.

- **Newest build (G):** see the next part.
- **Build C:** commit cf3ce58, 25 December 2026, SHA-256 `b424bb404be9f90b6ad53b8809efcdbf100ecaaaa00aaf3156b3c2c798ad2c25`. `check-system.sh`: 159 passed, 0 failed. What was seen on it is below.
- **Builds before it:** commit ad9c943 (B), commit 08afb2c (A). Results marked A or B were seen there, and not yet again on C. Everything ran in a slow, emulated virtual machine.
- **Before it:** the automatic tests, `tools/test-docker.sh`, and `tools/check-system.sh` on the unpacked system.

## Build G, 25 December 2026

Commit 218a2a4, SHA-256 `6df1be9539f63413e690b97fe2a39f40396f97d630b599081aaa4c04f1f1c430`. `check-system.sh`: 179 passed, 0 failed. New: Vatayana's own apps have the taskbar's world behind them.

- **Started from the ISO** with UEFI and Secure Boot: the desktop is complete and nothing crashed. Welcome, Network and the calculator opened with the new look. Welcome changed at once when the colours went from light to dark.
- **Without a virtual machine**, with KDE's own style: the other apps in light or dark, two of them in German, and Backup and Network inside Settings.
- Not done again for this build: `test-encryption.py`. It didn't finish where it was run, and the part it tests hasn't changed.

## Build F, 25 December 2026

Commit faa46ad, SHA-256 `1eb09c298d5863d6adfd7e06a688fefedd27656098ce983d448bc2cefee9f6ec`. `check-system.sh`: 177 passed, 0 failed. New: **Algebra** in the calculator.

- **Started from the ISO** with UEFI and Secure Boot: the desktop is complete and nothing crashed. Firefox's service started without being stopped halfway, as in build E. `snapd.seeded` still gave up waiting for it on so slow a machine.
- **Algebra** there: an equation typed with a symbol's key was solved, with its graph, and the groups of symbols change.
- `test-algebra.py` checks the rest without a screen: known answers, solutions put back into their equations, the example of every symbol in two ways to write numbers, odd and random input, and questions that take too long.

## Build E, 25 December 2026

Commit e9ab455, SHA-256 `b0d2a3549e7b90999e9c5b2379fe33f147824aed7cb9afab1f7f53a99bb7be7c`. `check-system.sh`: 176 passed, 0 failed. New: a faster start, clearer icons, and a ring around the Start button.

- **Faster start**: with the same changes on an installed, encrypted system, the sign-in screen began to load after 60 seconds instead of 76, counted from the end of the start-up file. That's one run each in a very slow virtual machine, so a real computer's numbers will be different. In that run Firefox's preparation also gave way to everything else. That was taken out again afterwards, because it then missed its time limit, and the time wasn't measured again. The start-up file went from 94 to 70 MB. Unlocking, signing in and the network worked, and no service failed.
- **Started from the ISO** with UEFI and Secure Boot: the desktop is complete, with the new ring and icons, and nothing crashed. `snapd.service` ran into Ubuntu's time limit of 90 seconds, so `snapd.seeded` failed. It started again by itself and Firefox was there. The machine was very busy with other tests then; build C did the same.
- **Pinning**, in the desktop of the build just before, which differs only in the setting for Firefox: **Pin to taskbar**, **Add to Desktop**, **Pin to Start** and **Unpin from Start** all work, and the icon on the desktop opens the app.
- **Updating** the installed system from a test address, with throwaway keys: an update signed by a stranger and a damaged one were refused, and nothing changed. A good one was installed, switched the unneeded helpers off and made the smaller start-up file by itself. **Going back** worked, the version wasn't installed again by itself, and `--again` brought it back.
- The battery's and Wi-Fi's new signs were only seen as drawings. This image itself wasn't installed: the build before it was, with encryption, all 44 steps.

## Build D, 25 December 2026

166 checks passed while it was built. The finished image was only started from the ISO: Secure Boot on, no crash, no failed service, the desktop complete. What's new was tried by copying the same files into an installed build C:

- Memory full: one message with the program's name, for a program started as Files is. When only a helper of a program is closed, no message. Pressing **Open again** wasn't checked with a closed window: Files was open already.
- An update adds this to an installed system, and leaves a line someone changed themselves alone.
- Disk nearly full before signing in: one message, and its button opens Disk Space. The message was put into plainer words afterwards, and those were only tested without a screen.
- After snapping a window, the others appear on the free side. A click puts one there, and typing still goes to the snapped window. On an auto-hiding taskbar and after locking: not yet.
- A word inside a Word document and a PDF is found from the Start menu. Files in OneDrive are left out.
- **E-mail links**: with Gmail chosen, a link opens a new message there. A file that a link tries to attach is dropped. Nobody was signed in to Gmail.
- A Windows program (Wine's Notepad) opened from Files with the screen at 125%: right size, sharp, also maximised. The first start took six minutes here, with "Getting ready" on screen.
- The font Aptos is shown as Carlito.
- Files lists an encrypted disk once. Before, it showed two technical parts of it as well.

## Build C, 25 December 2026

Seen on the finished image, with UEFI and Secure Boot, except where another build is named:

- Started from the ISO. No crash and no failed service.
- Installed with **Encrypt this computer** to an empty pretend disk: all 44 steps, about an hour here. It started alone, refused a wrong disk password in plain words, and took the right one. The encrypted disk passes on what's empty (`fstrim`).
- First sign-in, Welcome, Terminal with Ctrl+Alt+T, Search with Windows+R.
- Windows+Tab with **+** for a new desktop, the Task View button, and Ctrl+Windows+F4: the windows move to the desktop that's left.
- A program was made to crash: one message, and **Open again** works. **Details**, and a crash of the taskbar (back by itself, without a message), were seen on the build before, with the same files copied in.
- On that build too: a hard power cut (no damage), locking with Windows+L and unlocking, a pretend battery's icon, and Firefox without a data notice or sites chosen beforehand.
- The desktop stayed black for over 8 minutes on a very busy computer. With the cure it took 3 and a half minutes under the same load.
- `test-odd-input.py` and the ten tests of `test-encryption.py` passed inside it.
- Failed here, as expected: the updater refuses this network's own certificate. `snapd.seeded` gives up waiting on so slow a computer; the apps arrive anyway.

## 1. Starting and installing

| Test | Result |
|---|---|
| Start from the ISO through the normal menu (UEFI) | not yet |
| Start with Secure Boot on, also after installing | **passed** (A, C) |
| Try it without installing: stays awake, changes no disk | not yet |
| Install to an empty disk without internet, start without the ISO | **passed** (A, encrypted, Secure Boot) |
| Install with **Encrypt this computer**, unlock, restart. Also with a French or German keyboard, and beside a stand-in Windows | **partly passed** (A): installed, unlocked and restarted with an English keyboard. Beside a stand-in Windows: see part 2. Other keyboards: not yet |
| Divide the disk by hand with an encrypted `/` and no `/boot`: the installer says that it wouldn't start | not yet |
| Install to an external drive: internal disk unchanged, starts from the drive alone | not yet |
| Cancel the installer: disk unchanged | not yet |

## 2. Beside Windows

| Test | Result |
|---|---|
| Install beside a stand-in Windows, its files unchanged | **simulated** (the released 2.0, with less software to save time, UEFI, no Secure Boot): with **Encrypt this computer** and **Replace a partition**, once in empty space and once over an encrypted Vatayana that was cut off. The first try stopped because the test's own copy lacked files, the second went through all steps but the log's. `EFI/Microsoft` and the beginning of Windows' parts are unchanged. Ubuntu's start-up program replaces `EFI/Boot/bootx64.efi`, as Ubuntu always does |
| The same without `/var/log/syslog`, as builds before 2.0 were | **simulated**: "Installation Failed" at the end, but it starts, takes the disk password, refuses a wrong one, and the desktop is complete |
| Start each from the menu, and Restart into Windows | **simulated** (an installed system from before 2.0 with the start-up menu of 26 December copied in, UEFI, no Secure Boot, not encrypted; a stand-in for Windows' start-up program on a second disk): the menu shows both, starts Vatayana by itself after 10 seconds, and starts the stand-in when it's chosen. **Restart into Windows**: see the next line |
| Windows' PIN: what the computer's TPM has measured when Windows starts | **simulated** (a stand-in that reads the TPM). Through the old menu it differs from a direct start, with Secure Boot on. Through the new one it's the same, with Secure Boot on (start-up files only) and on an encrypted computer without Secure Boot, where **Restart into Windows** also gives the same |
| Secure Boot's list of unsafe files stays as it is, from the stick and beside Windows | **simulated**: the released 2.0 changed it from the stick alone. With the fix it doesn't |
| A disk locked with BitLocker, and a Windows that is only half shut down | not yet |
| **Files from Windows** beside a stand-in Windows: asks for the password, copies, leaves the drive unchanged | not yet |
| A real Windows | not yet: needs a real computer |

## 3. Signing in and safety

| Test | Result |
|---|---|
| Password at sign-in and on the lock screen, wrong password, Caps Lock | **partly passed** (A, C): right and wrong password at sign-in, right one on the lock screen. The rest: not yet |
| PIN, and the password when the PIN is refused | not yet |
| Locked after sleep | not yet |
| Firewall on, Vatayana's helpers ask for the administrator | not yet |

## 4. Updates and getting back

| Test | Result |
|---|---|
| A signed update installs, a wrongly signed one is refused | **passed** (A, to a test version made with a throwaway key). A file changed by hand was kept |
| Switched off in the middle of an update, then started again | **passed** (A): it started with half the files, and the next ordinary update finished the rest. All files matched the list |
| Undo, and the undone version stays away | **passed** (A), with the command and with **Go back** in Updates |
| Make a restore point and go back to it | not yet |
| Plug in an empty drive: asked once, backs up. Delete and change files, bring them back | not yet |
| Encryption: change the disk password, make a recovery key, start with each | **partly passed** (A, with the fixes of B): made a recovery key and started with it. Changing the password: not yet |
| Make a locked folder, lock and open it | not yet |

## 5. Languages

| Test | Result |
|---|---|
| Add Chinese typing on an English desktop, type in Firefox, LibreOffice and KWrite | **partly passed** (A): KWrite only |
| Windows+Space goes through every language, and the taskbar shows which | not yet |
| Install and remove Japanese, Korean and one with other letters | not yet |
| The desktop in each of the five languages | not yet |
| On-screen keyboard, also on the lock screen, while Chinese typing is on | not yet |

## 6. Every day

| Test | Result |
|---|---|
| Start menu, search, pinning, taskbar previews, the three layouts, dark mode | not yet |
| Screen at 100%, 125%, 150% and 200% | not yet |
| Battery icon, with a pretend battery | **passed** (between B and C) |
| Snip, copy text from the screen, record the screen | not yet |
| Open .iso, .url, Office, PDF, picture, sound and video files | not yet |
| New > Word, Excel and PowerPoint document, save and open again | not yet |
| Copy, move, undo, Recycle Bin, zip | not yet |
| Run a Windows program | not yet |
| Network app with and without internet | not yet |
| Phone let through the firewall | not yet |
| Print to a pretend printer | not yet |
| Calculator: from the Start menu and the keyboard's calculator key, no second one in the menu, currencies with and without internet | not yet |
| Sound, sleep and waking up | not yet |
| Power button and Ctrl+Alt+Del show the shutdown screen (KDE closes it if it can't be drawn within 3 seconds, which happened on a slow, busy virtual machine) | not yet |
| Install and remove an app in the App Store | not yet |
| Little memory and a nearly full disk | not yet |

## Earlier build, for comparison

On the build before this list (24 December 2026, UEFI, no Secure Boot): installed to a virtual USB drive with an internal disk beside it. The internal disk was the same to the last bit afterwards. The drive then started alone, on firmware that had never seen it, up to the desktop with a working Start menu.

## Only a real computer or account can show

Wi-Fi, touchpad, battery life, sleep, camera, screen brightness, Bluetooth, real printers, a real phone, a real Microsoft account, real Windows, and Microsoft Office on this computer.
