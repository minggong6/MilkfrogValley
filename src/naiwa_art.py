"""Shared text and miniature sprites used in the valley interface."""
from functools import lru_cache
from pathlib import Path
import pygame as pg
from .naiwa_poses import small_frame, pose, large_pose

INK = "#513728"
CREAM = "#fff3ce"
LEAF = "#285943"


@lru_cache(None)
def font(size):
    for path in ("/System/Library/Fonts/STHeiti Medium.ttc",
                 "/System/Library/Fonts/PingFang.ttc",
                 "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf",
                 "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"):
        if Path(path).exists():
            return pg.font.Font(path, size)
    return pg.font.SysFont("sans", size)


def label(s, msg, pos, size=20, color=INK, center=False):
    im = font(size).render(msg, True, color)
    s.blit(im, im.get_rect(center=pos) if center else pos)


def farmer(side, direction="down", step=0, arms=True, blink=False):
    return small_frame(side, direction, step)


@lru_cache(None)
def frames(side, arms):
    return {d: [farmer(side,d,i,arms) for i in range(4)]
            for d in ("down","up","left","right")}
