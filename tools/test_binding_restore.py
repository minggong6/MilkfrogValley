"""One-row, conflict-safe key recovery with the actual menu input path."""

from unittest.mock import patch

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness


def main():
    pg = harness.pygame
    g = harness.s_boot()
    from src import savegame
    from src.settings import DEFAULT_P1_KEYS, DEFAULT_P2_KEYS, P1_KEYS, P2_KEYS
    m = g.menu

    def event(t, **kw):
        pg.event.post(pg.event.Event(t, **kw))
        g.handle_events()
        g.step(harness.DT)
        g.draw()

    def key(code, scan=0):
        event(pg.KEYDOWN, key=code, mod=0, unicode="", scancode=scan)

    def click(rect):
        event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)

    def action(name):
        return next(row["hit"] for row in m.layout() if row.get("action") == name)

    def bind_row(player, act):
        return next(row for row in m.layout() if row.get("which") == player and row.get("act") == act)

    def rebind(player, act, code):
        click(bind_row(player, act)["ctrl"])
        assert m.binding
        key(code)
        assert not m.binding

    click(action("settings"))
    click(action("controls"))
    rebind("p1", "up", pg.K_z)
    rebind("p2", "prev", pg.K_u)
    first = bind_row("p1", "up")
    second = bind_row("p2", "prev")
    assert first["hit"].contains(first["restore"]) and not first["ctrl"].colliderect(first["restore"])
    assert second["hit"].contains(second["restore"])
    with patch.object(g, "save_settings", wraps=g.save_settings) as writes:
        click(first["restore"])
        assert P1_KEYS["up"] == DEFAULT_P1_KEYS["up"]
        assert P2_KEYS["prev"] == pg.K_u
        assert savegame.load_settings()["keys"]["p1"]["up"] == DEFAULT_P1_KEYS["up"]
        key(pg.K_BACKSPACE)
        writes.assert_called_once()
        event(pg.MOUSEMOTION, pos=second["ctrl"].center)
        key(pg.K_BACKSPACE, scan=42)
        key(pg.K_BACKSPACE, scan=42)
        assert writes.call_count == 2 and P2_KEYS["prev"] == DEFAULT_P2_KEYS["prev"]
        event(pg.KEYUP, key=pg.K_BACKSPACE, scancode=42)
    print("PASS  isolated mouse and held-key restores, correct device preferences")

    rebind("p1", "up", pg.K_z)
    rebind("p2", "down", DEFAULT_P1_KEYS["up"])
    before = savegame.load_settings()
    with patch.object(g, "save_settings", wraps=g.save_settings) as writes:
        click(first["restore"])
        assert "P2「向下」占用" in m.bind_msg
        assert P1_KEYS["up"] == pg.K_z and P2_KEYS["down"] == DEFAULT_P1_KEYS["up"]
        assert savegame.load_settings() == before
        writes.assert_not_called()
        click(bind_row("p2", "down")["restore"])
        click(first["restore"])
        assert P1_KEYS["up"] == DEFAULT_P1_KEYS["up"]
        assert P2_KEYS["down"] == DEFAULT_P2_KEYS["down"]
        assert writes.call_count == 2
    print("PASS  conflicts say who owns the key; no automatic reassignment")

    rebind("p2", "right", pg.K_BACKSPACE)
    assert P2_KEYS["right"] == pg.K_BACKSPACE
    before = savegame.load_settings()
    with patch.object(g, "save_settings", return_value=False):
        key(pg.K_BACKSPACE)
        assert P2_KEYS["right"] == DEFAULT_P2_KEYS["right"] and m.settings_error
        assert savegame.load_settings() == before
    pg.quit()
    print("PASS  Backspace still binds, persisted changes survive write failure")


if __name__ == "__main__":
    main()
