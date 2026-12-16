"""Local play HUD: safe clicks and independent previews in both toolbars."""
from contextlib import contextmanager
from unittest.mock import patch

import pygame as pg

from src import farm_hud as hud
from src.inventory import Inventory
from src.timesystem import TimeSystem
from src.ui.meme_overlay import MemeOverlay


def run(g, check, H):
    @contextmanager
    def fresh():
        with patch.object(g, "state", "play"), patch.object(g, "meme", MemeOverlay()), \
                patch.object(g, "time", TimeSystem()), patch.object(g, "net_mode", None), \
                patch.object(g, "weather", "sunny"), patch.object(g, "weather_tomorrow", "rain"), \
                patch.object(g, "gold", 300), patch.object(g.ui, "_gold_last", None), \
                patch.object(g.ui, "_gold_disp", 300), \
                patch.object(g.ui, "_coin_at", None, create=True), \
                patch.object(g, "_almanac_open", False, create=True), \
                patch.object(g, "reduce_motion", False, create=True), \
                patch.object(g.players[0], "inv", Inventory()), \
                patch.object(g.players[1], "inv", Inventory()):
            yield

    def click(rect):
        pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        g.handle_events()

    def hit_targets():
        with fresh(), patch.object(g, "player_action") as world:
            for box in (hud._STATUS, hud._RANK, hud._CLOCK):
                click(box)
            with patch("pygame.key.get_pressed", return_value=H.Keys([pg.K_m])):
                click(pg.Rect(hud._MINIMAP.left, hud._MINIMAP.bottom-6, 4, 4))
            world.assert_not_called()
            click(g.screen.get_rect())
            world.assert_called_once_with(0)
            for mode in ("host", "client"):
                g.net_mode = mode
                assert not hud.click_hotbar(g, hud._CLOCK.center)

    def numbers():
        with fresh():
            g.gold = 1234567890123456789
            g.players[1].inv.add("iron", g.gold)
            g.players[1].inv.selected = 9
            assert hud.selected_name(g.players[1]) == "铁矿"
            for side in (0, 1):
                pointer = hud.slot_rect(side, g.players[side].inv.selected, True).center
                with patch("pygame.mouse.get_pos", return_value=pointer), \
                        patch.object(hud, "text", wraps=hud.text) as painted, \
                        patch.object(g, "hud_reserve", wraps=g.hud_reserve) as reserved:
                    g.draw()
                    labels = [c.args[1] for c in painted.call_args_list]
                    expected = f"× {g.gold:,}" if side else "基础工具"
                    assert expected in labels and "已装备" in labels
                    tooltip = next(pg.Rect(c.args[0]) for c in reserved.call_args_list
                                   if pg.Rect(c.args[0]).size == (280, 64))
                    assert g.screen.get_rect().contains(tooltip)
                    assert tooltip.bottom < hud.hotbar_rect(side).top
                    assert not tooltip.colliderect(pg.Rect(279, 589, 722, 36))
                    assert g.ui._gold_disp == g.gold
            H.shot(g, "hud_item_details")
            g.reduce_motion = True
            g.gold += 1
            hud.clock(g, g.screen)
            assert g.ui._coin_at is None and g.ui._gold_disp == g.gold

    check("date, balance, player and minimap clicks never use P1's tool", hit_targets)
    check("co-op slot details, translated quantities and reduced motion", numbers)
