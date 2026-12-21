# Desktop Clock Preview

**Alpha · 0.8.0** — A floating, customizable local-time clock for keeping
track of time while gaming or working. The name is provisional.

Drag the clock anywhere on your desktop. Open the cyan tray icon to change
the face, colors, size, or padding. Use the Schedule tab to switch appearance
automatically throughout the day. Profiles can cross midnight, inherit
individual settings, and be previewed without changing the system clock.

[View the changelog](CHANGELOG.md) · [Read the 0.8.0 performance and compatibility review](docs/alpha.md)

The alpha reduces background wakeups and speeds up scheduling checks. It
also labels more controls for assistive technology. Evaluation has covered
virtual displays on Mint and Windows 11. Physical display and gaming
testing is still in progress.

## Windows packages

The alpha includes a private Windows 11 x64 setup wizard and a portable ZIP.
The installer adds Start menu access and optional desktop and login shortcuts.
The portable edition can keep your settings beside the clock. See the
[Windows guide](docs/windows.md) for setup, data storage and removal.
Public downloads are pending release review.

## Linux packages

The private 0.8.0 evaluation builds include a Debian package and a portable
archive with an optional user installer. See [installation and rollback](docs/linux.md)
and [test coverage](docs/engineering.md#m18--070--linux-packages). Choose a single
installation method. Public binaries are pending review.

## Try the preview from source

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

## Placement and optional gaming controls

Under **General**, choose a monitor and select **Move here**. The clock moves
near its top right. **Reset position** uses your main monitor. Lock position
prevents dragging while keeping these buttons available. Snap to screen edges
aligns the clock within 14 logical pixels when you release it. Lock and snap
are saved. The clock checks its position again when the screen layout changes.

Gaming Mode combines position lock, click-through and global shortcuts with
the usual always-on-top request. Switch it off to restore your previous choices.
You can also enable click-through or shortcuts separately. These session controls
start off each time. They are available on Windows and X11.

| When shortcuts are enabled | Action |
| --- | --- |
| Ctrl + Alt + Shift + C | Hide or show the clock |
| Ctrl + Alt + Shift + L | Lock, or unlock and show the clock, leaving Gaming Mode and click-through |

If registration fails, both shortcuts stay unavailable. Choose **Unlock and
show clock** in General or the tray. Without a tray, reopen the minimized
Settings window. Restarting clears click-through even if the clock was hidden.
No game integration is required. Test in windowed or borderless mode first.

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

## Plan a weekly schedule

Open **Schedule** and drag the marker to see your clock at another time.
Click **Now** to return to the current local time. The preview works even
when the schedule is off. Gray gaps use your usual appearance.

1. Click the timeline where you want a change to start, then **Add time slot**.
2. Choose a saved theme or built-in sample. Optionally give the slot a name.
   Choose Daily, Weekdays or Weekends, or click individual days. A Friday
   slot from 10 PM to 6 AM continues through Saturday morning.
3. Drag Start and End. The handles snap to quarter hours. Hold Ctrl while
   dragging a handle for fine adjustments. Use the arrow keys
   for one minute or Page Up and Page Down for 15 minutes. An earlier end
   means the next day. Slots can touch but enabled slots cannot overlap.
4. Save. The first enabled slot turns on **Use schedule** automatically.
   Use the checkboxes to turn individual slots on or off. Select a slot
   to edit or remove it. The colored banner reports the live look and next
   scheduled change, even while you preview a different date or time.

**Pause** restores your usual look for an hour or until local midnight. Click
**Resume** to end it early. Turn off **Use schedule** for an indefinite pause.
An amber banner indicates a pause. You can still preview the planned schedule.

Choose **Skip dates** to add or remove one-time exceptions. Each skipped date
uses your usual look from midnight to midnight, including any portion of an
overnight slot on that date. Select a date in Preview to check it. **Now**
returns to today's date and current time. Your computer clock is never changed.

Each slot stores a copy of the chosen appearance, including
size. Scheduled clocks and labels follow the main clock’s 12-hour or 24-hour
format. Outside a slot, the preview names the matching saved theme or built-in
look. An unmatched appearance is labeled Custom. After changing a theme, edit the slot and select the theme again to update
it. **Keep current** preserves the saved copy. **Individual settings** supports
partial changes that inherit the rest from your usual look. Existing profiles
retain those individual settings. Older daily slots continue to repeat every day until edited.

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
