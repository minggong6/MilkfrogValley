"""The wooden orchard sign and interactive title meadow."""
from functools import lru_cache
from pathlib import Path
import math
import random

import pygame as pg
from .wood import panel, text, dim, button, font, bevel, CREAM, INK, LEAF
from .naiwa_poses import large_pose, large_pixel_pose
from .player_profiles import model_key, model_index, short_name
from .title_motion import draw_mascot
from . import assets, savegame, weather


@lru_cache(1)
def landscape():
    from .core.content import picture
    bg = picture("valley.png")
    if bg is None:
        try:
            bg = pg.image.load(str(Path(__file__).with_name("art") / "valley.png")).convert()
        except (OSError,pg.error):
            from .offline_art import meadow
            return pg.transform.scale(meadow(),(1280,720))
    return pg.transform.smoothscale(bg, (1280,720))


def petals(s,t):
    for i in range(34):
        x = int((i*383 + 31*t + math.sin(t+i)*20)%1320)-20
        y = int((i*97 + t*(17+i%5*5))%744)-12
        col = ("#fffed0","#ffd8a8","#fff6e5","#ffad99")[i%4]
        pg.draw.rect(s,col,(x,y,4+int(3*math.sin(t*4+i)),3))
        if i%3==1:
            pg.draw.rect(s,col,(x+2,y-2,4,2))


def sprig(s,x,y,sign):
    d=pg.draw
    for i in range(6):
        a=x+i*sign*5
        b=y-6*i
        d.rect(s,"#3e401c",(a,b,9,12))
        d.rect(s,"#75a235",(a+2,b,5,11))
        for j in (-1,1):
            if i%2==0 and j==-1:
                continue
            for k in range(4):
                r=pg.Rect(a+j*(5+k*6)-6,b-5*k,15,14-k*2)
                bevel(s,r,"#40441d",2)
                bevel(s,r.inflate(-4,-4),"#66952c",2)
                d.rect(s,"#afcc3f",(r.x+4,r.y+2,r.w-8,3))
    for dx,dy in ((0,0),(16,-20)):
        a=x+dx*sign
        b=y+dy
        for u,v in ((-8,0),(8,0),(0,8),(0,-8)):
            bevel(s,(a+u-6,b+v-6,13,13),"#ad4b31",2)
            bevel(s,(a+u-5,b+v-5,11,10),"#fff6c8",2)
        d.rect(s,"#f59927",(a-4,b-4,9,9))


@lru_cache(1)
def orchard_sign():
    s=pg.Surface((820,270),pg.SRCALPHA)
    d=pg.draw
    rng=random.Random(372)
    for x in (144,656):
        for i in range(6):
            r=pg.Rect(x,9*i-12,20,21)
            d.ellipse(s,"#482a25",r,6)
            d.ellipse(s,"#ce9754",r.inflate(-5,-3),3)
    for i in range(3):
        x=(65,53,71)[i]
        y=45+i*49
        w=820-x*2
        bevel(s,(x-1,y+7,w+2,59),"#43211e",6)
        bevel(s,(x,y,w,56),"#50251a",6)
        bevel(s,(x+5,y+4,w-10,48),"#a75226",4)
        bevel(s,(x+6,y+4,w-12,39),("#cd7831","#c46d2b","#b85f29")[i],4)
        d.rect(s,"#efa846",(x+9,y+5,w-18,5))
        d.rect(s,"#853f20",(x+8,y+45,w-16,4))
        for _ in range(70):
            bx=rng.randint(x+12,x+w-56)
            by=rng.randint(y+11,y+39)
            d.rect(s,rng.choice(("#984a24","#df8c37","#aa5627")),(bx,by,rng.randint(5,47),2))
        for bx in (x+22,x+w-24):
            for offset,rad,c in ((2,7,"#602e23"),(0,5,"#48251f"),(-2,3,"#ffca79")):
                d.circle(s,c,(bx,y+29+offset),rad)
    # Small bitmap glyphs, outlined and raised like carved painted letters.
    for i,ch in enumerate("奶娃谷物语"):
        glyph=font(38,False).render(ch,False,"white")
        mask=pg.mask.from_surface(glyph)
        bounds=glyph.get_bounding_rect()
        origin=(410+(i-2)*119-bounds.centerx*3,119-bounds.centery*3)
        for col,rad,dy in (("#492016",3,3),("#612c16",3,0),("#a24b17",2,0),
                           ("#ffbd36",1,1),("#fff29b",1,0)):
            ink=mask.to_surface(setcolor=col,unsetcolor=None)
            ink=pg.transform.scale_by(ink,3)
            for dx,off in ((-rad,0),(rad,0),(0,rad),(0,-rad),(0,0)):
                s.blit(ink,(origin[0]+dx*3,origin[1]+(off+dy)*3))
        shine=mask.to_surface(setcolor="#fffcce",unsetcolor=None)
        s.blit(pg.transform.scale_by(shine,3),origin)
    for a,b,k in [(73,98,-1),(725,87,1),(103,197,1),(707,197,-1)]:
        sprig(s,a,b,k)
    for x,sign in ((192,1),(628,-1)):
        d.polygon(s,"#703821",[(x,194),(x+55*sign,194),(x+55*sign,238),(x,238),(x+14*sign,215)])
    panel(s,(225,184,370,58),"green")
    text(s,"N A I W A    V A L L E Y",(410,212),23,CREAM,"center",True)
    return s


