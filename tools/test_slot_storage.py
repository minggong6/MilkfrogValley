"""Isolated disk and restart tests. Run: python tools/test_slot_storage.py"""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


PROJECT = Path(__file__).resolve().parents[1]


def farm(gold):
    return {"gold": gold, "current": "farm", "crops": [],
            "time": {"day": 4, "season_idx": 2, "year": 3, "minutes": 420},
            "players": [{"name": name, "x": 20, "y": 12, "inv": {"items": {}},
                         "look": {"naiwa": 1 - i, "style": i + 1}}
                        for i, name in enumerate(("秋叶", "小溪"))]}


class SlotStorageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, APPDATA=tmp.name, XDG_DATA_HOME=tmp.name,
                         HOME=tmp.name, USERPROFILE=tmp.name, HD_NO_EXTERNAL="1",
                         SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", HD_STRICT_HOOKS="1")
        env.start()
        self.addCleanup(env.stop)
        for name in ("open", "open_new", "open_new_tab"):
            browser = patch("webbrowser." + name, return_value=True)
            browser.start()
            self.addCleanup(browser.stop)
        sys.path.insert(0, str(PROJECT))
        self.addCleanup(sys.path.pop, 0)

    def boot(self):
        # Import an isolated module each time to exercise actual startup code,
        # including migration, without reconfiguring another game's save paths.
        spec = importlib.util.spec_from_file_location("src._test_slots", PROJECT / "src/savegame.py")
        s = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(s)
        self.assertTrue(Path(s.save_location()).is_relative_to(self.home))
        return s

    def snapshot(self):
        return {p: p.read_bytes() for p in self.home.rglob("*") if p.is_file()}

    def test_migration_and_no_slot_crossing(self):
        old = self.home / "NaiwaValley-0.3"
        old.mkdir()
        (old / "savegame.json").write_bytes(b'{"gold":49}')
        (old / "savegame.bak").write_bytes(b'{"gold":18}')
        (old / "settings.json").write_bytes(b'{"music":0.7}')
        s = self.boot()
        self.assertEqual(s.active_slot(), 1)
        self.assertEqual(Path(s.SAVE_PATH).name, "savegame.json")
        self.assertEqual(s.load_game(), {"gold": 49})
        self.assertEqual([s.slot_info(n)["status"] for n in s.SLOT_IDS], ["valid", "empty", "empty"])
        originals = self.snapshot()
        self.assertTrue(s.select_slot(2))
        self.assertFalse(s.has_save())
        self.assertIsNone(s.load_game())
        self.assertEqual(s.load_settings(), {"music": 0.7})
        self.assertTrue(s.save_game(farm(24)))
        self.assertTrue(s.save_game(farm(39)))
        self.assertTrue(s.remember_slot(2))
        self.assertEqual(s.load_game(), farm(39))
        self.assertEqual(list(s.candidates()), [(farm(39), False), (farm(24), True)])
        self.assertTrue(s.select_slot(3))
        self.assertFalse(s.has_save())
        self.assertTrue(s.save_game(farm(101)))
        self.assertEqual(self.boot().active_slot(), 2)
        for path, raw in originals.items():
            self.assertEqual(path.read_bytes(), raw)
        self.assertTrue(s.save_settings({"music": 0.5}))
        s.select_slot(1)
        self.assertEqual(s.load_settings(), {"music": 0.5})
        self.assertEqual(s.load_game(), {"gold": 49})

    def test_previews_are_read_only_and_show_the_recoverable_file(self):
        s = self.boot()
        for slot in s.SLOT_IDS:
            s.select_slot(slot)
            self.assertTrue(s.save_game(farm(slot)))
            self.assertTrue(s.save_game(farm(20 + slot)))
            s.log_error(f"log {slot}")
        broken = Path(s.SAVE_PATH)
        backup = Path(s.BAK_PATH)
        broken.write_bytes(b"bad")
        s.select_slot(2)
        before = self.snapshot()
        info = s.slot_info(3)
        self.assertEqual((info["status"], info["gold"], info["mtime"]),
                         ("backup", 3, backup.stat().st_mtime))
        self.assertEqual((info["id"], info["season"], info["day"], info["year"]), (3, "Fall", 4, 3))
        self.assertEqual(info["players"], [{"name": "秋叶", "avatar": 1, "style": 1},
                                           {"name": "小溪", "avatar": 0, "style": 2}])
        self.assertEqual(s.active_slot(), 2)
        self.assertEqual(self.snapshot(), before)
        s.select_slot(3)
        self.assertTrue(s.save_game(farm(77), preserve_primary=True))
        self.assertEqual(Path(s.CORRUPT_PATH).read_bytes(), b"bad")
        self.assertEqual(backup.read_bytes(), before[backup])
        broken.unlink()
        self.assertEqual(s.slot_info(3)["status"], "backup")
        backup.write_bytes(b"bad too")
        self.assertEqual(s.slot_info(3)["status"], "corrupt")
        for slot in (1, 2):
            s.select_slot(slot)
            self.assertEqual(s.load_game(), farm(20 + slot))
            self.assertFalse(Path(s.CORRUPT_PATH).exists())
            self.assertEqual(Path(s.ERROR_LOG).read_text(), f"log {slot}")

    def test_plot_shapes_do_not_promote_malformed_files_over_a_backup(self):
        import json

        s = self.boot()
        self.assertTrue(s.save_game(farm(51)))
        s.select_slot(2)
        self.assertTrue(s.save_game(farm(52)))
        main, backup = Path(s.SAVE_PATH), Path(s.BAK_PATH)
        original = main.read_bytes()
        backup.write_bytes(original)
        for field, value in (
                ("tilled", "farm|2|4"), ("watered", ["farm|-1|4"]),
                ("watered", [None]), ("tilled", ["farm|2|4|5"]),
                ("tilled_idle", []), ("tilled_idle", {"farm|2|4": False}),
                ("tilled_idle", {"farm|2|4": -1}), ("tilled_idle", {"bad": 3}),
                ("farm_objects", [[1, 2]]), ("farm_objects", [[[], 2, "chest"]]),
                ("farm_objects", [[1, 2, {}]])):
            with self.subTest(field=field, value=value):
                broken = dict(farm(999), **{field: value})
                main.write_bytes(json.dumps(broken).encode())
                before = self.snapshot()
                self.assertEqual(s.slot_info(2)["status"], "backup")
                self.assertEqual(s.load_game(), farm(52))
                self.assertFalse(s.save_game(broken))
                self.assertEqual(self.snapshot(), before)
                self.assertEqual(s.slot_info(1)["gold"], 51)
                self.assertEqual(s.slot_info(3)["status"], "empty")
        backup.unlink()
        self.assertEqual(s.slot_info(2)["status"], "corrupt")
        legacy = {"gold": 9, "tilled": ["farm|2|4"], "watered": [],
                  "farm_objects": [[2, 3, "custom_decor"]]}
        main.write_bytes(json.dumps(legacy).encode())
        self.assertEqual(s.load_game(), legacy)

    def test_untrusted_ids_and_damaged_preference(self):
        s = self.boot()
        s.select_slot(3)
        self.assertTrue(s.save_game(farm(10)))
        self.assertTrue(s.remember_slot(3))
        before = self.snapshot()
        for bad in (True, False, 0, -1, 4, 2.0, "2", "../savegame", None, []):
            for call in (s.select_slot, s.remember_slot, s.slot_info):
                with self.assertRaises(ValueError):
                    call(bad)
        self.assertEqual(s.active_slot(), 3)
        self.assertEqual(self.snapshot(), before)
        pref = Path(s.save_location()) / "last_slot.json"
        for raw in (b"2", b"false", b"../savegame", b"\xff"):
            pref.write_bytes(raw)
            self.assertEqual(self.boot().active_slot(), 3)

    def test_future_primary_or_backup_cannot_be_rolled_back(self):
        s = self.boot()
        s.select_slot(2)
        for future, other in ((s.SAVE_PATH, s.BAK_PATH), (s.BAK_PATH, s.SAVE_PATH)):
            Path(future).write_bytes(b'{"save_schema":12,"gold":143}')
            Path(other).write_bytes(b'{"gold":19}')
            before = self.snapshot()
            self.assertEqual(s.slot_info(2)["status"], "future")
            self.assertIsNone(s.load_game())
            self.assertFalse(s.save_game(farm(999)))
            self.assertEqual(self.snapshot(), before)

    def test_failed_commit_or_selection_leaves_previous_farm_active(self):
        s = self.boot()
        self.assertTrue(s.save_game(farm(10)))
        self.assertTrue(s.remember_slot(1))
        s.select_slot(2)
        self.assertTrue(s.save_game(farm(20)))
        s.select_slot(1)
        before = self.snapshot()
        with patch.object(os, "replace", side_effect=OSError("disk full")):
            self.assertFalse(s.select_slot(2, persist=True))
            self.assertFalse(s.save_game(farm(99)))
        self.assertEqual(self.snapshot(), before)
        self.assertEqual((s.active_slot(), self.boot().active_slot()), (1, 1))
        self.assertTrue(s.select_slot(2, persist=True))
        self.assertEqual(self.boot().load_game(), farm(20))

    def test_primary_lock_does_not_erase_previous_backup(self):
        s = self.boot()
        s.select_slot(2)
        self.assertTrue(s.save_game(farm(101)))
        self.assertTrue(s.save_game(farm(202)))
        before = self.snapshot()
        replace = os.replace

        def lock_primary(src, dst):
            if dst == s.SAVE_PATH:
                raise PermissionError("locked primary")
            replace(src, dst)

        with patch.object(os, "replace", side_effect=lock_primary):
            self.assertFalse(s.save_game(farm(303)))
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(list(s.candidates()), [(farm(202), False), (farm(101), True)])

    def test_invalid_preview_details_and_io_errors_are_not_empty_farms(self):
        s = self.boot()
        data = farm(1)
        data["players"][0]["name"] = "\n\t\x00"
        data["players"][1]["name"] = "Naiwa"
        data["players"][1]["look"]["custom_name"] = True
        self.assertTrue(s.save_game(data))
        self.assertEqual(s.slot_info(1)["players"][0]["name"], "P1")
        self.assertTrue(s.slot_info(1)["players"][1]["custom_name"])
        for style in (-1, True, 4, "2", 1.5):
            data["players"][1]["look"]["style"] = style
            self.assertFalse(s.save_game(data))
        with patch.object(s, "_read_bytes", side_effect=PermissionError):
            self.assertEqual(s.slot_info(1)["status"], "corrupt")


if __name__ == "__main__":
    unittest.main(verbosity=2)
