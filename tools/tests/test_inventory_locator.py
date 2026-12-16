"""Inventory locator: independent cursors, live registries, zero automatic swaps."""
from contextlib import contextmanager
from unittest.mock import patch

import pygame as pg

from src import wood
from src.inventory import HOTBAR_SIZE as HOT, Inventory
from src.inventory_locator import ALL, CATEGORIES, category, positions
from src.inventory_screen import InventoryScreen, ROWS
from src.loot import MATERIALS
from src.settings import P1_KEYS, P2_KEYS


def run(g, check, H):
    @contextmanager
    def fresh():
        with patch.object(g.players[0], "inv", Inventory()), \
                patch.object(g.players[1], "inv", Inventory()), \
                patch.object(g, "state", "inventory"), patch.object(g, "net_mode", None), \
                patch.object(g, "inv_screen", InventoryScreen(g)):
            yield g.inv_screen

    def press(screen, key):
        screen.handle_event(pg.event.Event(pg.KEYDOWN, key=key))

    def choose(screen, side, kind):
        index = len(CATEGORIES) if kind == "下一件" else CATEGORIES.index(kind)
        pos = screen.panes[side].finder_rect(index).center
        screen.handle_event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=pos))

    def snapshot(pane):
        inv = pane.inv
        return inv.hotbar() + inv.backpack(), dict(inv.items), inv.selected

    def dual():
        with fresh() as screen:
            a, b = screen.panes
            for i in range(HOT * (ROWS + 1)):
                a.inv.add(f"slot_{i}", i+1)
            a.inv.add("seed:potato", 7)
            b.inv.add("carp", 4)
            b.inv.add("salmon", 8)
            before = [snapshot(pane) for pane in screen.panes]
            press(screen, P1_KEYS["action"])
            choose(screen, 0, "种子")
            choose(screen, 1, "鱼获")
            for i in range(3):
                choose(screen, 0, "下一件")
            assert a.held == ("hot", 0) and a._entry(a.cursor) == ("item", "seed:potato")
            assert a.bp_top > 0 and a.bounds.contains(a.slot_rect(*a.cursor))
            assert b.cursor == ("hot", 9) and b.bp_top == 0
            choose(screen, 1, "鱼获")
            assert b.cursor == ("bp", 0) and a.held == ("hot", 0)
            assert before == [snapshot(pane) for pane in screen.panes]
            src = a.cursor
            press(screen, P1_KEYS["action"])
            assert a._entry(src) == ("tool", "hoe") and a.inv.hotbar()[0] == ("item", "seed:potato")
            assert snapshot(b) == before[1]
            press(screen, pg.K_ESCAPE)
            assert g.state == "play" and a.find == b.find == ALL

    def live():
        with fresh() as screen, patch.dict(P2_KEYS, {"prev": pg.K_v, "emote": pg.K_y}):
            a, b = screen.panes
            choose(screen, 0, "鱼获")
            assert a.find == ALL
            press(screen, pg.K_v)
            assert b.find == "种子" and a.find == ALL
            press(screen, pg.K_y)
            assert b._entry(b.cursor) == ("item", "seed:strawberry")
            for key in ("seed:carrot", "seed:strawberry", "seed:sunflower"):
                b.inv.remove(key, b.inv.count(key))
            b.draw(g.screen, 0, (-1, -1))
            assert b.find == ALL and b._entry(b.cursor)
            with patch.dict(MATERIALS, {"new_ore": {"label": "New Ore", "sell": 4}}):
                b.inv.add("new_ore")
                choose(screen, 1, "材料")
                assert b._entry(b.cursor) == ("item", "new_ore")

    def layout():
        with fresh() as screen, patch.object(g, "reduce_motion", True, create=True):
            a, b = screen.panes
            counts = 1234567890123456789
            for item in ("iron", "carp", "corn", "fried_egg", "milk"):
                a.inv.add(item, counts)
            b.inv.add("carp", 5)
            categories = positions(a.inv.hotbar(), a.inv.backpack())
            assert all(categories.values())
            for kind, found in categories.items():
                assert all(category(a._entry(pos)) == kind for pos in found if kind != ALL)
            choose(screen, 0, "材料")
            choose(screen, 1, "鱼获")
            for pane in screen.panes:
                rects = [pane.finder_rect(i) for i in range(len(CATEGORIES)+1)]
                assert all(pane.bounds.contains(r) and len(r.collidelistall(rects)) == 1 for r in rects)
                assert rects[0].top > pane.slot_rect("bp", HOT*ROWS-1).bottom
                assert rects[-1].bottom < pane.y0 + 440
            with patch.object(wood, "text", wraps=wood.text) as draw:
                screen.draw(g.screen)
                lines = [c.args[1] for c in draw.call_args_list]
            assert "铁矿" in lines and "鲤鱼" in lines
            label, info = a._entry_info(("item", "iron"))
            assert info.endswith(" G") and info.split("     ")[-1] in lines
            assert any(f"{counts:,}" in line for line in lines)
            H.shot(g, "inventory_locator")
            screen.update(.42)
            first = pg.image.tobytes(g.screen, "RGB")
            screen.draw(g.screen)
            assert pg.image.tobytes(g.screen, "RGB") == first

    check("two-player category jumps preserve ownership and real swap slots", dual)
    check("inventory locator adapts to rebindings, custom loot and emptied categories", live)
    check("inventory chips, Chinese details, exact large totals and reduced motion", layout)
