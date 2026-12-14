"""Hero animation from the original transparent front, back and profile cutouts."""
from functools import lru_cache
import math
from pathlib import Path
import pygame as pg

from .character_images import HEROES, sprite, shadow

_TITLE_PIXEL_DIR = Path(__file__).resolve().parents[1] / "assets" / "characters" / "title"


def _frame(side, name, t, facing, height):
    """Return the pose and the vertical offset above the common foot line."""
    rate = math.tau * t
    jump = 0
    motion = "bob"
    if name == "walk":
        motion = "walk"
        jump = abs(math.sin(rate*2)) * .062
    elif name == "spin":
        facing = ("down", "left", "up", "right")[int(t*9) % 4]
        motion = "hop"
        jump = abs(math.sin(rate*2)) * .1
    elif name == "shock":
        motion = "tremble"
        jump = max(0, math.sin(rate*1.6)) * .15
    elif name in ("dance", "wave"):
        motion = "walk"
        if name == "dance":
            facing = ("left", "down", "right", "down")[int(t*5) % 4]
            jump = abs(math.sin(rate*2.5)) * .1
        else:
            jump = max(0, math.sin(rate*2)) * .075
    elif name in ("belly", "heart"):
        motion = "hop"
        if name == "heart":
            jump = abs(math.sin(rate*1.4)) * .115
    elif name == "squat":
        height -= round(height * .21 * (1 - math.cos(rate*1.6)) / 2)
    elif name == "dab":
        facing = "right" if int(t*3)%2 else "left"
        motion = "tremble"
    elif name == "sleep":
        height = round(height*.8)
        facing = "left"
    pic = sprite(HEROES[int(bool(side))], t, height=height, facing=facing, motion=motion)
    if name in ("sleep", "dab"):
        angle = 84 if name == "sleep" else (26 if facing == "left" else -26)
        pic = pg.transform.rotozoom(pic, angle, 1.)
    return pic, round(height*jump)


