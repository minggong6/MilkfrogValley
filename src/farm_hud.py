"""Shared-keyboard play HUD. Fixed anchors leave the centre of the field open."""
import math
import re
from functools import lru_cache

import pygame as pg

from . import assets, festival, weather as climate
from .character_images import portrait
from .crops import CROPS
from .inventory import HOTBAR_SIZE, Inventory
from .local_text import item_name
from .player_profiles import model_key, short_name
from .settings import (MAX_ENERGY, MAX_HEALTH, AREA_FARM, AREA_MINE, AREA_HOME,
                       DAY_START_MIN, DAY_END_MIN, DAYS_PER_SEASON, SCREEN_W, SCREEN_H,
                       P1_KEYS, P2_KEYS, JOURNAL_KEY, BUILD_KEY)
from .ui import key_label
from .ui_kit import ellipsize
from .wood import panel, text, font

INK = "#502d20"
PALE = "#fff1c9"
RED = "#b33a26"
PINK = "#a12c58"
ACCENT = (RED, PINK)
TINT = ("#ffca83", "#f9b8c9")
_KEYS = (P1_KEYS, P2_KEYS)
MAP_BUTTON = pg.Rect(1052, 124, 115, 26)
_BAR_WIDTH = 614
_BAR_HEIGHT = 69
_BAR_Y = SCREEN_H - 82
_SLOT = 44
_STEP = 47
_BAR_X = (17, SCREEN_W - 17 - _BAR_WIDTH)
CONTROLS_KEY = pg.K_F1
ALMANAC_KEY = pg.K_F2
ALMANAC_TAB_KEY = pg.K_F3
_STATUS = pg.Rect(13, 13, 220, 141)
_RANK = pg.Rect(19, 152, 208, 36)
_MINIMAP = pg.Rect(8, 8, 212, 182)
_CLOCK = pg.Rect(SCREEN_W-240, 13, 227, 148)
_ALMANAC = pg.Rect(_CLOCK.left-266, _CLOCK.top, 258, _CLOCK.h)
_CONTROLS_TOP = 170
_CONTROLS_HEAD = 34
_CONTROLS_ROWS = (
    ("移动", ("left", "down", "right")),
    ("使用", ("action",)),
    ("换物品", ("prev", "next")),
    ("表情", ("emote",)),
)
_KEYCAP_LABELS = {
    "UP": "↑", "LEFT": "←", "DOWN": "↓", "RIGHT": "→", "TAB": "Tab",
    "LEFT SHIFT": "LShift", "RIGHT SHIFT": "RShift",
    ",": "逗号", ".": "句号", "ENTER": "小回车", "CAPS LOCK": "Caps",
    "PRINT SCREEN": "PrtSc", "SCROLL LOCK": "ScrLk", "NUMLOCK": "Num",
    "LEFT CTRL": "LCtrl", "RIGHT CTRL": "RCtrl",
    "LEFT ALT": "LAlt", "RIGHT ALT": "RAlt",
    "BACKSPACE": "退格", "DELETE": "Del", "PAGE UP": "PgUp", "PAGE DOWN": "PgDn",
}
LOCATIONS = {"farm": "奶娃农场", "town": "小镇", "forest": "森林", "beach": "海滩",
             "temple": "寺院", "home": "小屋", "coop": "鸡舍", "meadow": "花甸",
             "mine": "矿洞", "mistcity": "雾城"}
SEASONS = {"Spring": "春", "Summer": "夏", "Fall": "秋", "Winter": "冬"}
WEATHERS = {"sunny": "晴", "windy": "风", "rain": "雨", "storm": "雷雨",
            "snow": "雪", "fog": "雾"}


def location(g):
    if g.world.current == AREA_MINE:
        return f"矿洞 {g.world.mine_level} 层"
    return LOCATIONS.get(g.world.current, g.world.current)


def inset(s, rect, fill, rim="#874424"):
    r = pg.Rect(rect)
    pg.draw.rect(s, rim, r, border_radius=3)
    pg.draw.rect(s, "#ffd58c", r.inflate(-2, -2), border_radius=2)
    pg.draw.rect(s, fill, r.inflate(-4, -4))


