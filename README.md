# Desktop Clock Preview

**Pre-alpha · 0.1.2** — A floating, customizable local-time clock for keeping
track of time while gaming or working. The name is provisional.

Drag the clock anywhere on your desktop. Open the cyan tray icon to change
the face, colors, size, or padding. Use the Schedule tab to switch appearance
automatically throughout the day. Profiles can cross midnight, inherit
individual settings, and be previewed without changing the system clock.

## Try the preview

Download the source using **Code → Download ZIP** and extract it first.

**Linux Mint 22.2, X11** is the tested desktop. Run the following in the
extracted directory with Python 3.12 and venv support.

```sh
python3 install.py
```

Open **Desktop Clock Preview** from the application menu. The installer
uses pip and a private environment. The optional wmctrl utility enables
workspace requests. To uninstall, run `python3 install.py uninstall`.
Preferences remain in the desktop-clock-dev directory under your XDG
configuration directory.

**Windows 11 x64** is experimental. Install 64-bit Python 3.12 with the
Windows launcher and double-click `Start-Preview.cmd`. It sets up a local
environment and checks the pinned dependencies through pip. Native
Windows testing is pending. Use the tray menu to quit before removing the
extracted directory. The Linux installer is specific to Linux.

## Controls and limits

- Left-click the tray icon for Settings. Right-click to show, hide, reposition
  or quit. If no tray is available, minimize the Settings window to retain control.
- Choose among five display styles, 12/24-hour time and optional seconds.
  The preview saves preferences locally. The clock runs without an account.
- Use the timeline to set a start and end. The end minute is excluded.
  Enabled profiles cannot overlap. Schedule changes affect appearance only.
- Always-on-top behavior depends on your game and desktop. Exclusive fullscreen
  visibility, native Wayland behavior and additional distributions need testing.

## Development

Run `python3 -m venv .venv`, then
`.venv/bin/python -m pip install -r requirements.txt` on Linux.
Launch with `QT_QPA_PLATFORM=xcb .venv/bin/python clock.py`.
Use `QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v`
for the regression suite. On Windows use
`.venv-win\Scripts\python.exe -m unittest discover -s tests -v`.

Please report issues with the operating system, desktop session, display
scaling, steps to reproduce, and expected and actual behavior. Remove
private information from screenshots and logs. Planned work includes
Windows validation, themes, more fonts and backgrounds, and weekly scheduling.

## Source and permissions

GitHub downloads are free. See [preview terms](LICENSE) for use, private
modification and commercial resale restrictions. Python, PySide6 and
Shiboken are obtained separately under their respective licenses. This
source release includes no third-party binaries or fonts.
