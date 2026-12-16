"""Pose both models independently for a downloadable two-line reaction meme."""
from datetime import datetime
from functools import lru_cache
from pathlib import Path
import random

import pygame as pg

from .dance import MOVES, SHOUTS, TITLES
from .title_valley import actor, landscape, petals
from .wood import button, dim, panel, text, CREAM, INK, RED

REPLIES = (
    "下一位受害萝卜，请进！", "听这声儿，九分熟了。",
    "地没翻，腰先翻了。", "啊？实习期也要光合作用？",
    "看，那是我飞走的全勤奖。", "我负责把梦种下去。",
    "先说好，彩礼要两包化肥。", "小点声，土豆刚睡着。",
    "你转你的，我晕我的。",
)
FRAME = pg.Rect(208, 91, 864, 432)
BACK = pg.Rect(198, 23, 164, 49)
MORE = pg.Rect(900, 23, 182, 49)
SHUFFLE = pg.Rect(387, 624, 242, 55)
SNAP = pg.Rect(651, 624, 242, 55)
ARROWS = tuple(pg.Rect(x, 548, 59, 53) for x in (208, 550, 671, 1013))


@lru_cache(1)
def meadow():
    scaled = pg.transform.smoothscale(landscape(), (864, 486))
    return scaled.subsurface((0, 54, *FRAME.size))


class PhotoBooth:
    def __init__(self, menu):
        self.menu = menu
        self.indices = [1, 1]
        self._started = [menu.t, menu.t]
        self._photo_ready = False
        self.photo = pg.Surface(FRAME.size)
        self.status = ""
        self.until = 0

    def change(self, side, delta):
        self.indices[side] = (self.indices[side] + delta) % len(MOVES)
        self._started[side] = self.menu.t
        self._photo_ready = False
        self.menu.g.audio.play("emote")
        self.until = 0

    def snap(self):
        # Usually preserve the exact displayed instant. Multiple inputs can
        # arrive before draw(), e.g. switching poses and pressing P together.
        if not self._photo_ready:
            self._compose()
        try:
            folder = Path.home() / "Pictures" / "奶娃谷物语"
            folder.mkdir(parents=True, exist_ok=True)
            # Windows strftime encodes the format using the active locale.
            name = "合影-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".png"
            pg.image.save(self.photo, str(folder / name))
            self.status = "合影已保存到「图片 / 奶娃谷物语」"
            self.menu.g.audio.play("bell")
        except (OSError, UnicodeError, pg.error):
            self.status = "保存失败，请检查「图片」文件夹的写入权限。"
        self.until = self.menu.t + 3.5

    def handle_event(self, e):
        if e.type == pg.KEYDOWN:
            key = e.key
        elif e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            key = None
            for rect, value in zip((BACK, MORE, SHUFFLE, SNAP, *ARROWS),
                                    (pg.K_ESCAPE, pg.K_TAB, pg.K_SPACE, pg.K_p,
                                     pg.K_a, pg.K_d, pg.K_LEFT, pg.K_RIGHT)):
                if rect.collidepoint(e.pos):
                    key = value
                    break
            if FRAME.collidepoint(e.pos):
                self.change(int(e.pos[0] >= FRAME.centerx), 1)
                return
        else:
            return
        if key == pg.K_ESCAPE:
            self.menu._close_gallery()
        elif key == pg.K_TAB:
            self.menu._activate({"kind": "button", "action": "catalogue"})
        elif key in (pg.K_a, pg.K_d):
            self.change(0, -1 if key == pg.K_a else 1)
        elif key in (pg.K_LEFT, pg.K_RIGHT):
            self.change(1, -1 if key == pg.K_LEFT else 1)
        elif key == pg.K_SPACE:
            for side in (0, 1):
                self.change(side, random.randrange(1, len(MOVES)))
        elif key in (pg.K_p, pg.K_RETURN):
            self.snap()

    def _compose(self):
        t = self.menu.t
        self.photo.blit(meadow(), (0, 0))
        petals(self.photo, t)
        for side, index in enumerate(self.indices):
            x = (228, 636)[side]
            # Leave headroom for the highest jump beneath the speech tail.
            actor(self.photo, side, MOVES[index], (t - self._started[side]) * .86, x, 388, 292)
            bubble = pg.Rect(x - 197, 24, 394, 63)
            for col, y in ((INK, 0), ("#ffe6ab", -5)):
                pg.draw.polygon(self.photo, col, [(x-16, 83+y), (x, 103+y), (x+16, 83+y)])
            panel(self.photo, bubble, "paper")
            caption = (SHOUTS, REPLIES)[side][index]
            text(self.photo, caption, bubble.center, 22, INK, "center", True)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 2), (0, 0)):
            text(self.photo, "奶娃谷物语", (848 + dx, 417 + dy), 16,
                 INK if dx or dy else CREAM, "bottomright", True)
        self._photo_ready = True

    def draw(self, s):
        t = self.menu.t
        s.blit(landscape(), (0, 0))
        dim(s, 134)
        panel(s, (452, 13, 376, 65), "green")
        text(s, "奶娃谷  ·  表情馆", (640, 45), 29, CREAM, "center", True)
        button(s, BACK, "返回   Esc", size=18)
        button(s, MORE, "物品图鉴   Tab", size=18)
        panel(s, FRAME.inflate(28, 28), "wood")
        self._compose()
        s.blit(self.photo, FRAME)
        for i, r in enumerate(ARROWS):
            button(s, r, ("A", "D", "←", "→")[i], size=21)
        for side, x in enumerate((408, 872)):
            panel(s, (x-136, 548, 272, 53), "paper")
            label = ("奶娃", "奶粉")[side]
            text(s, label, (x-103, 574), 21, RED, "midleft", True)
            text(s, TITLES[self.indices[side]], (x+37, 574), 21, INK, "center", True)
        button(s, SHUFFLE, "随机搭戏   空格", size=21)
        button(s, SNAP, "拍张表情包   P", True, 21)
        msg = self.status if self.until > t else "点击角色切换表情    ·    拍照会把合影存到「图片」文件夹"
        panel(s, (365, 685, 550, 35), "dark")
        text(s, msg, (640, 702), 16, CREAM, "center")
