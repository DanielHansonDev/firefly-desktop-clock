import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from configuration import Preferences
from desktop_integration import install_root, menu_entry, set_autostart, startup_entry
from identity import APP_ID
import sys


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux installer and XDG layout")
class IdentityTests(unittest.TestCase):
    def test_preview_has_independent_storage_and_autostart(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(
            os.environ, {"XDG_CONFIG_HOME": folder, "XDG_DATA_HOME": folder}
        ):
            root = Path(folder)
            personal = root / "desktop-clock" / "settings.json"
            personal.parent.mkdir()
            personal.write_text('{"version":1,"appearance":{"size":520}}')
            prefs = Preferences()
            self.assertNotEqual(APP_ID, "desktop-clock")
            self.assertEqual(prefs.path, root / APP_ID / "settings.json")
            self.assertTrue(prefs.change_appearance(size=420))
            self.assertEqual(Preferences().appearance.size, 420)
            self.assertEqual(Preferences(personal).appearance.size, 520)
            self.assertEqual(install_root(), root / APP_ID)
            self.assertEqual(menu_entry().name, f"{APP_ID}.desktop")
            self.assertEqual(startup_entry().name, f"{APP_ID}.desktop")
            set_autostart(True)
            self.assertTrue(startup_entry().exists())
            self.assertFalse((root / "autostart/desktop-clock.desktop").exists())
            from install import APP_FILES
            self.assertIn("identity.py", APP_FILES)

    def test_firefly_accepts_only_the_existing_installer_marker(self):
        from install import INSTALL_MARKER, installation_marker, owns_installation
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            marker = installation_marker(root)
            marker.write_text("Desktop Clock Preview user installation\n")
            self.assertTrue(owns_installation(root))
            self.assertEqual(INSTALL_MARKER, marker.read_text())
            marker.write_text("Unrelated app\n")
            self.assertFalse(owns_installation(root))
