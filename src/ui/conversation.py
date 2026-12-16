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
    lines = wrap(font(size), body, width)
    return tuple(tuple(lines[n:n+page_rows]) for n in range(0, len(lines), page_rows))


@lru_cache(maxsize=16)
def speech_parts(message):
    """Recognise dialogue prefixes without treating e.g. a time as a name."""
    from ..npc import speaker_key
    speaker, body = None, message
    head, colon, rest = message.partition(":")
    if "：" in head:
        head, colon, rest = message.partition("：")
    head = head.strip()
    actor = speaker_key(message)
    if colon and rest.strip() and 0 < len(head) <= 22 and "\n" not in head:
        if (head[0].isupper() and (rest.startswith(" ") or speaker_key(head + ":"))
                and len(head.split()) <= 3 and not any(c in head for c in ".!?,()\"'+")):
            speaker, body = head, rest.strip()
            actor = speaker_key(head + ":")
        elif not head.isascii():
            # Use the actual village register. "提示：…" is not a speaker.
            from ..villagers import VILLAGERS
            from ..village_art import asset_key
            for npc in VILLAGERS:
                if head == npc.name:
                    speaker, body, actor = head, rest.strip(), asset_key(npc.key)
                    break
    body = "\n".join(" ".join(p.split()) for p in body.split("\n"))
    return speaker, body, actor


@lru_cache(maxsize=12)
def dialogue_meadow(w, h):
    """Miniature of the postcard meadow, with room above the speaker's head."""
    s = pg.Surface((w, h))
    s.fill("#bce0d7")
    pg.draw.circle(s, "#fff3b1", (w - 16, 15), 9)
    for x, y in ((7, 12), (w - 34, 23)):
        bevel(s, (x, y, 27, 6), "#f4f4d9", 2)
        bevel(s, (x + 7, y - 4, 12, 6), "#f4f4d9", 2)
    floor = h // 2 + min(38, h // 2 - 12)
    for x in range(0, w, 4):
        y = floor - 8 + 4 * round(math.sin(x * .078))
        pg.draw.rect(s, "#b0cd77", (x, y, 4, h - y))
        y = floor + 4 + 4 * round(math.sin(x * .11 + 2))
        pg.draw.rect(s, "#7fa965", (x, y, 4, h - y))
    for x, y in ((8, h - 7), (19, h - 9), (w - 12, h - 11)):
        pg.draw.rect(s, "#fff4d9", (x - 3, y - 1, 7, 3))
        pg.draw.rect(s, "#fff4d9", (x - 1, y - 3, 3, 7))
        pg.draw.rect(s, "#e89436", (x - 1, y - 1, 3, 3))
    return s


DIALOGUE_FOOTER = 77


def dialogue_controls(box):
    """Same hit areas for short and long pages, independent of hover."""
    return (pg.Rect(box.right - 266, box.bottom - 65, 108, 43),
            pg.Rect(box.right - 149, box.bottom - 65, 123, 43),
            pg.Rect(box.right - 55, box.top - 14, 42, 42))


def action_keys(g):
    """Shared script reading is available to either farmer and the LAN client."""
    if getattr(g, "net_mode", None) == "client":
        from ..systems.net_system import CLIENT_KEYS
        return tuple(dict.fromkeys((CLIENT_KEYS["action"], pg.K_RETURN)))
    return tuple(dict.fromkeys([p.keys["action"] for p in g.players] + [pg.K_RETURN]))


def focusable(page, total):
    return ("back", "forward", "close") if page and total > 1 else ("forward", "close")


def dialogue_footer(s, box, page, total, pointer, focus, keys):
    from ..farmbook import keyname
    from ..ui_kit import ellipsize

    back, forward, close = dialogue_controls(box)

    def hover(r):
        return pointer is not None and r.collidepoint(pointer)

    panel(s, close, "active" if hover(close) or focus == "close" else "wood")
    text(s, "×", close.center, 24, INK, "center", True)
    for x in range(box.left + 26, box.right - 26, 12):
        pg.draw.line(s, "#cc9951", (x, box.bottom - DIALOGUE_FOOTER),
                     (x + 6, box.bottom - DIALOGUE_FOOTER), 2)

    if total > 1:
        x = box.left + 28
        text(s, f"{page + 1} / {total}", (x + 48, back.centery - 11), 16, LEAF, "center", True)
        meter(s, (x, back.centery + 6, 96, 11), page + 1, total)
        if page:
            button(s, back, "上一页", hover(back) or focus == "back", 17)
        else:
            bevel(s, back, "#eac281")
            text(s, "上一页", back.center, 17, "#815939", "center")

    keys = " / ".join(keyname(k) for k in keys)
    label = "下一页" if page + 1 < total else "知道了"
    x = box.left + (145 if total > 1 else 28)
    width = (back if total > 1 else forward).left - x - 10
    hint = f"{keys} 确认" if focus else f"{keys}  或点击正文"
    hint = ellipsize(font(15, True), hint, width)
    text(s, hint, (x, back.centery - 10), 15, LEAF, "midleft", True)
    turn = "左右键 / 滚轮翻页   " if total > 1 else ""
    shortcut = ellipsize(font(14), turn + "Tab 选按钮  Esc 离开", width)
    text(s, shortcut, (x, back.centery + 11), 14, INK, "midleft")
    button(s, forward, label, focus in (None, "forward"), 18)
    if hover(forward):
        pg.draw.line(s, CREAM, (forward.x + 12, forward.y + 8),
                     (forward.right - 12, forward.y + 8), 2)
    if focus is not None:
        r = {"back": back, "forward": forward, "close": close}[focus].inflate(8, 7)
        for dx in (1, -1):
            for dy in (1, -1):
                x, y = (r.left if dx > 0 else r.right), (r.top if dy > 0 else r.bottom)
                pg.draw.lines(s, LEAF, False, [(x, y+dy*7), (x, y), (x+dx*7, y)], 2)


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
