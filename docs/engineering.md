# Engineering baseline and verification

This independent repository starts with the runtime and tests of the
personal 1.0.0 release (commit d8aa06d). Its guides were preserved separately
in the original repository at b0b6a1b. The preview has its own Git history,
virtual environment, runtime lock, XDG paths, launcher and startup entry.
No settings migration runs automatically.

## Architecture and next portability work

| Boundary | Current implementation | Next step |
| --- | --- | --- |
| Product identity | identity.py defines the temporary name, version and storage identifier. | Keep storage identifiers stable across cosmetic renames or provide explicit migration. |
| Clock and rendering | clock.py coordinates the Qt event loop. clock_display.py and display_styles.py render the live clock and previews. | Keep wall-clock evaluation and rendering shared. Measure repaint cost and font fallback. |
| Persistence | configuration.py validates version 1 JSON and uses QSaveFile. | Test schema migrations and retain old profiles. |
| Schedule | scheduler.py contains daily interval and inheritance rules. schedule_window.py and time_range.py expose them to the user. | Keep evaluation independent of the desktop. Extend preview and validation together. |
| UI | settings_window.py, settings_widgets.py, choice_controls.py and system_tray.py | Separate platform capabilities from user choices. Provide a fallback for missing trays. |
| Placement | window_manager.py uses Qt logical coordinates and wmctrl. | Isolate X11 workspace requests. Evaluate native Windows and Wayland behavior independently. |
| Packaging | desktop_integration.py and install.py use XDG, fcntl, /proc, Linux process descriptors and the XCB launcher. | Separate platform-specific installers and startup providers before testing Windows. |

Preference files contain version, appearance, position and schedule. A null
position uses the primary-screen default. Profiles use local minutes 0–1439,
inclusive start and exclusive end. A smaller end wraps midnight. Equal times
and overlapping enabled profiles are invalid. Null overrides inherit base
values. A malformed schedule falls back to disabled. Release tests should
use temporary configuration directories for destructive settings scenarios.

## Quality gates

Run from the checkout with the development environment set up.

```sh
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m pip check
.venv/bin/python clock.py --version
git diff --check
```

Exercise the normal launcher, real tray controls, a duplicate launch, saved
placement, every style, hidden and visible states, schedule boundaries,
resume and clean exit. Check the personal edition remains independent.
For each claimed OS record build, desktop, scaling, monitor arrangement,
game and mode where applicable. Distinguish physical and simulated tests.
Before release, exercise a fresh install, upgrade, failed upgrade, uninstall,
reinstall, startup toggle and actual login. Record CPU and memory with
duration and options. Keep a recoverable commit and milestone tag.

## M9 results

All 14 automatic tests passed, including independent settings and startup
paths. Dependency checks passed. On X11 a temporary package installed,
passed desktop-file validation, reported 0.1.0 and mapped its own preview
window. A duplicate preview launch was rejected. The preview exited cleanly
on SIGINT and uninstalled. The personal lock and preferences matched their
pre-test contents. No Windows, Wayland, other distribution, gaming or
login-cycle test was performed for M9. See the README for owner acceptance.

## M10 · 0.1.1

The Qt desktop service in `platform_services.py` handles tray availability
and the instance lock. It uses local application data when Qt has no runtime
path. Linux selects `linux_desktop.py` for XDG login integration and the
delayed X11 workspace request. Only the xcb backend with wmctrl available
issues that command. Placement and scheduled resize recovery remain shared.
A missing tray opens Settings with a Quit button and minimizes on close.

All 17 tests passed, including simulated generic platform selection, missing
wmctrl, and no-tray controls. The temporary Linux installation passed desktop
entry validation, X11 launch, sticky, above and skip-taskbar checks, duplicate
rejection, clean exit and uninstall. Personal settings and lock were preserved.
The Linux installer remains platform-specific. Windows and Wayland require
native testing before compatibility claims. The next gate is Windows feasibility.

## M11 · 0.1.2 Windows feasibility

Use Start-Preview.cmd with Python 3.12 x64 for a source launch. The Windows
adapter uses Qt's local data directory for the instance lock. The Qt
Windows backend handles the clock, placement and tray. Native login
integration, signing and standalone Windows packaging are still pending.

The Windows embedded Python 3.12.10 x64 runtime with the pinned Windows
wheels passed 14 tests under Wine, with four Linux-specific skips. A separate
Windows Qt smoke test exercised visible rendering, Settings, hide/show and
a saved live size change. Linux passed all 18 tests. Native Windows 11
validation remains open. Check launch, duplicate rejection, tray actions,
restart, focus, monitors with different DPI, and game modes on real hardware.

