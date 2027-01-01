import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest


class WindowsActionsTests(unittest.TestCase):
    def test_standalone_generator_matches_shell(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            stage = pathlib.Path(folder)
            shell = stage / "windows_modern_shell"
            shell.mkdir()
            for filename in ("media_formats.py", "file_types.py"):
                shutil.copy(root / filename, stage)
            script = shell / "generate_actions.py"
            shutil.copy(root / "windows_modern_shell" / script.name, script)
            subprocess.run([sys.executable, "-I", str(script)], cwd=stage, check=True, capture_output=True)
            generated = (shell / "generated_actions.h").read_text(encoding="utf-8")
            self.assertEqual(generated, (root / "windows_modern_shell/generated_actions.h").read_text(encoding="utf-8"))
            self.assertIn('L"Audio - Convert To M4A"', generated)
            self.assertIn('L"Video - Convert To TS"', generated)
            self.assertNotIn("Other - ", generated)
            for preset in ("LOSSLESS", "25", "50", "75"):
                row = next(line for line in generated.splitlines() if f'"VIDEO_COMPRESS_{preset}"' in line)
                self.assertIn(".m4v;", row)
                self.assertIn(".mp4;", row)
