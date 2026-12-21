# Engineering baseline and verification

This independent repository starts with the runtime and tests of the
personal 1.0.0 release (commit d8aa06d). Its guides were preserved separately
in the original repository at b0b6a1b. The preview has its own Git history,
virtual environment, runtime lock, XDG paths, launcher and startup entry.
No settings migration runs automatically.

## Architecture and next portability work

| Boundary | Current implementation | Next step |
| --- | --- | --- |
| Product identity | identity.py defines the public name, version and storage identifier. | Keep storage identifiers stable across cosmetic renames or provide explicit migration. |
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

## M15 · 0.5.0 · Interactive daily schedule

DaySlider selects a preview minute in local time. It previews enabled slots
even with the master switch off. It never changes the system time or calls
the live clock controller. The running clock still evaluates the schedule on
minute transitions, schedule changes and base appearance changes.

ThemeEditor snapshots all appearance fields in Overrides. Profile.theme is
a display name, never a lookup key. This allows an imported theme to be
renamed or removed independently. Older profiles have no theme field and
retain sparse overrides. Missing values still come from the base appearance.
Select Keep current when changing timing alone. Choosing a theme again
refreshes its snapshot. The older individual settings editor is available
for partial overrides. Avoid opening new schedules in older previews because
they may reject expanded overrides.

The candidate schedule uses the same validation as persistence before Save
is enabled. Endpoints are exclusive, midnight splits an interval in two,
and disabled slots do not reserve a range. The original 0.5.0 display used 24-hour labels.
Five-minute pointer snapping leaves one-minute keyboard steps available.

Mint X11 passed 33 tests, an isolated install and removal, and a running
clock check for activation, preview isolation and restoration. The Windows
11 Atlas VM (build 26200.9711) passed 29 tests with four Linux-only skips
and the live scheduling smoke check. The demo screenshots use temporary
preferences. No demonstration slots are installed by default.

## 0.5.1 · Schedule controls

The base clock owns the time convention for daily schedules. Retain the stored
theme snapshot for compatibility, but ignore its use_24_hour override when
computing the effective clock. Labels, conflict feedback and both rulers follow
the same base preference. In the preview, exact saved matches take priority,
followed by saved styles ignoring dimensions and time options, built-ins, and
the Custom fallback. The first matching name wins for duplicate looks.

Only the Start and End handles snap to quarter hours. Ctrl-dragging a handle
uses relative motion at one minute per logical pixel. Clicking with Ctrl uses
the raw pointer position. Value loading and keyboard events bypass snapping.
The main preview scrubber retains its five-minute pointer steps. Existing
times, including off-grid times, are preserved when editing a saved slot.

## M16 · 0.6.0 · Weekly schedule

Profile.days stores weekday numbers from Monday (0) to Sunday (6). An absent
field migrates to all seven days. The editor and conflict checker use the same
weekday intervals. An overnight occurrence is split at local midnight. Date
exceptions suppress only the part falling on that date. Disabled slots do not
block other slots. Identical time ranges on disjoint weekdays are allowed.

Schedule.skipped stores ISO calendar dates. Schedule.pause_until is an optional
local date and time at minute precision. Timed pauses survive restarts and use
local wall time, including clock adjustments. The master switch remains the
indefinite pause. The first transition from zero to one enabled slot in the
editor turns the schedule on. Reading settings never enables existing rules.

The live banner checks scheduled boundaries and pause expiry separately from
the interactive preview. Preview ignores pauses but respects skipped dates and
disabled slots. The date and minute both trigger live reevaluation after sleep.
Weekly regression tests include legacy data, Sunday overnight spillover, date
exceptions, pause expiry and persistence, activation and conflict detection.

### 0.6.1

Opening Schedule resets the preview to today and the current local minute.
Day buttons use solid purple for selection and a dark underline for keyboard focus.

### 0.6.2

Returning from a slot editor or reopening Settings from the tray resets the schedule preview to now. Clicking a slot still previews its start.

## M17 · 0.6.3 · Desktop controls

DesktopControls connects General and the tray to WindowManager. Explicit moves
clear the scheduled size anchor. Drag completion optionally snaps each axis
to the center screen's available area before existing recovery runs. The
optional locked and snap fields accept JSON booleans only and default off.
Click-through changes Qt.WindowTransparentForInput and restores position,
visibility and workspace requests. Gaming Mode overlays manual choices.

Shortcuts are opt-in. Windows uses RegisterHotKey and a Qt native event filter.
X11 uses libxcb and libxcb-keysyms on a separate connection with Qt socket
notification. Modifier assumptions are Mod1 for Alt and Mod2 for Num Lock.
Missing libraries or a conflicting chord leave the tray usable. Wayland
gaming toggles are disabled. No key logging or polling is required.

