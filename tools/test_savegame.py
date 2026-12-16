"""Isolated real-Game save regressions. Run: python tools/test_savegame.py"""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


class FarmSaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        env = patch.dict(os.environ, APPDATA=tmp.name, XDG_DATA_HOME=tmp.name, HOME=tmp.name,
                         SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                         HD_NO_EXTERNAL="1", HD_STRICT_HOOKS="1")
        env.start()
        cls.addClassCleanup(env.stop)
        for fn in ("open", "open_new", "open_new_tab"):
            stub = patch("webbrowser." + fn, return_value=True)
            stub.start()
            cls.addClassCleanup(stub.stop)

        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        cls.addClassCleanup(sys.path.pop, 0)
        global pg, Game, savegame
        import pygame as pg
        from src.game import Game
        from src import savegame
        # Never write through an existing module imported with a different HOME.
        if not Path(savegame.save_location()).is_relative_to(tmp.name):
            raise RuntimeError("savegame was already imported outside the isolated test home")
        cls.addClassCleanup(pg.quit)

    def setUp(self):
        self.root = Path(savegame.save_location())
        self.main = Path(savegame.SAVE_PATH)
        self.bak = Path(savegame.BAK_PATH)
        self.corrupt = Path(savegame.CORRUPT_PATH)
        for path in (self.main, self.bak, self.corrupt, Path(savegame.SETTINGS_PATH)):
            path.unlink(missing_ok=True)
        self.g = Game()
        self.assertTrue(self.g.new_game())

    def press(self, key):
        pg.event.post(pg.event.Event(pg.KEYDOWN, key=key, unicode=""))
        self.g.handle_events()

    def test_new_farm_and_f5_f6_roundtrip(self):
        g = self.g
        self.assertTrue(g.has_save)
        self.assertEqual(json.loads(self.main.read_bytes())["save_schema"], 1)
        g.gold = 314
        g.time.day = 9
        g.players[0].inv.add("wood", 7)
        g.players[1].inv.add("tomato", 8)
        g.players[1].inv.move_slot(0, 4)
        g.players[1].inv.selected = 4
        g.active_quests.append(g.quest_offers.pop())
        g.valley["harvest"] = 6
        g.dog.affection = 5
        before = json.dumps(g._collect_save(), sort_keys=True)
        self.press(pg.K_F5)
        self.assertEqual(json.dumps(savegame.load_game(), sort_keys=True), before)
        g.gold = 1
        g.players[1].inv.remove("tomato", 7)
        self.press(pg.K_F6)
        self.assertEqual(json.dumps(g._collect_save(), sort_keys=True), before)
        g.draw()
        self.assertTrue(g.start_new(g.look))
        self.assertEqual(json.loads(self.bak.read_bytes())["gold"], 314)
        self.assertEqual(Game().time.day, 1)

    def test_recover_without_poisoning_backup(self):
        g = self.g
        g.gold = 600
        self.assertTrue(g._save())
        original = self.bak.read_bytes()
        self.main.write_bytes(b'{"gold":4')
        loaded = Game()
        self.assertTrue(loaded.save_recovered)
        self.assertEqual(loaded.gold, json.loads(original)["gold"])
        self.assertEqual(self.corrupt.read_bytes(), b'{"gold":4')
        loaded.begin_play()
        loaded.gold += 1
        self.assertTrue(loaded._save())
        self.assertEqual(self.bak.read_bytes(), original)
        self.assertEqual(savegame.load_game()["gold"], loaded.gold)
        self.main.unlink()
        self.assertTrue(loaded.quick_load())
        self.assertTrue(loaded.save_recovered)

    def test_nonfinite_extension_never_enters_a_saveable_session(self):
        game = self.g
        base = self.main.read_bytes()
        expected = json.loads(base)["gold"]
        for numeric in (b"NaN", b"Infinity", b"-Infinity", b"1e999"):
            with self.subTest(numeric=numeric):
                self.bak.write_bytes(base)
                raw = base[:-1] + b', "add_on": [{"number": ' + numeric + b"}]}"
                self.main.write_bytes(raw)
                self.assertEqual(savegame.slot_info(1)["status"], "backup")
                self.press(pg.K_F6)
                self.assertTrue(game.save_recovered)
                self.assertEqual(game.gold, expected)
                self.assertEqual(self.corrupt.read_bytes(), raw)
                self.press(pg.K_F5)
                self.assertEqual(self.bak.read_bytes(), base)
                self.assertTrue(game.has_save and not game.save_error)

        future = b'{"save_schema":999,"add_on":{"number":NaN}}'
        self.main.write_bytes(future)
        self.assertEqual(savegame.slot_info(1)["status"], "future")
        self.press(pg.K_F6)
        self.assertTrue(game.load_failed)
        self.assertFalse(game._save())
        self.assertEqual(self.main.read_bytes(), future)

    def test_broken_idle_counter_cannot_crash_the_next_morning(self):
        g = self.g
        key = ("farm", 13, 14)
        g.world.tilled.add(key)
        g.tilled_idle[key] = 1
        g.gold = 831
        self.assertTrue(g._save())
        good = self.main.read_bytes()
        self.bak.write_bytes(good)
        broken = json.loads(good)
        broken["gold"] = 1
        broken["tilled_idle"]["farm|13|14"] = "1"
        raw = json.dumps(broken).encode()
        self.main.write_bytes(raw)

        preview = savegame.slot_info(1)
        self.assertEqual((preview["status"], preview["gold"]), ("backup", 831))
        self.assertTrue(g.quick_load())
        self.assertTrue(g.save_recovered)
        self.assertEqual(g.gold, 831)
        self.assertEqual(self.corrupt.read_bytes(), raw)
        g._revert_idle_tilled()
        self.assertNotIn(key, g.world.tilled)
        self.assertNotIn(key, g.tilled_idle)
        self.assertTrue(g._save())
        self.assertEqual(self.bak.read_bytes(), good)

    def test_failed_domain_load_restores_all_live_objects(self):
        g = self.g
        g.gold = 878
        prior = (g.world, g.players, g.look, g.time)
        raw = json.loads(self.main.read_bytes())
        raw["guests"] = "bad"
        self.main.write_text(json.dumps(raw), encoding="utf-8")
        self.assertFalse(g.quick_load())
        self.assertEqual(g.gold, 878)
        for a, b in zip(prior, (g.world, g.players, g.look, g.time)):
            self.assertIs(a, b)
        self.assertTrue(g.load_failed)
        self.assertFalse(g._save())
        g.draw()

    def test_domain_failure_tries_the_last_good_farm(self):
        g = self.g
        g.gold = 540
        self.assertTrue(g._save())
        previous = self.bak.read_bytes()
        broken = json.loads(self.main.read_bytes())
        broken["guests"] = "bad"
        self.main.write_text(json.dumps(broken), encoding="utf-8")
        # Production hooks track exceptions rather than immediately raising.
        with patch("src.systems.hooks._STRICT", False):
            self.assertTrue(g.quick_load())
        self.assertTrue(g.save_recovered)
        self.assertEqual(g.gold, json.loads(previous)["gold"])
        self.assertEqual(self.corrupt.read_bytes(), self.main.read_bytes())
        g.gold += 2
        self.assertTrue(g._save())
        self.assertEqual(self.bak.read_bytes(), previous)
        g.draw()

    def test_invalid_json_and_schema_are_locked_until_confirmed_new(self):
        g = self.g
        self.bak.write_bytes(b'not JSON')
        original = json.loads(self.main.read_bytes())
        for bad in ([], {}, {"gold": False}, {"save_schema": 1, "gold": 1},
                    dict(original, time=dict(original["time"], day=-1)),
                    dict(original, mine_level=10**20),
                    dict(original, players=[{}]), dict(original, active_quests=[{}])):
            with self.subTest(bad_type=type(bad)):
                raw = json.dumps(bad).encode()
                self.main.write_bytes(raw)
                self.assertFalse(g.quick_load())
                self.assertTrue(g.load_failed)
                self.assertFalse(g._save())
                self.assertEqual(self.main.read_bytes(), raw)
        boot = Game()
        self.assertTrue(boot.load_failed)
        boot.begin_play()
        self.assertFalse(boot._save())
        self.assertTrue(boot.new_game())
        self.assertFalse(boot.load_failed)
        self.assertEqual(boot.gold, savegame.load_game()["gold"])

    def test_invalid_backpack_or_ledger_recovers_before_play(self):
        g = self.g
        g.players[1].inv.add("wood", 13)
        g.valley["harvest"] = 5
        self.assertTrue(g._save())
        good = self.main.read_bytes()
        self.bak.write_bytes(good)
        for field in ("inv", "harvest", "claimed"):
            with self.subTest(field=field):
                broken = json.loads(good)
                if field == "inv":
                    broken["players"][1]["inv"] = {}
                else:
                    broken["valley"][field] = "bad"
                raw = json.dumps(broken).encode()
                self.main.write_bytes(raw)
                self.assertTrue(g.quick_load())
                self.assertTrue(g.save_recovered)
                self.assertEqual(g.players[1].inv.count("wood"), 13)
                self.assertEqual(g.guest_level(), 3)
                self.assertEqual(self.corrupt.read_bytes(), raw)
                g.gold += 1
                self.assertTrue(g._save())
                self.assertEqual(self.bak.read_bytes(), good)

    def test_migrate_farm_pair_independently_of_settings(self):
        with tempfile.TemporaryDirectory() as home:
            old, newer, dst = (Path(home, name) for name in
                               ("NaiwaValley", "NaiwaValley-0.3", "NaiwaValley-0.4"))
            for path in (old, newer, dst):
                path.mkdir()
            main, bak, settings = dst / "savegame.json", dst / "savegame.bak", dst / "settings.json"
            (old / main.name).write_bytes(b'{"gold": 131}')
            (old / bak.name).write_bytes(b'{"gold": 72}')
            (newer / settings.name).write_bytes(b'{"music": 0.1}')
            with patch.multiple(savegame, _DIR=str(dst), SAVE_PATH=str(main),
                                BAK_PATH=str(bak), SETTINGS_PATH=str(settings)):
                write = savegame._atomic_write

                def interrupt_backup(path, raw):
                    if path == str(bak):
                        raise OSError("disk full")
                    write(path, raw)

                with patch.object(savegame, "_atomic_write", side_effect=interrupt_backup):
                    savegame._migrate_once()
                self.assertTrue(main.exists())
                self.assertFalse(bak.exists())
                self.assertFalse((dst / ".migrated").exists())
                savegame._migrate_once()
                self.assertEqual(savegame.load_game(), {"gold": 131})
                self.assertEqual(bak.read_bytes(), (old / bak.name).read_bytes())
                self.assertEqual(savegame.load_settings(), {"music": 0.1})
                bak.unlink()
                (dst / ".migrated").unlink()
                main.write_bytes(b'{"gold": 222}')
                savegame._migrate_once()
                self.assertEqual(savegame.load_game(), {"gold": 222})
                self.assertFalse(bak.exists())
                # A backup-only 0.3 farm must not be hidden by an older primary.
                for path in (main, settings, dst / ".migrated"):
                    path.unlink()
                (newer / settings.name).replace(old / settings.name)
                (newer / bak.name).write_bytes(b'{"gold": 590}')
                savegame._migrate_once()
                self.assertFalse(main.exists())
                self.assertEqual(savegame.load_game(), {"gold": 590})
                self.assertEqual(savegame.load_settings(), {"music": 0.1})

    def test_migration_legacy_farm_and_future_version_lock(self):
        old = self.root.parent / "NaiwaValley-0.3" / "savegame.json"
        old.parent.mkdir(exist_ok=True)
        old.write_bytes(b'{"gold": 73}')
        self.main.unlink()
        (self.root / ".migrated").unlink(missing_ok=True)
        savegame._migrate_once()
        self.assertTrue(self.g.quick_load())
        self.assertEqual(self.g.gold, 73)
        self.assertTrue(self.g._save())
        self.assertEqual(old.read_bytes(), b'{"gold": 73}')
        future = b'{"save_schema": 99, "gold": 512}'
        self.main.write_bytes(future)
        self.assertFalse(self.g.quick_load())
        self.assertFalse(self.g.new_game())
        self.assertEqual(self.main.read_bytes(), future)
        self.main.replace(self.bak)
        self.assertFalse(self.g.quick_load())
        self.assertFalse(self.g.new_game())
        self.assertEqual(self.bak.read_bytes(), future)

    def test_failed_replace_and_fsync_leave_current_farm_intact(self):
        g = self.g
        original = self.main.read_bytes()
        g.gold = 721
        world = g.world
        replace = os.replace

        def fail_main(src, dst):
            if Path(dst) == self.main:
                raise OSError("disk full")
            replace(src, dst)

        with patch.object(os, "replace", side_effect=fail_main):
            self.assertFalse(g.new_game())
            self.assertIs(world, g.world)
            self.assertEqual(g.gold, 721)
            self.assertFalse(g._save())
        with patch.object(os, "fsync", side_effect=OSError("not durable")):
            self.assertFalse(g._save())
        self.assertFalse(list(self.root.glob(".naiwa-*.tmp")))
        self.assertEqual(self.main.read_bytes(), original)

    def test_save_hook_failure_keeps_progress(self):
        original = self.main.read_bytes()
        self.g.gold = 555
        with patch.object(self.g, "_on_save_coop", side_effect=ValueError("bad hook")):
            self.assertFalse(self.g._save())
        self.assertEqual(self.main.read_bytes(), original)

    def test_demo_and_lan_client_cannot_overwrite(self):
        g = self.g
        original = self.main.read_bytes()
        self.press(pg.K_F9)
        self.assertTrue(g.demo)
        self.assertFalse(g._save())
        self.assertFalse(g.new_game())
        self.press(pg.K_F6)
        self.assertFalse(g.demo)
        g.net_mode = "client"
        g._net_client_session = True
        g.gold += 900
        self.assertFalse(g._save())
        self.assertFalse(g.new_game())
        self.assertFalse(g.quick_load())
        g.net_stop()
        self.assertEqual(self.main.read_bytes(), original)
        self.assertEqual(g.gold, json.loads(original)["gold"])

    def test_settings_failure_and_invalid_input(self):
        self.assertTrue(self.g.save_settings())
        initial = savegame.load_settings()
        with patch.object(os, "replace", side_effect=OSError("disk full")):
            self.assertFalse(savegame.save_settings({"music": 0.0}))
        self.assertEqual(initial, savegame.load_settings())
        for text in ('{"master":"quiet"}', '{"keys":{"p1":[]}}', '[]', '{"music":NaN}'):
            Path(savegame.SETTINGS_PATH).write_text(text, encoding="utf-8")
            self.assertIsNone(savegame.load_settings())

    def test_old_bindings_repair_only_shortcuts_and_conflicts(self):
        from src.settings import P1_KEYS, P2_KEYS, DEFAULT_P1_KEYS, DEFAULT_P2_KEYS

        with patch.dict(P1_KEYS, DEFAULT_P1_KEYS), patch.dict(P2_KEYS, DEFAULT_P2_KEYS):
            self.g._apply_settings({"keys": {
                "p1": {"prev": pg.K_2, "action": pg.K_g, "next": pg.K_m, "emote": pg.K_z,
                       "left": 10**60, "right": -100, "down": 99999},
                "p2": {"emote": pg.K_UNKNOWN, "up": pg.K_x, "down": pg.K_DOWN}}})
            self.assertEqual(P1_KEYS, dict(DEFAULT_P1_KEYS, emote=pg.K_z))
            self.assertEqual(P2_KEYS, dict(DEFAULT_P2_KEYS, up=pg.K_x))
            # No reserved key: action clashes with P2, then falls back onto
            # the custom 'prev' key. Neither player's valid remap should move.
            self.g._apply_settings({"keys": {"p1": {"action": pg.K_RETURN, "prev": pg.K_SPACE}}})
            self.assertEqual(P1_KEYS, dict(DEFAULT_P1_KEYS, emote=pg.K_z))
            self.assertEqual(P2_KEYS, dict(DEFAULT_P2_KEYS, up=pg.K_x))


if __name__ == "__main__":
    unittest.main(verbosity=2)
