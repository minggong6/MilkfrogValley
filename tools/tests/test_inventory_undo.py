"""Moving stacks cannot retarget a held item; undo is one player at a time."""
from contextlib import contextmanager
from unittest.mock import patch

import pygame as pg

from src.inventory import Inventory
from src.inventory_screen import UNDO_KEYS
from src.settings import P1_KEYS, P2_KEYS
from src.ui.meme_overlay import MemeOverlay


def run(g, check, H):
    @contextmanager
    def fresh():
        with patch.object(g, "state", "play"), patch.object(g, "inv_screen", None), \
                patch.object(g, "meme", MemeOverlay()), patch.object(g, "net_mode", None), \
                patch.object(g.menu, "_held", set()), \
                patch.object(g.players[0], "inv", Inventory()), \
                patch.object(g.players[1], "inv", Inventory()):
            for p in g.players:
                for i, item in enumerate(("carp", "wood", "stone", "corn", "fried_egg")):
                    p.inv.add(item, (i+1)*2)
            g._open_inventory()
            yield g.inv_screen

    def event(kind, **fields):
        pg.event.post(pg.event.Event(kind, **fields))
        g.handle_events()

    def click(rect):
        event(pg.MOUSEBUTTONDOWN, pos=rect.center, button=1)
        event(pg.MOUSEBUTTONUP, pos=rect.center, button=1)

    def key(code):
        for kind in (pg.KEYDOWN, pg.KEYUP):
            event(kind, key=code, mod=0, scancode=39)

    def order(pane):
        return pane.inv.hotbar() + pane.inv.backpack()

    def changed():
        with fresh() as screen:
            a, b = screen.panes
            p2 = order(b)
            src = a.slot_rect("bp", 0)
            click(src)
            assert a._entry(a.held) == ("item", "wood")
            a.inv.remove("wood", 4)
            state = order(a)
            # Stone is now in Wood's old slot. It must not be equipped by
            # confirming the earlier mouse click (the released game did).
            click(a.slot_rect("hot", 0))
            assert a.held is None and order(a) == state and order(b) == p2
            assert a.feedback == "拿起的物品已变化，已取消"
            click(a.slot_rect("hot", 0))
            a.player.inv.move_slot(0, 1)
            state = order(a)
            key(P1_KEYS["action"])
            assert a.held is None and order(a) == state

    def undo():
        with fresh() as screen:
            a, b = screen.panes
            orders = [order(a), order(b)]
            gold = g.gold
            amounts = [p.inv.items.copy() for p in screen.panes]
            click(a.slot_rect("bp", 0)); click(a.slot_rect("hot", 1))
            key(P2_KEYS["action"])
            key(P2_KEYS["right"])
            key(P2_KEYS["action"])
            a_after, b_after = order(a), order(b)
            assert a_after != orders[0] and b_after != orders[1]
            g.draw()
            H.shot(g, "inventory_undo_ready")
            click(a.undo_rect())
            assert order(a) == orders[0] and order(b) == b_after
            assert a.feedback == "已撤回这次交换" and b.feedback == "已交换，可撤回"
            event(pg.KEYDOWN, key=UNDO_KEYS[1], mod=0, scancode=59)
            assert order(b) == orders[1]
            click(b.slot_rect("hot", 0)); click(b.slot_rect("hot", 2))
            b_after = order(b)
            # Simulate Windows SDL auto-repeat without a repeat attribute.
            event(pg.KEYDOWN, key=UNDO_KEYS[1], mod=0, scancode=59)
            assert order(b) == b_after
            event(pg.KEYUP, key=UNDO_KEYS[1], mod=0, scancode=59)
            key(UNDO_KEYS[1])
            assert order(b) == orders[1]
            assert [p.inv.items for p in screen.panes] == amounts and g.gold == gold
            assert not any(p._undo for p in screen.panes)
            g.draw()
            H.shot(g, "inventory_undo_restored")

    def protect_undo():
        with fresh() as screen, patch.dict(P2_KEYS, {"action": UNDO_KEYS[0]}):
            a, b = screen.panes
            click(a.slot_rect("hot", 0)); click(a.slot_rect("bp", 1))
            a.inv.remove("stone", a.inv.count("stone"))
            state = order(a)
            click(a.undo_rect())
            assert order(a) == state and a.feedback == "物品已变化，不能撤回"
            key(UNDO_KEYS[0])
            assert b.held == ("hot", 0) and a.held is None
            key(UNDO_KEYS[0])
            source, target = a.slot_rect("hot", 1), a.slot_rect("hot", 2)
            event(pg.MOUSEBUTTONDOWN, pos=source.center, button=1)
            # Switching the actual owner inventory while the pointer is held
            # must not rearrange the new inventory, even with identical icons.
            a.player.inv = Inventory()
            snapshot = order(a)
            event(pg.MOUSEMOTION, pos=target.center, rel=(53,0), buttons=(1,0,0))
            event(pg.MOUSEBUTTONUP, pos=target.center, button=1)
            assert order(a) == snapshot and a.feedback == "拖动的物品已变化，已取消"
            click(a.slot_rect("hot", 0)); click(a.slot_rect("hot", 1))
            assert a._undo
            key(pg.K_ESCAPE)
            assert g.state == "play" and a._undo is None

    check("replacement in a held cell never becomes the moved item", changed)
    check("each player can undo one move by mouse or F key; repeats cannot undo another", undo)
    check("undo rejects stale cells, yields to a rebind and does not cross inventory sessions", protect_undo)
