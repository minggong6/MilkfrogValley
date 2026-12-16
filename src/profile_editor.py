"""Two local players, one draft: edit either farmer without resetting a game."""
import math
from functools import lru_cache

import pygame as pg

from . import savegame
from .character_images import portrait, shadow, sprite
from .player_profiles import (LABELS, MODELS, NAME_MAX, apply_profiles, display_name,
                              model_index, model_key, name_char_ok, set_model)
from .title_valley import landscape, petals
from .wood import CREAM, INK, LEAF, bevel, button, font, panel, text

CARDS = (pg.Rect(78, 101, 550, 462), pg.Rect(652, 101, 550, 462))
BACK = pg.Rect(374, 589, 217, 58)
APPLY = pg.Rect(611, 589, 295, 58)
ACCENTS = ("#864321", "#375c74")


def name_box(side):
    return pg.Rect(CARDS[side].left + 91, 124, 314, 48)


def rename_button(side):
    return pg.Rect(CARDS[side].left + 415, 124, 112, 48)


def arrow(side, step):
    return pg.Rect(CARDS[side].centerx + step * 197 - 28, 257, 56, 60)


def tile(side, index):
    return pg.Rect(CARDS[side].x + 24 + index * 63, 410, 60, 72)


@lru_cache(2)
def _meadow(side):
    """A small pastoral diorama with two palettes, painted once at UI scale."""
    s = pg.Surface((500, 211))
    sky, far, near, grass, light = (
        ("#ffedb8", "#deb774", "#9bb865", "#749051", "#fffad6"),
        ("#d5ece9", "#92bbac", "#82ad83", "#577d63", "#fffbe1")
    )[side]
    s.fill(sky)
    pg.draw.circle(s, light, (105 if side == 0 else 395, 61), 33)
    for x, y in ((55, 84), (364, 57), (400, 80)):
        for dx, dy, r in ((0, 0, 8), (11, -4, 12), (24, 0, 8)):
            pg.draw.circle(s, "#fff8e3", (x+dx, y+dy), r)
        pg.draw.line(s, sky, (x-10, y+7), (x+33, y+7), 3)
    for color, r in ((far, (-157, 95, 490, 181)), (far, (223, 83, 421, 220)),
                     (near, (-77, 126, 525, 192)), (grass, (42, 142, 636, 121))):
        pg.draw.ellipse(s, color, r)
    pg.draw.ellipse(s, near, (108, 149, 284, 49))
    for i, x in enumerate((12, 66, 89, 135, 341, 381, 407, 463, 488)):
        y = 166 + 12 * (i % 3)
        pg.draw.lines(s, "#466039", False, ((x-5, y-3), (x, y+1), (x+4, y-5)), 2)
        if i % 2:
            pg.draw.circle(s, "#fff6d8", (x-1, y-7), 5)
            pg.draw.circle(s, "#ee9c40", (x-1, y-7), 2)
    return s


