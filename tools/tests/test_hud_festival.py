"""Season board uses real festival dates and never triggers world input."""
from contextlib import contextmanager
from unittest.mock import patch

import pygame as pg

from src import farm_hud as hud, festival
from src.settings import DAYS_PER_SEASON, P1_KEYS, SEASONS
from src.timesystem import TimeSystem
from src.ui.meme_overlay import MemeOverlay


def run(g, check, H):
    @contextmanager
    def fresh():
        with patch.object(g, "time", TimeSystem()), patch.object(g, "state", "play"), \
                patch.object(g, "meme", MemeOverlay()), patch.object(g, "net_mode", None), \
                patch.object(g, "weather_tomorrow", "rain"), \
                patch.object(g, "_almanac_page", 0, create=True), \
                patch.object(g, "_almanac_open", False, create=True), \
                patch.object(g, "story_lantern_nights", set()), \
                patch.object(g.menu, "_held", set()):
            yield

    def key(k):
        for kind in (pg.KEYDOWN, pg.KEYUP):
            e = pg.event.Event(kind, key=k, scancode=10, mod=0, unicode="")
            pg.event.post(e)
            g.handle_events()

    def click(r):
        for kind in (pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP):
            pg.event.post(pg.event.Event(kind, pos=r.center, button=1))
            g.handle_events()

    def interactive():
        with fresh(), patch.object(g, "player_action") as world:
            dates = g.time.year, g.time.season, g.time.day, g.time.minutes, g.gold
            click(hud._CLOCK)
            assert g._almanac_open and hud._almanac_tab(g) == 0
            click(hud.almanac_tabs()[1])
            assert hud._almanac_tab(g) == 1
            key(hud.ALMANAC_TAB_KEY)
            assert hud._almanac_tab(g) == 0
            click(hud.almanac_tabs()[1])
            world.assert_not_called()
            with patch.dict(P1_KEYS, {"action": hud.ALMANAC_TAB_KEY}):
                key(hud.ALMANAC_TAB_KEY)
                world.assert_called_once_with(0)
                assert hud._almanac_tab(g) == 1
                click(hud.almanac_tabs()[0])
                assert hud._almanac_tab(g) == 0
            key(hud.ALMANAC_KEY)
            assert not g._almanac_open
            assert dates == (g.time.year, g.time.season, g.time.day, g.time.minutes, g.gold)

    def countdown():
        with fresh(), patch.object(festival, "FEST_DAY", 16):
            t = g.time
            t.year = 21
            for i, season in enumerate(SEASONS):
                t.season_idx = i
                t.day = festival.FEST_DAY-1
                assert festival.upcoming_festival(t) == (season, 16, 21, 1)
                t.day += 1
                assert festival.is_festival_day(t)
                assert festival.upcoming_festival(t) == (season, 16, 21, 0)
                t.day = DAYS_PER_SEASON
                assert festival.upcoming_festival(t) == (
                    SEASONS[(i + 1) % len(SEASONS)], 16, 21 + (i == len(SEASONS)-1), 16)
                t.sleep()
                assert festival.upcoming_festival(t)[-1] == 15

    def lantern_display():
        with fresh(), patch.object(hud, "text", wraps=hud.text) as drawn, \
                patch.object(festival, "LANTERN_START_MIN", 18*60+20), \
                patch.object(g, "_lantern_ready", [-9.0, -9.0]), \
                patch.object(g, "_popup") as popup:
            g.time.season_idx = 3
            g.time.day = festival.FEST_DAY
            g.time.year = 123456789
            g.time.minutes = festival.LANTERN_START_MIN - 10
            key(hud.ALMANAC_KEY)
            click(hud.almanac_tabs()[1])
            def labels():
                drawn.reset_mock()
                g.draw()
                return [c.args[1] for c in drawn.call_args_list]
            ls = labels()
            assert "今晚开放" in ls and "海滩码头" in ls and "今天" in ls
            assert any(v.startswith(f"冬 {festival.FEST_DAY} 日") for v in ls)
            assert any(v.startswith("18:20 起") for v in ls)
            assert not g._story_lantern_press(0, g.players[0])
            g.time.minutes += 10
            assert "今天可以参加" in labels()
            assert g._story_lantern_press(0, g.players[0])
            g.story_lantern_nights.add(str(g.time.year))
            assert "本年度已参加" in labels()
            H.shot(g, "hud_festival_extreme_year")
            g.time.year = 4
            g.story_lantern_nights.add(str(g.time.year))
            g.draw()
            H.shot(g, "hud_festival_today")
            g.time.day += 1
            ls = labels()
            assert "花卉节" in ls and "27 天后" in ls and "近期节庆" in ls
            assert not any("海滩码头" == phrase for phrase in ls)
            H.shot(g, "hud_festival_rollover")
            assert all(hud._ALMANAC.contains(r) for r in hud.almanac_tabs())

    check("F2 opens calendar; clicking or F3 tabs never uses a world tool", interactive)
    check("festival dates and countdown use the event registry through year rollover", countdown)
    check("winter card matches the activation threshold and handles completed events", lantern_display)
