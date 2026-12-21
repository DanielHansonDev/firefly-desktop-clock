"""Entry point for the installed and portable Windows launchers."""
import ctypes
from pathlib import Path
import sys


import clock

ROOT = Path(__file__).resolve().parents[1]


def main():
    installed = (ROOT / "installed.flag").is_file()
    if installed:
        # Keep the private runtime in place while Windows has its libraries open.
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateMutexW.restype = ctypes.c_void_p
        guard = kernel.CreateMutexW(None, False, r"Local\DesktopClockPreviewFiles")
        if not guard or ctypes.get_last_error() == 183:
            return 1
    elif (ROOT / "portable.ini").is_file():
        path = ROOT / "Data" / "settings.json"
        original = clock.Preferences
        clock.Preferences = lambda: original(path)
    return clock.main()


if __name__ == "__main__":
    sys.exit(main())
