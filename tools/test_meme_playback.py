"""End-to-end smoke test with an isolated farm. Run from the project root."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def check(tmp):
    os.environ.update(APPDATA=str(tmp), SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                      HD_NO_EXTERNAL="1", HD_STRICT_HOOKS="1")
    import pygame as pg
    from src.game import Game
    from src.showcase import CLIPS, PAGE_SIZE, PAGE_COUNT, NEXT_PAGE, PREV_PAGE, tile
    from src.ui.meme_overlay import Clips, MEMES
    from src.core.events import TRIGGER_MEME_POPUP
    from src.savegame import SAVE_PATH

    g = Game()
    def key(*keys):
        for k in keys:
            pg.event.post(pg.event.Event(pg.KEYDOWN, key=k, unicode="", mod=0))
            pg.event.post(pg.event.Event(pg.KEYUP, key=k, mod=0))
            g.handle_events()

    def click(rect):
        pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        g.handle_events()

    def shot(name):
        g.draw()
        dest = os.environ.get("VALLEY_SCREENSHOTS")
        if dest:
            pg.image.save(g.screen, str(Path(dest) / ("val" + name + ".png")))

    def settle():
        assert g.meme.active
        g.meme.future.result(timeout=8)
        g.step(.01)
        return g.meme.clip

    shot("03title")
    key(pg.K_F8)
    assert g.state == "showcase"
    shot("03theatre")
    assert len(CLIPS)==29 and PAGE_COUNT==4 and PAGE_SIZE==8
    assert len({row[0] for row in CLIPS})==len(CLIPS)
    click(NEXT_PAGE)
    assert g.cinema_index==8
    key(pg.K_PAGEDOWN, pg.K_PAGEDOWN)
    assert g.cinema_index==24
    shot("04lastpage")
    click(tile(7, True))
    assert g.cinema_index==24 and not g.meme.active
    click(tile(4, True))
    assert g.cinema_index==28 and settle() and g.meme.name==CLIPS[-1][0]
    key(pg.K_SPACE, pg.K_UP)
    assert g.cinema_index==24
    click(PREV_PAGE)
    assert g.cinema_index==16
    key(pg.K_PAGEUP, pg.K_PAGEUP)
    assert g.cinema_index==0
    count = 0
    for i,(name,_,_,duration) in enumerate(CLIPS):
        assert i == g.cinema_index
        if i % PAGE_SIZE == 0:
            shot("04cinema"+str(i//PAGE_SIZE+1))
        key(pg.K_RETURN)
        clip = settle()
        assert clip and len(clip.frames) > 1, name
        assert clip.ends[-1] == round(duration*1000), name
        assert clip.frame(0) is clip.frames[0]
        assert clip.frame((clip.ends[0]+1)/1000) is clip.frames[1]
        count += len(clip.frames)
        before = g.time.minutes
        g.step(.8)
        shot("03"+name)
        g.step(duration)
        assert not g.meme.active and g.time.minutes == before
        key(pg.K_RIGHT)
    key(pg.K_ESCAPE, pg.K_TAB)
    # Returning from F8 restores focus to the theatre button.
    click(next(row["hit"] for row in g.menu.layout() if row.get("action") == "start"))
    assert g.state == "play" and g.skin() == 1
    g.fade = 0
    key(pg.K_TAB)
    g.step(.05)
    shot("03farm")
    key(pg.K_F5)
    save = Path(SAVE_PATH)
    original = save.read_bytes()
    g.gold = 99
    key(pg.K_F6)
    assert g.gold == 200
    key(pg.K_F9)
    assert g.demo and g.gold == 500 and g.state == "showcase"
    shot("03demo")
    key(pg.K_RETURN)
    assert g.state=="guest"
    shot("03npc")
    key(pg.K_RETURN)
    assert settle() and g.meme.name == "salute_ready"
    key(pg.K_SPACE, pg.K_ESCAPE, pg.K_TAB)
    assert g.movies and g.state == "showcase"
    shot("03clips")
    key(pg.K_ESCAPE)
    assert g.state == "play"
    key(pg.K_f)
    assert settle() and g.meme.name == "pup_laugh"
    key(pg.K_SPACE)
    key(*[pg.K_f]*4)
    assert settle() and g.meme.name == "calm_down"
    key(pg.K_ESCAPE)
    g.start_guest("whale")
    key(pg.K_RETURN)
    g.step(1)
    shot("03think")
    assert not g.meme.active
    g.step(1)
    assert settle() and g.meme.name == "show_foot"
    key(pg.K_SPACE,pg.K_ESCAPE)
    g.do_sleep()
    assert g.time.day == 1 and settle() and g.meme.name == "smash_alarm"
    key(pg.K_SPACE)
    assert g.state == "sleep" and g.time.day == 2
    g.update_sleep(2.)
    if g.state=="day_report":
        shot("03day")
        key(pg.K_ESCAPE)
    key(pg.K_F6)
    assert not g.demo and g.gold == 200 and g.time.day == 1
    assert save.read_bytes() == original
    g.meme.clips = Clips(tmp)
    g.event_bus.emit(TRIGGER_MEME_POPUP, {"gif":"missing.gif", "caption":"没有动图也能玩",
                                         "duration":2, "sound":None, "shake":True})
    assert settle() is None
    shot("03fallback")
    key(pg.K_ESCAPE)
    assert not g.meme.active
    (tmp/"test.gif").write_bytes(b"not a gif")
    (tmp/"test.webp").write_bytes((MEMES/"show_foot.webp").read_bytes())
    cache = g.meme.clips
    clip = cache.load("test.gif")
    assert clip and cache.load("test.webp") is clip
    (tmp/"test.gif").write_bytes((MEMES/"naifen_cry.gif").read_bytes())
    assert cache.load("test") is not clip
    print("PASS", len(CLIPS), "clips,", count, "frames, skips, timing, invalid and missing assets, F9 isolation")
    pg.quit()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp))