def _panel(side, name, t, facing, size):
    frame, dy = _frame(side, name, t, facing, round(size*.81))
    canvas = pg.Surface((size, size), pg.SRCALPHA)
    canvas.blit(frame, frame.get_rect(midbottom=(size//2, round(size*.96)-dy)))
    return canvas


def large_pose(side, name, t, facing="down", size=192):
    return _panel(side, name, t, facing, size)


@lru_cache(maxsize=16)
def _title_pixel(side, facing):
    path = _TITLE_PIXEL_DIR / (HEROES[int(bool(side))] + "_" + facing + ".png")
    try:
        pic = pg.image.load(str(path)).convert_alpha()
    except (OSError, pg.error):
        return None
    return pic if pg.mask.from_surface(pic).count() else None


def large_pixel_pose(side, name, t, facing="down", size=192):
    """Pixel-art title pose with the same facing changes and beats as large_pose."""
    rate = math.tau * t
    jump = 0.0
    if name == "spin":
        facing = ("down", "left", "up", "right")[int(t * 9) % 4]
        jump = abs(math.sin(rate * 2)) * .1
    elif name == "shock":
        jump = max(0, math.sin(rate * 1.6)) * .15
    elif name == "dance":
        facing = ("left", "down", "right", "down")[int(t * 5) % 4]
        jump = abs(math.sin(rate * 2.5)) * .1
    elif name == "wave":
        jump = max(0, math.sin(rate * 2)) * .075
    elif name in ("belly", "heart"):
        jump = abs(math.sin(rate * 2.5)) * .04
    elif name == "dab":
        facing = "right" if int(t * 3) % 2 else "left"
        jump = abs(math.sin(rate * 2)) * .03
    elif name == "idle":
        jump = math.sin(rate * 4) * .02
    elif name == "walk":
        jump = abs(math.sin(rate * 2)) * .062
    height = round(size * .81)
    pic = _title_pixel(side, facing)
    if pic is None:
        return None
    if pic.get_height() != height:
        pic = pg.transform.scale(pic, (max(1, round(pic.width * height / pic.height)), height))
    canvas = pg.Surface((size, size), pg.SRCALPHA)
    canvas.blit(pic, pic.get_rect(midbottom=(size // 2, round(size * .96) - round(height * jump))))
    return canvas


def pose(side, name, t, facing="down"):
    return _panel(side, name, t, facing, 96)


@lru_cache(None)
def small_frame(side, direction, step):
    return _panel(side, "walk" if step else "idle", step/8, direction, 48)


@lru_cache(None)
def seated(side):
    key = HEROES[int(bool(side))]
    return {d: sprite(key, facing=d, height=50) for d in ("left", "right", "up", "down")}


def _draw_prop(player, surf, x, y, kind, item):
    """Pivot a tool around the model's palm or present a held inventory item."""
    from . import assets
    from .craft import TIER_COLORS
    from .entities.player import _swing_theta

    sign = -1 if player.fx < 0 else 1
    prop = pg.Surface((80, 80), pg.SRCALPHA)
    if kind == "tool":
        if player.swing > 0:
            progress = 1 - player.swing / .28
            theta = _swing_theta(progress, player.fx, player.fy)
            dx, dy = math.cos(theta), math.sin(theta)
            tilt = math.sin(progress * math.pi)
        else:
            dx, dy = sign * .8, -.6
            tilt = 0
        if item == "watering_can":
            assets.draw_can(prop, 40 + sign * 4, 44, player.fx, player.fy, tilt)
        else:
            tier = player.tool_tiers.get(item, 0)
            head = TIER_COLORS[tier] if tier else None
            assets.draw_tool(prop, item, 40, 40, dx, dy, head)
    else:
        scale, tilt = .79, 0
        if player.item_use > 0 and player.item_use_dur > 0:
            progress = 1 - player.item_use / player.item_use_dur
            reach = math.sin(math.pi * progress)
            if player.item_use_kind in ("eat", "drink"):
                x -= sign * reach * (0 if player.fx else 16)
                y -= reach * 32
                scale -= .35 * progress
                tilt = reach * .75 * sign
            elif player.item_use_kind in ("sow", "place"):
                x += reach * sign * 11
                y += reach * 13
            else:
                y -= reach * 8
        assets.draw_held_item(prop, item, 40 + sign * 5, 37, scale, tilt)

    # Keep a thin outline around the tool so its handle reads against the grass.
    left, top = round(x) - 40, round(y) - 40
    silhouette = pg.mask.from_surface(prop).to_surface(
        setcolor="#513527", unsetcolor=(0, 0, 0, 0))
    for dx, dy in ((-1, 0), (1, 0), (0, 1), (0, -1)):
        surf.blit(silhouette, (left + dx, top + dy))
    surf.blit(prop, (left, top))


def draw_player(player, surf, cam):
    side = player.appearance.get("naiwa", 0)
    x, feet = round(player.x - cam.x), round(player.y - cam.y) + 10
    shadow(surf, x, feet)
    meme = getattr(player, "meme_name", "")
    performing = meme and player.item_use <= 0 and player.swing <= 0
    if performing:
        action, t = meme, player.meme_t
    elif player.moving:
        action, t = "walk", player.anim_t / 8
    else:
        action, t = "idle", player.idle_t
    frame, lift = _frame(side, action, t, player.dirname, 68)
    if player.hop_t > 0:
        lift += round(7 * math.sin(math.pi * player.hop_t / player.hop_dur))
    if player.hurt_cd > .6:
        frame = frame.copy()
        frame.fill((110, 34, 34), special_flags=pg.BLEND_RGB_ADD)
    pos = frame.get_rect(midbottom=(x, feet - lift))
    entry = player.inv.selected_entry() if player.inv else None
    if player.item_use > 0 and player.item_use_name:
        entry = ("item", player.item_use_name)
    if player.fy >= 0:
        surf.blit(frame, pos)
    if entry and not performing:
        grip = -15 if player.fx < 0 else 15
        _draw_prop(player, surf, x + grip, pos.bottom - 26, *entry)
    if player.fy < 0:
        surf.blit(frame, pos)
