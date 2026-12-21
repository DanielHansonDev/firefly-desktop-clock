#!/usr/bin/env python3
"""Install Desktop Clock and its menu launcher for the current user."""

import argparse
import fcntl
import os
import select
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from desktop_integration import (
    desktop_entry, install_root, is_managed_entry, menu_entry,
    require_managed_entry, runtime_home, startup_entry, write_text,
)


from identity import APP_ID, APP_NAME, APP_VERSION


SOURCE = Path(__file__).resolve().parent
# Stable ownership marker shared with older releases for upgrades and rollback.
INSTALL_MARKER = "Desktop Clock Preview user installation\n"
LAUNCHER = """#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
release=$(CDPATH='' cd -- "$root/current" && pwd -P)
export QT_QPA_PLATFORM=xcb
if [ -d "$release/app/PySide6" ]; then
    exec /usr/bin/python3 -EsB "$release/app/clock.py" "$@"
fi
exec "$release/venv/bin/python" "$release/app/clock.py" "$@"
"""
APP_FILES = (
    "firefly.ico", "tray-on-dark.ico", "tray-on-light.ico", "firefly.svg",
    "platform_services.py", "linux_desktop.py", "identity.py", "choice_controls.py", "clock.py", "clock_display.py", "configuration.py",
    "desktop_integration.py", "display_styles.py", "schedule_window.py",
    "scheduler.py", "settings_widgets.py", "settings_window.py", "system_tray.py",
    "themes.py", "theme_gallery.py", "time_range.py", "window_manager.py", "shortcuts.py", "desktop_controls.py",
)
GENERATE_ICON = '''
from PySide6.QtWidgets import QApplication
from system_tray import application_icon
import sys

app = QApplication([])
if not application_icon().pixmap(128, 128).save(sys.argv[1]):
    sys.exit("Could not save the launcher icon.")
'''


def installation_marker(root):
    return root / f".managed-by-{APP_ID}"


def owns_installation(root):
    marker = installation_marker(root)
    if not root.is_dir() or root.is_symlink() or not marker.is_file() or marker.is_symlink():
        return False
    try:
        return marker.read_text(encoding="utf-8") == INSTALL_MARKER
    except (OSError, UnicodeError):
        return False


def stop_installed_clock(root):
    lock = runtime_home() / f"{APP_ID}.lock"
    try:
        pid = int(lock.read_text(encoding="utf-8").splitlines()[0])
        if pid <= 0:
            return
        process = os.pidfd_open(pid)
    except (FileNotFoundError, ProcessLookupError, IndexError, ValueError):
        return

    try:
        arguments = (Path("/proc") / str(pid) / "cmdline").read_bytes().split(b"\0")
        if len(arguments) < 2:
            return
        if arguments[1] == b"-EsB" and len(arguments) > 2:
            arguments = arguments[1:]
        program = Path(os.fsdecode(arguments[1]))
        if not program.is_absolute() or program.name != "clock.py" or program.parent.name != "app":
            return
        if program.resolve().parent.parent.parent != (root / "releases").resolve():
            return
        signal.pidfd_send_signal(process, signal.SIGINT)
        waiter = select.poll()
        waiter.register(process, select.POLLIN)
        if not waiter.poll(8000):
            raise OSError("Firefly Desktop Clock is still running. Quit from the tray and retry.")
    except (FileNotFoundError, ProcessLookupError):
        return
    finally:
        os.close(process)


def prepare_release(release):
    app = release / "app"
    app.mkdir()
    for name in APP_FILES:
        shutil.copy2(SOURCE / name, app / name)
    requirements = release / "requirements.txt"
    shutil.copy2(SOURCE / "requirements.txt", requirements)
    if (SOURCE / "bundle.txt").is_file():
        for component in ("PySide6", "shiboken6", *SOURCE.glob("*.dist-info")):
            directory = SOURCE / component
            shutil.copytree(directory, app / directory.name)
        for name in ("icon.png", "PRIVACY.md", "LICENSE", "NOTICES", "LGPL-3", "GPL-3", "bundle.txt"):
            shutil.copy2(SOURCE / name, release / name)
        subprocess.run(["/usr/bin/python3", "-EsB", str(app / "clock.py"), "--version"], check=True)
        return
    subprocess.run([sys.executable, "-m", "venv", str(release / "venv")], check=True)
    python = release / "venv" / "bin" / "python"
    subprocess.run([
        str(python), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(requirements),
    ], check=True)
    subprocess.run([str(python), "-m", "pip", "check"], check=True)
    icon = release / "icon.png"
    subprocess.run([str(python), "-c", GENERATE_ICON, str(icon)], cwd=app, check=True,
                   env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})


def install(root):
    entry = menu_entry()
    require_managed_entry(entry)
    if root.exists() or root.is_symlink():
        if not owns_installation(root):
            raise OSError(f"An unrelated directory or file already exists at {root}.")
    else:
        root.mkdir(parents=True)
        try:
            write_text(installation_marker(root), INSTALL_MARKER)
        except OSError:
            root.rmdir()
            raise

    releases = root / "releases"
    if releases.is_symlink():
        raise OSError(f"Expected a release directory at {releases}.")
    releases.mkdir(exist_ok=True)
    current = root / "current"
    previous = None
    if current.is_symlink():
        previous = current.resolve()
        if previous.parent != releases.resolve():
            raise OSError(f"Unexpected installation pointer at {current}.")
    elif current.exists():
        raise OSError(f"Unexpected file at {current}.")

    release = Path(tempfile.mkdtemp(dir=releases, prefix=f"{APP_VERSION}-"))
    pointer = root / f".current-{release.name}"
    entry_existed = entry.exists()
    try:
        prepare_release(release)
        write_text(root / "run", LAUNCHER, mode=0o755)
        pointer.symlink_to(release.relative_to(root))
        write_text(entry, desktop_entry())
        stop_installed_clock(root)
        pointer.replace(current)
    except (OSError, subprocess.SubprocessError, KeyboardInterrupt):
        if not entry_existed and is_managed_entry(entry):
            entry.unlink()
        pointer.unlink(missing_ok=True)
        shutil.rmtree(release, ignore_errors=True)
        raise

    if previous is not None and previous.is_dir():
        try:
            shutil.rmtree(previous)
        except OSError as error:
            print(f"Installed successfully. The previous release could not be removed: {error}",
                  file=sys.stderr)
    if not shutil.which("wmctrl"):
        print("The optional wmctrl command is unavailable. Workspace visibility may be limited.")
    print(f"{APP_NAME} {APP_VERSION} installed. Open {APP_NAME} from the application menu.")
    print(f"Launcher: {root / 'run'}")


def uninstall(root):
    if root.exists() or root.is_symlink():
        if not owns_installation(root):
            raise OSError(f"An unrelated directory or file already exists at {root}.")
        stop_installed_clock(root)
        shutil.rmtree(root)
    for entry in (menu_entry(), startup_entry()):
        if is_managed_entry(entry):
            entry.unlink()
    print("Firefly Desktop Clock uninstalled. Your settings were kept.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "uninstall"), nargs="?", default="install")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {APP_VERSION}")
    args = parser.parse_args()
    runtime = runtime_home()
    if not runtime.is_dir():
        parser.exit(1, "Run this command from your desktop login session.\n")
    try:
        with (runtime / f"{APP_ID}-install.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            operation = install if args.action == "install" else uninstall
            operation(install_root())
    except (OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Firefly Desktop Clock: {error}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Firefly Desktop Clock installation was interrupted.\n")


if __name__ == "__main__":
    main()
