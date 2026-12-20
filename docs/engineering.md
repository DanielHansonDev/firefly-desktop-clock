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
