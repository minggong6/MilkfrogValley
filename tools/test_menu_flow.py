"""Run: python tools/test_menu_flow.py. Uses smoke_test's isolated save folder."""
from unittest.mock import patch

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness


def main():
    pg = harness.pygame
    game = harness.s_boot()
    from src import savegame
    from src.settings import P1_KEYS, P2_KEYS, DEFAULT_P1_KEYS, KEY_ACTIONS
    from src.title_valley import CONFIRM, CANCEL

    menu = game.menu
    pg.event.clear()

    def send(event_type, **fields):
        pg.event.post(pg.event.Event(event_type, **fields))
        game.handle_events()
        game.step(harness.DT)
        game.draw()

    def key(code, char=""):
        send(pg.KEYDOWN, key=code, mod=0, unicode=char, scancode=0)

    def click(pos):
        send(pg.MOUSEBUTTONDOWN, button=1, pos=pos)

    def hit(action):
        return next(row["hit"].center for row in menu.layout() if row.get("action") == action)

    def focused():
        return menu.layout()[menu.sel].get("action")

    def small_layout():
        # SDL SCALED keeps a logical 1280x720 canvas. Test projected hit areas
        # at a narrow 16:9 size without changing the game display mode.
        rects = [row["hit"] for row in menu.layout()]
        w, h = game.screen.get_size()
        for rect in rects:
            assert game.screen.get_rect().contains(rect)
            assert sum(rect.colliderect(other) for other in rects) == 1
            x, y = round(rect.centerx * 800/w), round(rect.centery * 450/h)
            assert rect.collidepoint(round(x * w/800), round(y * h/450))
            assert rect.h * 450/h >= 20
        assert pg.transform.smoothscale(game.screen, (800, 450)).get_bounding_rect().size == (800, 450)

    assert not game.has_save and not game.started
    small_layout()
    click((308, 420))
    click((972, 420))
    assert all(t > menu.t for t in menu.greet)
    key(pg.K_TAB)
    assert game.skin(0) == 1 and game.skin(1) == 0
    click(hit("help"))
    small_layout()
    click(hit("back"))
    key(pg.K_TAB)
    assert game.skin(0) == 0
    print("PASS  title, both character reactions, swaps and controls guide")

    canvas = game.screen.get_size()
    window = pg.display.get_window_size()
    mode = pg.display.set_mode
    click(hit("fullscreen"))
    assert game.fullscreen and pg.display.is_fullscreen()
    assert game.screen.get_size() == canvas and pg.display.get_window_size() in pg.display.get_desktop_sizes()
    assert savegame.load_settings()["fullscreen"] is True
    small_layout()
    key(pg.K_F11)
    assert not game.fullscreen and not pg.display.is_fullscreen()
    assert pg.display.get_window_size() == window and game.screen.get_size() == canvas
    assert savegame.load_settings()["fullscreen"] is False

    def reject_fullscreen(size, flags=0):
        if flags & pg.FULLSCREEN:
            raise pg.error("simulated display driver rejection")
        return mode(size, flags)

    with patch.object(pg.display, "set_mode", side_effect=reject_fullscreen):
        click(hit("fullscreen"))
    assert not game.fullscreen and "无法切换全屏" in menu.notice
    assert savegame.load_settings()["fullscreen"] is False

    # Startup must not replace saved rebinding data while restoring the mode.
    saved = savegame.load_settings()
    saved["fullscreen"] = True
    saved["keys"]["p1"]["up"] = pg.K_z
    assert savegame.save_settings(saved)
    game._apply_settings(saved)
    assert game.fullscreen and P1_KEYS["up"] == pg.K_z
    assert savegame.load_settings() == saved
    P1_KEYS.update(DEFAULT_P1_KEYS)
    click(hit("fullscreen"))
    assert not game.fullscreen
    print("PASS  fullscreen button, F11, window restoration, driver failure and saved controls")

    # Pygame CE repeats physical KEYDOWNs without a repeat flag. Holding
    # Enter across the transition must not toggle the first settings row.
    send(pg.MOUSEMOTION, pos=hit("settings"))
    with patch.object(game, "toggle_fullscreen") as fullscreen:
        for _ in range(3):
            send(pg.KEYDOWN, key=pg.K_RETURN, scancode=40, mod=0, unicode="\r")
        assert menu.page == "settings"
        fullscreen.assert_not_called()
        send(pg.KEYUP, key=pg.K_RETURN, scancode=40)
        key(pg.K_RETURN)
        fullscreen.assert_called_once()
    small_layout()
    row = menu.layout()[1]
    before = game.audio.master
    click((row["hit"].left + 30, row["hit"].centery))
    assert menu.dragging is None and game.audio.master == before
    track = row["track"]
    with patch.object(game, "save_settings", wraps=game.save_settings) as persist:
        click(track.center)
        send(pg.MOUSEMOTION, pos=(track.x-20, track.centery))
        assert game.audio.master == 0
        send(pg.MOUSEMOTION, pos=(track.right+20, track.centery))
        assert game.audio.master == 1
        assert not persist.called
        send(pg.MOUSEBUTTONUP, button=1, pos=track.midright)
        persist.assert_called_once()
    key(pg.K_LEFT)
    assert abs(savegame.load_settings()["master"] - 0.95) < 1e-6
    click(track.center)
    send(pg.WINDOWFOCUSLOST)
    assert not menu.dragging and abs(savegame.load_settings()["master"] - 0.5) < 0.01
    click(track.center)
    send(pg.MOUSEBUTTONUP, button=1, pos=track.midleft)
    assert not menu.dragging and savegame.load_settings()["master"] == 0
    with patch.object(game, "save_settings", return_value=False):
        key(pg.K_RIGHT)
        assert menu.settings_error and savegame.load_settings()["master"] == 0
    key(pg.K_RIGHT)
    assert not menu.settings_error and abs(savegame.load_settings()["master"] - 0.1) < 1e-6
    print("PASS  slider bounds, keyboard, drag write coalescing and lost focus")

    click(hit("controls"))
    small_layout()
    count = len(KEY_ACTIONS)
    for side in range(2):
        for i in range(count + 1):
            expected = side * count + i if i < count else 2 * count + side
            assert menu.sel == expected
            key(pg.K_DOWN)
        assert menu.sel == side * count
        key(pg.K_UP)
        assert menu.sel == 2 * count + side
        key(pg.K_DOWN)
        key(pg.K_RIGHT if side == 0 else pg.K_LEFT)
    assert menu.sel == 0
    # Clicking the label, not just the keycap, starts capture.
    first = menu.layout()[0]["hit"]
    click((first.x + 15, first.centery))
    assert menu.binding
    key(pg.K_ESCAPE)
    assert not menu.binding and menu.page == "controls"
    key(pg.K_RETURN)
    key(P2_KEYS["up"])
    assert menu.binding and P1_KEYS == DEFAULT_P1_KEYS
    key(pg.K_F5)
    assert menu.binding and P1_KEYS == DEFAULT_P1_KEYS
    with patch.object(game, "toggle_fullscreen") as fullscreen:
        key(pg.K_F11)
        fullscreen.assert_not_called()
        assert menu.binding and "F11" in menu.bind_msg
    send(pg.WINDOWFOCUSLOST)
    assert not menu.binding
    key(pg.K_RETURN)
    key(pg.K_z)
    assert not menu.binding and savegame.load_settings()["keys"]["p1"]["up"] == pg.K_z
    assert menu.changed_bindings() == (1, 0)
    custom = savegame.load_settings()
    with patch.object(game, "save_settings", wraps=game.save_settings) as persist:
        opener = hit("resetkeys")
        click(opener)
        assert menu.page == "reset_confirm" and focused() == "cancel_reset"
        small_layout()
        click(opener)  # a double click must not confirm
        assert focused() == "cancel_reset"
        key(pg.K_RETURN)
        assert menu.page == "controls" and focused() == "resetkeys"
        key(pg.K_RETURN)
        key(pg.K_RIGHT)
        key(pg.K_ESCAPE)
        assert menu.page == "controls" and focused() == "resetkeys"
        assert P1_KEYS["up"] == pg.K_z and savegame.load_settings() == custom
        persist.assert_not_called()
        # Held Enter must not cross from controls into the confirmation.
        for _ in range(3):
            send(pg.KEYDOWN, key=pg.K_RETURN, scancode=40, mod=0, unicode="")
        assert menu.page == "reset_confirm" and focused() == "cancel_reset"
        send(pg.KEYUP, key=pg.K_RETURN, scancode=40)
        key(pg.K_RIGHT)
        key(pg.K_KP_ENTER)
        assert menu.page == "controls" and focused() == "resetkeys"
        assert P1_KEYS == DEFAULT_P1_KEYS and savegame.load_settings()["keys"]["p1"] == DEFAULT_P1_KEYS
        click(hit("resetkeys"))
        assert menu.page == "controls" and menu.changed_bindings() == (0, 0)
        persist.assert_called_once()
    print("PASS  both focus columns, label hit areas, repeated Enter, safe reset and no-op")
    click(menu.layout()[0]["hit"].center)
    assert menu.binding
    click(hit("back"))
    assert not menu.binding
    assert menu.page == "settings" and focused() == "controls"
    key(pg.K_RETURN)
    key(pg.K_ESCAPE)
    assert menu.page == "settings" and focused() == "controls"
    key(pg.K_ESCAPE)
    assert menu.page == "main" and focused() == "settings"
    click(hit("settings"))
    click(hit("back"))
    assert menu.page == "main" and focused() == "settings"
    print("PASS  dual-player rebinding, collisions, reserved keys, restore defaults")

    with patch("src.net.transport.local_ip", return_value="127.0.0.1") as ip:
        click(hit("online"))
        for _ in range(10):
            game.draw()
        ip.assert_called_once()
    small_layout()
    click(hit("editip"))
    assert game._text_input_enabled
    for c in "127.0.0.1":
        key(ord(c), c)
    with patch.object(game, "start_client") as connect:
        key(pg.K_RETURN)
        connect.assert_called_once_with("127.0.0.1")
    assert menu.page == "main" and not menu.editing_ip
    assert not game._text_input_enabled
    from src.net import PORT
    with patch("src.net.transport.local_ip", return_value="127.0.0.1"):
        click(hit("online"))
    with patch.object(game, "start_client") as connect:
        menu.ip_text = "127.0.0.256"
        click(hit("join"))
        assert menu.page == "online" and menu.ip_error and menu.editing_ip
        assert menu.layout()[menu.sel]["kind"] == "ipfield"
        key(pg.K_BACKSPACE)
        assert not menu.ip_error
        menu.ip_text = "127.0.0.1:9999"
        key(pg.K_RETURN)
        connect.assert_not_called()
        menu.ip_text = f"127.0.0.1:{PORT}"
        key(pg.K_RETURN)
        connect.assert_called_once_with("127.0.0.1")
    print("PASS  LAN text entry and return to main menu (network connection mocked)")

    key(pg.K_RETURN)
    assert game.state == "play" and game.started
    with patch.object(pg.key, "stop_text_input", wraps=pg.key.stop_text_input) as stop:
        send(pg.WINDOWFOCUSGAINED)
        send(pg.KEYDOWN, key=pg.K_i, mod=pg.KMOD_SHIFT, unicode="I", scancode=0)
        assert game.state == "inventory"
        key(pg.K_ESCAPE)
        stop.assert_called_once()
    game.open_creator()
    game.creator._focus_name(0)
    with patch.object(pg.key, "start_text_input", wraps=pg.key.start_text_input) as start:
        key(pg.K_a, "a")
        assert game.creator.looks[0]["name"].endswith("a")
        key(pg.K_RETURN)
        start.assert_called_once()
    assert not game._text_input_enabled
    game.begin_play()
    game._open_cat_card(0)
    game.cat_card.sel = game.cat_card.OPTS.index("rename")
    key(P1_KEYS["action"])
    assert game._text_input_enabled
    key(pg.K_ESCAPE)
    assert not game._text_input_enabled
    key(pg.K_ESCAPE)
    assert game.state == "play"
    print("PASS  Shift shortcuts, focus recovery and text input only while editing")
    game.gold = 357
    key(pg.K_ESCAPE)
    assert game.state == "menu"
    small_layout()
    game.gold = 358
    click(hit("save"))
    assert savegame.load_game()["gold"] == 358
    game.gold = 359
    key(pg.K_F6)
    assert menu.page == "reload"
    key(pg.K_RETURN)
    assert menu.page == "main" and game.gold == 359 and focused() == "reload"
    key(pg.K_LEFT)
    assert focused() == "save"
    key(pg.K_DOWN)
    assert focused() == "new"
    key(pg.K_RIGHT)
    assert focused() == "dance"
    key(pg.K_UP)
    assert focused() == "reload"
    reload_pos = hit("reload")
    click(reload_pos)
    click(reload_pos)
    assert menu.page == "reload" and game.gold == 359
    click(CONFIRM.center)
    assert game.state == "play" and game.gold == 358
    key(pg.K_ESCAPE)
    click(hit("new"))
    click((3, 3))
    assert menu.page == "confirm"
    click(CANCEL.center)
    assert menu.page == "main" and game.gold == 358 and focused() == "new"
    click(hit("new"))
    key(pg.K_y)
    assert game.state == "play" and game.gold != 358
    print("PASS  play, ESC pause, manual save, guarded reload and new farm")

    key(pg.K_ESCAPE)
    game.net_mode = "client"
    with patch.object(game, "_net_client_step") as network:
        before = menu.t
        game.step(harness.DT)
        network.assert_called_once_with(harness.DT)
        assert abs(menu.t - before - harness.DT) < 1e-8
    game.net_mode = None
    with patch.object(game, "_save") as write, patch.object(game, "quick_load") as read:
        for mode in ("host", "client"):
            game.net_mode = mode
            actions = {r["action"] for r in menu.layout()}
            assert "leave" in actions and not actions.intersection({"save", "reload", "new"})
            for code in (pg.K_F5, pg.K_F6):
                menu.handle_event(pg.event.Event(pg.KEYDOWN, key=code))
        game.net_mode = None
        game.load_failed = True
        key(pg.K_F5)
        write.assert_not_called()
        read.assert_not_called()
        game.started = False
        assert menu.main_items()[0][0] == "重试读档"
        click(hit("start"))
        read.assert_called_once()
        assert game.state == "menu" and not game.started
    print("PASS  LAN and unreadable-farm overwrite guards; projected 800x450 layouts")


if __name__ == "__main__":
    try:
        main()
    finally:
        harness.pygame.quit()
