"""Shared postcard and controls for village performances and guest stalls."""
from functools import lru_cache
import math

import pygame as pg

from ..character_images import portrait
from ..wood import CREAM, INK, LEAF, RED, bevel, button, dim, font, panel, text


# Keep hit boxes stationary while the character and glints animate.
CHOICES = (pg.Rect(410, 490, 345, 58), pg.Rect(768, 490, 345, 58))
NEXT = pg.Rect(900, 490, 213, 58)
CLOSE = pg.Rect(1097, 286, 52, 50)


def meter(s, rect, count, goal):
    """A stepped track with a highlighted top edge; empty really is empty."""
    track = pg.Rect(rect)
    bevel(s, track, "#84532f")
    inner = track.inflate(-4, -4)
    bevel(s, inner, "#e7b775", 2)
    inner.width = round(inner.width * min(1, max(0, count / max(1, goal))))
    if inner.width:
        bevel(s, inner, "#407446", 2)
        pg.draw.rect(s, "#99c960", (inner.x, inner.y, inner.w, 2))


def _portrait(s, image, name, t, happy):
    """A little pixel meadow behind the game's actual character portrait."""
    panel(s, (155, 333, 222, 256), "wood")
    bevel(s, (169, 347, 194, 188), INK)
    bevel(s, (172, 350, 188, 182), "#bce0d7")
    pg.draw.circle(s, "#ffefaa", (327, 382), 19)
    for x, y in ((185, 383), (299, 410)):
        x += round(7 * math.sin(t * .55 + y))
        bevel(s, (x, y, 49, 8), "#f6f6d6", 2)
        bevel(s, (x + 12, y - 6, 23, 9), "#f6f6d6", 2)
    for j in range(47):
        x = 172 + j * 4
        y = 469 + round(math.sin(j * .135) * 3) * 4
        pg.draw.rect(s, "#b0cd77", (x, y, 4, 529-y))
        y = 493 - round(math.sin(j * .15) * 2) * 4
        pg.draw.rect(s, "#7fa965", (x, y, 4, 529-y))
    # Wildflowers frame the portrait without drawing on the face. Their
    # stems lean together in the breeze; the name plate never shifts.
    for x, y, petals in ((184, 501, CREAM), (198, 512, "#ffc4af"),
                         (335, 507, CREAM), (349, 496, "#ffc4af")):
        tip = x + round(2 * math.sin(t * 2.2 + x * .06))
        pg.draw.line(s, LEAF, (x, y + 10), (tip, y), 2)
        pg.draw.rect(s, LEAF, (x - 4, y + 6, 5, 2))
        pg.draw.rect(s, petals, (tip - 4, y - 1, 9, 3))
        pg.draw.rect(s, petals, (tip - 1, y - 4, 3, 9))
        pg.draw.rect(s, "#e99c3a", (tip - 1, y - 1, 3, 3))
    for i, (x, y) in enumerate(((192, 455), (344, 482), (331, 432), (202, 404))):
        arm = 3 + round(1.5 * (1 + math.sin(t * 3 + i * 2)))
        pg.draw.rect(s, CREAM, (x - arm, y - 1, arm * 2, 3))
        pg.draw.rect(s, CREAM, (x - 1, y - arm, 3, arm * 2))
    lift = round(8 * math.sin(t * 5) ** 2 if happy else 2 * math.sin(t * 3))
    shadow = pg.Rect(206, 502, 119, 16).inflate(-2 * lift, -lift // 2)
    pg.draw.ellipse(s, "#557c49", shadow)
    y = 514 + round(10 * max(0, 1 - t / .24) ** 3) - lift
    s.blit(image, image.get_rect(midbottom=(266, y)))
    tag = panel(s, (177, 523, 178, 54), "green")
    text(s, name, tag.center, 22, CREAM, "center", True)


def _lines(message, size, width):
    face = font(size)
    line = ""
    for c in message:
        if c == "\n":
            yield line
            line = ""
            continue
        if line and face.size(line + c)[0] > width:
            split = len(line) - int(len(line) > 1 and c in "，。！？、；…）”")
            yield line[:split]
            line = line[split:]
        line += c
    yield line


@lru_cache(maxsize=8)
def dialogue_pages(body, size, width, page_rows):
    """Keep ordinary words intact, but wrap CJK/long tokens by glyph width."""
    from ..ui_kit import wrap
    face = font(size)
    lines = []
    for line in wrap(face, body, width):
        if face.size(line)[0] <= width:
            lines.append(line)
        else:
            lines.extend(_lines(line, size, width))
    return tuple(tuple(lines[n:n+page_rows]) for n in range(0, len(lines), page_rows))


def postcard(g, *, image, name, title, status, line, t, player, phase, choices=(),
             selected=0, note="", next_label="知道啦", task=None, wait=None):
    from ..farmbook import keyname
    from ..player_profiles import model_key, short_name

    s = g.screen
    dim(s, 102)
    panel(s, (126, 306, 1028, 314))
    _portrait(s, image, name, t, phase == "done")
    panel(s, CLOSE, "wood")
    text(s, "×", CLOSE.center, 26, INK, "center", True)
    text(s, title, (410, 357), 21, LEAF, "midleft", True)
    text(s, status, (1113, 357), 17, RED, "midright", True)
    for x in range(410, 1113, 12):
        pg.draw.line(s, "#cc9951", (x, 382), (x + 6, 382), 2)

    lines = list(_lines(line, 22, 700))
    for i, part in enumerate(lines):
        y = (417 if task else 433) + round((i - (len(lines) - 1) / 2) * 30)
        text(s, part, (410, y), 22, INK, "midleft")
    if task:
        count = g.valley[task["metric"]]
        goal = task["goal"]
        bevel(s, (410, 444, 703, 35), "#f3cd87")
        text(s, task["name"], (426, 461), 17, LEAF, "midleft", True)
        text(s, f'{task["label"]}  {min(count, goal)} / {goal}', (614, 461), 16, INK, "midleft")
        meter(s, (762, 454, 190, 14), count, goal)
        text(s, f'+{task["gold"]} G', (1096, 461), 17, RED, "midright", True)

    action = keyname(g.players[player].keys["action"])
    hint = f"{action} / 回车  确认" if action != "回车" else "回车  确认"
    if phase == "ask":
        for i, label in enumerate(choices):
            button(s, CHOICES[i], label, i == selected, 20)
        hint = "左右选择     " + hint
    elif phase == "thinking":
        meter(s, (410, 508, 703, 20), t, wait)
        hint = "取消不会消耗番茄"
    else:
        text(s, note, (410, 519), 18, RED, "midleft", True)
        button(s, NEXT, next_label, True, 20)
    text(s, hint + "     Esc  离开", (410, 579), 16, LEAF, "midleft")
    owner = g.players[player]
    s.blit(portrait(model_key(owner), 40), (912, 557))
    text(s, f"P{player + 1}  {short_name(owner, 118, 17)}", (1113, 579), 17, LEAF, "midright", True)
