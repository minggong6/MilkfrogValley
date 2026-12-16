"""Verify pixel world sprites and crisp dialogue portraits against the PNG pipeline."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace
import tempfile
from unittest.mock import patch


def check():
    from PIL import Image, ImageOps, ImageDraw
    import pygame as pg
    from scripts.character_assets import (cutout, SOURCES, raw_image, square_portrait,
                                          pixel_sprite, pixel_title)
    from src.booth import PhotoBooth
    from src.character_images import IMAGES, HEROES, REACTIONS, check_textures, sprite, portrait
    from src.dance import MOVES
    from src.entities import Player
    from src.settings import P1_KEYS
    from src.naiwa_poses import _frame, large_pose, large_pixel_pose
    from src.showcase import CLIPS
    from src.npc import NPC_DATA, asset_key
    from src.village_art import RESIDENTS
    from src.guests import GUESTS

    pg.init()
    pg.display.set_mode((300, 180))
    assert check_textures()
    used = set(RESIDENTS.values()) | {asset_key(k) for k in NPC_DATA}
    used.update(row["asset"] for row in GUESTS.values())
    assert used | set(HEROES) | {"naigou", "naimao"} <= REACTIONS.keys()
    assert set(REACTIONS.values()) <= {row[0] for row in CLIPS}

    def pixels(surface):
        return pg.image.tobytes(surface, "RGBA")

    def original(name):
        return raw_image((IMAGES / "raw" / (name + ".webp")).read_bytes(), SOURCES[name])

    # Compare what Pygame actually loads with each png and with the source cutout.
    for key in SOURCES:
        raw = original(key)
        img = cutout(raw, key)
        if key == "naiwa_portrait":
            assert pixels(portrait("naiwa")) == square_portrait(img).tobytes()
            continue
        with Image.open(IMAGES / (key + ".png")) as full:
            assert full.size == img.size and full.tobytes() == img.tobytes(), key
        assert pixels(portrait(key)) == square_portrait(img).tobytes(), key
        expected_sprite = pixel_sprite(img)
        with Image.open(IMAGES / (key + "_sprite.png")) as world:
            assert pixels(sprite(key)) == world.tobytes(), key
            assert world.size == expected_sprite.size, key
            assert world.tobytes() == expected_sprite.tobytes(), key

    # Title-screen heroes use a higher-density version of the same pixel style.
    for actor in HEROES:
        for direction in ("down", "up", "right", "left"):
            key = f"{actor}_{direction}"
            with Image.open(IMAGES / (key + ".png")) as source:
                expected_title = pixel_title(source)
            with Image.open(IMAGES / "title" / (key + ".png")) as title_pic:
                assert title_pic.size == expected_title.size, key
                assert title_pic.tobytes() == expected_title.tobytes(), key
    for side in (0, 1):
        for action in ("wave", "belly", "idle", "dance", "shock", "spin", "dab"):
            pic = large_pixel_pose(side, action, .35, size=267)
            assert pic is not None and pg.mask.from_surface(pic).count() > 0, action

    for side, actor in enumerate(HEROES):
        p = Player(actor, P1_KEYS, {"naiwa": side}, 2, 2)
        cam = SimpleNamespace(x=0, y=0)
        surface = pg.Surface((256, 256), pg.SRCALPHA)
        for direction, axis in (("up", (0, -1)), ("right", (1, 0)), ("down", (0, 1)), ("left", (-1, 0))):
            p.dirname, (p.fx, p.fy) = direction, axis
            p.moving = False
            with Image.open(IMAGES / f"{actor}_{direction}_sprite.png") as img:
                assert pixels(sprite(actor, facing=direction)) == img.tobytes()
                if direction == "left":
                    assert ImageOps.mirror(img).tobytes() == pixels(sprite(actor, facing="right"))
            p.draw(surface, cam)
            p.moving = True
            rendered = set()
            for step in range(8):
                surface.fill((0, 0, 0, 0))
                p.anim_t = step/2
                p.draw(surface, cam)
                rendered.add(pixels(surface))
            assert len(rendered) >= 4
            for t, angle in ((.125, 6), (.375, -6)):
                pic, dy = _frame(side, "walk", t, direction, 68)
                assert dy == 4
                movement = -2
                base = sprite(actor, facing=direction)
                scaled = pg.transform.smoothscale(base, (base.get_width()+1, 68+movement))
                assert pixels(pg.transform.rotozoom(scaled, angle, 1.)) == pixels(pic)
        for name in MOVES:
            p.meme_name, p.meme_t = name, .4
            surface.fill((0, 0, 0, 0))
            p.draw(surface, cam)
            assert pg.mask.from_surface(surface).count() > 350, name
            # Rotation padding must not lift the foot line in a close-up.
            for tick in range(20):
                t = tick / 30
                _, lift = _frame(side, name, t, "down", round(245*.81))
                pose = large_pose(side, name, t, size=245)
                assert pose.get_bounding_rect(128).bottom + lift == round(245*.96), (actor, name, t)

    # Cumulative dt must not delay a direction change by one frame.
    for move, seconds in (("dance", .2), ("spin", 1/3), ("dab", 1/3)):
        for fps in (15, 30, 60, 120):
            elapsed = sum(1/fps for _ in range(round(seconds*fps)))
            assert pixels(large_pose(0, move, elapsed)) == pixels(large_pose(0, move, seconds))

    # A closed pale region must be kept even when it matches the background.
    scene = Image.new("RGB", (19, 19), "#f6f6f6")
    ImageDraw.Draw(scene).rectangle((3, 3, 15, 15), outline="#ac7542", width=2)
    clean = cutout(scene)
    assert clean.size == (13, 13) and clean.getpixel((6, 6))[3] == 255

    # Two events before the next draw: export the new pose, not the stale frame.
    audio = SimpleNamespace(play=lambda sound: None)
    menu = SimpleNamespace(g=SimpleNamespace(audio=audio), t=0.)
    booth = PhotoBooth(menu)
    stage = pg.Surface((1280, 720))
    with tempfile.TemporaryDirectory() as tmp, patch.object(Path, "home", return_value=Path(tmp)):
        booth.draw(stage)
        before = pg.image.tobytes(booth.photo, "RGB")
        booth.handle_event(pg.event.Event(pg.KEYDOWN, key=pg.K_d))
        booth.handle_event(pg.event.Event(pg.KEYDOWN, key=pg.K_p))
        folder = Path(tmp) / "Pictures" / "奶娃谷物语"
        photo, = folder.glob("合影-*.png")
        saved = pg.image.tobytes(pg.image.load(str(photo)), "RGB")
        booth.draw(stage)
        assert before != saved == pg.image.tobytes(booth.photo, "RGB")
        # A photo taken between animation frames must preserve the displayed frame.
        menu.t = .3
        with patch("src.booth.pg.image.save") as save:
            booth.snap()
            assert pg.image.tobytes(save.call_args.args[0], "RGB") == saved
    print("PASS originals, sprites, portraits, player facings, walk, grounded poses and photos")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(APPDATA=tmp, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        check()
