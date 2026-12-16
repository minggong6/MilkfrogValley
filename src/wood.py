"""Shared pixel joinery, paper and Chinese type for the valley screens."""
from functools import lru_cache
from pathlib import Path
import os
import random
import pygame as pg

INK = "#502d20"
CREAM = "#fff3c7"
LEAF = "#365c35"
RED = "#9d3c23"
GOLD = "#ffcb64"

_BUNDLED_FONT = (Path(__file__).resolve().parent.parent / "assets" / "fonts"
                 / "fusion-pixel-12px-proportional-zh_hans.ttf")


_CJK_PROBE = "奶娃谷物语背包存档铜钱"
_MISSING_GLYPH = "\u0378"


def _font_candidates():
    windows = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for path in (
        _BUNDLED_FONT,
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        windows / "msyh.ttc",
        windows / "simhei.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ):
        if Path(path).is_file():
            yield path
    # SDL's family discovery also covers fonts installed in user directories.
    for family in ("Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei",
                   "PingFang SC", "WenQuanYi Zen Hei"):
        try:
            path = pg.font.match_font(family)
        except (OSError, pg.error):
            continue
        if path:
            yield path


def _glyph_shape(face, char):
    surface = face.render(char, True, "white")
    return surface.get_size(), pg.image.tobytes(surface, "RGBA")


@lru_cache(1)
def _chinese_face():
    for path in _font_candidates():
        try:
            face = pg.font.Font(path, 20)
            probe = face.metrics(_CJK_PROBE)
            missing = _glyph_shape(face, _MISSING_GLYPH)
            # SDL_ttf may report valid metrics for .notdef (the same box
            # rendered for every unsupported character). Check the pixels too.
            if probe and all(metric is not None for metric in probe):
                if all(_glyph_shape(face, ch) != missing for ch in _CJK_PROBE):
                    return path
        except (OSError, pg.error):
            continue
    return None


@lru_cache(64)
def font(size, bold=False):
    path = _chinese_face()
    f = pg.font.Font(path, size) if path else pg.font.SysFont("sans", size)
    f.set_bold(bold)
    return f


@lru_cache(700)
def _glyphs(msg, size, color, bold):
    return font(size, bold).render(msg, True, color)


def text(surface, string, pos, size=20, color=INK, anchor="topleft", bold=False):
    image = _glyphs(str(string), size, tuple(pg.Color(color)), bold)
    rect = image.get_rect(**{anchor: pos})
    surface.blit(image, rect)
    return rect


def bevel(s, rect, color, step=3):
    r = pg.Rect(rect)
    q = min(step, r.h//4, r.w//4)
    if not q:
        pg.draw.rect(s, color, r)
        return
    x,y,w,h = r
    pg.draw.rect(s, color, (x+q,y,w-q*2,h))
    pg.draw.rect(s, color, (x,y+q,w,h-q*2))


@lru_cache(96)
def _board(w,h,kind):
    from .core.content import picture
    ext = picture(f"ui/{kind}.png", (w,h))
    if ext:
        return ext
    s = pg.Surface((w,h),pg.SRCALPHA)
    r = s.get_rect()
    colors = {
        "paper": ("#49281c","#a4512e","#ffcb73","#bb692f","#834326","#f3bb6d","#ffe6ab"),
        "wood": ("#43251b","#924523","#ffca69","#e69040","#a45827","#f8ac4e","#ed9642"),
        "dark": ("#402119","#8b4626","#e5a553","#995122","#452822","#60392b","#60392b"),
        "active": ("#502a19","#b1501d","#fff3b2","#ffae30","#d57622","#ffe878","#ffcf57"),
        "green": ("#3e2718","#734227","#ffc96a","#c47a32","#374222","#608943","#48713e"),
    }[kind]
    for i,col in enumerate(colors):
        m = (0,3,5,7,9,11,14)[i] if min(w,h)>=60 else (0,2,3,4,5,6,8)[i]
        if w<=2*m or h<=2*m:
            break
        bevel(s,r.inflate(-2*m,-2*m), col, 5 if i==0 else 3)
    if kind in ("wood","active") and w>50:
        rng = random.Random(w*81+h)
        for _ in range(w*h//870):
            x,y = rng.randint(10,w-15),rng.randint(9,max(9,h-11))
            col = rng.choice(("#e08335","#f8af52") if kind=="wood" else ("#fabc45","#ffde6a"))
            pg.draw.line(s,col,(x,y),(min(x+rng.randint(5,40),w-9),y),2)
    if min(w,h)>=60:
        for x in (8,w-9):
            for y in (8,h-9):
                pg.draw.rect(s,"#743a20",(x-3,y-3,7,7))
                pg.draw.rect(s,"#daa059",(x-2,y-2,5,5))
                pg.draw.rect(s,"#ffdf95",(x-2,y-2,3,2))
    return s


def panel(surface, rect, kind="paper"):
    r = pg.Rect(rect)
    surface.blit(_board(r.w,r.h,kind),r)
    return r


def dim(surface, alpha=130):
    shade=pg.Surface(surface.get_size())
    shade.fill("#231823")
    shade.set_alpha(alpha)
    surface.blit(shade,(0,0))


def button(s,r,title,selected=False,size=22):
    r=pg.Rect(r)
    bevel(s,r.move(0,4),"#58311f",5)
    panel(s,r,"active" if selected else "wood")
    text(s,title,r.center,size,INK,"center",True)
    if selected:
        for sign in (1,-1):
            x=r.left+12 if sign==1 else r.right-12
            for i in range(4):
                pg.draw.rect(s,RED,(x+i*sign*3,r.centery-9+i*2,3,18-4*i))
    return r
