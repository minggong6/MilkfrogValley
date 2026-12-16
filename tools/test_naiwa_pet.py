"""Run from the repository root with python tools/test_naiwa_pet.py."""
from pathlib import Path
import os
import sys
import tempfile
from unittest.mock import patch


def check():
    import pygame as pg
    from src.game import Game
    from src.animals import Animal, ANIMALS
    from src.critters import FARM_IMAGES, farm_animal
    from src.character_images import reaction
    from src.settings import TILE

    g = Game()
    g.new_game()
    g.fade = 0
    g._on_update_dog(.51)
    g.draw()
    assert g.dog.idle >= .5
    calls = []
    trigger = g.trigger_meme
    g.trigger_meme = lambda gif, caption: calls.append(gif)
    gold = g.gold
    for day, item in enumerate(("wood", "naishi", "gold", None)):
        with patch("src.entities.pet.random") as rng:
            rng.random.return_value = .25 if item else .75
            rng.choice.return_value = item
            for _ in range(5):
                assert g.pet_dog()
                g._on_update_dog(.1)
            rng.random.assert_called_once()
        if not day:
            snapshot = g._collect_save()
            g._apply_save(snapshot)
            with patch("src.entities.pet.random") as rng:
                assert g.pet_dog()
                rng.random.assert_not_called()
            g._on_update_dog(3)
        g.time.sleep()
        g._on_new_day_dog()
    assert calls == [reaction("naigou"), "calm_down"] * 4
    assert g.gold == gold + 15
    inv = g.players[0].inv
    assert inv.count("naishi") == inv.count("wood") == 1
    assert g.dog.affection == 21
    g.warp("home", (6, 7))
    g.fade = 0
    assert g.pet_dog()
    g.draw()
    g.warp("farm", (12, 12))
    p = g.players[0]
    for fps in (15, 30, 60, 120):
        p.moving = True
        p.x = 12.5 * TILE
        g.dog.place(p, g.world.area)
        for _ in range(fps):
            p.x += 180 / fps
            g._on_update_dog(1 / fps)
        assert 57 < g.dog.pos.distance_to((p.x, p.y)) < 72
        p.moving = False
        g._on_update_dog(.51)
        assert g.dog.idle >= .5
        assert 59 < g.dog.pos.distance_to((p.x, p.y)) < 63
    p.x += 160
    assert not g.pet_dog()
    # Validate downloaded livestock images in the gallery and game. Collecting
    # produce is separate from petting and must not fire a second reaction.
    g.warp("coop", (7, 5))
    for kind, key in FARM_IMAGES.items():
        thumb = pg.Surface((46, 42), pg.SRCALPHA)
        farm_animal(thumb, 23, 26, 11, 1, kind)
        assert pg.mask.from_surface(thumb).count() > 50
        if kind not in ANIMALS:
            continue
        animal = Animal(kind, 4, 4)
        g.animals = [animal]
        g.draw()
        calls.clear()
        n = p.inv.count(animal.produce)
        g._farm_animal_press(p, animal)
        assert not calls and p.inv.count(animal.produce) == n+1
        g._farm_animal_press(p, animal)
        assert calls == [reaction(key)] and animal.friend > 8
        g.draw()
    # Exercise the real hotkey, event bus and overlay, including fallback media.
    g.trigger_meme = trigger
    g.warp("farm", (12, 12))
    g._on_update_dog(3)
    g.time.sleep()
    g._on_new_day_dog()
    for i in range(5):
        pg.event.post(pg.event.Event(pg.KEYDOWN, key=pg.K_f, mod=0, unicode="f"))
        g.handle_events()
        if i == 0:
            assert g.meme.active and g.meme.name == reaction("naigou")
            now = g.dog.clock
            g.meme.future.result(timeout=10)
            g.step(g.meme.duration + .01)
            assert g.dog.clock == now and g.dog.streak == 1 and not g.meme.active
        elif i < 4:
            assert not g.meme.active
    assert g.meme.active and g.meme.name == "calm_down"
    clip = g.meme.future.result(timeout=10)
    if any((Path(__file__).resolve().parents[1] / "assets/memes").glob("calm_down.*")):
        assert clip and len(clip.frames) > 1
    minute = g.time.minutes
    g.step(.1)
    g.draw()
    assert g.time.minutes == minute and g.meme.active
    pg.event.post(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE, mod=0, unicode=""))
    g.handle_events()
    assert g.state == "play" and not g.meme.active
    print("Pet checks passed")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(APPDATA=tmp, HOME=tmp, SDL_VIDEODRIVER="dummy",
                          SDL_AUDIODRIVER="dummy", HD_NO_EXTERNAL="1", HD_STRICT_HOOKS="1")
        check()
