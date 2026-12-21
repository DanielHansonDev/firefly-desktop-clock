# Firefly Desktop Clock changelog

Versions below describe development checkpoints. The packaged builds are
private test builds. See the [engineering notes](docs/engineering.md) for
test coverage and known limitations.

## 1.0.0

- First release of Firefly for Windows 11 x64 and Linux X11 x86-64.
- Includes six presets, custom themes, weekly appearance scheduling and gaming controls.
- Preserves existing preview profiles and reduces the Linux runtime bundle.
- Uses the separately installed Microsoft Visual C++ x64 runtime on Windows.

## 0.8.1 alpha

- Renamed the app to Firefly Desktop Clock and added the launcher and transparent tray icons.
- Preserved existing profile paths, scheduled themes, login commands and instance locks.
- Kept the installed Windows executable name for shortcut and startup compatibility.

## 0.8.0 alpha

- Aligned clock updates to the displayed time and paused hidden appearance previews.
- Reused digit layouts for text-based faces and improved conflict checks on large weekly schedules.
- Added accessible names for the clock, weekday buttons and appearance controls.
- Added regression tests for time jumps, leap days, skipped dates, overlapping schedules, scaling and keyboard use.
- Published the [alpha review and measurement procedure](docs/alpha.md).

## 0.7.1

- Added an offline Windows x64 installer with a Start menu entry, optional desktop shortcut, login setting and uninstaller.
- Added a portable ZIP with a launcher and a choice of local or Windows profile storage.
- Added native Windows packaging checks for upgrades, removal and duplicate prevention.

## 0.7.0

- Added Debian packaging and a portable Linux archive with optional per-user installation.
- Fixed quitting and upgrading when the desktop has no system tray.
- Tested portable installation on Mint 22.2, Debian 12 and Ubuntu 24.04. Tested Debian packages on Debian 12 and Ubuntu 24.04.

## 0.6.4

- Fixed an X11 issue where clicking through the clock could bring another window over it.

## 0.6.3

- Added monitor selection, position locking, edge snapping and optional Gaming Mode.
- Added global shortcuts and a tray action to recover a hidden or locked clock.

## 0.6.2

- Restored the current time when returning from slot editors or reopening the schedule from the tray.

## 0.6.1

- Reset the preview on entering Schedule and clarified selected days.

## 0.6.0

- Added weekly repeats, skipped dates, temporary pauses and a live display of the next change.
- Enabled scheduling when the first active slot is created.

## 0.5.1

- Added quarter-hour snapping with Ctrl for precision. Schedule labels follow the clock format and show the usual theme name.

## 0.5.0

- Added an interactive daily timeline, saved theme slots and overlap checks.

## 0.3.0

- Added custom theme collections, editing, import and export.

## 0.2.0–0.2.1

- Expanded appearance options and redesigned Settings with visual previews.

## 0.1.0–0.1.2

- Established the independent Linux preview, isolated settings and added experimental Windows support.
