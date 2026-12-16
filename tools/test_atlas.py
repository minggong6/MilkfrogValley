"""Exercise the full map with the same isolated save used by smoke_test."""
from unittest.mock import patch

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness

pg = harness.pygame


def main():
    g = harness.s_boot()
    from src.atlas import CLOSE, SITES, route
    from src.farm_hud import MAP_BUTTON

    def send(event):
        pg.event.post(event)
        g.handle_events()
        g.step(harness.DT)
        g.draw()

    def key(k):
        send(pg.event.Event(pg.KEYDOWN, key=k, unicode="", mod=0, scancode=0))

    def click(pos):
        send(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=pos))

    g.begin_play()
    before = (vars(g.time).copy(), g.players[0].x, g.players[0].y)
    key(pg.K_m)
    assert g.state == "atlas"
    send(pg.event.Event(pg.KEYUP, key=pg.K_m))
    assert g.state == "atlas" and pg.key.get_repeat() == (0, 0)
    a = g.atlas
    assert set(a.groups) == set(SITES) == set(g.world.areas) | {"mistcity"}
    assert route(a.groups, "beach", "mistcity") == ["beach", "farm", "town", "forest", "mistcity"]
    with patch.object(g, "player_action") as action:
        key(pg.K_SPACE)
        key(pg.K_i)
        key(pg.K_TAB)
        assert a.detail == "farm"
        key(pg.K_TAB)
        for name, rect in a.labels.items():
            with patch.object(pg.mouse, "get_pos", return_value=rect.center):
                g.draw()
            click(rect.center)
            assert a.detail == name
            for dest in a.groups[name]:
                click(a.buttons[dest].center)
                assert a.detail == dest
                click(a.buttons[name].center)
                assert a.detail == name
            key(pg.K_TAB)
            assert not a.detail
        action.assert_not_called()
    assert before == (vars(g.time), g.players[0].x, g.players[0].y)
    key(pg.K_m)
    assert g.state == "play" and g.atlas is None
    click(MAP_BUTTON.center)
    assert g.state == "atlas"
    click(CLOSE.center)
    assert g.state == "play"
    print("PASS  map toggle, pause, 10 locations, routes, all exits, mouse and keyboard")
    g.mist_enter()
    run = g.mist_run
    key(pg.K_m)
    key(pg.K_TAB)
    assert g.atlas.detail == "mistcity" and g._host_activity() == "mistcity"
    key(pg.K_ESCAPE)
    assert g.state == "mistcity" and g.mist_run is run and not run.esc_armed
    g.mist_exit()
    g.net_mode = "client"
    g.p_area = ["town", g.world.current]
    key(pg.K_m)
    assert g.state == "atlas"
    key(pg.K_ESCAPE)
    assert g.state == "play"
    print("PASS  mist run resumes, client can open and close locally")


if __name__ == "__main__":
    try:
        main()
    finally:
        pg.quit()
