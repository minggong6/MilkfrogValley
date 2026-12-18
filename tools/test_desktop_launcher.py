"""Exercise native shell entry points without opening a window or touching saves."""
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import launcher

WIN = ("启动奶娃谷物语.cmd", "start_game.bat", "Play HarvestDuo.bat")
MAC = "启动奶娃谷物语.command"


class DesktopLauncher(unittest.TestCase):
    def test_existing_environment_never_installs(self):
        with patch.object(launcher, "ready", return_value=True), patch.object(launcher.venv, "EnvBuilder") as builder:
            self.assertTrue(launcher.game_python().is_file())
            builder.assert_not_called()

    def test_never_claim_unrelated_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            occupied = Path(temp) / ".milkfrog-venv"
            occupied.mkdir()
            keep = occupied / "keep.txt"
            keep.write_text("untouched")
            with (patch.object(launcher, "MANAGED", occupied),
                  patch.object(launcher, "ready", return_value=False),
                  patch("sys.stdout", new_callable=io.StringIO)):
                with self.assertRaisesRegex(RuntimeError, "占用"):
                    launcher.game_python()
            self.assertEqual(keep.read_text(), "untouched")

    def test_double_click_equivalent(self):
        # Native CI runs all three Windows names and the executable Finder script.
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            project = base / "奶娃 Game & Friends (2)!"
            project.mkdir()
            for name in (*WIN, MAC):
                shutil.copy2(ROOT / name, project / name)
            # A stub separates shell entry verification from the real --check-assets
            # run in CI. Nonzero game exit must survive both wrapper levels.
            (project / "launcher.py").write_text(
                "from pathlib import Path\nimport sys\n"
                "assert Path.cwd().samefile(Path(__file__).resolve().parent)\n"
                "assert sys.argv[1] == 'two words'\n"
                "print('reached-game')\nraise SystemExit(int(sys.argv[2]))\n")
            env = dict(os.environ, MILKFROG_NO_PAUSE="1", PYTHONIOENCODING="utf-8")
            for name in (WIN if os.name == "nt" else (MAC,)):
                for rc in (0, 37):
                    with self.subTest(name=name, rc=rc):
                        entry = project / name
                        cmd = (f'cmd.exe /d /s /c ""{entry}" "two words" {rc}"'
                               if os.name == "nt" else [str(entry), "two words", str(rc)])
                        p = subprocess.run(cmd, cwd=base, env=env, capture_output=True,
                                           text=True, encoding="utf-8", errors="replace", timeout=25)
                        self.assertEqual(p.returncode, rc, p.stdout + p.stderr)
                        self.assertIn("reached-game", p.stdout)

    def test_all_entries_launch_only_local_source(self):
        for name in (*WIN, MAC, "launcher.py"):
            with self.subTest(name=name):
                s = (ROOT / name).read_text(encoding="utf-8")
                self.assertNotIn("updater.py", s)
                self.assertNotIn("pythonw.exe", s)


if __name__ == "__main__":
    unittest.main()