def meter(s, x, y, fraction, bright, shadow):
    pg.draw.rect(s, "#633822", (x, y, 108, 10))
    pg.draw.rect(s, "#945530", (x+2, y+2, 104, 6))
    length = round(104 * max(0, min(1, fraction)))
    pg.draw.rect(s, shadow, (x+2, y+2, length, 6))
    pg.draw.rect(s, bright, (x+2, y+2, length, 3))
    for bx in (26, 52, 78):
        pg.draw.line(s, "#815030", (x+bx+1, y+2), (x+bx+1, y+3))


def binding(code):
    """Display the current binding, not the factory default."""
    label = key_label(code)
    return {"SPACE": "空格", "RETURN": "回车", "ESCAPE": "Esc"}.get(label, label)


def quantity(s, count, slot):
    """Keep the icon visible even with a very large stack; detail shows exact count."""
    caption = str(count) if count <= 999 else "999+"
    w = max(16, font(13, True).size(caption)[0] + 6)
    badge = pg.Rect(0, 0, w, 16)
    badge.bottomright = slot.bottomright
    pg.draw.rect(s, INK, badge, border_radius=3)
    text(s, caption, (badge.centerx, badge.centery - 1), 13, PALE, "center", True)


def status(g, s):
    panel(s, _STATUS)
    pg.draw.line(s, "#d79b55", (29, 83), (216, 83), 2)
    for i, p in enumerate(g.players):
        y = 27 + i * 59
        inset(s, (27, y+2, 50, 50), TINT[i])
        s.blit(portrait(model_key(p), 44), (30, y+6))
        text(s, short_name(p, 90, 17), (84, y+8), 17, INK, "midleft", True)
        pg.draw.rect(s, ACCENT[i], (180, y, 30, 17), border_radius=4)
        text(s, f"P{i+1}", (195, y+7), 13, PALE, "center", True)
        s.blit(assets.hud.heart_icon(15), (82, y+19))
        meter(s, 101, y+22, p.health/max(1,getattr(p,"max_health",MAX_HEALTH)), "#ff9670", "#d44e38")
        s.blit(assets.hud.bolt_icon(15, (83,143,50)), (82, y+35))
        meter(s, 101, y+38, p.energy/MAX_ENERGY, "#c6ea69", "#75b841")
    r = panel(s, _RANK, "green")
    text(s, f"Lv.{g.guest_level()}   {g.guest_title()}", r.center, 16, PALE, "center", True)
    if getattr(g, "in_sync", False):
        s.blit(assets.hud.heart_icon(21), (40, 73))


def gold_text(s, gold, right, y, width, *, delta=False):
    """Keep even late-game balances within their plaque. Never round the value."""
    caption = f"{gold:+,} G" if delta and gold else f"{gold:,} G"
    ink = "#ffeb99"
    if delta and gold:
        ink = "#d1f79b" if gold > 0 else "#ffad84"
    for size in (20, 18, 16, 14):
        if font(size, True).size(caption)[0] <= width:
            text(s, caption, (right, y-1), size, ink, "midright", True)
            return
    label = font(14, True).render(caption, True, ink)
    label = pg.transform.smoothscale(label, (width, label.get_height()))
    s.blit(label, label.get_rect(midright=(right, y-1)))


def draw_balance(g, s, rect):
    """Play and overlays always show the same live balance. Animate only the coin."""
    ui = g.ui
    if g.state != "play" or getattr(g, "reduce_motion", False):
        ui._coin_at = None
    elif ui._gold_last is not None and ui._gold_last < g.gold:
        ui._coin_at = g.anim_t
    ui._gold_last = ui._gold_disp = g.gold
    start = getattr(ui, "_coin_at", None)
    lift = 0
    if start is not None and 0 <= g.anim_t - start < .35:
        lift = round(3 * math.sin(math.pi * (g.anim_t - start) / .35))
    r = pg.Rect(rect)
    pg.draw.rect(s, "#67412b", r, border_radius=5)
    s.blit(assets.hud.coin_icon(22), (r.left + 5, r.centery - 11 - lift))
    gold_text(s, ui._gold_disp, r.right - 9, r.centery - 1, r.w - 42)


