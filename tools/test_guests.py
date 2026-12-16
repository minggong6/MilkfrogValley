"""Headless check of the local stalls. Run from the repo root with python tools/test_guests.py."""
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def check():
    import pygame as pg
    from src.game import Game
    from src.guests import GUESTS
    from src.character_images import reaction
    from src.villagers import VILLAGERS, asset_key
    from src import npc, story_art
    from src.settings import TILE, MAX_ENERGY
    from src.crops import Crop

    g = Game()
    g.begin_play()
    # Exercise an actual modal clip from F9, including return to the directory.
    def send(k):
        pg.event.post(pg.event.Event(pg.KEYDOWN, key=k, mod=0, unicode=""))
        g.handle_events()
        g.step(.02)
        g.draw()

    send(pg.K_F9)
    assert g.demo and g.state=="showcase" and not g.movies
    send(pg.K_RETURN)
    assert g.state=="guest"
    send(pg.K_RIGHT)
    send(pg.K_RETURN)
    assert g.meme.active and g.meme.name=="naifen_cry"
    if g.meme.future:
        g.meme.future.result(timeout=15)
    g.step(.2)
    g.draw()
    send(pg.K_SPACE)
    assert not g.meme.active and g.state=="guest"
    send(pg.K_RETURN)
    assert g.state=="showcase"
    send(pg.K_F6)
    assert not g.demo and g.state=="play"
    calls = []
    g.trigger_meme = lambda gif, caption, **_: calls.append(gif)
    p = g.players[0]
    g.gold = 1000

    def key(k):
        g._state_event_guest(pg.event.Event(pg.KEYDOWN, key=k))

    def answer(name, option=0):
        before = len(calls)
        g.start_guest(name)
        g._state_draw_guest()
        if option:
            key(pg.K_RIGHT)
        key(pg.K_RETURN)
        expected = 0 if g._guest_phase == "thinking" else 1
        assert len(calls) == before + expected, (name, option, calls[before:])

    from src.talk_focus import _available, prompts
    from collections import Counter
    for area in g.world.areas:
        g.world.current = area
        targets = _available(g)
        counts = Counter(t.key for t in targets)
        assert counts["egg"] == (4 if area == "coop" else 0)
        assert counts["naidan"] == (3 if area == "coop" else 0)
        for k in ("whale", "capybara", "melon"):
            assert counts[k] == int(area == "farm")
        for t in targets:
            if t.key not in ("egg", "naidan", "whale", "capybara", "melon"):
                continue
            x, y = t.tile
            a = g.world.area
            assert a.is_water(x, y) == (area == "farm")
            for dx, dy in ((1,0), (-1,0), (0,1), (0,-1)):
                if not a.is_solid(x-dx, y-dy):
                    break
            else:
                raise AssertionError(("unreachable", t))
            p.x, p.y = (x-dx+.5)*TILE, (y-dy+.5)*TILE
            p.fx, p.fy = dx, dy
            assert t in prompts(g, by_tile=True)
            g.player_action(0)
            assert g.state == t.kind, (t, g.state)
            close = g._state_event_guest if t.kind == "guest" else g._state_event_village
            close(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE))
            assert g.state == "play"
    for area in ("town", "farm", "forest"):
        g.world.current = area
        expected = {k for k,v in GUESTS.items() if v["area"] == area}
        visitors = list(g._guest_positions())
        assert {k for k,x,y in visitors} == expected
        assert len({(x,y) for k,x,y in visitors}) == len(expected)
        for name,x,y in visitors:
            p.x, p.y = (x-.5)*TILE, (y+.5)*TILE
            p.fx,p.fy = 1,0
            assert g._interact_early_02_guests(0,p) and g._guest_key==name
            g._state_draw_guest()
            key(pg.K_ESCAPE)
            assert g._on_keydown_01_guests(pg.K_e)
            key(pg.K_ESCAPE)
            answer(name,1)
            g._state_draw_guest()
            key(pg.K_ESCAPE)

    g.world.current = "farm"
    g.gold = 0
    answer("naifen")
    assert g.gold == 0 and calls[-1] == "naifen_cry.gif"
    g.gold = 1000
    answer("naifen")
    assert g.gold == 990 and calls[-1] == "salute_ready.gif"
    count = p.inv.count("seed:carrot")
    answer("mouse")
    answer("mouse")
    assert p.inv.count("seed:carrot")==count+1
    with patch("src.guests.random.random", return_value=.99):
        for name in ("naidan","king","lucky"):
            answer(name)
        assert p.inv.count("weed")==2 and p.inv.count("stone")==1
    with patch("src.guests.random.random", return_value=0):
        for name in ("naidan","king","lucky"):
            answer(name)
        assert p.inv.count("seed:naiwa_fruit")==5
    g.time.minutes = 1200
    answer("naidan")
    assert calls[-1]=="naidan_sleep.gif"
    g.time.minutes = 600
    p.energy = 0
    answer("courier")
    assert p.energy == MAX_ENERGY
    p.energy = 10
    g.start_guest("aunt")
    assert p.energy == MAX_ENERGY and calls[-1]=="calm_down.gif"
    answer("capybara")
    assert g.guest_buff(0,"calm")
    p.inv.add("wood",5)
    gold = g.gold
    answer("monkey")
    answer("monkey")
    assert g.gold == gold + 80 and g.guest_buff(0,"chop")
    state = g._on_save_guests()
    g._on_reset_guests()
    g._on_load_guests(state)
    assert g.guest_buff(0,"chop") and not g.guest_buff(1,"chop")
    g.time.sleep()
    assert not g.guest_buff(0,"chop") and not g.guest_buff(0,"calm")

    p.inv.add("tomato")
    p.x, p.y = 13.5*TILE, 14.5*TILE
    grid = {("farm",x,y) for x in range(12,15) for y in range(13,16)}
    g.world.tilled.update(grid)
    for k in grid:
        g.world.crops[k] = Crop("carrot")
    answer("whale")
    g._state_update_guest(1.99)
    assert g._guest_phase == "thinking" and p.inv.count("tomato") == 1
    key(pg.K_ESCAPE)
    assert p.inv.count("tomato")==1
    answer("whale")
    g._state_update_guest(2.0)
    assert calls[-1]=="show_foot.gif" and p.inv.count("tomato")==0
    assert grid <= g.world.watered and all(g.world.crops[k].watered for k in grid)
    assert g.guest_level()==1
    for task in GUESTS["candy"]["tasks"]:
        answer("candy")
        g.valley[task["metric"]] = task["goal"]
        gold = g.gold
        answer("candy")
        assert g.gold-gold == task["gold"]
    assert g.guest_level()==5
    answer("candy")
    expected = {"naifen_cry", "salute_ready", "stare_to_laugh", "naidan_sleep",
                "calm_down", "show_foot"}
    assert expected.issubset({Path(path).stem for path in calls})
    # Each confirmed branch plays exactly one reaction. Returning never replays it.
    for resident in VILLAGERS:
        for branch in (0, 1):
            g._start_skit(resident, 0)
            g._choice = branch
            before = len(calls)
            g._state_event_village(pg.event.Event(pg.KEYDOWN, key=pg.K_SPACE))
            assert calls[before:] == [reaction(asset_key(resident.key))]
            g._state_draw_village()
            g._state_event_village(pg.event.Event(pg.KEYDOWN, key=pg.K_SPACE))
            assert len(calls) == before + 1 and g.state == "play"
    for name in npc.NPC_DATA:
        person = npc.NPC(name, 8, 8)
        for umbrella in (None, (240,180,96)):
            person.umbrella = umbrella
            person.draw(g.screen, g.cam)
        msg = person.talk()
        assert npc.speaker_key(msg) == npc.asset_key(name)
        g.ui.draw_dialogue(g.screen, msg)
        assert story_art.portrait(person.frames, name).get_size() == (192, 192)
    print("Passed 12 guests, 16 residents, 8 town NPCs, timed effects, daily rewards and reactions.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(APPDATA=folder, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                          HD_STRICT_HOOKS="1", HD_NO_EXTERNAL="1")
        check()
