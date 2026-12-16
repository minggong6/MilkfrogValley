"""Windows/Linux SDL regression: rain rendering stays beneath UI and off farmers."""

from random import getstate
from types import SimpleNamespace
from unittest.mock import patch

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness


def main():
    pg = harness.pygame
    g = harness.s_boot()
    from src import rain_fx, weather
    from src.settings import AREA_FARM, AREA_HOME
    from src.world import Area, COBBLE, GRASS, WATER

    cam = SimpleNamespace(x=0, y=0)
    canvas = pg.Surface((320, 192))
    base = "#405064"

    def pixels(surface):
        return pg.image.tobytes(surface, "RGB")

    def foreground(at, *, safe=(), quiet=False, storm=False):
        canvas.fill(base)
        rain_fx.streaks(canvas, at, cam, storm=storm, dark=True, foreground=True,
                        quiet=quiet, safe=safe)
        return pixels(canvas)

    canvas.fill(base)
    empty = pixels(canvas)
    rng = getstate()
    for intense in (False, True):
        for t in range(50):
            t *= .67
            d, slope = rain_fx.wind(t, intense)
            assert abs((rain_fx.wind(t+.001, intense)[0] - d)*1000 - slope) < .001
            assert -.49 < slope < 0
        assert foreground(.42, storm=intense) != foreground(2.5, storm=intense) != empty
        quiet = foreground(.42, quiet=True, storm=intense)
        assert quiet == foreground(2.5, quiet=True, storm=intense) != empty
        assert foreground(.42, safe=[canvas.get_rect()], storm=intense) == empty
        keep = pg.Rect(80, 35, 145, 95)
        foreground(.42, safe=[keep], storm=intense)
        actual = pixels(canvas.subsurface(keep))
        canvas.fill(base)
        assert actual == pixels(canvas.subsurface(keep))
    assert getstate() == rng, "visual RNG must not change the weather/game RNG"
    assert rain_fx._streak.cache_info().currsize <= 192
    print("PASS  smooth wind, two intensities, stable reduced motion and protected regions")

    def wet_at(kind, at=0., *, cam=cam, storm=False, quiet=False):
        area = Area("trial", [kind * 12 for _ in range(9)])
        canvas.fill(base)
        rain_fx.ground(canvas, area, cam, at, storm=storm, quiet=quiet)
        return pixels(canvas)

    assert wet_at(GRASS, 4.2) == empty
    assert wet_at(WATER, 0.0) != wet_at(WATER, 1.2) != empty
    assert wet_at(WATER, 0.0, quiet=True) == empty
    assert wet_at(COBBLE, 0.0, quiet=True) == wet_at(COBBLE, 3.4, quiet=True) != empty
    assert wet_at(COBBLE, 0.0, quiet=True) != wet_at(COBBLE, 0.0, quiet=True, storm=True)
    box = pg.Rect(48, 48, 172, 106)
    wet_at(COBBLE, .42)
    anchored = pixels(canvas.subsurface(box))
    wet_at(COBBLE, .42, cam=SimpleNamespace(x=12, y=9))
    assert anchored == pixels(canvas.subsurface(box.move(-12, -9)))
    print("PASS  dry grass, fixed puddles, independent water ripples and camera anchoring")

    g.begin_play()
    g.warp(AREA_FARM, (10, 6))
    g.fade = 0.
    g.time.minutes = 21*60+30
    for kind, active in ((weather.RAIN, True), (weather.STORM, True),
                         (weather.SUNNY, False), (weather.SNOW, False),
                         (weather.WINDY, False), (weather.FOG, False)):
        g.weather = kind
        with patch.object(rain_fx, "ground", wraps=rain_fx.ground) as ground, \
             patch.object(rain_fx, "streaks", wraps=rain_fx.streaks) as streaks:
            g.draw()
            assert ground.call_count == int(active)
            calls = streaks.call_args_list
            assert len(calls) == 2*int(active)
            if active:
                assert not calls[0].kwargs.get("foreground")
                assert calls[1].kwargs["foreground"] and calls[1].kwargs["dark"]
                assert calls[1].kwargs["storm"] == (kind == weather.STORM)
                assert any(g._player_screen_rects())
                assert all(any(safe.contains(box) for safe in calls[1].kwargs["safe"])
                           for box in g._player_screen_rects())
                assert all(box in calls[1].kwargs["safe"] for box in g._prompt_rects_last)
    g.state = "shop"
    g.weather = weather.RAIN
    g.shop.build(g.time.season, False, "Shipping Bin")
    with patch("pygame.time.get_ticks", return_value=5400):
        g.draw()
        before = pixels(g.screen)
        # The selected shop row has its own independent highlight animation.
        ui_box = pg.Rect(396, 320, 486, 207)
        panel = pixels(g.screen.subsurface(ui_box))
    with patch("pygame.time.get_ticks", return_value=5860):
        g.draw()
        assert g._rain_frame == 5.86 and before != pixels(g.screen)
        assert panel == pixels(g.screen.subsurface(ui_box))
    g.state = "play"
    with patch.object(rain_fx, "streaks") as streaks:
        g.warp(AREA_HOME, (6, 7))
        g.fade = 0.
        g.weather = weather.STORM
        g.draw()
        streaks.assert_not_called()
    print("PASS  live draw order for all kinds, world prompts, players and indoor exclusion")

    g.warp(AREA_FARM, (10, 6))
    g.fade = 0.
    g.weather = weather.STORM
    g.reduce_motion = True
    g._wx["flash"] = .9
    g._wx["thunder"] = .001
    with patch.object(g, "add_shake") as shake, patch.object(g.audio, "play") as sound:
        g._on_update_weather(.016)
        shake.assert_not_called()
        sound.assert_any_call("thunder")
    before = pixels(g.screen)
    g._draw_sky_weather()
    assert pixels(g.screen) == before and g._wx["flash"] > 0
    g.reduce_motion = False
    g._draw_sky_weather()
    assert pixels(g.screen) != before  # not a weather logic change
    print("PASS  opt-out controls lightning overlay and shake, not thunder or weather")
    pg.quit()


if __name__ == "__main__":
    main()
