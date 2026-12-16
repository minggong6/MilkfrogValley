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

    def footer_matches_buyer():
        from src import ui_kit
        from src.settings import P2_KEYS

        shop = ShopMenu()
        shop.build("Spring", False, "Shipping Bin")
        with patch.dict(P2_KEYS, {"action": pg.K_k, "prev": pg.K_COMMA}), \
                patch.object(ui_kit, "blit_text", wraps=ui_kit.blit_text) as draw:
            g.ui.draw_shop(g.screen, shop, 1)
            labels = [c.args[2] for c in draw.call_args_list]
            assert any("K 确认" in label and "逗号" in label for label in labels)
            assert not any("空格 确认" in label for label in labels)
            draw.reset_mock()
            shop.build_sell(g.players[1])
            g.ui.draw_shop(g.screen, shop, 1)
            labels = [c.args[2] for c in draw.call_args_list]
            assert any("Shift+K 卖一组" in label for label in labels)

    def pointer_safe_sale():
        from src import shop_layout as layout
        p = g.players[0]
        shop = ShopMenu()
        shop.build("Spring", False, "Shipping Bin")

        def event(kind, pos):
            pg.event.post(pg.event.Event(kind, button=1, pos=pos))
            g.handle_events()

        def click(pos):
            event(pg.MOUSEBUTTONDOWN, pos)
            event(pg.MOUSEBUTTONUP, pos)

        with patch.object(g, "state", "shop"), patch.object(g, "shop", shop), \
                patch.object(g, "net_mode", None), patch.object(g, "shop_buyer", 0), \
                patch.object(g, "gold", 200), patch.object(p, "inv", Inventory()), \
                patch.object(g, "emit"), patch.object(g.ui, "messages", []):
            p.inv.add("stone", 3)
            _, _, rows = layout.rows(shop)
            pos = next(rect.center for i, rect in rows if shop.options[i][2] == "sellmenu")
            click(pos)
            assert shop.mode == "main"
            click(layout.CONFIRM.center)
            assert shop.mode == "sell"
            _, _, rows = layout.rows(shop)
            pos = next(rect.center for i, rect in rows if shop.options[i][2] == "sellitem:stone")
            click(pos)
            event(pg.MOUSEBUTTONDOWN, layout.CONFIRM.center)
            event(pg.MOUSEBUTTONUP, pos)
            assert p.inv.count("stone") == 3 and g.gold == 200
            click(layout.CONFIRM.center)
            assert p.inv.count("stone") == 2 and g.gold > 200
            g.ui.draw_shop(g.screen, shop, 0)
            H.shot(g, "shop_pointer")
            click(layout.BACK.center)
            assert shop.mode == "main" and shop.options[shop.sel][2] == "sellmenu"
            click(layout.CLOSE.center)
            assert g.state == "play"

    def bulk_preview():
        p, q = g.players
        shop = ShopMenu()
        shop.build("Spring", False, "Shipping Bin")
        shop.sel = next(i for i, row in enumerate(shop.options) if row[2] == "sell")
        with patch.object(g, "state", "shop"), patch.object(g, "shop", shop), \
                patch.object(g, "net_mode", None), patch.object(g, "gold", 200), \
                patch.object(p, "inv", Inventory()), patch.object(q, "inv", Inventory()), \
                patch.object(g, "emit"), patch.object(g.ui, "messages", []):
            p.inv.add("stone", 3)
            p.inv.add("fried_egg", 1)
            q.inv.add("wood", 2)
            g.shop_input(pg.K_RETURN)
            assert shop.sale_quote and not shop.sale_choice and g.gold == 200
            g.ui.draw_shop(g.screen, shop, 0)
            H.shot(g, "bulk_sale_preview")
            g.shop_input(pg.K_RETURN)
            assert shop.sale_quote is None and p.inv.count("stone") == 3
            g.shop_input(pg.K_RETURN)
            g.shop_input(pg.K_RIGHT)
            p.inv.add("stone", 1)
            g.shop_input(pg.K_RETURN)
            assert shop.sale_quote and not shop.sale_choice and g.gold == 200
            g.shop_input(pg.K_RIGHT)
            award = sum(row[2] * row[3] for row in shop.sale_quote)
            g.shop_input(pg.K_RETURN)
            assert shop.sale_quote is None and g.gold == 200 + award
            assert p.inv.count("stone") == q.inv.count("wood") == 0
            assert p.inv.count("fried_egg") == 1

    check("keyboard overlay: IME only activates for a focused text field", text_focus)
    check("shipping bin: P1/P2 arrows, return, rebind and no auto-sell", shipping_bin)
    check("shipping bin: footer follows the opening farmer's live bindings", footer_matches_buyer)
    check("shipping bin: mouse selection and release require deliberate confirmation", pointer_safe_sale)
    check("shipping bin: bulk sale previews both players, cancels and rechecks the quote", bulk_preview)
