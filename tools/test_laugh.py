"""Check the local co-op laugh through the real input and mixer paths."""
import array
import math
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def check():
    import pygame as pg
    from src.game import Game
    from src.settings import TILE

    game = Game()
    game.begin_play()
    a, b = game.players
    laugh = game.audio.sfx["naiwa_laugh"]

    def press(key):
        for kind in (pg.KEYDOWN, pg.KEYUP):
            pg.event.post(pg.event.Event(kind, key=key, mod=0, unicode=chr(key)))
        game.handle_events()

    assert 10 < laugh.get_length() < 10.3
    original = pg.mixer.Sound(str(Path(__file__).resolve().parents[1] / "assets/audio/naiwa_laugh.mp3"))
    before = array.array("h", original.get_raw())
    after = array.array("h", laugh.get_raw())
    gain_db = 10 * math.log10(sum(x*x for x in after) / sum(x*x for x in before))
    assert abs(gain_db - 9) < 0.1 and max(map(abs, after)) < 32767
    print(f"Laugh gain {gain_db:.2f} dB")
    music_volume = game.audio.music_chan.get_volume()
    b.y = a.y
    b.x = a.x + 17*TILE
    press(pg.K_r)
    assert not laugh.get_num_channels()
    assert "17.0 格" in game._laugh_hint
    b.x = a.x + 16*TILE
    press(pg.K_r)
    assert laugh.get_num_channels() == 1
    press(pg.K_SLASH)
    assert game._combo_until < 0
    laugh.stop()
    game._show_clock += 1
    b.x = a.x + TILE
    press(pg.K_r)
    assert laugh.get_num_channels() == 1 and laugh.get_volume() > 0
    assert "哈哈" in game._laugh_hint
    assert game.audio.music_chan.get_volume() == music_volume
    press(pg.K_r)
    press(pg.K_SLASH)
    assert laugh.get_num_channels() == 1
    assert all(p.meme_name == "dance" for p in game.players)
    game.audio.set_sfx(0)
    assert laugh.get_volume() == 0
    laugh.stop()
    press(pg.K_r)
    assert not laugh.get_num_channels()
    assert "静音" in game._laugh_hint
    game.audio.set_sfx(1)
    press(pg.K_SLASH)
    assert not laugh.get_num_channels()
    press(pg.K_r)
    assert laugh.get_num_channels() == 1
    print("Passed proximity, single R, repeat, combo, mute and replay", laugh.get_length())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(APPDATA=folder, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                          HD_STRICT_HOOKS="1", HD_NO_EXTERNAL="1")
        check()
