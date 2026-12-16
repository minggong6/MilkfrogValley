"""Local farm almanac. UI reads live inventories and the original shop's prices."""
import pygame as pg
from . import assets
from .crops import CROPS, VALLEY
from .naiwa_poses import pose, large_pose
from .player_profiles import model_index, short_name
from .settings import AREA_FARM, P1_KEYS, P2_KEYS
from .systems.shop_system import unit_sell_value
from .villagers import VILLAGERS, portrait
from .ui.conversation import meter
from .wood import text, panel, button, bevel, dim, LEAF, INK, CREAM, RED

from .core.content import QUESTS
RANKS = QUESTS["titles"]
TABS = ("上手指南", "蛙谷商店", "村民委托", "村民图鉴", "休息过夜")
AREAS = {"coop":"鸡舍", "farm":"农场", "town":"小镇", "forest":"森林", "meadow":"花甸", "beach":"海滩"}
TAB_RECTS=[pg.Rect(171+i*189,114,181,54) for i in range(5)]
SWAP=pg.Rect(792,49,154,50)
CLOSE=pg.Rect(1090,43,50,50)
SLEEP=pg.Rect(473,459,334,62)
BUY=pg.Rect(651,506,186,52)
SELL=pg.Rect(851,506,211,52)
CLAIM=pg.Rect(776,506,286,52)
ROWS=(1,5,2,16,1)


def panel_frame(s,title):
    dim(s,132)
    panel(s,(139,69,1002,600))
    panel(s,(171,41,286,65),"green")
    text(s,title,(314,73),27,CREAM,"center",True)


def keyname(k):
    return {pg.K_UP:"↑",pg.K_DOWN:"↓",pg.K_LEFT:"←",pg.K_RIGHT:"→",
            pg.K_RETURN:"回车",pg.K_SPACE:"空格"}.get(k,pg.key.name(k).upper())


def guide(s, game):
    t = 0.0 if getattr(game, "reduce_motion", False) else pg.time.get_ticks() / 1000
    guide_lines = []
    for keys in (P1_KEYS, P2_KEYS):
        moves = " ".join(keyname(keys[a]) for a in ("up", "left", "down", "right"))
        guide_lines.append((f"{moves}   移动",
                            f"{keyname(keys['prev'])} / {keyname(keys['next'])}    切换工具",
                            f"{keyname(keys['action'])}  使用或对话     {keyname(keys['emote'])}  整活"))
    face = game.menu._help_player_font(guide_lines[0] + guide_lines[1], 252)
    for i, lines in enumerate(guide_lines):
        skin = model_index(game.players[i])
        x = 185+i*469
        panel(s,(x,191,441,166),"wood")
        panel(s,(x+13,204,415,140))
        pic=pg.transform.smoothscale(large_pose(skin,("wave","belly")[i],t),(132,132))
        s.blit(pic,(x+14,202))
        text(s,f"{short_name(game.players[i], 196, 23)}  P{i+1}",(x+161,229),23,RED,"midleft",True)
        for j, line in enumerate(lines):
            image = face.render(line, True, INK)
            if image.get_width() > 252:
                image = pg.transform.smoothscale(image, (252, image.get_height()))
            s.blit(image, image.get_rect(midleft=(x+161, 266+27*j)))
    for i,(name,desc) in enumerate((
        ("种地", f"按 1 锄地、4 选种、2 浇水，每步按{keyname(P1_KEYS['action'])}。3 斧头，5 收获物，6 道具。"),
        ("接梗","E 对话或睡觉    F 撸狗    Tab 换主角    H 手册    G 斗舞    I 背包    M 地图"),
        ("逛逛","F5 存档    F6 读档或结束演示    F8 放映室    F9 演示    Esc 暂停存档"))):
        y=395+i*57
        panel(s,(191,y-21,92,42),"green")
        text(s,name,(237,y),19,CREAM,"center")
        text(s,desc,(305,y),19,INK,"midleft")


