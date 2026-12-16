"""Keyboard-only title navigation and deliberate save confirmations."""

from unittest.mock import patch

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness


def main():
    pg = harness.pygame
    g = harness.s_boot()
    from src import savegame
    from src.title_valley import CANCEL, CONFIRM

    m = g.menu

    def event(t, **kw):
        pg.event.post(pg.event.Event(t, **kw))
        g.handle_events()
        g.step(harness.DT)
        g.draw()

    def key(code, scan=0):
        event(pg.KEYDOWN, key=code, mod=0, unicode="", scancode=scan)

    def click(name):
        rect = next(row["hit"] for row in m.layout() if row["action"] == name)
        event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)

    def focus():
        return m.layout()[m.sel]["action"]

    # All visible bottom buttons now share one left-to-right focus row.
    key(pg.K_DOWN)
    key(pg.K_DOWN)
    assert focus() == "online"
    for action in ("gallery", "help", "theatre", "preview", "quit", "settings", "online"):
        key(pg.K_LEFT)
        assert focus() == action
    for action in ("settings", "quit", "preview", "theatre"):
        key(pg.K_RIGHT)
        assert focus() == action
    key(pg.K_RETURN)
    assert g.state == "showcase" and g.movies
    key(pg.K_ESCAPE)
    assert g.state == "menu" and focus() == "theatre"
    key(pg.K_LEFT)
    key(pg.K_SPACE)
    assert g.state == "showcase" and g.demo and not g.movies
    key(pg.K_F6)
    assert g.state == "menu" and not g.demo and focus() == "preview"
    key(pg.K_F8)
    key(pg.K_ESCAPE)
    assert focus() == "theatre"
    key(pg.K_F9)
    key(pg.K_F6)
    assert focus() == "preview" and not g.demo
    click("gallery")
    key(pg.K_ESCAPE)
    assert focus() == "gallery"
    click("profiles")
    key(pg.K_ESCAPE)
    assert focus() == "profiles"
    # Physical shortcuts are still unavailable while playing on another machine.
    for mode in ("host", "client"):
        g.net_mode = mode
        assert not {"theatre", "preview"}.intersection(r["action"] for r in m.layout())
        with patch.object(g, "_net_client_step"), patch.object(g, "open_showcase") as opening:
            key(pg.K_F8)
            opening.assert_not_called()
    g.net_mode = None
    print("PASS  directional access, mouse parity, return focus, F8/F9 and LAN scope")

    g.begin_play()
    g.gold = 123
    assert g._save()
    key(pg.K_ESCAPE)
    g.gold = 987
    key(pg.K_F6)
    assert m.page == "reload" and focus() == "cancel"
    # A moving mouse over Read should not override the safe keyboard default.
    event(pg.MOUSEMOTION, pos=CONFIRM.center)
    assert focus() == "cancel"
    key(pg.K_RETURN)
    assert m.page == "main" and focus() == "reload" and g.gold == 987
    for _ in range(3):
        key(pg.K_RETURN, 40)
    # The repeated held Enter must not confirm or skip the dialog.
    assert m.page == "reload" and focus() == "cancel"
    event(pg.KEYUP, key=pg.K_RETURN, scancode=40)
    key(pg.K_RIGHT)
    assert focus() == "accept"
    key(pg.K_KP_ENTER)
    assert g.state == "play" and g.gold == 123
    key(pg.K_ESCAPE)
    click("new")
    assert focus() == "cancel"
    key(pg.K_RIGHT)
    key(pg.K_ESCAPE)
    assert g.state == "menu" and focus() == "new" and g.gold == 123
    assert savegame.load_game()["gold"] == 123
    click("new")
    key(pg.K_RIGHT)
    key(pg.K_SPACE)
    assert g.state == "play" and savegame.load_game()["gold"] != 123
    print("PASS  safe default, no mouse-hover hijack or held Enter, arrow and keypad controls")
    pg.quit()


if __name__ == "__main__":
    main()