def actor(s,side,name,t,x,floor,size):
    sh=assets.hud.soft_shadow(int(size*.68),int(size*.115),110)
    s.blit(sh,sh.get_rect(center=(x,floor-4)))
    im=large_pixel_pose(side,name,t,size=size)
    if im is None:                       # no title art yet: keep the old renderer working
        im=large_pose(side,name,t,size=size)
    s.blit(im,(x-size//2,floor-round(size*184/192)))


THEATRE = pg.Rect(94,584,180,58)
PREVIEW = pg.Rect(1006,584,180,58)


# Never put an affirmative button under its opener: the second half of a
# double click must not discard progress.
CONFIRM = pg.Rect(655, 477, 206, 53)
CANCEL = pg.Rect(419, 477, 206, 53)


def can_use_slots(game):
    """The other player's farm and the demo are never local save targets."""
    return not (game.net_mode or getattr(game, "_net_client_session", False)
                or getattr(game, "demo", False))


def _has_progress(g):
    return g.started or g.has_save or g.load_failed


def title_rows(menu):
    g = menu.g
    rows = []

    def add(action, label, *rect):
        rows.append({"kind": "button", "label": label, "action": action, "hit": pg.Rect(*rect)})

    if _has_progress(g):
        start = "继续游戏" if g.started else ("重试读档" if g.load_failed else "继续农场")
        add("start", start, 464, 321, 352, 69)
        if g.started and can_use_slots(g):
            add("save", "保存   F5", 464, 407, 170, 54)
            add("reload", "读档   F6", 646, 407, 170, 54)
            add("new", "重新开局", 464, 478, 170, 54)
            add("dance", "村口斗舞", 646, 478, 170, 54)
        elif g.net_mode:
            add("leave", "退出联机" if g.net_mode == "client" else "停止联机", 490, 412, 300, 56)
        elif can_use_slots(g):
            add("new", "重新开局", 490, 412, 300, 56)
            add("dance", "村口斗舞", 490, 484, 300, 56)
    else:
        add("start", "开始游戏", 472, 317, 336, 78)
        add("dance", "村口斗舞", 500, 415, 280, 58)
    shortcuts = (("help", "玩法"), ("gallery", "表情馆"), ("online", "联机"),
                 ("settings", "设置"), ("quit", "退出"))
    for idx, (action, label) in enumerate(shortcuts):
        add(action, label, 291 + 141 * idx, 584, 134, 58)
    if not g.net_mode:
        add("theatre", "F8   放映室", *THEATRE)
        add("preview", "F9   演示场", *PREVIEW)
    if can_use_slots(g):
        label = f"切换存档  {savegame.active_slot():02}" if _has_progress(g) else "选择存档"
        add("slots", label, 33, 24, 174, 47)
        add("profiles", "玩家设置", 33, 82, 174, 47)
    add("fullscreen", "F11  退出全屏" if g.fullscreen else "F11  全屏", 1073, 24, 174, 47)
    return rows


@lru_cache(1)
def _small_sign():
    return pg.transform.smoothscale(orchard_sign(), (574, 189))


def _farm_pass(menu, s):
    """Show the already loaded day. Never read files in the draw loop."""
    from .farm_hud import SEASONS
    g = menu.g
    card = pg.Rect(421, 198, 438, 106)
    panel(s, card)
    if g.load_failed and not g.started and can_use_slots(g):
        text(s, "存档暂时无法读取", (640, 232), 23, INK, "center", True)
        text(s, "原文件已保留，可重试读档。", (640, 268), 18, LEAF, "center")
        return
    stamp = g.time
    mins = int(stamp.minutes) % 1440
    date = f"第 {stamp.year} 年   {SEASONS[stamp.season]} {stamp.day} 日"
    state = "联机中" if g.net_mode else ("已暂停" if g.started else "上次进度")
    panel(s, (441, 216, 119, 40), "green")
    text(s, state, (500, 235), 18, CREAM, "center", True)
    text(s, date, (702, 235), 22, INK, "center", True)
    pg.draw.line(s, "#d79656", (447, 261), (833, 261), 2)
    s.blit(assets.hud.weather_icon(weather.current(g.weather, stamp.minutes), 26), (457, 264))
    text(s, f"{mins//60:02d}:{mins%60:02d}", (502, 276), 18, LEAF, "midleft", True)
    s.blit(assets.hud.coin_icon(22), (642, 266))
    text(s, f"{g.gold:,} G", (822, 276), 18, INK, "midright", True)


def draw_title(menu, s):
    t, g = menu.motion_t, menu.g
    s.blit(landscape(), (0, 0))
    petals(s, t)
    lift = round(3 * math.sin(1.4 * t))
    if _has_progress(g):
        s.blit(_small_sign(), (353, 4 + lift))
        _farm_pass(menu, s)
    else:
        s.blit(orchard_sign(), (230, 7 + lift))

    for side, x in enumerate((308, 972)):
        expiry = 0 if getattr(g, "reduce_motion", False) else menu.greet[side]
        draw_mascot(s, side, model_key(g.players[side]), t, x, 523, 245, expiry)
        name = short_name(g.players[side], 174, 18)
        width = max(154, 78 + font(18, True).size(name)[0])
        tag = pg.Rect(x - width//2, 528, width, 41)
        panel(s, tag, "paper")
        text(s, f"P{side+1}    {name}", tag.center, 18, INK, "center", True)

    icons = {"help": "carrot", "gallery": "sunflower", "online": "strawberry",
             "settings": "wood", "quit": "tomato"}
    for i, row in enumerate(menu.layout()):
        action = row["action"]
        r = row["hit"].move(0, -round(4 * menu.focus.get(action, 0)))
        active = menu.sel == i
        if action in ("fullscreen", "slots", "profiles", "theatre", "preview"):
            panel(s, r, "active" if active else "green")
            size = 21 if action in ("theatre", "preview") else 18
            text(s, row["label"], r.center, size, INK if active else CREAM, "center", True)
        elif action not in icons:
            button(s, r, row["label"], active, 31 if not i else 21)
        else:
            panel(s, r, "active" if active else "wood")
            s.blit(pg.transform.scale(assets.item_icon(icons[action]), (34, 34)), (r.x + 17, r.y + 11))
            text(s, row["label"], (r.x + 84, r.centery), 19 if len(row["label"]) > 2 else 21,
                 INK, "center", True)

    for side, expiry in enumerate(menu.greet):
        if expiry > menu.t:
            y = round(225 + 3 * math.sin(4 * t))
            bubble = pg.Rect(195 + side * 664, y, 226, 47)
            panel(s, bubble, "paper")
            model = model_index(g.players[side])
            lines = ("这块地，转让！", "我才是正经粉。", "等我破壳！", "粮仓就交给我。",
                     "田埂巡逻中！", "先晒会儿太阳。", "浇水，我很在行。", "给你一场好收成！")
            text(s, lines[model],
                 bubble.center, 19, INK, "center")
    note = "方向键选择     回车确认     Tab 换主角     点击两只大肚子试试"
    if menu.notice_until > menu.t:
        note = menu.notice
    elif g.net_mode:
        note = "联机仍在进行     Esc 返回农场     本地存读档暂不可用"
    elif getattr(g, "save_error", ""):
        note = g.save_error
    elif getattr(g, "save_recovered", False):
        note = "已从备份恢复农场进度"
    elif g.started:
        note = "Esc 继续游戏     F5 保存     F6 读取最近存档"
    panel(s, (258, 657, 764, 49), "dark")
    text(s, note, (640, 681), 18, CREAM, "center")


def draw_confirm(menu, s):
    loading = menu.page == "reload"
    s.blit(landscape(), (0, 0))
    petals(s, menu.motion_t)
    dim(s, 147)
    panel(s, (354, 284, 572, 296))
    actor(s, model_index(menu.g.players[0]), "idle", menu.motion_t, 640, 260, 125)
    panel(s, (500, 258, 280, 58), "green")
    title = {"reload": "读取存档", "confirm": "重新开局", "reset_confirm": "恢复默认按键"}
    text(s, title[menu.page], (640, 287), 24, CREAM, "center", True)
    if menu.page == "reset_confirm":
        p1, p2 = menu.changed_bindings()
        text(s, f"将 {p1 + p2} 项按键恢复为默认值？", (640, 369), 24, INK, "center", True)
        text(s, f"P1：{p1} 项     ·     P2：{p2} 项", (640, 420), 18, LEAF, "center")
        for i, row in enumerate(menu.layout()):
            button(s, row["hit"], row["label"], menu.sel == i, 19)
        return
    slot = savegame.active_slot()
    action = f"重新读取存档 {slot:02}？" if loading else f"覆盖存档 {slot:02} 并重新开始？"
    note = "当前未保存的更改将丢失。" if loading else "想保留原农场？取消后在左上角选择空存档。"
    text(s, action, (640, 372), 25, INK, "center", True)
    text(s, note, (640, 421), 18, INK, "center")
    for i, row in enumerate(menu.layout()):
        button(s, row["hit"], row["label"], menu.sel == i, 19)
    text(s, "左右键选择   ·   回车确认", (640, 552), 16, LEAF, "center")


def _switch(s, rect, enabled):
    """A wooden latch with position and text cues, not just a colour change."""
    panel(s, rect, "green" if enabled else "dark")
    knob = pg.Rect(0, 0, 22, 22)
    knob.center = (rect.right-20 if enabled else rect.left+20, rect.centery)
    bevel(s, knob, INK)
    bevel(s, knob.inflate(-3, -3), CREAM)
    bevel(s, knob.inflate(-9, -9), "#ffcb64" if enabled else "#b88454")
    label_x = rect.centerx + (-12 if enabled else 12)
    text(s, "开启" if enabled else "关闭", (label_x, rect.centery), 16, CREAM, "center", True)


_KEY_NAMES = {
    pg.K_UP: "↑", pg.K_DOWN: "↓", pg.K_LEFT: "←", pg.K_RIGHT: "→",
    pg.K_SPACE: "空格", pg.K_RETURN: "回车", pg.K_KP_ENTER: "小键盘回车",
    pg.K_ESCAPE: "Esc", pg.K_TAB: "Tab", pg.K_DELETE: "删除", pg.K_BACKSPACE: "退格",
    pg.K_LSHIFT: "左 Shift", pg.K_RSHIFT: "右 Shift", pg.K_LCTRL: "左 Ctrl",
    pg.K_RCTRL: "右 Ctrl", pg.K_LALT: "左 Alt", pg.K_RALT: "右 Alt",
    pg.K_PAGEUP: "上翻页", pg.K_PAGEDOWN: "下翻页",
}


def keyname(code):
    from .ui import key_label
    return _KEY_NAMES.get(code) or key_label(code)


def _binding_row(s, menu, row, selected):
    from .profile_editor import ACCENTS

    hit, r = row["hit"], row["ctrl"]
    accent = ACCENTS[0 if row["which"] == "p1" else 1]
    value = row["kd"][row["act"]]
    waiting = (menu.binding is not None and menu.binding[0] is row["kd"]
               and menu.binding[1] == row["act"])
    if selected:
        bevel(s, hit.inflate(0, 2), "#ffcf75", 4)
        bevel(s, (hit.left, r.y+3, 5, r.h-6), accent, 2)
    text(s, row["label"], (hit.left+14, r.centery), 17, INK, "midleft", selected)
    if value != row["default"]:
        reset_hit = row["restore"]
        hovered = not waiting and menu.pointer is not None and reset_hit.collidepoint(menu.pointer)
        badge = reset_hit.inflate(-6, -9)
        bevel(s, badge.move(0, 2), "#71482b")
        bevel(s, badge, "#55734b" if hovered else LEAF)
        text(s, "还原", badge.center, 14, CREAM, "center", True)
    panel(s, r, "green" if waiting else "active" if selected else "paper")
    label = "请按键" if waiting else keyname(value)
    size = 20 if label in ("↑", "↓", "←", "→") else 16
    while size > 11 and font(size, selected).size(label)[0] > r.w - 18:
        size -= 1
    text(s, label, r.center, size, CREAM if waiting else INK, "center", selected)


def draw_options(menu,s,box):
    s.blit(landscape(),(0,0))
    dim(s)
    panel(s,box)
    r=pg.Rect(502,box.y-26,276,59)
    panel(s,r,"green")
    title={"controls":"按键设置","settings":"游戏设置","online":"局域网联机"}
    text(s,title[menu.page],r.center,25,CREAM,"center",True)
    if menu.page in ("controls", "settings"):
        for edge, sign in ((box.left + 17, 1), (box.right - 17, -1)):
            sprig(s, edge, box.top + 26, sign)
    if menu.page == "controls":
        from .profile_editor import ACCENTS
        for side, x in enumerate((box.centerx - 173, box.centerx + 173)):
            actor(s, model_index(menu.g.players[side]), "idle", menu.motion_t, x-96, box.y+104, 55)
            text(s, f"{short_name(menu.g.players[side], 118, 21)}  P{side+1}", (x+20, box.y+82), 21,
                 ACCENTS[side], "center", True)
            pg.draw.line(s, ACCENTS[side], (x-145, box.y+110), (x+145, box.y+110), 2)
    if menu.page=="online":
        from .net import PORT
        text(s,f"同一局域网   ·   本机 {menu.lan_ip or '…'}:{PORT}",(640,box.y+78),19,LEAF,"center")
    for i,row in enumerate(menu.layout()):
        r=row["hit"]
        sel=i==menu.sel
        kind=row["kind"]
        if kind=="button":
            lift = round(3 * menu.focus.get(row["action"], 0))
            button(s,r.move(0,-lift),row["label"],sel,19)
        elif kind=="rebind":
            _binding_row(s, menu, row, sel)
        elif kind=="ipfield":
            text(s,row["label"],(640,r.y-27),17,INK,"center")
            panel(s,r,"active" if sel or menu.editing_ip else "paper")
            value = menu.ip_text or ("请输入房主 IP" if menu.editing_ip else "点击输入房主 IP")
            text(s, value + ("|" if menu.editing_ip and (getattr(menu.g, "reduce_motion", False) or int(menu.t*2)%2) else ""),
                 (640, r.centery), 18, INK, "center")
        else:
            if sel:
                bevel(s, r.inflate(20, 13), "#e8a94d", 6)
                bevel(s, r.inflate(16, 9), "#ffce72", 5)
            else:
                bevel(s, r.inflate(20, 13), "#f9d998", 6)
            if kind=="toggle":
                text(s, row["label"], (r.x + 9, r.centery), 20, INK, "midleft")
                text(s, row["hint"], (r.x + 199, r.centery), 16, LEAF, "midleft")
                _switch(s, row["ctrl"], row["enabled"])
            else:
                text(s, row["label"], (r.x + 9, r.centery), 20, INK, "midleft")
                track=row["track"]
                v=menu._slider_val(row["which"])
                fill = round(track.w * v)
                bevel(s, track.inflate(4, 4), INK, 3)
                bevel(s, track, "#c98a4e")
                bevel(s, (*track.topleft, fill, track.h), "#64944a")
                thumb = pg.Rect(0, 0, 18, 26)
                thumb.center = track.x + fill, track.centery
                bevel(s, thumb, INK)
                bevel(s, thumb.inflate(-4, -4), CREAM)
                bevel(s, thumb.inflate(-8, -10), "#f1af41" if sel else "#d99546")
                text(s,f"{round(v*100)}%",r.midright,17,INK,"midright")
    note="方向键选择和调整     回车确认     Esc 返回"
    if menu.page == "controls":
        note = "上下选动作     左右换玩家     回车改键     Esc 返回"
        row = menu.layout()[menu.sel]
        if row["kind"] == "rebind" and row["kd"][row["act"]] != row["default"]:
            note = f"退格还原本项为 {keyname(row['default'])}   ·   回车重设   ·   Esc 返回"
        if menu.bind_msg_t > 0:
            note = menu.bind_msg
    if menu.settings_error and menu.page in ("settings", "controls"):
        note = "本次设置未能保存到文件，仅在本次游戏生效。"
    if menu.page == "settings" and menu.notice_until > menu.t:
        note = menu.notice
    if menu.binding:
        note = menu.bind_msg if menu.bind_msg_t > 0 else "请按下新的按键     Esc 取消"
    if menu.editing_ip:
        note = menu.ip_error or "输入房主 IP     回车连接     Esc 取消输入"
    elif menu.page=="online" and menu.g.net_status:
        note=menu.g.net_status
    panel(s,(322,654,636,45),"dark")
    text(s,note,(640,676),17,CREAM,"center")
