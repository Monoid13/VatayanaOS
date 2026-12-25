# Test report

Results count only for the build named here. Mark each line **passed**, **failed**, **simulated** (a stand-in was used) or **not yet**, and say what was seen.

- **Build to test:** not built yet. Write down the commit and the ISO's SHA-256 here.
- **Before it:** the automatic tests, `tools/test-docker.sh`, and `tools/check-system.sh` on the unpacked system.

## 1. Starting and installing

| Test | Result |
|---|---|
| Start from the ISO through the normal menu (UEFI) | not yet |
| Start with Secure Boot on, also after installing | not yet |
| Try it without installing: stays awake, changes no disk | not yet |
| Install to an empty disk without internet, start without the ISO | not yet |
| Install with **Encrypt this computer**, unlock, restart. Also with a French or German keyboard, and beside a stand-in Windows | not yet |
| Divide the disk by hand with an encrypted `/` and no `/boot`: the installer says that it wouldn't start | not yet |
| Install to an external drive: internal disk unchanged, starts from the drive alone | not yet |
| Cancel the installer: disk unchanged | not yet |

## 2. Beside Windows

| Test | Result |
|---|---|
| Install beside a stand-in Windows, its files unchanged | not yet |
| Start each from the menu, and Restart into Windows | not yet |
| A disk locked with BitLocker, and a Windows that is only half shut down | not yet |
| **Files from Windows** beside a stand-in Windows: asks for the password, copies, leaves the drive unchanged | not yet |
| A real Windows | not yet: needs a real computer |

## 3. Signing in and safety

| Test | Result |
|---|---|
| Password at sign-in and on the lock screen, wrong password, Caps Lock | not yet |
| PIN, and the password when the PIN is refused | not yet |
| Locked after sleep | not yet |
| Firewall on, Vatayana's helpers ask for the administrator | not yet |

## 4. Updates and getting back

| Test | Result |
|---|---|
| A signed update installs, a wrongly signed one is refused | not yet |
| Switched off in the middle of an update, then started again | not yet |
| Undo, and the undone version stays away | not yet |
| Make a restore point and go back to it | not yet |
| Plug in an empty drive: asked once, backs up. Delete and change files, bring them back | not yet |
| Encryption: change the disk password, make a recovery key, start with each | not yet |
| Make a locked folder, lock and open it | not yet |

## 5. Languages

| Test | Result |
|---|---|
| Add Chinese typing on an English desktop, type in Firefox, LibreOffice and KWrite | not yet |
| Windows+Space goes through every language, and the taskbar shows which | not yet |
| Install and remove Japanese, Korean and one with other letters | not yet |
| The desktop in each of the five languages | not yet |
| On-screen keyboard, also on the lock screen, while Chinese typing is on | not yet |

## 6. Every day

| Test | Result |
|---|---|
| Start menu, search, pinning, taskbar previews, the three layouts, dark mode | not yet |
| Screen at 100%, 125%, 150% and 200% | not yet |
| Battery icon, with a pretend battery | not yet |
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
