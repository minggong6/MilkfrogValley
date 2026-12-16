"""The farm's illustrated evening paper, shown after both players sleep."""
from functools import lru_cache
import math
import random

import pygame as pg

from . import assets
from .farm_hud import ACCENT, SEASONS, WEATHERS
from .naiwa_poses import large_pose
from .player_profiles import LABELS, model_index, short_name
from .settings import DAYS_PER_SEASON, P1_KEYS, P2_KEYS, SCREEN_W, SCREEN_H
from .settings import SEASONS as SEASON_ORDER
from .wood import INK, RED, CREAM, GOLD, LEAF, panel, text, font

# The first field is the ledger label, the second a title for the busiest job.
JOBS = {
    "crops": ("收获作物", "丰收显眼包", "belly"),
    "planted": ("播下种子", "种田永动机", "wave"),
    "animal": ("收集畜产", "鸡舍扛把子", "dance"),
    "fish": ("成功上鱼", "池塘清空术", "dab"),
    "forage": ("野外采集", "雁过拔毛", "squat"),
    "monsters": ("打倒怪物", "矿洞扛把子", "dab"),
    "rocks": ("敲碎矿石", "石头粉碎机", "shock"),
    "trees": ("砍树", "伐木劳模", "squat"),
    "cooked": ("做饭", "干饭第一名", "belly"),
    "crafted": ("制作物品", "手工小天才", "spin"),
    "gifts": ("送礼给村民", "人情往来大师", "heart"),
    "partner_gifts": ("送礼给搭档", "投喂小能手", "heart"),
    "emotes": ("表情互动", "村口舞王", "dance"),
    "gold_sales": ("卖货收入", "带货一把手", "dab"),
}
FESTIVALS = {"Spring": "花朝节", "Summer": "夏日宴", "Fall": "丰收节", "Winter": "星光节"}


def _caption(report):
    counts = {key:a+b for key,a,b,_ in report["rows"]}
    if report.get("passed_out"):
        return "凌晨两点，田里多了两颗倒头就睡的土豆。体力只恢复了 55%。"
    if report.get("record"):
        return "收入破纪录！小麦刚打电话来，问咱俩缺不缺干儿子。"
    if report.get("love") or counts.get("partner_gifts",0) >= 2:
        return "两人忙着互相投喂，田里的草莓都给看酸了。"
    if report["gold_delta"] < 0:
        return "钱没丢。它只是换了个地方，去小麦的钱包里住了。"
    if not counts:
        return ("今天最大的收获，是睡到了明天。", "锄头安然无恙，枕头磨损严重。",
                "土地休耕一天，两位农场主做了个表率。")[report["day"]%3]
    if counts.get("emotes",0) >= 3:
        return "村委会来电，问你俩明天能不能领跳广场舞。"
    if counts.get("fish"):
        return "池塘发来一条未读消息，内容是「明天请假」。"
    if counts.get("crops"):
        return "稻草人下班前数了三遍，菜少了，钱多没多它不敢问。"
    if counts.get("planted"):
        return "刚才去田里听了听，有颗种子已经在喊妈了。"
    if report.get("deepest") or counts.get("rocks"):
        return "石头挺硬，咱俩的头更硬。今天的矿洞先睡了。"
    return "村长说你俩干得漂亮，然后把明天的活也送来了。"


