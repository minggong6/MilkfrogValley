"""Large real backpacks: dragging and rebound keys can reach every row."""
from contextlib import contextmanager
from unittest.mock import patch

import pygame as pg

from src.inventory import HOTBAR_SIZE as HOT, Inventory
from src.inventory_screen import EDGE_REPEAT, EDGE_WAIT, ROWS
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
            for i, p in enumerate(g.players):
                for j in range(75):
                    p.inv.add(f"preview_{i}_{j}", j+1)
            g._open_inventory()
            yield g.inv_screen

    def send(kind, **fields):
        pg.event.post(pg.event.Event(kind, **fields))
        g.handle_events()

    def click(pos):
        send(pg.MOUSEBUTTONDOWN, pos=pos, button=1)
        send(pg.MOUSEBUTTONUP, pos=pos, button=1)

    def key(code, mod=0):
        for kind in (pg.KEYDOWN, pg.KEYUP):
            send(kind, key=code, mod=mod, scancode=code)

    def drag_pages():
        with fresh() as screen:
            a, b = screen.panes
            original = a.inv.hotbar() + a.inv.backpack(), b.inv.hotbar() + b.inv.backpack()
            source = ("hot", 3)
            start = a.slot_rect(*source).center
            edge = a.slot_rect("bp", 2*HOT).move(0, -3).midbottom
            send(pg.MOUSEBUTTONDOWN, pos=start, button=1)
            send(pg.MOUSEMOTION, pos=edge, rel=(0, 0), buttons=(1, 0, 0))
            screen.update(EDGE_WAIT*.8)
            assert (a.bp_top, b.bp_top) == (0, 0)
            screen.update(EDGE_WAIT*.3)
            assert (a.bp_top, b.bp_top) == (1, 0)
            screen.update(EDGE_REPEAT*1.1)
            assert (a.bp_top, b.bp_top) == (2, 0)
            assert screen.drag.source == source
            assert (a.inv.hotbar()+a.inv.backpack(), b.inv.hotbar()+b.inv.backpack()) == original
            g.draw()
            H.shot(g, "inventory_drag_pages")
            dest = ("bp", 2*HOT+4)
            send(pg.MOUSEMOTION, pos=a.slot_rect(*dest).center, rel=(0, 0), buttons=(1, 0, 0))
            screen.update(1.)
            assert a.bp_top == 2
            send(pg.MOUSEBUTTONUP, pos=a.slot_rect(*dest).center, button=1)
            expected = list(original[0])
            expected[3], expected[HOT+dest[1]] = expected[HOT+dest[1]], expected[3]
            assert a.inv.hotbar() + a.inv.backpack() == expected
            assert b.inv.hotbar() + b.inv.backpack() == original[1]

    def page_cursor():
        with fresh() as screen, patch.dict(P2_KEYS, {"up": pg.K_y, "down": pg.K_j}):
            a, b = screen.panes
            first = a.inv.hotbar() + a.inv.backpack(), b.inv.hotbar() + b.inv.backpack()
            key(P2_KEYS["right"])
            key(P2_KEYS["down"], pg.KMOD_LSHIFT)
            assert b.cursor == ("bp", 1)
            key(P2_KEYS["down"], pg.KMOD_LSHIFT)
            assert b.cursor == ("bp", ROWS*HOT+1) and b.bp_top == ROWS
            key(P1_KEYS["down"], pg.KMOD_RSHIFT)
            key(P1_KEYS["down"], pg.KMOD_RSHIFT)
            assert a.cursor == ("bp", ROWS*HOT) and a.bp_top == ROWS
            key(P2_KEYS["up"], pg.KMOD_LSHIFT)
            key(P2_KEYS["up"], pg.KMOD_LSHIFT)
            assert b.cursor == ("hot", 1) and b.bp_top == 0 and a.bp_top == ROWS
            click((b.scroll_rect().centerx, b.scroll_rect().bottom-4))
            assert b.bp_top == 1
            click((b.scroll_rect().centerx, b.scroll_rect().bottom-17))
            assert b.bp_top == b._max_scroll()
            assert first == (a.inv.hotbar() + a.inv.backpack(), b.inv.hotbar() + b.inv.backpack())

    def safe_edges():
        with fresh() as screen:
            a, b = screen.panes
            start = a.slot_rect("bp", 0).center
            edge = b.slot_rect("bp", 2*HOT).move(0, -3).midbottom
            snapshots = [p.inv.hotbar() + p.inv.backpack() for p in screen.panes]
            for (event, pos) in ((pg.MOUSEBUTTONDOWN, start), (pg.MOUSEMOTION, edge)):
                kwargs = dict(button=1) if event == pg.MOUSEBUTTONDOWN else dict(rel=(0,0), buttons=(1,0,0))
                send(event, pos=pos, **kwargs)
            screen.update(1)
            assert (a.bp_top, b.bp_top) == (0,0)
            send(pg.MOUSEBUTTONUP, pos=edge, button=1)
            assert snapshots == [p.inv.hotbar() + p.inv.backpack() for p in screen.panes]
            press = a.slot_rect("bp", 2*HOT).move(0,-3).midbottom
            send(pg.MOUSEBUTTONDOWN, pos=start, button=1)
            send(pg.MOUSEMOTION, pos=press, rel=(0,0), buttons=(1,0,0))
            screen.update(1)
            assert a.bp_top == 1 and not a.visible(("bp", 0))
            send(pg.WINDOWFOCUSLOST)
            assert screen.drag is None and snapshots == [p.inv.hotbar() + p.inv.backpack() for p in screen.panes]

    check("long backpack drag auto-pages before the one deliberate swap", drag_pages)
    check("both rebound keyboards and scrollbar reach distant rows without edits", page_cursor)
    check("cross-player edges and focus loss cannot move items", safe_edges)