def clock(g, s):
    t = g.time
    panel(s, _CLOCK)
    mins = int(t.minutes) % 1440
    night = t.is_night
    inset(s, (1056, 29, 51, 51), "#626789" if night else "#98daed")
    sky = climate.current(g.weather, t.minutes)
    if night and sky == climate.SUNNY:
        pg.draw.circle(s, "#fff5bc", (1080, 54), 14)
        pg.draw.circle(s, "#626789", (1086, 49), 12)
        pg.draw.circle(s, "#ffe2ad", (1094, 51), 2)
    else:
        s.blit(assets.hud.weather_icon(sky, 38), (1062, 35))
    s.blit(assets.hud.season_icon(t.season, 20), (1114, 28))
    text(s, f"{SEASONS[t.season]} {t.day} 日", (1138, 36), 17, INK, "midleft", True)
    text(s, WEATHERS.get(sky, "晴"), (1247, 36), 15, "#794627", "midright")
    text(s, f"{mins//60:02d}:{mins%60:02d}", (1116, 63), 24, INK, "midleft", True)
    text(s, ellipsize(font(14), f"第 {t.year} 年", 60), (1247, 65), 14, "#794627", "midright")
    # The game day runs past midnight until forced sleep. Never rewind at 00:00.
    day = max(0, min(1, (t.minutes - DAY_START_MIN) / (DAY_END_MIN - DAY_START_MIN)))
    pg.draw.rect(s, "#c08752", (1057, 86, 192, 4), border_radius=2)
    pg.draw.rect(s, "#4e743b" if not night else "#545585", (1057, 86, int(day*192), 4), border_radius=2)
    pg.draw.circle(s, INK, (1057 + int(day*192), 88), 4)
    pg.draw.circle(s, "#ffdf76", (1057 + int(day*192), 88), 2)
    draw_balance(g, s, (1056, 96, 194, 28))
    text(s, ellipsize(font(15), "M "+location(g), 108), (1058, 135), 15, INK, "midleft")
    if _controls_available(g):
        active = getattr(g, "_almanac_open", False)
        hover = _CLOCK.collidepoint(pg.mouse.get_pos())
        label = "收起" if active else "日历"
        if _almanac_key_free():
            label = f"{binding(ALMANAC_KEY)}  {label}"
        button = pg.Rect(1174, 126, 75, 20)
        pg.draw.rect(s, "#46713e" if active else "#8a4a27" if hover else "#ffce7e",
                     button, border_radius=4)
        text(s, label, button.center, 14, PALE if active or hover else INK, "center", True)
    else:
        text(s, "M 地图", (1248, 135), 14, "#98512d", "midright")


def almanac_tabs():
    return tuple(pg.Rect(_ALMANAC.x+x, _ALMANAC.y+14, 58, 23) for x in (113, 177))


def _almanac_tab(g):
    return getattr(g, "_almanac_page", 0)


def _set_almanac_tab(g, index):
    if index != _almanac_tab(g):
        g._almanac_page = index
        g.audio.play("page")


def _almanac_title(g, s, r):
    pg.draw.line(s, "#966639", (r.left+19, r.y+43), (r.right-19, r.y+43))
    text(s, "农场日历", (r.x+19, r.y+25), 17, PALE, "midleft", True)
    pointer = pg.mouse.get_pos()
    for i, (box, name) in enumerate(zip(almanac_tabs(), ("今日", "节庆"))):
        selected = _almanac_tab(g) == i
        bg = "#4d7544" if selected else "#98633e" if box.collidepoint(pointer) else "#543123"
        pg.draw.rect(s, bg, box, border_radius=4)
        pg.draw.rect(s, "#c69d5e" if selected else "#955d3b", box, 1, border_radius=4)
        text(s, name, box.center, 14, PALE, "center", selected)


def _almanac_footer(s, r, label):
    shortcut = f"{binding(ALMANAC_TAB_KEY)} 切换" if _key_free(ALMANAC_TAB_KEY) else ""
    font_width = 162 if shortcut else 222
    text(s, ellipsize(font(13), label, font_width), (r.x+19, r.y+130),
         13, "#ffd786", "midleft")
    if shortcut:
        text(s, shortcut, (r.right-19, r.y+130), 13, "#ffd786", "midright")


