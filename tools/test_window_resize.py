"""Run on Windows: python tools/test_window_resize.py.

Exercise the real Windows SDL driver on a non-interactive test desktop.
No pointer movement, focus changes on the user's desktop, or player saves.
"""
import ctypes
import os
import sys
import tempfile
from ctypes import wintypes as win


def main():
    if sys.platform != "win32":
        print("SKIP  Windows caption controls need the Windows SDL driver")
        return
    user = ctypes.WinDLL("user32", use_last_error=True)
    user.CreateDesktopW.restype = win.HANDLE
    user.SetThreadDesktop.argtypes = [win.HANDLE]
    desktop = user.CreateDesktopW(f"ValleyResize-{os.getpid()}", None, None, 0, 0x1FF, None)
    if not desktop or not user.SetThreadDesktop(desktop):
        raise ctypes.WinError(ctypes.get_last_error())

    with tempfile.TemporaryDirectory(prefix="milk_resize_") as profile:
        os.environ.update(APPDATA=profile, XDG_DATA_HOME=profile,
                          SDL_VIDEODRIVER="windows", SDL_AUDIODRIVER="dummy",
                          HD_NO_EXTERNAL="1")
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import pygame as pg
        from src.game import Game
        try:
            check_window(Game(), user, pg)
        finally:
            pg.quit()


def check_window(game, user, pg):
    display = pg.display
    hwnd = win.HWND(display.get_wm_info()["window"])
    logical = game.screen.get_size()

    def frame():
        game.handle_events()
        game.step(1 / 60)
        game.draw()
        display.flip()
        assert game.screen.get_size() == logical

    def geometry():
        return display.get_window_position(), display.get_window_size()

    def click(action):
        # Convert a menu target to Windows client coordinates. The SDL event
        # must map it back into the logical canvas despite the letterboxing.
        x, y = next(r["hit"].center for r in game.menu.layout() if r["action"] == action)
        w, h = display.get_window_size()
        scale = min(w / logical[0], h / logical[1])
        px = round(w / 2 + (x - logical[0] / 2) * scale)
        py = round(h / 2 + (y - logical[1] / 2) * scale)
        for msg, button in ((0x200, 0), (0x201, 1), (0x202, 0)):  # move, press, release
            user.SendMessageW(hwnd, msg, button, (py << 16) | px)
        frame()

    def round_trip():
        previous = geometry()
        click("fullscreen")
        assert display.is_fullscreen() and game.fullscreen
        assert display.get_window_size() in display.get_desktop_sizes()
        for kind in (pg.KEYDOWN, pg.KEYUP):
            pg.event.post(pg.event.Event(kind, key=pg.K_F11, mod=0, scancode=68, unicode=""))
        frame()
        assert not display.is_fullscreen() and not game.fullscreen
        assert geometry() == previous

    frame()
    caption_flags = 0x10000 | 0x40000  # WS_MAXIMIZEBOX | WS_THICKFRAME
    assert user.GetWindowLongW(hwnd, -16) & caption_flags == caption_flags
    assert user.SetWindowPos(hwnd, None, 38, 48, 920, 605, 0x14)  # no Z-order/focus changes
    frame()
    normal = geometry()
    assert normal[1] != logical
    round_trip()
    user.SendMessageW(hwnd, 0x112, 0xF030, 0)  # WM_SYSCOMMAND: SC_MAXIMIZE
    frame()
    assert user.IsZoomed(hwnd) and not game.fullscreen
    assert geometry() != normal
    maximized = geometry()
    round_trip()
    assert user.IsZoomed(hwnd)
    user.SendMessageW(hwnd, 0x112, 0xF120, 0)  # SC_RESTORE
    frame()
    assert not user.IsZoomed(hwnd) and geometry() == normal
    print("PASS  native resize, maximize, scaled menu clicks, F11 and restore:",
          normal[1], maximized[1], logical)


if __name__ == "__main__":
    main()