## M12 · 0.2.0 appearance and native guest checks

The frozen Appearance data class holds the base style. Old JSON files default
missing fields, and validation rejects unknown effects, out-of-range integers
and malformed colors. Profiles still override only their original fields.
ClockDisplay draws both previews and the overlay. Effects fit within the
existing window footprint. Glow caches one reduced-resolution image keyed by
time, appearance and dimensions, then paints the sharp face over it.

### Reproduce Windows checks

Use a disposable Windows desktop session with no preview running. From the
source root after dependency installation run the following in cmd.exe.

    .venv-win\Scripts\python.exe -m unittest discover -s tests
    .venv-win\Scripts\python.exe tests\windows_smoke.py
    .venv-win\Scripts\python.exe tests\windows_smoke.py

Run twice to check lock release. This script uses a temporary preference
file and the normal preview lock. It requires a visible interactive desktop
with a tray and Python assertions enabled. Quit any preview before testing.

### Evidence and limits

KVM guest, Atlas-customized Windows 11 x64 build 26200.9711, 100% scale,
embedded Python 3.12.10 and Qt 6.8.3 on read-only test media.

- M11 passed 14 applicable tests and the original render, settings,
  hide/show and resize checks. Four Linux checks skipped.
- M12 passed 17 applicable tests with the same four skips. Two consecutive
  smoke runs passed the tray availability and action checks, inactive clock,
  native topmost flag, duplicate rejection, resize, preset rendering,
  saved appearance reload and clean quit. Start-Preview.cmd launched the
  bundled clock. Linux passed 21 tests plus isolated X11 lifecycle checks.
- Mean of 12 repeated grabs at width 420, two runs per preset. Midnight
  measured 1.15 and 1.42 ms, Afterglow 0.56 and 0.69 ms after optimization.
  These cached captures do not measure game frame rate or first-paint cost.
- Still open: stock Windows, source setup, manual Explorer tray interaction,
  mixed DPI monitors, focus during gameplay, exclusive fullscreen, hardware
  GPU behavior, packaging and signing. A VM does not settle those claims.

## 0.2.1 · Settings redesign

Appearance opens on a six-sample gallery. The gallery and detailed editor share
one live preview. Its timer runs while the settings window is visible. Thumbnail
clocks use a common sample time so the faces can be compared directly.
The sky illustration is painted locally and never affects the desktop clock.

Preset changes use the existing atomic preference write. Undo remembers the last
appearance in memory for the current visit. It leaves position and schedules
alone. The preview remains independent of active schedule overrides. Launch
with `clock.py --settings` to open Settings directly when starting a new instance.

Test gallery selection, keyboard navigation, Undo, tab switching, the compact
layout and close behavior in tests/test_appearance.py. Check the live window
on both desktop backends, including the smaller Customize view. The first
Windows 11 VM run passed 18 tests with four Linux-only skips. The Mint suite
also covers the final compact layout and keyboard checks.

## M13 · 0.3.0 · Theme collections

The library is a separate themes.json beside the preview settings. The document
contains version 1 and a themes array. One portable .clocktheme file contains
version 1 and a single theme object holding name and appearance. See
[the Aurora example](../examples/Aurora.clocktheme). Every Appearance field is
required. Position, profiles and executable content have no fields in this format.
Fonts are referenced by family name. The receiving system supplies the font.

The importer accepts up to 16 KiB of UTF-8 JSON. It rejects repeated, extra and
missing keys, unsupported versions, non-printable names and invalid appearance
values. Names use NFC normalization, trimming and case-insensitive uniqueness
across presets and custom themes. Collections can hold 100 snapshots. Updates
replace the file atomically before changing the rendered gallery. A malformed
library stays untouched and the built-in gallery remains usable.

Run the regression suite with unittest discovery as described in the README.
The Windows smoke check needs the examples directory beside clock.py. It imports
Aurora, checks the active display, reopens the saved collection and verifies a
portable round trip. The smoke check uses a temporary library. For a manual
check, switch to My themes, import a file twice and give the second copy a new
name. Check that nothing changes on the floating clock until a card is clicked.

Verification for 0.3.0 on Mint X11 passed 29 tests and an isolated installation,
launch, duplicate rejection, shutdown and uninstall. The native Windows 11
guest (build 26200.9711, Atlas) passed 25 tests with four Linux-only skips.
The smoke test applied Aurora from Linux and completed the export round trip.
The guest used embedded Python on read-only media. Physical GPU and multi-DPI
testing remain open.