def _almanac_festival(g, s, r):
    season, day, year, days = festival.upcoming_festival(g.time)
    name, venue, action, history = festival.CALENDAR_DETAILS[season]
    chosen = str(year) in getattr(g, history, ())
    t = g.time
    winter = season == "Winter"
    wait_time = winter and not days and int(t.minutes) < festival.LANTERN_START_MIN
    s.blit(assets.hud.season_icon(season, 23), (r.x+18, r.y+50))
    text(s, name, (r.x+50, r.y+60), 18, PALE, "midleft", True)
    badge = "今天" if not days else f"{days} 天后"
    inset(s, (r.right-72, r.y+50, 54, 20), "#437246" if not days else "#5e4231", "#9c6841")
    text(s, badge, (r.right-45, r.y+60), 13, PALE, "center", True)
    text(s, ellipsize(font(14), f"{SEASONS[season]} {day} 日  ·  第 {year} 年", 141),
         (r.x+19, r.y+87), 14, PALE, "midleft")
    text(s, venue, (r.right-19, r.y+87), 14, "#ffe3ac", "midright")
    if winter:
        hour, minute = divmod(festival.LANTERN_START_MIN, 60)
        action = f"{hour:02d}:{minute:02d} 起 · {action}"
    text(s, ellipsize(font(14), action, r.w-38), (r.x+19, r.y+108),
         14, "#dcf7a8" if not days and not wait_time else PALE, "midleft")
    if chosen:
        footer = "本年度已参加"
    elif wait_time:
        footer = "今晚开放"
    else:
        footer = "近期节庆" if days else "今天可以参加"
    _almanac_footer(s, r, footer)


def almanac(g, s):
    """Read the forecast or the closest seasonal celebration."""
    r = panel(s, _ALMANAC, "dark")
    _almanac_title(g, s, r)
    if _almanac_tab(g) == 1:
        _almanac_festival(g, s, r)
        return
    x, y = r.topleft
    t = g.time
    tomorrow = g._season_after(1)
    date = f"{SEASONS[tomorrow]} {t.day % DAYS_PER_SEASON + 1} 日"
    future = getattr(g, "weather_tomorrow", None)
    if not climate.valid(future, tomorrow):
        # The next-day routine re-rolls invalid forecasts in older slots.
        future = None
    remaining = max(0, DAY_END_MIN - int(t.minutes))
    title = "本季最后一天" if t.day == DAYS_PER_SEASON else f"本季剩余 {DAYS_PER_SEASON-t.day} 天"
    text(s, "明日", (x+19, y+58), 15, PALE, "midleft")
    s.blit(assets.hud.season_icon(tomorrow, 18), (x+62, y+50))
    text(s, date, (x+86, y+58), 16, PALE, "midleft", True)
    if future in WEATHERS:
        s.blit(assets.hud.weather_icon(future, 22), (x+171, y+47))
    text(s, WEATHERS.get(future, "未知"), (r.right-19, y+58), 15, PALE, "midright", True)
    text(s, "距自动休息", (x+19, y+80), 15, PALE, "midleft")
    text(s, f"{remaining//60} 小时 {remaining%60:02d} 分", (r.right-19, y+80),
         16, "#ffad84" if remaining <= 120 else PALE, "midright", True)
    box = pg.Rect(x+16, y+92, r.w-32, 27)
    pg.draw.rect(s, "#43291f", box, border_radius=5)
    text(s, "今日收支", (box.left+7, box.centery), 14, PALE, "midleft")
    # Use the same saved baseline as the nightly summary.
    net = int(g.gold - getattr(g, "_day_gold0", g.gold))
    gold_text(s, net, box.right-6, box.centery, box.w-77, delta=True)
    _almanac_footer(s, r, title)


def selected_name(p):
    entry = p.inv.selected_entry()
    return item_name(entry[1], Inventory.label(entry)) if entry else ""


def hotbar_rect(side):
    return pg.Rect(_BAR_X[side], _BAR_Y, _BAR_WIDTH, _BAR_HEIGHT)


def slot_rect(side, index, selected):
    return pg.Rect(_BAR_X[side]+130+_STEP*index, _BAR_Y+13-(4 if selected else 0),
                   _SLOT, _SLOT)


def _controls_open(g):
    return getattr(g, "_controls_expanded", True)


def _controls_available(g):
    return g.state == "play" and not g.net_mode


def _key_free(key):
    return all(key not in keys.values() for keys in _KEYS)


def _controls_key_free():
    return _key_free(CONTROLS_KEY)


def _toggle_controls(g):
    g._controls_expanded = not _controls_open(g)
    g.audio.play("ui_move")


def _almanac_key_free():
    return _key_free(ALMANAC_KEY)


