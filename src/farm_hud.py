"""Shared-keyboard play HUD. Fixed anchors leave the centre of the field open."""
from pathlib import Path
import re
from functools import lru_cache

import pygame as pg

from . import assets
from .crops import VALLEY
from .inventory import Inventory
from .settings import MAX_ENERGY, MAX_HEALTH, AREA_FARM, AREA_MINE, AREA_HOME
from .wood import panel, text, font

INK = "#502d20"
PALE = "#fff1c9"
RED = "#b33a26"
PINK = "#a12c58"
ACCENT = (RED, PINK)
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


@lru_cache(None)
def portrait(side):
    from .character_images import HEROES, portrait as headshot
    return headshot(HEROES[side], 44)


def meter(s, x, y, fraction, bright, shadow):
    pg.draw.rect(s, "#633822", (x, y, 108, 10))
    pg.draw.rect(s, "#945530", (x+2, y+2, 104, 6))
    length = round(104 * max(0, min(1, fraction)))
    pg.draw.rect(s, shadow, (x+2, y+2, length, 6))
    pg.draw.rect(s, bright, (x+2, y+2, length, 3))
    for bx in (26, 52, 78):
        pg.draw.line(s, "#815030", (x+bx+1, y+2), (x+bx+1, y+3))


def status(g, s):
    panel(s, (13, 13, 220, 141))
    pg.draw.line(s, "#ce904b", (29, 83), (216, 83), 2)
    for i,p in enumerate(g.players):
        y = 27+i*59
        inset(s,(26, y+2, 51, 51), ("#ffbc68","#f6acbd")[i])
        s.blit(portrait(g.skin(i)), (30, y+7))
        text(s, ("奶娃","奶粉")[g.skin(i)], (84,y-1), 18, INK)
        text(s, f"P{i+1}", (208,y+9), 15, ACCENT[i], "midright")
        s.blit(assets.hud.heart_icon(15), (82, y+19))
        meter(s, 101, y+22, p.health/max(1,getattr(p,"max_health",MAX_HEALTH)), "#ff9670", "#d44e38")
        s.blit(assets.hud.bolt_icon(15, (83,143,50)), (82, y+35))
        meter(s, 101, y+38, p.energy/MAX_ENERGY, "#c6ea69", "#75b841")
    r = panel(s, (19, 152, 208, 36), "green")
    text(s, f"Lv.{g.guest_level()}   {g.guest_title()}", r.center, 16, PALE, "center", True)
    if getattr(g,"in_sync",False):
        s.blit(assets.hud.heart_icon(21), (40,73))


def clock(g, s):
    t = g.time
    panel(s,(1040,13,227,141))
    inset(s,(1053,26,54,54),"#96d6eb")
    s.blit(assets.hud.weather_icon(g.weather,40),(1060,33))
    weather = WEATHERS.get(g.weather, "晴")
    text(s,f"{SEASONS[t.season]} {t.day} 日   {weather}",(1118,26),19,INK)
    mins = int(t.minutes)%1440
    text(s,f"{mins//60:02d}:{mins%60:02d}",(1118,48),27,INK)
    text(s,f"第 {t.year} 年",(1251,64),14,"#874524","midright")
    inset(s,(1054,88,198,28),"#f4be70")
    s.blit(assets.hud.coin_icon(22),(1060,91))
    text(s,f"{g.gold:,} G",(1238,102),20,INK,"midright")
    text(s,location(g),(1058,131),16,INK,"midleft")
    text(s,"M 地图",(1248,131),15,"#98512d","midright")


def selected_name(p):
    from .valley import item_name
    entry = p.inv.selected_entry()
    return item_name(entry[1],Inventory.label(entry)) if entry else ""


def hotbar(g, s, side):
    p = g.players[side]
    x, y = (17, 649)[side], 638
    panel(s,(x,y,614,69),"wood")
    inset(s,(x+12, y+11, 110, 47),PALE)
    text(s,f"P{side+1}",(x+22,y+23),15,ACCENT[side],"midleft")
    text(s, ("Q   E", ",    .")[side],(x+110,y+23),16,INK,"midright")
    name = selected_name(p)
    while font(15).size(name)[0] > 91:
        name = name[:-2]+"…"
    text(s,name,(x+67,y+44),15, INK, "center")
    bar = p.inv.hotbar()
    for index in range(10):
        chosen = index == p.inv.selected
        slot = pg.Rect(x+130+47*index,y+13,44,44)
        if chosen:
            slot.y -= 4
            pg.draw.rect(s,"#512c22",slot.inflate(7,7),border_radius=4)
            pg.draw.rect(s,ACCENT[side],slot.inflate(4,4),border_radius=3)
        inset(s,slot,"#fff4bb" if chosen else "#e9b66c", ACCENT[side] if chosen else "#945029")
        if index>=len(bar):
            continue
        entry=bar[index]
        icon=assets.hotbar_icon(entry)
        s.blit(icon, icon.get_rect(center=slot.center))
        if entry[0]=="item":
            qty = str(p.inv.count(entry[1]))
            badge = pg.Rect(0,0,max(15,len(qty)*9+3),15)
            badge.bottomright=slot.bottomright
            pg.draw.rect(s,INK,badge)
            text(s,qty,badge.center,13,PALE,"center")
        elif p.tool_tiers.get(entry[1],0):
            text(s,str(p.tool_tiers[entry[1]]),(slot.right-5,slot.top+2),13,INK,"topright")
        if chosen:
            px,py = slot.midtop
            pg.draw.polygon(s, INK, [(px-8,py-13),(px+8,py-13),(px,py-3)])
            pg.draw.polygon(s, "#ffd553", [(px-5,py-11),(px+5,py-11),(px,py-5)])


