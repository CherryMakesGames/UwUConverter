import configparser
import pathlib
import tempfile
import unittest
from unittest.mock import patch

import linux_menu
import settings
from file_types import file_types


class DolphinMediaTests(unittest.TestCase):
    def generate(self, types):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = pathlib.Path(temp.name)
        with patch.object(linux_menu, "DOLPHIN_FOLDER", root):
            linux_menu.create_dolphin_file_menus(types)
        return root

    def test_mp4_and_m4v_share_four_compression_presets(self):
        root = self.generate(file_types)
        base = "uwuconverter-mime-video-mp4"
        video = (root / f"{base}.desktop").read_text()
        audio = (root / f"{base}-audio.desktop").read_text()
        compression = (root / f"{base}-compress.desktop").read_text()
        self.assertIn("Convert To MKV", video)
        self.assertNotIn("Convert To MP3", video)
        self.assertNotIn("VIDEO_COMPRESS_", video)
        self.assertIn("Convert To MP3", audio)
        self.assertNotIn("Convert To MKV", audio)
        self.assertIn("MimeType=video/mp4;", compression)
        self.assertIn("X-KDE-Submenu=UwUConverter — Compress", compression)
        for preset in ("LOSSLESS", "25", "50", "75"):
            self.assertEqual(compression.count(f"__MULTI__ VIDEO_COMPRESS_{preset} %F"), 1)
        self.assertFalse((root / "uwuconverter-mime-video-x-flv-compress.desktop").exists())

    def test_disable_compression(self):
        config = configparser.ConfigParser()
        config.add_section("ContextMenu")
        config.set("ContextMenu", "compression", "false")
        root = self.generate(settings.filter_file_types(file_types, config))
        self.assertFalse(list(root.glob("*-compress.desktop")))
        self.assertTrue((root / "uwuconverter-mime-video-mp4.desktop").is_file())