def _toggle_almanac(g):
    g._almanac_open = not getattr(g, "_almanac_open", False)
    g.audio.play("ui_move")


def controls_key(g, key):
    if (key == ALMANAC_TAB_KEY and _controls_available(g) and
            getattr(g, "_almanac_open", False) and _key_free(ALMANAC_TAB_KEY)):
        _set_almanac_tab(g, 1 - _almanac_tab(g))
        return True
    if key == ALMANAC_KEY and _controls_available(g) and _almanac_key_free():
        _toggle_almanac(g)
        return True
    if key == CONTROLS_KEY and _controls_available(g) and _controls_key_free():
        _toggle_controls(g)
        return True
    return False


def controls_rect(g):
    w, h = (322, 169) if _controls_open(g) else (169, _CONTROLS_HEAD)
    return pg.Rect(SCREEN_W - 13 - w, _CONTROLS_TOP, w, h)


@lru_cache(128)
def _keycap(code, side, down, width):
    """Cache individual keycaps, never whole combinations of held keys."""
    label = binding(code)
    label = _KEYCAP_LABELS.get(label, label) or "?"
    size = 14 if len(label) == 1 else 13
    while size > 11 and font(size, True).size(label)[0] > width-4:
        size -= 1
    cap = pg.Surface((width, 18), pg.SRCALPHA)
    rim, face, shine = (("#b76d31", "#ffdfa2", "#fff1cd"),
                        ("#b35b69", "#ffced4", "#fff1e6"))[side]
    r = pg.Rect(0, 2 if down else 0, width, 16)
    if not down:
        pg.draw.rect(cap, rim, r.move(0, 2), border_radius=4)
    pg.draw.rect(cap, ACCENT[side] if down else face, r, border_radius=4)
    pg.draw.rect(cap, ACCENT[side] if down else rim, r, 1, border_radius=4)
    if not down:
        pg.draw.line(cap, shine, (3, 1), (width-4, 1))
    # Never truncate a key name: PgUp and PgDn must stay distinguishable.
    glyphs = font(size, True).render(label, True, PALE if down else INK)
    if glyphs.get_width() > width-4:
        glyphs = pg.transform.smoothscale(glyphs, (width-4, glyphs.get_height()))
    cap.blit(glyphs, glyphs.get_rect(center=r.center))
    return cap


def _control_row(s, cx, cy, side, fields, pressed):
    width = {"action": 62, "prev": 42, "emote": 42}.get(fields[0], 30)
    x = cx - (len(fields) * (width+3) - 3) // 2
    for field in fields:
        code = _KEYS[side][field]
        s.blit(_keycap(code, side, pressed[code], width), (x, cy-9))
        x += width+3


@lru_cache(2)
def _shared_controls(width, demo):
    """Space the four shared shortcuts by their actual typeset widths."""
    s = pg.Surface((width, 20), pg.SRCALPHA)
    pairs = ((pg.K_i, "背包"), (pg.K_m, "地图"),
             (pg.K_ESCAPE, "退出演示" if demo else "暂停"), (pg.K_F11, "全屏"))
    items = [(binding(code), caption) for code, caption in pairs]
    widths = [max(18, font(12, True).size(key)[0]+8) for key, _ in items]
    space = width-sum(widths)-sum(4+font(13).size(c)[0] for _, c in items)
    x, cy = 0, 10
    for i, ((key, caption), width) in enumerate(zip(items, widths)):
        r = pg.Rect(x, cy-8, width, 16)
        pg.draw.rect(s, "#805331", r, border_radius=4)
        text(s, key, r.center, 12, PALE, "center", True)
        end = text(s, caption, (r.right+4, cy), 13, INK, "midleft")
        x = end.right+(space+i)//3
    return s


