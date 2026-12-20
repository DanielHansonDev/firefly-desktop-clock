import os
import shutil
import sys
import subprocess
import tempfile
import time
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch

from desktop_integration import (
    autostart_enabled, desktop_entry, install_root, menu_entry, set_autostart, startup_entry,
    write_text,
)


@skipUnless(sys.platform.startswith("linux"), "Linux desktop entries")
class DesktopIntegrationTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = Path(directory.name)
        env = patch.dict(os.environ, {
            "XDG_DATA_HOME": str(base / "data with spaces 100%"),
            "XDG_CONFIG_HOME": str(base / "config"),
        })
        env.start()
        self.addCleanup(env.stop)

    def test_autostart_defaults_off_and_handles_external_disable(self):
        self.assertFalse(autostart_enabled())
        set_autostart(True)
        self.assertTrue(autostart_enabled())
        entry = startup_entry()
        entry.write_text(entry.read_text().replace("X-GNOME-Autostart-enabled=true",
                                                   "X-GNOME-Autostart-enabled=false"))
        self.assertFalse(autostart_enabled())
        set_autostart(False)
        self.assertFalse(entry.exists())

    def test_autostart_leaves_an_unrelated_entry_intact(self):
        entry = startup_entry()
        unrelated = "[Desktop Entry]\nType=Application\nName=Another clock\nExec=/bin/true\n"
        write_text(entry, unrelated)
        with self.assertRaises(OSError):
            set_autostart(True)
        self.assertEqual(entry.read_text(), unrelated)

    @skipUnless(shutil.which("gio"), "GIO launch is needed to exercise desktop quoting")
    def test_gio_launcher_handles_spaces_and_percent_in_data_home(self):
        root = install_root()
        write_text(root / "run", '#!/bin/sh\ntouch -- "$(dirname -- "$0")/started"\n', mode=0o755)
        write_text(menu_entry(), desktop_entry())
        subprocess.run(["gio", "launch", str(menu_entry())], check=True, timeout=5)
        marker = root / "started"
        deadline = time.monotonic() + 3
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(.05)
        self.assertTrue(marker.exists())