Validation used 50 Linux unit tests and 46 applicable tests on a customized
Windows 11 x64 guest (four Linux-only skips). The guest smoke test checks
native window flags, hotkeys, visibility and recovery. Isolated X11 testing
verified an underlying button receives clicks only during click-through,
duplicate reservations fail, holding C toggles once and L restores control.
Physical games, mixed-DPI monitor changes and other desktop sessions remain
manual checks. On hardware, move between displays, drag inside and outside
the snap threshold, disconnect the target screen and verify accessible placement.
Test hidden recovery and shortcut conflicts before relying on fullscreen use.

Rollback by quitting via the tray and starting the 0.6.2 source with the
existing Python environment. The earlier reader ignores new placement keys.
Back up the preview settings first if those choices need to survive rollback.

### 0.6.4 · X11 click-through

On Mint, changing QWidget flags while Settings was active could remap the
clock without _NET_WM_STATE_ABOVE. Clicking through then raised the underlying
window over it. Change the native QWindow input flag in place on X11.
Test with Settings open, a separate application behind the clock and Gaming
Mode enabled. Press, drag and release over the clock. The other app must
receive the press and the clock must remain visible throughout. Repeat after
hiding and showing the clock, then disable Gaming Mode and verify dragging.

## M18 · 0.7.0 · Linux packages

Private x86-64 evaluation only. Build with system Python 3.12 on Mint,
dpkg-deb, GNU tar, desktop-file-utils, Debian common license files and the
desktop libraries in packaging/linux/dependencies. Use a fresh output folder.

```sh
.venv/bin/python -m pip download --only-binary=:all: -r requirements.txt -d /tmp/clock-wheels
python3 packaging/linux/build.py /tmp/clock-wheels /tmp/clock-out
(cd /tmp/clock-out && sha256sum -c SHA256SUMS)
```

The builder checks both wheel hashes before extraction, generates the tray
icon offscreen and validates the desktop file. It ships the application file
list from install.py with wheel contents, metadata, hashes and preliminary
notices. The system interpreter loads the private modules with user site,
Python environment overrides and bytecode writes disabled. The preview
package has a placeholder maintainer address. Replace it and complete the
distribution review before publication. Do not publish these files.

### Verification record

- Mint 22.2 with Muffin on isolated X11 passed all 53 tests. The portable
  launcher, installation, running upgrade and removal passed.
- Debian 12 and Ubuntu 24.04 containers with Xvfb passed fresh APT install
  and removal, dpkg upgrade from packaging revision 1 to 2 and standalone
  X11 startup as a non-administrator. The package manager removed its
  launcher and private libraries. Per-user data stays outside its control.
- The same containers passed portable launch from a path containing spaces,
  user installation, a second installation over the running copy, duplicate
  rejection, removal while running and byte-for-byte preservation of sample
  schedule, appearance and theme files. The per-user menu and login entries
  were removed. Actual session login, physical desktops outside Mint,
  native Wayland and non-Debian package managers remain unverified.
- Revision 1 exposed a shutdown bug without a tray. Closing the fallback
  window minimizes it. Explicit Quit and installer SIGINT now exit the
  event loop directly. Do not distribute revision 1.

To rerun in a disposable Linux environment, install the dependencies, Xvfb,
xauth, coreutils and a font. Use a non-root test user. After installing the
.deb run `xvfb-run -a sh packaging/linux/smoke.sh system`. Remove the .deb,
then run `xvfb-run -a sh packaging/linux/smoke.sh portable /tmp/clock-out/*.tar.gz`.
The script uses a fresh home and runtime folder for each run. Discard the
test environment after checking the results. See [rollback](linux.md).

## M19 · 0.7.1 · Windows packaging

Build on Linux with Python 3.12, the project requirements, NSIS 3.09 and
the Debian common license texts. Place the official CPython 3.12.10
embeddable amd64 ZIP under inputs/python.zip. The builder checks it and
the Windows wheels against pinned SHA-256 digests before unpacking.

```sh
.venv/bin/python -m pip download --only-binary=:all: --platform win_amd64 -r requirements.txt -d inputs
.venv/bin/python packaging/windows/build.py inputs out
(cd out && sha256sum -c SHA256SUMS)
```