def controls_card(g, s, rect):
    x, y, w, _ = rect
    is_open = _controls_open(g)
    panel(s, rect)
    head = pg.Rect(x+10, y+9 if is_open else y+6, w-20, 24 if is_open else 22)
    pointer = pg.mouse.get_pos()
    hover = rect.collidepoint(pointer) and pointer[1] < y+_CONTROLS_HEAD
    pg.draw.rect(s, "#835333" if hover else "#613b27", head, border_radius=4)
    # The player headings line up with the two physical key clusters below.
    kx, ky = head.left+8, head.centery-6
    pg.draw.rect(s, PALE, (kx, ky, 19, 12), 1, border_radius=2)
    for dx in (4, 8, 12, 15):
        pg.draw.line(s, PALE, (kx+dx, ky+4), (kx+dx+1, ky+4))
    pg.draw.line(s, PALE, (kx+5, ky+8), (kx+14, ky+8))
    text(s, "按键" if is_open else "操作按键", (kx+24, head.centery), 15, PALE, "midleft", True)
    if _controls_key_free():
        text(s, binding(CONTROLS_KEY), (head.right-21, head.centery), 12, "#ffe099", "midright", True)
    ax, ay = head.right-11, head.centery
    direction = -1 if is_open else 1
    pg.draw.lines(s, PALE, False, ((ax-4, ay-direction*2), (ax, ay+direction*2),
                                  (ax+4, ay-direction*2)), 2)
    if not is_open:
        return

    cols = (x+123, x+227)
    pressed = g.movement.sample()
    for i, cx in enumerate(cols):
        pg.draw.rect(s, TINT[i], (cx-42, head.centery-9, 84, 18), border_radius=4)
        prefix = f"P{i+1} · "
        size = 14
        name = short_name(g.players[i], 78-font(size, True).size(prefix)[0], size)
        if name.endswith("…"):
            compact = short_name(g.players[i], 78-font(13, True).size(prefix)[0], 13)
            if not compact.endswith("…"):
                size, name = 13, compact
        text(s, prefix+name, (cx, head.centery), size, ACCENT[i], "center", True)
        # Inverted T: the same layout works after either player rebinds.
        _control_row(s, cx, y+45, i, ("up",), pressed)
    for row, (label, fields) in enumerate(_CONTROLS_ROWS):
        cy = y+65+row*20
        text(s, label, (x+45, cy-10 if row == 0 else cy), 14, INK, "center", True)
        for i, cx in enumerate(cols):
            _control_row(s, cx, cy, i, fields, pressed)
    pg.draw.line(s, "#d89f63", (x+18, y+136), (rect.right-18, y+136))
    footer = _shared_controls(w-36, getattr(g, "demo", False))
    s.blit(footer, (x+18, rect.bottom-32))


def click_hotbar(g, pos):
    """Consume clicks over the status, calendar, controls and both trays.

    HUD clicks must not also trigger a world action for player one.
    Network control stays with the existing input dispatcher.
    """
    if not _controls_available(g):
        return False
    if _CLOCK.collidepoint(pos):
        _toggle_almanac(g)
        return True
    if getattr(g, "_almanac_open", False) and _ALMANAC.collidepoint(pos):
        for index, tab in enumerate(almanac_tabs()):
            if tab.collidepoint(pos):
                _set_almanac_tab(g, index)
                break
        return True
    if pg.key.get_pressed()[pg.K_m] and _MINIMAP.collidepoint(pos):
        return True
    if _STATUS.collidepoint(pos) or _RANK.collidepoint(pos):
        return True
    card = controls_rect(g)
    if card.collidepoint(pos):
        if pos[1] < card.top+_CONTROLS_HEAD:
            _toggle_controls(g)
        return True
    for side, player in enumerate(g.players):
        inv = player.inv
        # The animated pointer protrudes above the tray. A click there is
        # still a HUD click, even over P2's bar (world clicks drive P1).
        if 0 <= inv.selected < HOTBAR_SIZE:
            x, y = slot_rect(side, inv.selected, True).midtop
            if pg.Rect(x-8, y-16, 17, 16).collidepoint(pos):
                return True
        if not hotbar_rect(side).collidepoint(pos):
            continue
        for i in range(len(inv.hotbar())):
            if slot_rect(side, i, i == inv.selected).collidepoint(pos):
                if i != inv.selected:
                    inv.selected = i
                    g.audio.play("ui_move")
                break
        return True
    return False


