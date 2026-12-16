"""Windows movement regressions, without opening a real save."""
import os
import pathlib
import sys
import tempfile
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))


def run():
    import pygame as pg
    from src.game import Game
    from src.settings import P1_KEYS, P2_KEYS

    game = Game()
    game.new_game()
    assert game.state == "play"
    first, second = game.players

    def press(event, **fields):
        pg.event.post(pg.event.Event(event, fields))
        game.handle_events()

    def step_frames():
        for _ in range(6):
            game.step(1 / 60)

    # Key events alone must still move either player, even on an input
    # route for which SDL's keyboard snapshot stays empty.
    overrides = {key: False for keys in (P1_KEYS, P2_KEYS) for key in keys.values()}
    with patch.object(pg.key, "get_pressed", return_value=overrides):
        y0, x0 = first.y, second.x
        press(pg.KEYDOWN, key=P1_KEYS["up"])
        press(pg.KEYDOWN, key=P2_KEYS["right"])
        step_frames()
        assert first.y < y0 and second.x > x0
        press(pg.KEYUP, key=P2_KEYS["right"])
        old_x = second.x
        step_frames()
        assert second.x == old_x
        # Minimize/focus changes must not retain a pressed movement key.
        press(pg.WINDOWMINIMIZED)
        y0 = first.y
        press(pg.KEYDOWN, key=P1_KEYS["up"])
        step_frames()
        assert first.y == y0
        press(pg.WINDOWFOCUSGAINED)
        step_frames()
        assert first.y == y0
        new_key = pg.K_z
        P1_KEYS["up"] = new_key
        press(pg.KEYDOWN, key=new_key)
        step_frames()
        assert first.y < y0
        press(pg.KEYUP, key=new_key)

    # The input-method state follows the game, not the Windows setting.
    game._text_input_enabled = None
    with patch.object(pg.key, "stop_text_input") as stop, patch.object(pg.key, "start_text_input") as start:
        game.handle_events()
        stop.assert_called_once()
        press(pg.KEYDOWN, key=pg.K_ESCAPE)
        start.assert_not_called()
        assert game.state == "menu" and not game._text_input_enabled
    pg.quit()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="valley-keyboard-") as directory:
        os.environ["APPDATA"] = directory
        os.environ["XDG_DATA_HOME"] = directory
        run()
    print("PASS: menu/play input method, P1/P2 movement, rebind, key-up, minimize and focus recovery")