def field_tip(g):
    if g.net_mode:
        return "I 背包      J 日志      Esc 菜单"
    if g.world.current==AREA_FARM:
        for i,p in enumerate(g.players):
            crop=g.world.crops.get((AREA_FARM,*p.target_tile()))
            if crop:
                state = "可以收获" if crop.ready_to_harvest else ("已浇水" if crop.watered else "等你浇水")
                return f"P{i+1}   {VALLEY.get(crop.name,crop.name)}   {crop.age}/{crop.data['grow']} 天    {state}        H 手册"
        return "1 锄地    4 种子    2 浇水      空格使用       F 撸狗    R 或 / 整活    G 斗舞    H 手册    F8 放映"
    return "I 背包     J 日志     F 撸狗    R 或 / 整活    G 斗舞    H 手册    F8 放映"


def strip(s,msg):
    length=font(16).size(msg)[0]+40
    rect=pg.Rect(0,0,length,36)
    rect.midtop=(640,589)
    panel(s,rect,"dark")
    text(s,msg,rect.center,16,PALE,"center")


def message_text(msg):
    phrases = {
        "Need tilled, empty soil here.": "先锄一块空地，种子可不想睡草坪。",
        "Pulled up the crop.": "这株作物被拔掉了。",
        "Filled the soil back in.": "把土填平了，假装无事发生。",
        "Not enough gold!": "金币不够，钱包正在装睡。",
        "Nothing to sell.": "两手空空，风吹得还挺响。",
        "Face the water to fish.": "先面向水边，草地里的鱼今天请假了。",
        "Tip: press B on the farm to decorate outdoors.": "按 B 布置庭院，给农场添点排面。",
        "Equip seeds or tools in your hotbar first (I).": "按 I 整理背包，把种子或农具放进快捷栏。",
    }
    if msg in phrases:
        return phrases[msg]
    for key,crop in VALLEY.items():
        if msg.startswith(f"Harvested {key}!"):
            return f"收获{crop}！" + ("今天双倍快乐，收成 × 2" if "x2" in msg else "")
    sale=re.fullmatch(r".+ sold (\d+) x (.+?) \(\+(\d+)g\).*",msg)
    if sale:
        qty,item,gold=sale.groups()
        item=VALLEY.get(item.lower().replace(" ","_"),item)
        return f"售出 {item} × {qty}，金币 +{gold}"
    if msg.startswith("Chopped wood"):
        return msg.replace("Chopped wood","收集木材")
    if msg.startswith("Love boost!"):
        return "默契爆棚！双人体力 +15"
    if msg.endswith("sleep and end the day? Press again to sleep."):
        return "今天先到这里？再按一次就睡觉了。"
    return msg


@lru_cache(100)
def note(msg):
    from .records import wrap_lines
    lines=wrap_lines(font(16),message_text(msg),636,2)
    if not lines:
        lines=[""]
    w=40+max(font(16).size(line)[0] for line in lines)
    h=22+20*len(lines)
    s=pg.Surface((w,h),pg.SRCALPHA)
    panel(s,s.get_rect(),"paper")
    for i,line in enumerate(lines):
        text(s,line,(w//2,21+i*20),16,INK,"center")
    return s


def feed(g,prs):
    y=578
    for msg,ttl in reversed(g.ui.messages[-2:]):
        surf=note(msg)
        rect=surf.get_rect(midbottom=(640,y))
        opacity=120 if any(rect.colliderect(p) for p in prs) else 245
        surf.set_alpha(round(opacity * max(0,min(1,ttl/.5))))
        g.screen.blit(surf,rect)
        y=rect.top-3


def draw(g):
    prs = g._player_screen_rects()
    g._hud_player_rects = prs
    def show(rect, fn):
        g.hud_reserve(rect)
        if any(pg.Rect(rect).colliderect(r) for r in prs):
            g._hud_faded(rect, 90, fn)
        else:
            fn(g.screen)
    if g.state=="play" and pg.key.get_pressed()[pg.K_m]:
        g.ui.draw_minimap(g.screen, g.world.area, g.players, g.npcs, g.world.current.upper())
    else:
        show((0,0,245,165), lambda s:status(g,s))
    show((1030,0,250,165), lambda s:clock(g,s))
    for i in range(2):
        show((i*640,620,640,100),lambda s:hotbar(g,s,i))
    if g.state=="play":
        show((279,583,722,45), lambda s:strip(s,field_tip(g)))
        feed(g,prs)
    if g.world.current==AREA_HOME and g.state=="play":
        g._draw_build_banner()
    if g.fishing_banner:
        g._draw_fishing_banner()
    offsets=g._draw_fortune_badges()
    for i in (0,1):
        g.ui.draw_buffs(g.screen,g.players[i],i,offsets.get(i,0))
