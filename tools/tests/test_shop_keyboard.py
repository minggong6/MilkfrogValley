"""Check keyboard menus without letting the Windows IME steal navigation."""
from types import SimpleNamespace
from unittest.mock import patch

import pygame as pg

from src.inventory import Inventory
from src.settings import P1_KEYS
from src.systems.shop_system import ShopMenu


def run(g, check, H):
    def text_focus():
        states = ("play", "shop", "quest", "cook", "craft", "storage", "build",
                  "inventory", "dialogue")
        with patch.object(g, "_text_input_enabled", None), patch.object(g, "state"), \
                patch.object(g, "profiles", SimpleNamespace(focus=None), create=True), \
                patch.object(pg.key, "start_text_input") as start, \
                patch.object(pg.key, "stop_text_input") as stop:
            for state in states:
                g.state = state
                g._set_text_input()
                assert not g._text_input_enabled, state
            assert start.call_count == 0 and stop.call_count == 1
            g.state = "profiles"
            g.profiles.focus = 0
            g._set_text_input()
            assert g._text_input_enabled
            g.state = "shop"
            g._set_text_input()
            assert not g._text_input_enabled
            with patch.object(g.menu, "editing_ip", True):
                g.state = "menu"
                g._set_text_input()
                assert g._text_input_enabled
            g._set_text_input()
            assert not g._text_input_enabled
            assert start.call_count == 2 and stop.call_count == 3

    def shipping_bin():
        gshop = ShopMenu()
        p = g.players[0]
        gshop.build("Spring", False, "Shipping Bin")

        def key(code, release=True):
            pg.event.post(pg.event.Event(pg.KEYDOWN, key=code, unicode="", mod=0, scancode=44))
            if release:
                pg.event.post(pg.event.Event(pg.KEYUP, key=code, mod=0))
            g.handle_events()

        with patch.object(g, "state", "shop"), patch.object(g, "shop", gshop), \
                patch.object(g, "net_mode", None), patch.object(g, "shop_buyer", 0), \
                patch.object(g, "gold", 200), patch.object(p, "inv", Inventory()), \
                patch.object(g, "emit"), patch.object(g.ui, "messages", []):
            p.inv.add("stone", 3)
            gshop.sel = next(i for i, op in enumerate(gshop.options) if op[2] == "sellmenu")
            key(pg.K_w)
            assert gshop.options[gshop.sel][2] == "leave"
            key(pg.K_DOWN)
            assert gshop.options[gshop.sel][2] == "sellmenu"
            key(pg.K_KP_ENTER)
            assert gshop.mode == "sell"
            key(pg.K_SPACE, release=False)
            key(pg.K_SPACE)
            assert p.inv.count("stone") == 2, "one physical press must not sell twice"
            key(pg.K_q)
            assert gshop.options[gshop.sel][2] == "sellmenu"
            with patch.dict(P1_KEYS, {"action": pg.K_k}):
                key(pg.K_k)
                assert gshop.mode == "sell", "a remapped confirm must still work"
            key(pg.K_ESCAPE)
            assert g.state == "play"

    check("keyboard overlay: IME only activates for a focused text field", text_focus)
    check("shipping bin: P1/P2 arrows, return, rebind and no auto-sell", shipping_bin)