class ProfileEditor:
    def __init__(self, game):
        self.game = game
        self.looks = [dict(p.appearance, name=p.name) for p in game.players]
        self.focus = None
        self.typed = self.preedit = self.warning = ""
        self.cursor = 0
        self.selected = False
        self.pointer = (-1, -1)
        self.t = self.warn_until = 0.
        self.changed = [-1., -1.]

    def _warn(self, msg):
        self.warning, self.warn_until = msg, self.t + 2.6
        self.game.audio.play("error")

    def _choose(self, side, index):
        if index % len(MODELS) != model_index(self.looks[side]):
            set_model(self.looks[side], index)
            self.changed[side] = self.t
            self.game.audio.play("ui_move")

    def _rename(self, side):
        if self.focus == side:
            return
        self._finish_name()
        self.focus = side
        self.typed = display_name(self.looks[side])
        self.selected = True
        self.cursor = len(self.typed)
        self.game._set_text_input()
        pg.key.set_text_input_rect(name_box(side))
        self.game.audio.play("ui_move")

    def _finish_name(self, *, cancel=False):
        if self.focus is None:
            return
        look = self.looks[self.focus]
        name = self.typed.strip()
        if not cancel:
            if not name or not any(ch.isalnum() for ch in name):
                self._warn("名字不能为空，已保留原名。")
            elif name != display_name(look):
                look.update(name=name, custom_name=True)
        self.focus = None
        self.preedit = ""
        self.game._set_text_input()

    def _insert(self, value):
        valid = "".join(ch for ch in value if name_char_ok(ch))
        if valid != value:
            self._warn("名字可用中文、英文字母、数字和空格。")
        if not valid:
            return
        if self.selected:
            self.cursor, self.typed, self.selected = 0, "", False
        capacity = NAME_MAX - len(self.typed)
        if len(valid) > capacity:
            self._warn(f"名字最多 {NAME_MAX} 个字。")
            valid = valid[:capacity]
        self.typed = self.typed[:self.cursor] + valid + self.typed[self.cursor:]
        self.cursor += len(valid)

    def _edit_key(self, e):
        # Only TEXTINPUT commits text, never e.unicode: Windows can deliver
        # both for the same key, and IME keystrokes aren't a completed name.
        key = e.key
        if self.preedit:
            if key == pg.K_ESCAPE:
                self.preedit = ""
            return
        if key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_ESCAPE):
            self._finish_name(cancel=key == pg.K_ESCAPE)
        elif key == pg.K_TAB:
            self._rename(1 - self.focus)
        elif key == pg.K_a and getattr(e, "mod", 0) & pg.KMOD_CTRL:
            self.selected = True
        elif key in (pg.K_BACKSPACE, pg.K_DELETE):
            if self.selected:
                self.typed, self.cursor, self.selected = "", 0, False
            elif key == pg.K_BACKSPACE and self.cursor:
                self.typed = self.typed[:self.cursor-1] + self.typed[self.cursor:]
                self.cursor -= 1
            elif key == pg.K_DELETE:
                self.typed = self.typed[:self.cursor] + self.typed[self.cursor+1:]
        elif key in (pg.K_HOME, pg.K_END, pg.K_LEFT, pg.K_RIGHT):
            if key == pg.K_HOME or self.selected and key == pg.K_LEFT:
                self.cursor = 0
            elif key == pg.K_END or self.selected and key == pg.K_RIGHT:
                self.cursor = len(self.typed)
            else:
                self.cursor = min(len(self.typed), max(0, self.cursor + (1 if key == pg.K_RIGHT else -1)))
            self.selected = False

    def _leave(self, save):
        self._finish_name(cancel=not save)
        g = self.game
        if save:
            if not apply_profiles(g, self.looks):
                self._warn("保存失败，已保留原进度。可重试或取消。")
                return
            note = (f"已更新存档 {savegame.active_slot():02} 的玩家" if g.has_save
                    else "已选好两位伙伴，开始游戏时随农场保存。")
            g.menu._notice(note)
        g.state = "menu"
        g._set_text_input()
        g.audio.play("ui_select" if save else "ui_move")

    def handle_event(self, e):
        if e.type == pg.WINDOWFOCUSLOST:
            self.preedit = ""
        elif e.type == pg.TEXTEDITING and self.focus is not None:
            self.preedit = e.text[:NAME_MAX]
        elif e.type == pg.TEXTINPUT and self.focus is not None:
            self.preedit = ""
            self._insert(e.text)
        elif e.type == pg.MOUSEMOTION:
            self.pointer = e.pos
        elif e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            self._click(e.pos)
        elif e.type == pg.KEYDOWN:
            if self.focus is not None:
                self._edit_key(e)
            elif e.key == pg.K_ESCAPE:
                self._leave(False)
            elif e.key in (pg.K_RETURN, pg.K_KP_ENTER):
                self._leave(True)
            elif e.key in (pg.K_F1, pg.K_F2, pg.K_TAB):
                self._rename(int(e.key == pg.K_F2))
            elif e.key in (pg.K_a, pg.K_d, pg.K_LEFT, pg.K_RIGHT):
                side = int(e.key in (pg.K_LEFT, pg.K_RIGHT))
                step = -1 if e.key in (pg.K_a, pg.K_LEFT) else 1
                self._choose(side, model_index(self.looks[side]) + step)

    def _click(self, pos):
        if BACK.collidepoint(pos) or APPLY.collidepoint(pos):
            self._leave(APPLY.collidepoint(pos))
            return
        for side in (0, 1):
            if name_box(side).collidepoint(pos) or rename_button(side).collidepoint(pos):
                if self.focus == side:
                    if rename_button(side).collidepoint(pos):
                        self._finish_name()
                    else:
                        self.selected = False
                        x = pos[0] - name_box(side).x - 14
                        face = font(21, True)
                        self.cursor = min(range(len(self.typed)+1), key=lambda i: abs(face.size(self.typed[:i])[0] - x))
                else:
                    self._rename(side)
                return
        self._finish_name()
        for side in (0, 1):
            for index in range(len(MODELS)):
                if tile(side, index).collidepoint(pos):
                    self._choose(side, index)
                    return
            for step in (-1, 1):
                if arrow(side, step).collidepoint(pos):
                    self._choose(side, model_index(self.looks[side]) + step)
                    return

    def _name(self, s, side):
        box, edit = name_box(side), rename_button(side)
        active = self.focus == side
        accent = ACCENTS[side]
        bevel(s, (box.x-66, box.y, 58, box.h), accent, 5)
        text(s, f"P{side+1}", (box.x-37, box.centery), 22, CREAM, "center", True)
        bevel(s, box, LEAF if active else "#ae6c37")
        bevel(s, box.inflate(-5, -5), "#fffcec" if active else CREAM)
        name = self.typed if active else display_name(self.looks[side])
        x, y = box.x + 14, box.centery
        if active and self.selected:
            bevel(s, (x-3, y-15, font(21, True).size(name)[0]+6, 30), "#cce3ad")
        text(s, name, (x, y), 21, INK, "midleft", True)
        if active:
            cx = x + font(21, True).size(name[:self.cursor])[0]
            if self.preedit:
                width = min(box.w-8, font(17).size(self.preedit)[0]+14)
                popup = pg.Rect(min(cx, box.right-width), box.bottom-2, width, 29)
                bevel(s, popup, "#493926")
                text(s, self.preedit, popup.center, 17, CREAM, "center")
            elif not self.selected and (getattr(self.game, "reduce_motion", False) or self.t % .9 < .55):
                pg.draw.line(s, LEAF, (cx, y-12), (cx, y+12), 2)
        button(s, edit, "完成" if active else f"改名 F{side+1}", active or edit.collidepoint(self.pointer), 16)

    def _card(self, s, side):
        card = CARDS[side]
        x, look = card.centerx, self.looks[side]
        model = model_index(look)
        panel(s, card)
        bevel(s, (card.x+22, 183, 506, 217), "#91552c")
        s.blit(_meadow(side), (card.x+25, 186))
        # Keep feet grounded, with a single small landing after each change.
        still = getattr(self.game, "reduce_motion", False)
        phase = 1. if still else min(1., (self.t - self.changed[side]) / .42)
        lift = round(math.sin(math.pi * phase) ** 2 * 17)
        height = 151 if model == 7 else 165
        img = sprite(model_key(look), .73*self.t + .84*side, height=height,
                     motion="still" if still else "bob")
        floor = 360
        shadow(s, x, floor, min(140, img.get_width()) - lift)
        s.blit(img, (x-img.get_width()//2, floor-lift-img.get_bounding_rect(128).bottom))
        bevel(s, (x-55, 363, 110, 31), LEAF)
        text(s, LABELS[model], (x, 378), 18, CREAM, "center", True)
        for step in (-1, 1):
            box = arrow(side, step)
            panel(s, box, "active" if box.collidepoint(self.pointer) else "wood")
            tip = box.centerx + 6*step
            pg.draw.lines(s, INK, False, ((tip-12*step, box.centery-11),
                                         (tip, box.centery), (tip-12*step, box.centery+11)), 5)
        for i, key in enumerate(MODELS):
            r = tile(side, i)
            picked = model == i
            hovered = r.collidepoint(self.pointer)
            if not still and (picked or hovered):
                r = r.move(0, -3)
            bevel(s, r.move(0, 3), "#a76935")
            bevel(s, r, LEAF if picked else "#a86735")
            bevel(s, r.inflate(-5, -5), "#dbedbd" if picked else "#fff8dd" if hovered else "#ffe4aa")
            pic = portrait(key, 43)
            s.blit(pic, pic.get_rect(midtop=(r.centerx, r.top+4)))
            text(s, LABELS[i], (r.centerx, r.bottom-14), 14, LEAF if picked else INK, "center", picked)
        self._name(s, side)
        if self.focus == side:
            hint = f"{len(self.typed)} / {NAME_MAX}    回车完成 · Esc 撤销"
        else:
            keys = ("A / D", "← / →")[side]
            hint = f"{keys}  切换形象     F{side+1}  修改名字"
        text(s, hint, (x, 517), 18, ACCENTS[side], "center", True)

    def draw(self, s):
        s.blit(landscape(), (0, 0))
        petals(s, 0. if getattr(self.game, "reduce_motion", False) else self.t)
        panel(s, (469, 17, 342, 68), "green")
        text(s, "农场伙伴", (640, 50), 30, CREAM, "center", True)
        for side in (0, 1):
            self._card(s, side)
        button(s, BACK, "取消" if self.focus is not None else "取消    Esc", BACK.collidepoint(self.pointer), 19)
        label = f"保存到存档 {savegame.active_slot():02}" if self.game.has_save else "确认选择"
        button(s, APPLY, label + ("" if self.focus is not None else "    回车"),
               not BACK.collidepoint(self.pointer), 20)
        if self.warn_until > self.t:
            note = self.warning
        elif self.focus is not None:
            note = "支持中文、英文和数字    Tab 切换玩家"
        elif self.game.has_save:
            note = "仅更新这座农场，背包、按键和进度保持不变。"
        else:
            note = "开始游戏后，名字和形象将随农场一起保存。"
        panel(s, (344, 660, 592, 48), "dark")
        text(s, note, (640, 684), 17, CREAM, "center")
