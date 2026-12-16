"""Exercise the device-wide motion switch through actual SDL menu events."""

from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness


def main():
    pg = harness.pygame
    g = harness.s_boot()
    from src import savegame
    from src.title_motion import GREETING_SECONDS, _resting_frame

    menu = g.menu
    pg.event.clear()
    assert not g.reduce_motion
    active = savegame.active_slot()

    def frame(dt=0):
        if dt:
            g.step(dt)
        g.draw()
        return pg.image.tobytes(g.screen, "RGB")

    def send(kind, **kwargs):
        pg.event.post(pg.event.Event(kind, **kwargs))
        g.handle_events()
        g.step(harness.DT)
        g.draw()

    def click(action):
        pos = next(row["hit"].center for row in menu.layout() if row.get("action") == action)
        send(pg.MOUSEBUTTONDOWN, button=1, pos=pos)

    def key(code):
        send(pg.KEYDOWN, key=code, mod=0, unicode="", scancode=0)

    assert frame() != frame(.45)
    click("settings")
    click("reduce_motion")
    prefs = savegame.load_settings()
    assert prefs["reduce_motion"] is True and not g.fullscreen
    with patch.object(g, "save_settings", wraps=g.save_settings) as save:
        key(pg.K_RIGHT)
        assert not save.called  # pressing on again shouldn't toggle, or write twice
        key(pg.K_LEFT)
        assert not g.reduce_motion and not savegame.load_settings()["reduce_motion"]
        key(pg.K_RETURN)
        assert g.reduce_motion and save.call_count == 2
    click("controls")
    assert frame() == frame(.6)
    key(pg.K_ESCAPE)
    key(pg.K_ESCAPE)
    still = frame()
    previous_hits = _resting_frame.cache_info().hits
    assert still == frame(.25) == frame(.73)
    assert _resting_frame.cache_info().hits >= previous_hits + 4
    send(pg.MOUSEBUTTONDOWN, button=1, pos=(308, 420))
    greeting = frame()
    assert greeting != still and greeting == frame(.65)
    menu.update(GREETING_SECONDS)
    assert frame() == still
    menu._notice("操作提示")
    assert frame() != still
    menu.update(3.1)
    assert frame() == still
    print("PASS  real setting, static frames, keyboard parity and live timers")

    click("profiles")
    assert g.state == "profiles"
    key(pg.K_d)
    assert frame() == frame(.18) == frame(.44)
    key(pg.K_ESCAPE)
    assert g.state == "menu" and savegame.active_slot() == active
    assert not Path(savegame.SAVE_PATH).exists()
    assert savegame.load_settings() == prefs
    print("PASS  still profile previews; no farm save or slot changes")

    from src import farmbook

    def guide_frame(ms):
        canvas = pg.Surface(g.screen.get_size())
        with patch.object(pg.time, "get_ticks", return_value=ms):
            farmbook.guide(canvas, g)
        return pg.image.tobytes(canvas, "RGB")

    times = (110, 490, 1330)
    assert len({guide_frame(ms) for ms in times}) == 1
    with patch.object(g, "reduce_motion", False):
        assert len({guide_frame(ms) for ms in times}) > 1
    print("PASS  farm guide respects reduced motion")

    g._apply_settings({"reduce_motion": "false"})
    assert not g.reduce_motion
    g._apply_settings({})
    assert not g.reduce_motion
    g._apply_settings(savegame.load_settings())
    assert g.reduce_motion
    click("settings")
    with patch.object(g, "save_settings", return_value=False):
        click("reduce_motion")
        assert not g.reduce_motion and menu.settings_error
        assert savegame.load_settings() == prefs
    click("reduce_motion")
    assert not menu.settings_error and g.reduce_motion
    click("reduce_motion")
    click("back")
    assert not g.reduce_motion and frame() != frame(.33)
    print("PASS  old and invalid settings, disk failure and restoring animation")
    pg.quit()


if __name__ == "__main__":
    main()
