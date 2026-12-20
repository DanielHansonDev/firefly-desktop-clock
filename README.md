# Desktop Clock Preview

**Pre-alpha · 0.3.0** — A floating, customizable local-time clock for keeping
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
environment and checks the pinned dependencies through pip. A bundled build passed a Windows 11 VM check. The Python setup path and
physical gaming hardware still need testing. Use the tray menu to quit before removing the
extracted directory. The Linux installer is specific to Linux.

## Controls and limits

- Left-click the tray icon for Settings. Right-click to show, hide, reposition
  or quit. If no tray is available, minimize the Settings window to retain control.
- Choose among five built-in styles or an installed font, 12/24-hour time and optional seconds.
  The preview saves preferences locally. The clock runs without an account.
- Use the timeline to set a start and end. The end minute is excluded.
  Enabled profiles cannot overlap. Schedule changes affect appearance only.
- Always-on-top behavior depends on your game and desktop. Exclusive fullscreen
  visibility, native Wayland behavior and additional distributions need testing.

## Customize the clock

In Appearance, click a clock sample to pick Arcade, Midnight, Parchment, Pine, Afterglow or Overlay.
A preset replaces the visual styling immediately and keeps size, padding,
time format and seconds. Use Undo to reverse the most recent appearance change while Settings is open.
Choose Customize for detailed controls, then Installed font to reveal family, weight
and italic controls. A missing font may be substituted by the system.

Select a color circle or use Hex… to pick a custom #RRGGBB color. Choose
Solid, Gradient or Transparent under Background. Opacity affects the fill.
The border uses the text color. The contrast hint compares lightness only.
For a transparent clock, check the real desktop and try Outline for legibility.
The pinned preview shows the base style. Scheduled overrides take precedence
on the floating clock. New background and effect settings are inherited.

## Save and share themes

1. Open **Appearance → Customize** and choose **Save as theme**. You can also
   open **My themes → Save current look**. Give the look a unique name.
2. Click any saved card to restore its size, padding, time format, seconds and
   styling. Use **Undo** to return to the previous appearance. **Built-in**
   always contains the six original presets.
3. Select **•••** on a saved card to rename, duplicate, export or delete it.
   To update a theme, adjust the clock first, then choose **Replace with
   current look** on the card you want to change.
4. Send the exported **.clocktheme** file. The recipient can choose **My
   themes → Import theme** and confirm a name. Try [Aurora](examples/Aurora.clocktheme).
   Import adds a card without changing the clock. Click the card to apply it.

Themes capture your base appearance. Scheduled changes, position, login settings
and font files stay on the original computer. A missing font may look different.
Deleting a theme leaves the current clock appearance alone. Restore defaults
keeps the collection. If the app reports a damaged themes.json, back up the
file before moving it aside with the preview closed.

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
Windows validation, more fonts and backgrounds, and weekly scheduling.

## Source and permissions

GitHub downloads are free. See [preview terms](LICENSE) for use, private
modification and commercial resale restrictions. Python, PySide6 and
Shiboken are obtained separately under their respective licenses. This
source release includes no third-party binaries or fonts.