@lru_cache(None)
def _night():
    # Paint the hills at one quarter resolution for deliberately stepped edges.
    w,h = SCREEN_W//4, SCREEN_H//4
    sky = pg.Surface((w,h))
    rng = random.Random(217)
    for y in range(h):
        k = (y//4)*4/h
        color = tuple(int(a+(b-a)*k) for a,b in zip((27,30,65),(170,110,148)))
        pg.draw.line(sky,color,(0,y),(w,y))
    for _ in range(143):
        sky.set_at((rng.randrange(w),rng.randrange(112)),rng.choice(("#9688bd","#ffe6af","#777eb1")))
    pg.draw.circle(sky,"#ffe4a6",(24,19),10)
    pg.draw.circle(sky,"#2a2b55",(28,16),9)
    for i,col in enumerate(("#564d7a","#3b3b63","#222d4e","#141f38")):
        for x in range(w):
            top = int(96+i*19+9*math.sin(x*.045+i)+3*math.cos(x*.087-i))
            pg.draw.line(sky,col,(x,top),(x,h))
            if rng.random() < .19:
                height = rng.randint(5,13+i*3)
                for dy in range(height):
                    half = (dy+dy%5)//6
                    pg.draw.line(sky,col,(x-half,top-height+dy),(x+half,top-height+dy))
    return pg.transform.scale(sky,(SCREEN_W,SCREEN_H))


@lru_cache(None)
def _rating_star(lit):
    colors = (INK,"#ffc933","#ee8c1b","#fff0a3") if lit else (
        "#c58a52","#ebb97d","#dfaa6c","#f8cf8b")
    star = pg.Surface((15,15),pg.SRCALPHA)
    for y,row in enumerate((
        "       0       ",
        "      030      ",
        "      030      ",
        "     03110     ",
        "     03110     ",
        "000003111100000",
        "033331111111120",
        " 0111111111120 ",
        "  01111111120  ",
        "   011111120   ",
        "   011111120   ",
        "  01111221120  ",
        "  01120002120  ",
        "  0200   0020  ",
        "  00       00  ",
    )):
        for x,c in enumerate(row):
            if c != " ":
                star.set_at((x,y),colors[int(c)])
    return pg.transform.scale_by(star,2)


def _farmer(s,side,rows,t,passed_out,skin):
    counts = {k:row[side] for k,*row in rows if row[side] and k in JOBS}
    # Gold is measured in coins, other jobs in actions.
    best = max(counts,key=lambda k: counts[k] / (40 if k=="gold_sales" else 1),default=None)
    if passed_out:
        title,pose = "凌晨两点躺平", "sleep"
    elif best:
        _,title,pose = JOBS[best]
    else:
        title,pose = (("枕头质检员","sleep"),("被窝钉子户","belly"))[side]
    cx = (252,1028)[side]
    panel(s,(cx-110,168,220,250),"wood")
    pg.draw.rect(s,INK,(cx-98,180,196,183))
    pg.draw.rect(s,("#ffdb8c","#ffd2be")[side],(cx-95,183,190,177))
    pg.draw.ellipse(s,("#dfa055","#eea88e")[side],(cx-60,333,120,16))
    for sign in (-1,1):
        for y in (207,272):
            x = cx+sign*(72 if y==207 else 81)
            _spark(s,x,y+round(math.sin(t*3+y+side)*4))
    if isinstance(skin, int):
        name = LABELS[skin]
    else:
        name, skin = short_name(skin, 67, 17), model_index(skin)
    spr = large_pose(skin,pose,t+side*.19)
    s.blit(spr,(cx-96,164))
    text(s,name,(cx-61,386),17,INK,"center",True)
    text(s,title,(cx+24,386),16,INK,"center")


def _spark(s,x,y):
    pg.draw.rect(s,"#fff0be",(x-2,y-6,4,12))
    pg.draw.rect(s,"#fff0be",(x-6,y-2,12,4))


def _table(s,rows,t,stat_icon):
    for x,label in ((466,"P1"),(640,"今日战绩"),(814,"P2")):
        text(s,label,(x,185),19,INK,"center",True)
    pg.draw.line(s,"#ca8747",(393,204),(887,204),2)
    if not rows:
        rows = [(k,0,0,None) for k in ("crops","planted","fish","trees","emotes")]
    step = min(42,210//len(rows))
    start = 312 - step*(len(rows)-1)//2
    for i,(key,a,b,item) in enumerate(rows):
        cy = start+i*step
        if i%2 == 0:
            pg.draw.rect(s,"#f7cf8b",(393,cy-step//2+1,494,step-2))
        if t < .12+i*.065:
            continue
        icon=stat_icon(key,item)
        s.blit(icon,icon.get_rect(center=(557,cy)))
        text(s,JOBS.get(key,("其他",))[0],(640,cy),18,INK,"center")
        for j,(x,value) in enumerate(((466,a),(814,b))):
            amount = f"{value:,} G" if key=="gold_sales" else str(value)
            text(s,amount,(x,cy),16 if len(amount)>8 else 19,
                 ACCENT[j] if value else "#ab7c56","center",True)


def draw_report(s,r,stat_icon,done,skins=(0,1)):
    t=r.get("t",0)
    s.blit(_night(),(0,0))
    for i,(x,y) in enumerate(((201,61),(385,34),(887,60),(1118,38),(57,294),(1215,216),(1167,666),(269,657))):
        if math.sin(t*2+i)>-.5:
            _spark(s,x,y)
    panel(s,(109,93,1062,511))
    panel(s,(456,48,368,86),"wood")
    text(s,"奶娃谷晚报",(640,90),37,INK,"center",True)
    text(s,f"第 {r['year']} 年    {SEASONS.get(r['season'],'春')} {r['day']} 日",
         (148,132),20,INK,"midleft")
    text(s,f"合伙种田第 {r.get('together',1)} 天",(1132,132),20,INK,"midright")
    pg.draw.line(s,"#c68544",(144,155),(1136,155),2)
    rows = r["rows"]
    for side in (0,1):
        _farmer(s,side,rows,t,r.get("passed_out"),skins[side])
    _table(s,rows,t,stat_icon)
    for i in range(5):
        s.blit(_rating_star(i<r.get("star_shown",0)),(153+i*41,434))
    caption = _caption(r)
    size = 20 if font(20).size(caption)[0]<740 else 18
    text(s,caption,(393,448),size,INK,"midleft")
    panel(s,(142,480,307,96),"dark")
    s.blit(assets.hud.coin_icon(32),(162,505))
    text(s,"今日净收入",(211,509),17,CREAM,"midleft")
    progress = min(1,max(0,(t-.7)/1.1))
    delta=round(r["gold_delta"]*(1-(1-progress)**2))
    text(s,f"{delta:+,} G",(210,542),27 if abs(delta)<1000000 else 21,
         GOLD if delta>=0 else "#ffb19a","midleft",True)
    if r.get("record") and t>=1.8:
        text(s,"新纪录",(427,508),16,"#ffbe97","midright",True)
    panel(s,(461,480,322,96))
    text(s,"钱袋余额",(486,510),18,INK,"midleft")
    text(s,f"{r['gold']:,} G",(759,510),20,LEAF,"midright",True)
    extra = []
    if r.get("deepest"):
        extra.append(f"矿洞 {r['deepest']} 层")
    if r.get("love"):
        extra.append(f"默契爆发 {r['love']} 次")
    if extra:
        text(s,"   ".join(extra),(622,545),17,RED,"center")
    else:
        text(s,"卖货收入",(486,545),18,INK,"midleft")
        text(s,f"{r.get('sales',0):,} G",(759,545),19,INK,"midright")
    panel(s,(795,480,343,96),"green")
    day,season = r["day"]+1,r["season"]
    if day>DAYS_PER_SEASON:
        day,season = 1,SEASON_ORDER[(SEASON_ORDER.index(season)+1)%len(SEASON_ORDER)]
    forecast = r.get("forecast","sunny")
    s.blit(assets.hud.weather_icon(forecast,49),(819,503))
    desc = WEATHERS.get(forecast,"晴")
    text(s,f"明日  {SEASONS[season]} {day} 日    {desc}",(884,511),19,CREAM,"midleft",True)
    tip = {"rain":"老天爷负责浇地","storm":"雷公上班，水壶放假","fog":"雾里别把搭档当萝卜",
           "windy":"假发请系好安全带","snow":"记得给鼻子保暖"}.get(forecast,"记得给菜喝水")
    if r.get("festival"):
        tip = FESTIVALS[season]+"，去镇上逛逛！"
    text(s,tip,(884,544),16,CREAM,"midleft")
    keys = {pg.K_SPACE:"空格",pg.K_RETURN:"回车"}
    binds = [k["action"] for k in (P1_KEYS,P2_KEYS)]
    action = " / ".join(keys.get(k,pg.key.name(k).upper()) for k in binds)
    text(s,action+"     "+("起床干活" if done else "跳过结算动画"),(640,657),21,CREAM,"center",True)