def hotbar(g, s, side):
    p = g.players[side]
    r = hotbar_rect(side)
    x, y = r.topleft
    panel(s, r, "wood")
    inset(s, (x+13, y+12, 108, 45), PALE)
    pg.draw.rect(s, ACCENT[side], (x+18, y+16, 28, 17), border_radius=4)
    text(s, f"P{side+1}", (x+32, y+23), 13, PALE, "center", True)
    prev, nxt = (binding(_KEYS[side][a]) for a in ("prev", "next"))
    switches = "逗号 句号" if (prev, nxt) == (",", ".") else f"{prev} / {nxt}"
    size = 14 if font(14).size(switches)[0] <= 63 else 12
    text(s, ellipsize(font(size), switches, 63), (x+113, y+23), size, INK, "midright")
    name = ellipsize(font(15, True), selected_name(p), 96)
    text(s, name, (x+67, y+42), 15, INK, "center", True)
    bar = p.inv.hotbar()
    pointer = pg.mouse.get_pos() if g.state == "play" and not g.net_mode else None
    for index in range(HOTBAR_SIZE):
        chosen = index == p.inv.selected
        slot = slot_rect(side, index, chosen)
        hover = pointer and index < len(bar) and slot.collidepoint(pointer)
        if chosen:
            pg.draw.rect(s, "#512c22", slot.inflate(7, 7), border_radius=4)
            pg.draw.rect(s, ACCENT[side], slot.inflate(4, 4), border_radius=3)
        fill = "#fff4bb" if chosen else PALE if hover else "#f0c483"
        inset(s, slot, fill, ACCENT[side] if chosen or hover else "#945029")
        if index >= len(bar):
            continue
        entry = bar[index]
        icon = assets.hotbar_icon(entry)
        s.blit(icon, icon.get_rect(center=slot.center))
        if entry[0] == "item":
            quantity(s, p.inv.count(entry[1]), slot)
        elif p.tool_tiers.get(entry[1], 0):
            text(s, str(p.tool_tiers[entry[1]]), (slot.right-5, slot.top+2), 13, INK, "topright")
        if chosen:
            px, py = slot.midtop
            tag = getattr(g, "_sel_tags", {}).get(side)
            if tag and tag[2] < .3 and not getattr(g, "reduce_motion", False):
                py -= round(3 * math.sin(math.pi * tag[2] / .3))
            pg.draw.polygon(s, INK, [(px-8, py-13), (px+8, py-13), (px, py-3)])
            pg.draw.polygon(s, "#ffd553", [(px-5, py-11), (px+5, py-11), (px, py-5)])


def _item_preview(g, side, index, entry):
    """Leave the centre hint and both players' buff rows unobstructed."""
    p = g.players[side]
    kind, key = entry
    x = _BAR_X[side] if not side else hotbar_rect(side).right-280
    r = pg.Rect(x, SCREEN_H-198, 280, 64)
    g.hud_reserve(r)
    s = g.screen
    panel(s, r, "dark")
    s.blit(assets.hotbar_icon(entry), (x+16, r.centery-16))
    label = item_name(key, Inventory.label(entry))
    prefix = f"P{side+1} · {index+1}   "
    text(s, ellipsize(font(15, True), prefix+label, 144),
         (x+55, r.y+22), 15, PALE, "midleft", True)
    active = index == p.inv.selected
    text(s, "已装备" if active else "点击装备", (r.right-17, r.y+22), 13,
         "#d1f79b" if active else "#ffe189", "midright")
    if kind == "item":
        from .systems.shop_system import unit_sell_value
        value = f"× {p.inv.count(key):,}"
        price = unit_sell_value(p, key)
        extra = ""
        if key.startswith("seed:") and key[5:] in CROPS:
            extra = f"浇水 {CROPS[key[5:]]['grow']} 天成熟"
        elif price:
            extra = f"单价 {price:,} G"
        if extra and font(14).size(value + extra)[0] <= 198:
            text(s, extra, (r.right-17, r.y+42), 14, PALE, "midright")
    else:
        tier = p.tool_tiers.get(key, 0)
        value = f"工具 · 等级 {tier}" if tier else "基础工具"
    text(s, ellipsize(font(14), value, 207), (x+55, r.y+42), 14, "#ffe189", "midleft")


