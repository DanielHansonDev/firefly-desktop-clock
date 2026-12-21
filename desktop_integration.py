"""Paths and XDG launcher entries shared by the installer and settings."""

import os
import tempfile
from pathlib import Path


from identity import APP_ID, APP_NAME
ENTRY_NAME = f"{APP_ID}.desktop"
MANAGED_ENTRY = "X-DesktopClockPreview-Managed=true"


def xdg_path(variable, fallback):
    value = os.environ.get(variable)
    path = Path(value) if value else fallback
    return path if path.is_absolute() else fallback


def data_home():
    return xdg_path("XDG_DATA_HOME", Path.home() / ".local" / "share")


def config_home():
    return xdg_path("XDG_CONFIG_HOME", Path.home() / ".config")


def runtime_home():
    return xdg_path("XDG_RUNTIME_DIR", Path(f"/run/user/{os.getuid()}"))


def install_root():
    return data_home() / APP_ID


def menu_entry():
    return data_home() / "applications" / ENTRY_NAME


def startup_entry():
    return config_home() / "autostart" / ENTRY_NAME


def system_package():
    return Path(__file__).resolve().parent == Path("/usr/lib") / APP_ID


def is_installed_copy():
    app_dir = Path(__file__).resolve().parent
    return system_package() or (
        app_dir.name == "app"
        and app_dir.parent.parent == install_root().resolve() / "releases"
        and (install_root() / "run").is_file()
    )


def write_text(path, text, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}-", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
        temporary.chmod(mode)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def desktop_string(value):
    return (value.replace("\\", "\\\\").replace("\n", "\\n")
            .replace("\r", "\\r").replace("\t", "\\t"))


def exec_argument(path):
    argument = str(path).replace("%", "%%")
    for character in ('\\', '"', '`', '$'):
        argument = argument.replace(character, "\\" + character)
    return desktop_string(f'"{argument}"')


def desktop_entry(autostart=False):
    root = install_root()
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        f"Name={APP_NAME}",
        "Comment=Show a floating clock on the desktop",
        f"Exec=/bin/sh {exec_argument(root / 'run')}",
        f"Icon={desktop_string(str(root / 'current' / 'icon.png'))}",
        "Terminal=false",
        "StartupNotify=false",
        "Categories=Utility;Clock;",
        MANAGED_ENTRY,
    ]
    if system_package():
        lines[4:6] = [f"Exec=/usr/bin/{APP_ID}", f"Icon={APP_ID}", f"TryExec=/usr/bin/{APP_ID}"]
    if autostart:
        lines.append("X-GNOME-Autostart-enabled=true")
    return "\n".join(lines) + "\n"


def is_managed_entry(path):
    if not path.is_file() or path.is_symlink():
        return False
    try:
        return MANAGED_ENTRY in path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return False


def require_managed_entry(path):
    if (path.exists() or path.is_symlink()) and not is_managed_entry(path):
        raise OSError(f"An unrelated desktop entry already exists at {path}.")


def autostart_enabled():
    path = startup_entry()
    if not is_managed_entry(path):
        return False
    try:
        properties = set(path.read_text(encoding="utf-8").splitlines())
    except (OSError, UnicodeError):
        return False
    return "Hidden=true" not in properties and "X-GNOME-Autostart-enabled=false" not in properties


def set_autostart(enabled):
    path = startup_entry()
    require_managed_entry(path)
    if enabled:
        write_text(path, desktop_entry(autostart=True))
    else:
        path.unlink(missing_ok=True)
