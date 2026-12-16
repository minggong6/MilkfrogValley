"""Drag and keyboard regressions over two independent real inventories."""
from types import SimpleNamespace
from unittest.mock import patch

import pygame as pg

from src.inventory import Inventory
from src.inventory_screen import InventoryScreen
from src.settings import P1_KEYS, P2_KEYS


def run(g, check, H):
    def setup():
        a, b = Inventory(), Inventory()
        a.add("stone", 7)
        a.add("wood", 4)
        return a, b

    def events(screen):
        def point(kind, p, button=1):
            kwargs = {"pos": p, "button": button} if kind != pg.MOUSEMOTION else {
                "pos": p, "rel": (12, 4), "buttons": (1, 0, 0)
            }
            screen.handle_event(pg.event.Event(kind, **kwargs))
        return point

    def moves():
        a, b = setup()
        with patch.object(g.players[0], "inv", a), patch.object(g.players[1], "inv", b):
            screen = InventoryScreen(g)
            p1, p2 = screen.panes
            point = events(screen)
            start, end = p1.slot_rect("bp", 0).center, p1.slot_rect("hot", 0).center
            before_a, before_b = dict(a.items), dict(b.items)
            left = a.hotbar()[0]
            right = a.backpack()[0]
            point(pg.MOUSEBUTTONDOWN, start)
            point(pg.MOUSEMOTION, end)
            assert screen.drag.moving and a.hotbar()[0] == left
            screen.draw(g.screen)
            H.shot(g, "inventory_drag_hover")
            point(pg.MOUSEBUTTONUP, end)
            assert a.hotbar()[0] == right and a.backpack()[0] == left
            assert dict(a.items) == before_a and dict(b.items) == before_b
            # Drop outside, over the other farmer or onto stale data: no swap.
            order = a.hotbar() + a.backpack()
            for bad in ((0, 0), p2.slot_rect("hot", 1).center):
                point(pg.MOUSEBUTTONDOWN, end)
                point(pg.MOUSEMOTION, bad)
                point(pg.MOUSEBUTTONUP, bad)
                assert a.hotbar() + a.backpack() == order
            point(pg.MOUSEBUTTONDOWN, end)
            point(pg.MOUSEMOTION, start)
            a.remove(right[1], a.count(right[1]))
            after = a.hotbar() + a.backpack()
            point(pg.MOUSEBUTTONUP, start)
            assert a.hotbar() + a.backpack() == after

    def keyboard():
        a, b = setup()
        with patch.object(g.players[0], "inv", a), patch.object(g.players[1], "inv", b), \
                patch.object(g, "state", "inventory"), \
                patch.dict(P1_KEYS, {"action": pg.K_i}), patch.object(g.menu, "_held", set()):
            screen = InventoryScreen(g)
            p1, p2 = screen.panes
            point = events(screen)
            def press(key, state=pg.KEYDOWN):
                e = pg.event.Event(state, key=key, scancode=44)
                if not g.menu.block_repeat(e):
                    screen.handle_event(e)
            assert p2.cursor == ("hot", 0)
            press(P2_KEYS["right"])
            assert p2.cursor == ("hot", 1) and p1.cursor == ("hot", 0)
            press(pg.K_i)
            assert p1.held == ("hot", 0) and g.state == "inventory"
            press(pg.K_i)
            assert p1.held == ("hot", 0), "a held key must not drop the stack"
            press(pg.K_i, pg.KEYUP)
            press(P1_KEYS["right"])
            assert p1.cursor == ("hot", 1)
            press(pg.K_i)
            press(pg.K_i, pg.KEYUP)
            assert p1.held is None and a.hotbar()[1] == ("tool", "hoe")
            # A click still offers single-click pick rather than starting a drag.
            pos = p2.slot_rect("hot", 1).center
            point(pg.MOUSEBUTTONDOWN, pos)
            point(pg.MOUSEBUTTONUP, pos)
            assert p2.held == ("hot", 1)
            point(pg.MOUSEBUTTONDOWN, pos, 3)
            assert p2.held is None
            point(pg.MOUSEBUTTONDOWN, pos)
            point(pg.MOUSEMOTION, p2.slot_rect("hot", 3).center)
            screen.handle_event(pg.event.Event(pg.WINDOWFOCUSLOST))
            assert screen.drag is None
            press(pg.K_ESCAPE)
            assert g.state == "play"

    check("inventory drag: visible ghost, same-owner swap and safe invalid drop", moves)
    check("inventory keyboard: both players, I rebound, repeat, focus and click parity", keyboard)
