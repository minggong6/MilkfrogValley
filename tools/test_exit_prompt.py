"""Verify the close-window and pause-menu save flow through SDL events."""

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

    def send(kind, **kwargs):
        pg.event.post(pg.event.Event(kind, **kwargs))
        g.handle_events()
        if g.running:
            g.step(harness.DT)
            g.draw()
            if g.menu.exit_prompt is not None:
                # A later scene draw used to hide the still-active dialog.
                expected = g.screen.copy()
                g.menu.exit_prompt.draw(expected)
                assert pg.image.tobytes(g.screen, "RGB") == pg.image.tobytes(expected, "RGB"), (
                    f"Exit prompt covered in {g.state}, phase {g.menu.exit_prompt.phase}"
                )

    def key(code, scan=0):
        send(pg.KEYDOWN, key=code, mod=0, unicode="", scancode=scan)

    def choose(action):
        r = next(r for a, _, r in g.menu.exit_prompt.choices() if a == action)
        send(pg.MOUSEBUTTONDOWN, button=1, pos=r.center)
        return r

    assert not g.started and not g.has_save
    path = Path(savegame.SAVE_PATH)
    send(pg.QUIT)
    assert g.menu.exit_prompt and g.running
    assert not g.menu.exit_prompt.save
    send(pg.QUIT)
    assert g.menu.exit_prompt.phase == "ask"
    with patch.object(g, "_save") as save:
        choose("cancel")
        assert not g.menu.exit_prompt and not path.exists()
        send(pg.QUIT)
        key(pg.K_y)
        assert not g.running and not path.exists()
        save.assert_not_called()
    g.running, g._exit_handled, g.menu.exit_prompt = True, False, None
    print("PASS  graceful close from empty title, cancel, repeated X, no unwanted save")

    g.begin_play()
    g.gold = 321
    assert g._save()
    old = path.read_bytes()
    g.gold = 493
    with patch.object(g, "_save", wraps=g._save) as save:
        send(pg.QUIT)
        assert g.state == "play" and g.running
        stamp = g.time.minutes
        g.step(10.)
        assert g.time.minutes == stamp and path.read_bytes() == old
        key(pg.K_F5)
        save.assert_not_called()
        key(pg.K_ESCAPE)
        assert g.running and g.menu.exit_prompt is None and g.state == "play"
        key(pg.K_ESCAPE)
        save.assert_called_once()  # pause retains the existing autosave
        save.reset_mock()
        hit = next(r["hit"] for r in g.menu.layout() if r.get("action") == "quit")
        send(pg.MOUSEBUTTONDOWN, button=1, pos=hit.center)
        assert g.menu.exit_prompt and g.menu.exit_prompt.save
        assert g.menu.exit_prompt.slot == savegame.active_slot()
        key(pg.K_RIGHT)
        # Queue an extra gameplay command with the confirm input. It must
        # never run after the save snapshot, and teardown mustn't rewrite it.
        pg.event.post(pg.event.Event(pg.KEYDOWN, key=pg.K_RETURN, mod=0, unicode="", scancode=40))
        pg.event.post(pg.event.Event(pg.KEYDOWN, key=pg.K_F5, mod=0, unicode="", scancode=1))
        g.handle_events()
        assert not g.running and savegame.load_game()["gold"] == 493
        with patch.object(pg, "quit"), patch.object(g, "net_stop") as stop:
            g.run()
            stop.assert_called_once()
        save.assert_called_once()
    print("PASS  native X and menu use one save-and-exit flow; pause/cancel and commit exactly once")

    for accept in (False, True):
        g.running, g._exit_handled, g.menu.exit_prompt = True, False, None
        original = path.read_bytes()
        g.gold += 1
        with patch.object(g, "_save", return_value=False) as blocked:
            send(pg.QUIT)
            key(pg.K_y, 28)
            key(pg.K_y, 28)
            assert g.running and g.menu.exit_prompt.phase == "failed"
            blocked.assert_called_once()
            send(pg.KEYUP, key=pg.K_y, scancode=28)
            opener = choose("ask_force")
            assert g.menu.exit_prompt.phase == "force"
            assert all(not r.colliderect(opener) for _, _, r in g.menu.exit_prompt.choices())
            send(pg.MOUSEBUTTONDOWN, button=1, pos=opener.center)
            assert g.running and g.menu.exit_prompt.phase == "force"
            if accept:
                choose("force")
                assert not g.running and g._exit_handled
            else:
                key(pg.K_ESCAPE)
                assert g.menu.exit_prompt.phase == "failed"
                choose("cancel")
                assert g.running and g.menu.exit_prompt is None
            assert path.read_bytes() == original
    g.running, g._exit_handled, g.menu.exit_prompt = True, False, None
    with patch.object(g, "_save", side_effect=[False, True]) as retry:
        send(pg.QUIT)
        key(pg.K_y)
        choose("try")
        assert not g.running and g._exit_handled and retry.call_count == 2
    print("PASS  failed writes preserve data and offer a retry or separate discard confirmation")

    for mode, demo, locked in ((None, True, False), ("client", False, False), (None, False, True)):
        g.running, g._exit_handled, g.menu.exit_prompt = True, False, None
        g.net_mode, g.demo, g.load_failed = mode, demo, locked
        with patch.object(g, "_save") as save, patch.object(g, "_net_client_step"):
            send(pg.QUIT)
            assert not g.menu.exit_prompt.save and g.running
            key(pg.K_y)
            assert not g.running and g._exit_handled
            save.assert_not_called()
    pg.quit()
    print("PASS  guest, demo and protected-farm exits never write local data")


if __name__ == "__main__":
    main()
