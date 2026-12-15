"""Shared text and miniature sprites used in the valley interface."""
from functools import lru_cache
import pygame as pg
from .naiwa_poses import small_frame, pose, large_pose

INK = "#513728"
CREAM = "#fff3ce"
LEAF = "#285943"


def font(size):
    from .wood import font as ui_font
    return ui_font(size)


def label(s, msg, pos, size=20, color=INK, center=False):
    im = font(size).render(msg, True, color)
    s.blit(im, im.get_rect(center=pos) if center else pos)


def farmer(side, direction="down", step=0, arms=True, blink=False):
    return small_frame(side, direction, step)


@lru_cache(None)
def frames(side, arms):
    return {d: [farmer(side,d,i,arms) for i in range(4)]
            for d in ("down","up","left","right")}