def rows(page):
    if page==1:
        return [pg.Rect(192,232+i*51,898,49) for i in range(5)]
    if page==2:
        return [pg.Rect(192,226+i*134,898,124) for i in range(2)]
    if page==3:
        return [pg.Rect(182+i%4*232,188+i//4*91,223,84) for i in range(16)]
    return []


def draw_shop(g,s):
    who=g.players[g.book_player]
    cols=(316,460,595,720,855,1011)
    for x,txt in zip(cols,("四季可种","生长","种子袋数","现有收成","种子单价","收购单价")):
        text(s,txt,(x,205),18,LEAF,"center",True)
    for i,((key,name),r) in enumerate(zip(VALLEY.items(),rows(1))):
        data=CROPS[key]
        if i==g.book_row:
            panel(s,r,"active")
        elif i%2==0:
            bevel(s,r,"#f5cd87")
        s.blit(pg.transform.scale(assets.item_icon(key),(38,38)),(211,r.y+5))
        values=(name,str(data["grow"])+" 天",who.inv.count("seed:"+key),who.inv.count(key),
                str(data["seed"])+" G",str(unit_sell_value(who,key))+" G")
        for x,val in zip(cols,values):
            text(s,val,(x,r.centery),19,INK,"center",i==g.book_row)
    text(s,"上下选择作物    P 切换买家",(207,533),18,LEAF,"midleft")
    button(s,BUY,"回车  买种子",False,19)
    button(s,SELL,"S  卖一份收成",False,19)


def draw_tasks(g, s, t):
    from .valley import item_name

    v = g.valley
    rank = g.guest_level() - 1
    text(s, f'Lv.{rank+1}  {RANKS[rank]}', (200, 198), 20, LEAF, "midleft", True)
    text(s, f'累计收获  {v["harvest"]} 次   /   两人进度共享',
         (1080, 198), 17, LEAF, "midright")
    starter, lumber = QUESTS["starter"], QUESTS["lumber"]
    labels = {"valley_tilled": "开垦", "crop_planted": "播种", "harvest": "收获"}
    goals = [(labels.get(key, key), v[key], target) for key, target in starter["goals"].items()]
    supplies = [(item_name(lumber["item"], lumber["item"]),
                 g._count_all(lumber["item"]), lumber["qty"])]
    actions = ("领取奖励", "交付并领奖")
    finished = ("已领取", "已交付")
    tasks = ((starter, v["claimed"], goals), (lumber, v["wood"], supplies))
    for i, (r, (task, done, group)) in enumerate(zip(rows(2), tasks)):
        ready = all(count >= goal for _, count, goal in group)
        status = finished[i] if done else ("可领奖", "可交付")[i] if ready else "进行中"
        panel(s, r, "active" if g.book_row == i else "paper")
        hero = pose(i, "heart" if done else "wave" if ready else "squat", t)
        s.blit(hero, hero.get_rect(center=(r.x + 64, r.centery)))
        text(s, task["name"], (r.x + 119, r.y + 35), 21, INK, "midleft", True)
        reward = f'+{task["gold"]} G'
        if "reward" in task:
            reward += f'    {item_name(task["reward"], task["reward"])} × {task["qty"]}'
        text(s, reward, (r.right - 143, r.y + 35), 17, RED, "midright", True)
        badge = pg.Rect(r.right - 125, r.y + 20, 100, 33)
        bevel(s, badge, LEAF if done else RED if ready else "#88522d")
        text(s, status, badge.center, 16, CREAM, "center", True)
        stride = (r.width - 119) // len(group)
        for j, (title, count, goal) in enumerate(group):
            # Handed-in wood is no longer in the bag. Keep the receipt full.
            have = goal if done else min(count, goal)
            x = r.x + 119 + j * stride
            text(s, title, (x, r.y + 73), 17, INK, "midleft")
            text(s, f"{have} / {goal}", (x + stride - 25, r.y + 73), 17,
                 LEAF if have == goal else INK, "midright", True)
            meter(s, (x, r.y + 91, stride - 25, 12), have, goal)
    who = short_name(g.players[g.book_player], 208, 18, False)
    text(s, f"领取人   P{g.book_player+1}  {who}     P 切换", (206, 532), 18, LEAF, "midleft")
    i = g.book_row
    _, done, group = tasks[i]
    ready = not done and all(count >= goal for _, count, goal in group)
    button(s, CLAIM, finished[i] if done else "回车   " + actions[i], ready, 19)


def draw_neighbours(g,s,t):
    for i,(v,r) in enumerate(zip(VILLAGERS,rows(3))):
        known=v.key in g.village_met
        panel(s,r,"active" if i==g.book_row else "paper")
        s.blit(portrait(v.key,62,t,int(i==g.book_row)),(r.x+10,r.y+10))
        text(s,v.name,(r.x+79,r.y+17),19,INK,bold=True)
        text(s,AREAS[v.area]+("   已盖章" if known else "   未见面"),(r.x+79,r.y+47),15,LEAF if known else RED)
    v=VILLAGERS[g.book_row]
    text(s,f"{v.name}   /   {v.title}      已见面 {len(g.village_met)} / 16 位，每收集四枚印章奖励 50 G",
         (640,578),18,LEAF,"center",True)


def draw_book(g):
    s=g.screen
    t=pg.time.get_ticks()/1000
    panel_frame(s,"奶娃农场手册")
    button(s,SWAP,f"P{g.book_player+1}   {short_name(g.players[g.book_player], 84, 18)}",False,18)
    panel(s,CLOSE,"wood")
    text(s,"×",CLOSE.center,28,INK,"center",True)
    money=panel(s,(952,49,130,50),"paper")
    text(s,f"{g.gold} G",money.center,19,INK,"center",True)
    for i,(r,title) in enumerate(zip(TAB_RECTS,TABS)):
        panel(s,r,"green" if i==g.book_page else "wood")
        text(s,title,r.center,21,CREAM if i==g.book_page else INK,"center",True)
    if g.book_page==0:
        guide(s, g)
    elif g.book_page==1:
        draw_shop(g,s)
    elif g.book_page==2:
        draw_tasks(g,s,t)
    elif g.book_page==3:
        draw_neighbours(g,s,t)
    else:
        for i in range(2):
            s.blit(large_pose(model_index(g.players[i]),"sleep",t+i*.35),(456+i*178,183))
            text(s,"Z z z",(589+i*180,225+int(t*3)%5),22,LEAF,"center",True)
        growing=[c for c in g.world.crops.values() if not c.grown]
        text(s,f"还在长的作物有 {len(growing)} 株，今天已浇水 {sum(c.watered for c in growing)} 株。",
             (640,409),22,LEAF,"center")
        if g.world.current==AREA_FARM:
            button(s,SLEEP,"回车  睡到明早并保存",True,21)
        else:
            text(s,"先回农场，再一起睡个好觉。",(640,491),22,RED,"center")
    text(s,g.book_note,(640,581),18,RED,"center",True)
    pg.draw.line(s,"#bc803c",(185,605),(1091,605),2)
    text(s,"左右翻页    上下选择    鼠标点选    H / Esc 返回",(640,629),17,LEAF,"center")


def book_event(g,e):
    if e.type==pg.MOUSEBUTTONDOWN and e.button==1:
        for i,r in enumerate(TAB_RECTS):
            if r.collidepoint(e.pos):
                g.book_page,g.book_row,g.book_note=i,0,""
                g.audio.play("page")
                return
        for i,r in enumerate(rows(g.book_page)):
            if r.collidepoint(e.pos):
                g.book_row,g.book_note=i,""
                return
        if CLOSE.collidepoint(e.pos):
            k=pg.K_ESCAPE
        elif SWAP.collidepoint(e.pos):
            k=pg.K_p
        elif g.book_page==1 and SELL.collidepoint(e.pos):
            k=pg.K_s
        elif any(g.book_page==n and r.collidepoint(e.pos) for n,r in ((1,BUY),(2,CLAIM),(4,SLEEP))):
            k=pg.K_RETURN
        else:
            return
    elif e.type==pg.KEYDOWN:
        k=e.key
    else:
        return
    g.book_note=""
    if k in (pg.K_ESCAPE,pg.K_TAB,pg.K_h):
        g.state="play"
    elif k in (pg.K_LEFT,pg.K_RIGHT):
        g.book_page=(g.book_page+(1 if k==pg.K_RIGHT else -1))%len(TABS)
        g.book_row=0
        g.audio.play("page")
    elif k in (pg.K_UP,pg.K_DOWN):
        g.book_row=(g.book_row+(1 if k==pg.K_DOWN else -1))%ROWS[g.book_page]
    elif k==pg.K_p:
        g.book_player=1-g.book_player
    elif g.book_page==1 and k in (pg.K_RETURN,pg.K_s):
        g.book_note=g._trade_valley(k==pg.K_RETURN)
    elif g.book_page==2 and k==pg.K_RETURN:
        g.book_note=g._claim_valley()
    elif g.book_page==4 and k==pg.K_RETURN and g.world.current==AREA_FARM:
        g.do_sleep()
