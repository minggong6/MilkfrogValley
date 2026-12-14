"""The wooden orchard sign and interactive title meadow."""
from functools import lru_cache
from pathlib import Path
import math
import random

import pygame as pg
from .wood import panel, text, dim, button, font, bevel, CREAM, INK, LEAF
from .naiwa_poses import large_pose, large_pixel_pose
from . import assets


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


def title_rows(menu):
    items=[("继续农场" if menu.g.started or menu.g.has_save else "开始游戏","start")]
    if menu.g.net_mode=="client":
        items.append(("退出联机","leave"))
    elif menu.g.started or menu.g.has_save:
        items.append(("新建农场","new"))
    if not menu.g.net_mode:
        items.append(("村口斗舞","dance"))
    items.extend([("玩法","help"),("表情馆","gallery"),("联机","online"),("设置","settings"),("退出","quit")])
    rows=[]
    for i,(label,action) in enumerate(items):
        if i==0:
            r=pg.Rect(488,312,304,76)
        elif i < len(items)-5:
            r=pg.Rect(500,405+69*(i-1),280,58)
        else:
            r=pg.Rect(291+141*(i-len(items)+5),584,134,58)
        rows.append({"kind":"button","label":label,"action":action,"hit":r})
    return rows


def draw_title(menu,s):
    t=menu.t
    s.blit(landscape(),(0,0))
    petals(s,t)
    s.blit(orchard_sign(),(230,int(7+math.sin(1.4*t)*3)))
    for side,x in enumerate((308,972)):
        actions=(("wave","belly","idle","dance"),("belly","idle","wave","shock"))[side]
        name=actions[int(t/3.6)%4]
        if menu.greet[side]>t:
            name=("spin","dab")[side]
        actor(s,menu.g.skin(side),name,t*.84,x,565,267)
    for i,row in enumerate(menu.layout()):
        r=row["hit"].copy()
        active=menu.sel==i
        if active:
            r.y-=3
        if r.w>180:
            button(s,r,row["label"],active,33 if not i else 25)
        else:
            panel(s,r,"active" if active else "wood")
            key={"help":"carrot","gallery":"sunflower","online":"strawberry","settings":"wood","quit":"tomato"}[row["action"]]
            s.blit(pg.transform.scale(assets.item_icon(key),(34,34)),(r.x+19,r.y+11))
            text(s,row["label"],(r.x+84,r.centery),19 if len(row["label"])>2 else 21,INK,"center",True)
    if not menu.g.net_mode:
        for rect, label in ((THEATRE,"F8   放映室"), (PREVIEW,"F9   演示场")):
            panel(s,rect,"green")
            text(s,label,rect.center,21,CREAM,"center",True)
    # Each farmer has a hidden click reaction.
    if menu.greet[0]>t or menu.greet[1]>t:
        i=int(menu.greet[1]>t)
        r=pg.Rect(195+i*664,282,226,47)
        panel(s,r,"paper")
        text(s,("这块地，转让！","我才是正经粉。")[i],r.center,19,INK,"center")
    panel(s,(289,666,702,40),"dark")
    text(s,"方向键选择     回车确认     Tab 换主角     点击两只大肚子试试",(640,687),16,CREAM,"center")


def draw_options(menu,s,box):
    from .ui import key_label
    s.blit(landscape(),(0,0))
    dim(s)
    panel(s,box)
    r=pg.Rect(502,box.y-26,276,59)
    panel(s,r,"green")
    title={"controls":"按键设置","settings":"游戏设置","online":"局域网联机"}
    text(s,title[menu.page],r.center,25,CREAM,"center",True)
    names={"controls":"自定义按键","resetkeys":"恢复默认","back":"返回",
           "host":"建立农场   P1","join":"加入农场   P2"}
    actions={"up":"上","left":"左","right":"右","down":"下","prev":"上一格","next":"下一格",
             "action":"使用","emote":"整活"}
    if menu.page=="controls":
        for x,name in [(489,"奶娃  P1"),(791,"奶粉  P2")]:
            text(s,name,(x,box.y+84),22,LEAF,"center",True)
    if menu.page=="online":
        from .net.transport import local_ip
        text(s,"同一局域网   ·   本机 " + local_ip(),(640,box.y+78),19,LEAF,"center")
        text(s,"房主 IP 地址",(640,box.y+191),17,INK,"center")
    for i,row in enumerate(menu.layout()):
        r=row["hit"]
        sel=i==menu.sel
        kind=row["kind"]
        if kind=="button":
            button(s,r,names[row["action"]],sel,19)
        elif kind=="rebind":
            text(s,actions[row["act"]],(row["lx"],r.centery),17,INK,"midleft")
            waiting=menu.binding and menu.binding[0] is row["kd"] and menu.binding[1]==row["act"]
            panel(s,r,"active" if sel else "paper")
            text(s,"请按键" if waiting else key_label(row["kd"][row["act"]]),r.center,15,INK,"center")
        elif kind=="ipfield":
            panel(s,r,"active" if sel else "paper")
            text(s,menu.ip_text or "点击输入房主 IP",(640,r.centery),18,INK,"center")
        else:
            if sel:
                bevel(s,r.inflate(14,6),"#fac363",4)
            if kind=="toggle":
                text(s,"全屏显示",r.midleft,20,INK,"midleft")
                panel(s,row["ctrl"],"green" if menu.g.fullscreen else "dark")
                text(s,"开" if menu.g.fullscreen else "关",row["ctrl"].center,18,CREAM,"center")
            else:
                tag={"master":"主音量","sfx":"动作音效","music":"背景音乐"}[row["which"]]
                text(s,tag,r.midleft,20,INK,"midleft")
                track=row["track"]
                v=menu._slider_val(row["which"])
                pg.draw.rect(s,INK,track.inflate(4,4))
                pg.draw.rect(s,"#ad6941",track)
                pg.draw.rect(s,"#74a54c",(*track.topleft,round(track.w*v),track.h))
                pg.draw.rect(s,INK,(track.x+round(track.w*v)-5,track.y-6,12,21))
                pg.draw.rect(s,CREAM,(track.x+round(track.w*v)-3,track.y-4,8,17))
                text(s,f"{round(v*100)}%",r.midright,17,INK,"midright")
    note="方向键选择和调整     Enter 确认     Esc 返回"
    if menu.bind_msg_t>0:
        note="该按键已被使用，请换一个"
    if menu.page=="online" and menu.g.net_status:
        note=menu.g.net_status
    panel(s,(322,654,636,45),"dark")
    text(s,note,(640,676),17,CREAM,"center")
