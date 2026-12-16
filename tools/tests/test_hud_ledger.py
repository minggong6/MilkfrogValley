"""Local play HUD: hit targets, calendar rollover and exact large balances."""
from contextlib import contextmanager
from unittest.mock import patch

import pygame as pg

from src import farm_hud as hud
from src.settings import DAYS_PER_SEASON, DAY_END_MIN, SEASONS, P2_KEYS
from src.timesystem import TimeSystem
from src.ui.meme_overlay import MemeOverlay


def run(g, check, H):
    @contextmanager
    def fresh():
        with patch.object(g, "state", "play"), patch.object(g, "meme", MemeOverlay()), \
                patch.object(g, "time", TimeSystem()), patch.object(g, "net_mode", None), \
                patch.object(g, "weather", "sunny"), patch.object(g, "weather_tomorrow", "rain"), \
                patch.object(g, "gold", 300), patch.object(g, "_day_gold0", 275), \
                patch.object(g, "_almanac_open", False, create=True), \
                patch.object(g, "reduce_motion", False, create=True):
            yield

    def click(rect):
        pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        g.handle_events()

    def hit_targets():
        with fresh(), patch.object(g, "player_action") as world:
            click(hud._CLOCK)
            assert g._almanac_open
            g.draw()
            assert hud._ALMANAC in g.hud_reserved()
            click(hud._ALMANAC)
            world.assert_not_called()
            g.on_keydown(hud.ALMANAC_KEY)
            assert not g._almanac_open
            click(hud._ALMANAC)
            world.assert_called_once_with(0)
            with patch.dict(P2_KEYS, {"action": hud.ALMANAC_KEY}):
                g.on_keydown(hud.ALMANAC_KEY)
                world.assert_called_with(1)
                assert not g._almanac_open
            for mode in ("host", "client"):
                g.net_mode = mode
                assert not hud.controls_key(g, hud.ALMANAC_KEY)
                assert not hud.click_hotbar(g, hud._CLOCK.center)

    def calendar():
        with fresh(), patch.object(hud, "text", wraps=hud.text) as painted:
            g.time.day = DAYS_PER_SEASON
            g.time.year = 9
            g.time.minutes = 24*60 + 10.0
            g.on_keydown(hud.ALMANAC_KEY)
            assert g._almanac_open
            for i in range(len(SEASONS)):
                g.time.season_idx = i
                painted.reset_mock()
                hud.almanac(g, g.screen)
                labels = [c.args[1] for c in painted.call_args_list]
                assert f"{hud.SEASONS[SEASONS[(i+1) % len(SEASONS)]]} 1 日" in labels
                assert "本季最后一天" in labels and "+25 G" in labels
                assert "1 小时 50 分" in labels
                assert g.time.year == 9 and g.time.day == DAYS_PER_SEASON
            g.draw()
            H.shot(g, "hud_calendar")
            g.time.minutes = DAY_END_MIN - .5
            g.gold = 0
            g.weather_tomorrow = "invalid"
            painted.reset_mock()
            hud.almanac(g, g.screen)
            labels = [c.args[1] for c in painted.call_args_list]
            assert "未知" in labels and "-275 G" in labels and "0 小时 01 分" in labels
            assert g.weather_tomorrow == "invalid" and g._day_gold0 == 275

    def amounts():
        with fresh():
            assert not hud._CLOCK.colliderect(hud._ALMANAC)
            assert not hud.controls_rect(g).colliderect(hud._ALMANAC)
            g.gold = 1234567890123456789
            for amount in (0, -800, g.gold, -(10**35)):
                for width in (44, 135, 190):
                    tile = pg.Surface((width+30, 46), pg.SRCALPHA)
                    hud.gold_text(tile, amount, 15+width, 23, width, delta=True)
                    ink = tile.get_bounding_rect()
                    assert ink.width > 0 and ink.left >= 15 and ink.right <= 15+width

    check("F2 or click opens calendar without taking an existing binding", hit_targets)
    check("calendar shows tomorrow, seasonal rollover, net balance and midnight timer", calendar)
    check("signed balances fit narrow plaques", amounts)