def field_tip(g):
    if g.net_mode:
        return f"I 背包      {binding(JOURNAL_KEY)} 日志      Esc 菜单"
    if g.leash_hint > 0:
        hint = "两人已到同屏边界，请靠近一些"
        if all(pg.K_F7 not in keys.values() for keys in _KEYS):
            hint += "    F7 让二号玩家集合到一号身边"
        return hint
    if g.world.current==AREA_FARM:
        for i,p in enumerate(g.players):
            crop=g.world.crops.get((AREA_FARM,*p.target_tile()))
            if crop:
                state = "可以收获" if crop.ready_to_harvest else ("已浇水" if crop.watered else "等你浇水")
                return f"P{i+1}   {item_name(crop.name, crop.name)}   {crop.age}/{crop.data['grow']} 天    {state}        H 手册"
        return f"1 锄地    4 种子    2 浇水    {binding(P1_KEYS['action'])} 使用    I 背包    H 手册    F 撸狗"
    return (f"I 背包    {binding(JOURNAL_KEY)} 日志    F 撸狗    "
            f"{binding(P1_KEYS['emote'])} 或 {binding(P2_KEYS['emote'])} 整活    G 斗舞    H 手册    F8 放映")


def strip(s,msg):
    msg = ellipsize(font(16), msg, 680)
    length=font(16).size(msg)[0]+40
    rect=pg.Rect(0,0,length,36)
    rect.midtop=(640,589)
    panel(s,rect,"dark")
    text(s,msg,rect.center,16,PALE,"center")


def message_text(msg):
    from .hint_translation import display_hint
    msg = display_hint(msg)
    phrases = {
        "Need tilled, empty soil here.": "先锄一块空地，种子可不想睡草坪。",
        "Pulled up the crop.": "这株作物被拔掉了。",
        "Filled the soil back in.": "把土填平了，假装无事发生。",
        "Not enough gold!": "金币不够，钱包正在装睡。",
        "Nothing to sell.": "两手空空，风吹得还挺响。",
        "Face the water to fish.": "先面向水边，草地里的鱼今天请假了。",
        "Tip: press B on the farm to decorate outdoors.": f"按 {binding(BUILD_KEY)} 布置庭院，给农场添点排面。",
        "Equip seeds or tools in your hotbar first (I).": "按 I 整理背包，把种子或农具放进快捷栏。",
    }
    if msg in phrases:
        return phrases[msg]
    harvest = re.match(r"Harvested (.+?)!", msg)
    if harvest and harvest[1] in CROPS:
        crop = item_name(harvest[1], harvest[1])
        return f"收获{crop}！" + ("今天双倍快乐，收成 × 2" if "x2" in msg else "")
    sale=re.fullmatch(r".+ sold (\d+) x (.+?) \(\+(\d+)g\).*",msg)
    if sale:
        qty,item,gold=sale.groups()
        item=item_name(item.lower().replace(" ","_"),item)
        return f"售出 {item} × {qty}，金币 +{gold}"
    if msg.startswith("Chopped wood"):
        return msg.replace("Chopped wood","收集木材")
    if msg.startswith("Love boost!"):
        return "默契爆棚！双人体力 +15"
    if msg.endswith("sleep and end the day? Press again to sleep."):
        return "今天先到这里？再按一次就睡觉了。"
    return msg


def draw(g):
    prs = g._player_screen_rects()
    g._hud_player_rects = prs
    def show(rect, fn):
        g.hud_reserve(rect)
        if any(pg.Rect(rect).colliderect(r) for r in prs):
            g._hud_faded(rect, 90, fn)
        else:
            fn(g.screen)
    show((0,0,245,190), lambda s:status(g,s))
    show(_CLOCK, lambda s:clock(g,s))
    if _controls_available(g):
        if getattr(g, "_almanac_open", False):
            show(_ALMANAC, lambda s:almanac(g,s))
        card = controls_rect(g)
        show(card, lambda s:controls_card(g,s,card))
    for i in range(2):
        show((i*640,620,640,100),lambda s:hotbar(g,s,i))
    if g.state=="play":
        show((279,583,722,45), lambda s:strip(s,field_tip(g)))
        if not g.net_mode:
            pointer = pg.mouse.get_pos()
            for side, p in enumerate(g.players):
                if hotbar_rect(side).collidepoint(pointer):
                    for i, entry in enumerate(p.inv.hotbar()):
                        if slot_rect(side, i, i == p.inv.selected).collidepoint(pointer):
                            _item_preview(g, side, i, entry)
                            break
    if g.world.current==AREA_HOME and g.state=="play":
        g._draw_build_banner()
    if g.fishing_banner:
        g._draw_fishing_banner()
    offsets=g._draw_fortune_badges()
    for i in (0,1):
        g.ui.draw_buffs(g.screen,g.players[i],i,offsets.get(i,0))