The compact build includes Qt Widgets and the Windows platform plugin.
The QML toolchain and unused Qt development tools stay out of the package.
The launcher starts the adjacent Python interpreter without a console.
The per-user installer stages files before replacing the application in
%LOCALAPPDATA%/Programs/DesktopClockPreview/Clock. It uses a session mutex
to guard the installed runtime and records removal information under HKCU.
The uninstaller removes the known payload, leaving user preferences intact.
All editions share the per-user clock lock. The portable marker selects
Data alongside the executable, without adding login or uninstall entries.

### Native verification procedure

Use a disposable Windows 11 x64 test VM only. Copy the setup executable to
ClockInstall.exe and portable ZIP to Clock.zip in a test folder. Copy
tests/windows_package.py alongside them. Extract the ZIP separately under
probe. Use the wizard with both optional items selected. Clear the final
launch checkbox. Run the following in the test folder.

```bat
probe\runtime\python.exe -B windows_package.py --disposable-vm
```

The package test writes sample preferences and exercises login entries,
shortcuts, install, removal and reinstall. It simulates an abrupt exit only
after matching a new guest window, lock owner and exact interpreter path.
Do not run it against a personal Windows profile. For the application suite,
copy tests and examples into probe/runtime and run unittest discovery and
tests/windows_smoke.py from there. See [Windows usage and rollback](windows.md).

### 0.7.1 verification

A customized Windows 11 x64 VM (build 26200.10251, 100% scaling) with
temporary disks passed 46 of 46 applicable tests, with seven Linux/X11
checks skipped. The graphical setup wizard, menu and optional desktop
shortcut, installed-app entry and login registration passed. Tested the
real launcher, duplicate rejection, setup refusal while running, in-place
replacement with the same version, uninstall, reinstall and portable Data
isolation. Test theme and preference files survived byte-for-byte. Tray,
topmost, input transparency, shortcut recovery, scheduling, import/export
and rendering smoke checks also passed.

This was the first installer version. Cross-version upgrades, a real sign-out
and login, stock Windows installations and physical gaming displays remain
untested. The binaries are unsigned and private pending packaging, licensing,
security and compatibility review. This is not a support claim for any other
Windows edition or build.

## 0.8.0 · Alpha review

See the [alpha report](alpha.md) for the regression matrix, idle process
measurements, redraw timings, stress results and remaining manual checks.
Use tests/alpha_probe.py in an isolated session to repeat the measurements.
The display timer now uses single shots tied to local boundaries. Hidden
or minute-only clocks still check for time jumps at most five seconds apart
so that the installer can interrupt a running copy within its eight-second
limit. The appearance preview runs only on the active Appearance page.

## M20 — 0.8.1 — Firefly identity and icons

The display name is Firefly Desktop Clock. Keep the profile, lock, managed
launcher marker, installer ownership marker, Windows mutex, registry key,
installed directory and Desktop Clock.exe path stable across upgrades.
The Linux installer marker identifies existing releases independently of the
display name. The Windows installer checks shortcut targets before migrating
old Start menu and desktop links. The historical license and test reports
retain their original names.

The application icon uses a centered ring and a separate 16 px drawing.
The tray uses transparent light- and dark-panel variants and responds to
Qt theme changes. Windows supplies SystemUsesLightTheme when available.
Linux panels may have a different color from the application palette.

All 65 tests passed at each Qt scale factor of 1, 1.5 and 2 under Xvfb.
The bundled Linux per-user upgrade from a running 0.8.0 preserved settings,
themes, schedules and enabled login startup. Duplicate launch and removal
passed. The Debian package was built. Its upgrade was not retested this round.

The customized Windows 11 VM ran 57 applicable tests with 7 skips before
the additional Linux-only ownership test was added. Tray, gaming controls,
theme persistence and scheduling checks passed. The 0.8.0 installer upgrade
retained settings, themes and login registration, replaced the Start menu
link, launched and uninstalled. No stock Windows or physical gaming claim.

## M21 — 1.0.0 release candidate

No new clock features. Verified the release files with the following checks.

- Mint X11 virtual display, 65 passing tests. Portable launch, duplicate prevention,
  running per-user upgrade from 0.8.1, enabled startup, saved profile and removal passed.
- Debian 12 container with a virtual display, installed 0.8.1, upgraded to 1.0.0-1,
  verified the retained profile, startup, launch and duplicate rejection, then removed it.
- Customized Windows 11 x64 VM, 57 tests passed with eight platform skips. The
  portable runtime passed tray, recovery, shortcut, game, theme, settings and
  scheduling checks. Silent setup upgraded 0.8.1 and retained settings, themes,
  Start menu access and login registration. The launcher and uninstall passed.
  This VM already had the Microsoft C++ runtime. The missing-runtime prompt
  was not exercised. No physical game, stock Windows or multi-DPI certification.
