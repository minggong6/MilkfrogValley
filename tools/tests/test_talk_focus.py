"""Prompt visibility, routing and range use the very same local candidates."""
from copy import copy
from types import SimpleNamespace
from unittest.mock import Mock

import pygame as pg

from src.settings import AREA_FARM, P1_KEYS, P2_KEYS, TILE
from src.talk_focus import draw_plate, prompts, target_for
from src.villagers import VILLAGERS


def run(g, check, H):
    milk = next(v for v in VILLAGERS if v.key == "fish")
    tag = ("village", milk.key)

    def place(p, x, y=9, facing=(0, 1)):
        p.x, p.y = (x+.5)*TILE, (y+.5)*TILE
        p.fx, p.fy = facing

    def fixture():
        game = copy(g)
        game._on_reset_village()
        game.state = "play"
        game.net_mode = None
        game.npcs = []
        game.forage_spawns = {}
        game.fishing = {}
        game.audio = Mock()
        game.world = copy(g.world)
        game.world.current = AREA_FARM
        game.world.farm_objects = {}
        game.world.tilled = set()
        game.world.crops = {}
        game.players = [copy(p) for p in g.players]
        for p, keys in zip(game.players, (P1_KEYS, P2_KEYS)):
            p.keys = dict(keys)
            p.sitting = None
            p.inv = Mock()
            p.inv.selected_entry.return_value = ("tool", "watering_can")
            place(p, 5, 17)
        return game, *game.players

    def approach():
        game, p, q = fixture()
        # Approach side-on, cross the exact centre, then jitter near the boundary.
        for offset, ready in ((1.6, False), (1.49, True), (0, True), (-.2, True),
                              (1.52, True), (1.74, True), (1.76, False), (1.55, False)):
            place(p, 13 + offset)
            assert (tag in prompts(game)) == ready
            assert bool(target_for(game, 0, "village")) == ready
        place(p, 13, 10, (0, -1))
        place(q, 12, 9, (1, 0))
        controls = prompts(game)[tag]
        assert [i for i, _ in controls] == [0, 1]
        s = pg.Surface((560, 140))
        r = draw_plate(s, milk.name, (280, 70), controls)
        assert draw_plate(s, milk.name, (280, 70), controls, True) == r
        assert r.midbottom == (280, 70)
        assert game._on_keydown_02_local(pg.K_e) and game._speaker == milk
        assert game._listener == 0
        game._close_skit()
        q.keys["action"] = pg.K_e
        assert "E" not in prompts(game)[tag][0][1] and "E" in prompts(game)[tag][1][1]
        assert not game._on_keydown_02_local(pg.K_e)
        assert game._interact_early_03_village(1, q) and game._listener == 1
        game._close_skit()
        game.world.tilled.add((AREA_FARM, 13, 9))
        assert tag not in prompts(game)
        assert not game._interact_early_03_village(0, p)

    def priorities():
        game, p, _ = fixture()
        game._guest_positions = lambda: iter((("whale", 15, 9),))
        place(p, 13.96)
        assert tag in prompts(game)
        place(p, 14.04)
        assert tag in prompts(game)  # tiny move cannot alternate two speakers
        place(p, 14.04, 9, (1, 0))
        assert ("guest", "whale") in prompts(game)
        game.start_guest = Mock()
        assert game._on_keydown_01_guests(pg.K_e)
        game.start_guest.assert_called_once_with("whale", 0)
        place(p, 14.04, 9, (-1, 0))
        assert not game._on_keydown_01_guests(pg.K_e)
        assert game._interact_early_03_village(0, p) and game._speaker == milk
        game._close_skit()
        place(p, 13, 10)
        game.world.tilled.add((AREA_FARM, 13, 11))
        assert not game._interact_early_03_village(0, p)
        assert prompts(game)[tag] == ((0, "P1  E"),)
        assert game._on_keydown_02_local(pg.K_e)
        game._close_skit()
        p.inv.selected_entry.return_value = ("tool", "fishing_rod")
        game.fishing[0] = SimpleNamespace(state="waiting")
        assert not prompts(game) and not game._interact_early_03_village(0, p)
        game.fishing.clear()
        for mode in ("host", "client"):
            game.net_mode = mode
            assert not prompts(game) and not game._on_keydown_01_guests(pg.K_e)
            assert not game._interact_early_03_village(0, p)

    check("talk: tile crossings, stationary badge, two listeners and rebound E", approach)
    check("talk: nearby stalls, farm work, fishing and LAN keep their priority", priorities)
