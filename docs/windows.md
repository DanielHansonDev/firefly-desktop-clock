# Desktop Clock Preview for Windows

Private, unsigned x64 test build for Windows 11. Both editions include
Python and Qt. No separate Python installation is required.

## Setup

Quit any preview from its tray icon. Run the Setup executable. Choose the
optional desktop shortcut and Launch at login if you want them. Setup uses
your Windows account and adds Desktop Clock Preview to Start. Open General
in Settings to change login startup later.

Quit before upgrading or uninstalling. Run the newer setup to upgrade.
Remove Desktop Clock Preview in Windows Settings under Installed apps.
Your clock settings and themes remain in your profile for reinstallation.
To roll back, quit, uninstall and run the previous trusted preview.

## Portable

Extract the whole ZIP to a writable folder. Start Desktop Clock.exe.
Keep the runtime folder next to it. With portable.ini present, settings
and themes live in Data beside the executable. Quit before moving the
folder or replacing files. Keep your Data folder when updating.

To use your Windows profile instead, rename portable.ini before starting.
This switches storage locations without copying settings. To remove the
portable copy, quit, back up Data and delete the extracted folder.
The portable clock does not add shortcuts or a login entry.

## Troubleshooting

Only one preview can run at once. Check the tray, including hidden icons.
Use Unlock and show clock to recover control. If setup says the clock is
running, quit the installed preview and close any other setup windows.
Exclusive fullscreen games, physical multi-monitor layouts and scaling
still need hardware testing. Do not disable security controls for this build.
