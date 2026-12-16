"""Single source of truth for the valley's 2D sprites and dialogue portraits."""
from functools import lru_cache
import json
import math
from pathlib import Path
import pygame as pg

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "assets" / "characters"
REACTIONS = json.loads((ROOT / "data/reactions.json").read_text(encoding="utf-8"))
HEROES = ("naiwa", "naifen")


def reaction(key):
    return REACTIONS.get(key, "frog_wave")


def check_textures():
    """Inspect actual files, bypassing the rendering fallbacks."""
    from PIL import Image
    sources = json.loads((ROOT / "data/character_sources.json").read_text(encoding="utf8"))
    keys = (set(sources) - {"naiwa_portrait"}) | {"naiwa", "naifen_down", "naiwa_left", "naifen_left"}
    errors = []
    for key in sources:
        path = IMAGES / "raw" / (key + ".webp")
        try:
            with Image.open(path) as img:
                img.load()
        except (OSError, ValueError) as e:
            errors.append(f"{path.name}  {e}")
    for key in sorted(keys):
        for suffix in ("", "_sprite", "_portrait"):
            path = IMAGES / (key + suffix + ".png")
            try:
                with Image.open(path) as img:
                    if img.mode != "RGBA" or img.format != "PNG" or img.getchannel("A").getextrema() != (0, 255):
                        errors.append(f"{path.name}  贴图缺少有效的透明通道")
                    if suffix == "_sprite" and img.height != 68:
                        errors.append(f"{path.name}  精灵高度不符")
                    if suffix == "_portrait" and img.size != (128, 128):
                        errors.append(f"{path.name}  头像尺寸不符")
            except (OSError, ValueError) as e:
                errors.append(f"{path.name}  {e}")
    print(f"原图 {len(sources)} 张，角色贴图 {len(keys)} 组，异常 {len(errors)} 项")
    for issue in errors:
        print(issue)
    return not errors


@lru_cache(maxsize=240)
def _load(name, kind):
    suffix = "_" + kind if kind else ""
    for file in dict.fromkeys((name+suffix+".png", name+".png", name+"_sprite.png",
                               name+"_portrait.png", "naiwa_down_sprite.png")):
        path = IMAGES / file
        if path.is_file():
            try:
                img = pg.image.load(str(path))
                if img.get_bounding_rect().height:
                    return img
            except (pg.error, OSError):
                continue
    # Never synthesize a replacement character. The installer restores the set.
    if not pg.font.get_init():
        pg.font.init()
    return pg.font.Font(None, 18).render("assets missing", True, "#bf4743")


@lru_cache(maxsize=180)
def portrait(key, size=128):
    pic = _load(key, "portrait")
    if pic.get_size() == (size, size):
        return pic
    scale = size / max(pic.get_size())
    canvas = pg.Surface((size, size), pg.SRCALPHA)
    face = pg.transform.smoothscale_by(pic, scale)
    canvas.blit(face, face.get_rect(center=(size//2, size//2)))
    return canvas


@lru_cache(maxsize=320)
def _base(key, facing, height):
    faces_left = key in ("naigou", "naidan", "naishu", "naimao", "naiyu", "naitianshi")
    mirror = facing == ("right" if faces_left else "left")
    if key in HEROES:
        facing = "right" if mirror else facing
        if facing in ("right", "up") or key == "naiwa":
            key = key + "_" + facing
    pic = _load(key, "sprite" if height <= 68 else "")
    if height != pic.get_height():
        width = max(1, round(pic.get_width()*height/pic.get_height()))
        pic = pg.transform.smoothscale(pic, (width, height))
    return pg.transform.flip(pic, True, False) if mirror else pic


def _transform(key, facing, height, angle, stretch):
    base = _base(key, facing, height)
    if stretch:
        base = pg.transform.smoothscale(base, (max(1, base.get_width()-round(stretch*.5)),
                                               max(1, height+stretch)))
    return pg.transform.rotozoom(base, angle, 1.) if angle else base


# Large, finely rotated close-ups would otherwise evict the field sprites
# and keep hundreds of large RGBA surfaces alive after leaving the booth.
_pose = lru_cache(maxsize=600)(_transform)
_close_up = lru_cache(maxsize=96)(_transform)


def sprite(key, t=0., *, height=68, facing="down", motion="still"):
    """Return a cached pose. The caller anchors it to the feet."""
    angle = stretch = 0
    if motion == "walk":
        step = math.sin(t * math.tau * 2)
        angle = 6*step
        stretch = round(height*.024*math.cos(t*math.tau*4))
    elif motion == "bob":
        angle = 2*math.sin(t*3)
        stretch = round(height*.025*math.sin(t*4))
    elif motion == "hop":
        stretch = round(height*.055*math.sin(t*8))
    elif motion == "squat":
        # Compress at the knees rather than shrinking the whole cutout.
        stretch = -round(height*.105*(1 - math.cos(t*math.tau*1.6)))
    elif motion == "spin":
        angle = int(t*12) % 24 * 15
    elif motion == "tremble":
        angle = 4*math.sin(t*26)
    elif motion == "sleep":
        angle = 84 + 1.5*math.sin(t*3)
        stretch = round(height*.018*math.sin(t*3))
    elif motion == "dab":
        # Rock through upright instead of snapping between two 26° tilts.
        angle = 26*math.sin(3*math.pi*t)
    # Finer angle steps on close-ups; keep small world sprites inexpensive.
    if height > 68:
        return _close_up(key, facing, int(height), round(angle*4)/4, stretch)
    return _pose(key, facing, int(height), round(angle), stretch)


def shadow(s, x, feet_y, width=50):
    from .assets.hud import soft_shadow
    image = soft_shadow(round(width), max(5,round(width*.26)), 105)
    s.blit(image, image.get_rect(center=(round(x), round(feet_y)-1)))


@lru_cache(maxsize=32)
def _ripples(phase):
    layer = pg.Surface((76, 25), pg.SRCALPHA)
    radius = 23 + phase
    pg.draw.ellipse(layer, (198, 251, 255, 175 - phase*12),
                    (38-radius, 5-phase//3, radius*2, 12+phase//2), 2)
    pg.draw.ellipse(layer, (24, 106, 145, 110), (18, 7, 40, 10))
    return layer


def draw_swimmer(s, key, t, x, y):
    """Keep the waterline in place while the floating cutout bobs through it."""
    water = y - 9
    s.blit(_ripples(int(t*7) % 12), (x-38, water-11))
    pic = sprite(key, t, height=62, motion="bob", facing="right" if key == "naiyu" else "down")
    submerged = 14 + round(3 * math.sin(t*2.8))
    visible = pic.height - submerged
    left = x - pic.width//2 + round(2 * math.sin(t*1.5))
    s.blit(pic, (left, water-visible), (0, 0, pic.width, visible))
    tail = pic.subsurface((0, visible, pic.width, submerged)).copy()
    tail.set_alpha(88)
    s.blit(tail, (left, water))
    pg.draw.arc(s, "#b5f4ff", (x-24, water-5, 48, 11), math.pi+.25, math.tau-.25, 2)
