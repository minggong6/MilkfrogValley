"""Original farm scenery. The ground is baked into RenderMixin's seasonal cache."""
from functools import lru_cache
import math
import random
import pygame as pg

from .settings import AREA_FARM, TILE
from .world import GRASS, GRASS2, COBBLE, PATH, FARM_FENCE
from .wood import text

d = pg.draw
INK = "#573324"
TIMBER = ("#603224","#964823","#cb7035","#f4a94f","#ffcf74")
GRASSES = {
    "Spring": ("#76b551","#87c457","#97ca59","#aad461","#bcdf6e","#d1eb7c"),
    "Summer": ("#51a65c","#69b353","#76bb50","#86c151","#9ece57","#bcde64"),
    "Fall": ("#b48040","#c5973d","#d7a84a","#e3b653","#eec567","#ffd173"),
    "Winter": ("#97bdcb","#bcdbe5","#d6e8ee","#dfeef1","#e7f4f7","#f9fcfc"),
}
FOLIAGE = {
    "Spring": ("#235a46","#387342","#5a9b3a","#7cba40","#a3d54a","#c5eb72"),
    "Summer": ("#1f553f","#296840","#398838","#60ad40","#90ce47","#c0e75e"),
    "Fall": ("#753d28","#a44e27","#cf6723","#e7922a","#f5af34","#ffd768"),
    "Winter": ("#42506a","#566984","#719395","#9ab8c2","#daedf0","#f4fbff")
}


def blossom(s, x, y, col):
    d.rect(s,"#498d3e",(x,y,1,3))
    d.line(s,"#478035",(x+1,y+2),(x+2,y+1))
    d.rect(s,col,(x-1,y,3,1))
    d.rect(s,col,(x,y-1,1,3))
    s.set_at((x,y),"#f79830")


def foliage(s,x,y,radius,rng,colors,flowers=False):
    """Several overlapping, individually shaded leaf clusters."""
    for cx,cy,r in ((x,y,radius),(x-radius*2//3,y+1,radius*2//3),
                    (x+radius*2//3,y+2,radius*2//3),(x-1,y-radius//2,radius*3//4)):
        d.circle(s,colors[0],(cx,cy),r+1)
        d.circle(s,colors[1],(cx,cy-1),r)
    for _ in range(radius*5):
        dx=rng.randint(-radius,radius)
        dy=rng.randint(-radius, radius*2//3)
        if dx*dx+dy*dy>radius*radius*1.05:
            continue
        i=max(1,min(4, 2-round(1.7*dy/radius)+rng.choice((0,0,1))))
        px,py=x+dx,y+dy
        d.ellipse(s,colors[i],(px-2,py-1,4,3))
        d.rect(s,colors[i+1],(px-1,py-1,2,1))
    if flowers:
        for _ in range(radius//2):
            dx=rng.randint(-radius+1,radius-1)
            dy=rng.randint(-radius+1,radius//2)
            blossom(s,x+dx,y+dy,rng.choice(("#fff6cb","#ffc5b7","#ff8392")))


def carpet(surf,area,season):
    """A varied, object-free meadow with continuous patches across tile seams."""
    scale=3
    res=TILE//scale
    s=pg.Surface((area.w*res,area.h*res),pg.SRCALPHA)
    rng=random.Random(381)
    palette=GRASSES[season]
    flowers=("#fff9d2","#fff9d2","#ffe457","#ffb3ab","#ff828e","#c4a0fb")
    for gy in range(area.h):
        for gx in range(area.w):
            x,y=gx*res,gy*res
            kind=area.tile(gx,gy)
            if kind in (GRASS,GRASS2):
                for dy in range(0,res,2):
                    for dx in range(0,res,2):
                        u,v=x+dx,y+dy
                        n=(math.sin(u*.082+v*.052)+math.sin(u*.131-v*.117)*.42+
                           math.sin(v*.26+u*.14)*.22+rng.uniform(-.24,.24))
                        d.rect(s,palette[2+round(n*.84)],(u,v,2,2))
                for _ in range(9):
                    px,py=x+rng.randrange(15),y+rng.randrange(15)
                    col=rng.choice(palette[1:])
                    d.rect(s,col,(px,py,rng.randint(1,3),1))
                if season=="Winter":
                    continue
                for _ in range(rng.choice((0,1,1,1,2,3))):
                    px,py=x+rng.randint(2,13), y+rng.randint(3,13)
                    d.line(s,palette[0],(px-1,py),(px-2,py-1))
                    d.line(s,palette[0],(px,py),(px,py-2))
                    d.line(s,palette[0],(px+1,py),(px+2,py-1))
                    d.rect(s,palette[5],(px-1,py-2,1,2))
                field=12<=gx<=28 and 11<=gy<=26
                if rng.random() < (.05 if field else .22):
                    for j in range(rng.randint(1,3)):
                        blossom(s,x+rng.randint(2,13),y+rng.randint(2,13),rng.choice(flowers))
            elif kind in (PATH,COBBLE) and season!="Winter" and area.name == AREA_FARM:
                d.rect(s,"#dfa555",(x,y,res,res))
                for k in range(4):
                    for j in range(2):
                        px=x+j*8+rng.randint(0,1)
                        py=y+k*4
                        width=rng.randint(5,8)
                        d.rect(s,"#d59148",(px,py,width,4),border_radius=1)
                        d.rect(s,rng.choice(("#f8c676","#ffd585","#edb663","#efb669")),(px,py,width,3),border_radius=1)
                        d.line(s,"#ffdf98",(px+1,py),(px+width-2,py))
                for _ in range(4):
                    d.rect(s,"#c88942",(x+rng.randrange(15),y+rng.randrange(16),2,1))
    for gx in range(area.w):
        for gy in range(area.h):
            if area.tile(gx,gy) not in (GRASS,GRASS2):
                continue
            x,y=gx*res,gy*res
            if season!="Winter":
                for dx,dy in ((0,1),(0,-1),(1,0),(-1,0)):
                    if area.tile(gx+dx,gy+dy) not in (COBBLE,PATH):
                        continue
                    for n in range(16):
                        px=x+8+dx*8+(n-8)*abs(dy)
                        py=y+8+dy*8+(n-8)*abs(dx)
                        d.rect(s,palette[rng.randint(0,2)],(px,py,rng.randint(1,3),rng.randint(1,3)))
                        if rng.random()<.4:
                            d.rect(s,palette[5],(px-1,py-1,2,1))
            if area.name == AREA_FARM and (gx,gy) in FARM_FENCE and rng.random()<.42:
                d.ellipse(s,palette[0],(x-2,y+8,19,7))
                foliage(s,x+8,y+5,6,rng,FOLIAGE[season],season=="Spring")
    if area.name != AREA_FARM:
        surf.blit(pg.transform.scale_by(s,scale),(0,0))
        return
    # Banks of wildflowers around the two lanes & borders. The real game
    # soil is drawn above this layer, so every tile can still be worked.
    for x,y in ((2,7),(4,7),(8,8),(12,8),(17,8),(23,8),(26,8),(8,12),(3,15),
                (1,13),(27,5),(12,4),(24,15),(3,22),(37,10),(31,19),(35,25)):
        x=x*res+5
        y=y*res+6
        for offset in range(-11,18,7):
            r=rng.randint(5,9)
            d.ellipse(s,palette[0],(x+offset-r,y-r//3,2*r+5,r+3))
            foliage(s,x+offset,y-r//2,r,rng,FOLIAGE[season],season!="Winter")
        if season!="Winter":
            for _ in range(5):
                blossom(s,x+rng.randint(-18,21),y+rng.randint(2,7),rng.choice(flowers))
    surf.blit(pg.transform.scale_by(s,scale),(0,0))


@lru_cache(20)
def tree(season,variant):
    rng=random.Random(119+variant)
    s=pg.Surface((38,48),pg.SRCALPHA)
    colors=FOLIAGE[season]
    d.ellipse(s,"#32604266",(2,39,34,8))
    for i,col in enumerate(TIMBER[:4]):
        d.polygon(s,col,[(13+i,43-i),(16+i,38),(15+i,21),(23-i,21),(22-i,38),(26-i,43-i)])
    d.line(s,TIMBER[1],(18,30),(19,39),1)
    for x,y,r in ((12,24,8),(25,23,8),(18,17,12),(11,16,7),(26,13,7),(18,10,8)):
        foliage(s,x,y,r,rng,colors,season=="Spring" and variant%2==0)
    return pg.transform.scale_by(s,3)


def window(s,x,y):
    d.rect(s,INK,(x,y,14,15))
    d.rect(s,"#9f5630",(x+1,y+1,12,12))
    for i in range(2):
        for j in range(2):
            px=x+2+5*i
            py=y+2+5*j
            d.rect(s,"#5f9eae",(px,py,4,4))
            d.line(s,"#d5efdf",(px,py+2),(px+2,py))
    d.rect(s,"#fac069",(x-1,y+12,16,2))
    for i in range(5):
        blossom(s,x+1+i*3,y+11-(i%2),("#ff9096","#ffe757")[i%2])


@lru_cache(4)
def cottage(coop,winter):
    s=pg.Surface((80,64),pg.SRCALPHA)
    rng=random.Random(250)
    wall="#ebac5d" if coop else "#ffe1a1"
    d.rect(s,INK,(3,20,74,44))
    d.rect(s,wall,(5,21,70,41))
    for y in range(31,63,5):
        d.line(s,"#e3a158",(5,y),(74,y))
        d.line(s,"#fff1b7",(5,y+1),(74,y+1))
    for x in (5,28,48,72):
        d.rect(s,"#98502c",(x,30,3,33))
        d.line(s,"#d07436",(x,30),(x,62))
    d.rect(s,"#8c4e38",(4,59,72,5))
    for x in range(5,72,8):
        d.rect(s,"#b98763",(x,60,7,3),border_radius=1)
        d.line(s,"#e5b680",(x+1,60),(x+5,60))
    d.rect(s,INK,(33,41,14,23),border_top_left_radius=5,border_top_right_radius=5)
    d.rect(s,"#94442a",(34,43,12,20),border_top_left_radius=5,border_top_right_radius=5)
    for x in range(35,46,3):
        d.line(s,"#b9652e",(x,44),(x,62))
    d.rect(s,"#ffdc77",(36,46,8,5))
    d.line(s,INK,(39,46),(39,50))
    d.line(s,INK,(36,48),(43,48))
    d.rect(s,"#ffdd69",(43,54,2,2))
    for x in (11,55):
        window(s,x,41)
    d.rect(s,INK,(55,0,9,18))
    d.rect(s,"#b36136",(56,2,7,13))
    d.rect(s,"#e88d45",(54,1,11,3))
    for i in range(9):
        x=10-i
        y=4+i*3
        w=80-2*x
        d.rect(s,INK,(x-1,y,w+2,7))
        d.rect(s,"#923831",(x,y+1,w,4))
        for j in range(0,w-4,5):
            c=rng.choice(("#cf4d2f","#df6033","#ed7741","#ca4731"))
            if winter and i<3:
                c="#eafafa"
            d.rect(s,c,(x+j,y+1,4,3))
            d.rect(s,"#faad56" if not winter else "#d5e2d9",(x+j,y+1,4,1))
    d.rect(s,INK,(1,34,78,3))
    d.rect(s,"#ed9b45",(1,34,78,1))
    d.polygon(s,INK,[(24,37),(40,21),(56,37)])
    d.polygon(s,"#ffbc53",[(27,36),(40,23),(53,36)])
    d.polygon(s,"#d98c3c",[(30,36),(40,26),(50,36)])
    d.circle(s, INK, (40,32), 4)
    d.circle(s, "#ffdf83", (40,32), 3)
    d.line(s,INK,(37,32),(43,32))
    d.line(s,INK,(40,29),(40,35))
    return pg.transform.scale_by(s,3)


@lru_cache(48)
def windmill(frame):
    s=pg.Surface((60,66),pg.SRCALPHA)
    d.ellipse(s,"#4159337f",(9,56,48,8))
    d.polygon(s,INK,[(12,60),(21,21),(39,21),(48,60)])
    d.polygon(s,"#fddd92",[(14,58),(22,23),(38,23),(46,58)])
    d.polygon(s,"#dfa259",[(15,57),(23,27),(28,27),(24,57)])
    for k in range(22):
        y=32+k%8*3
        x=20+k*17%19
        d.rect(s,"#d58e4b",(x,y,3,1))
    d.polygon(s,INK,[(13,29),(30,12),(47,29)])
    d.polygon(s,"#bb4532",[(16,28),(30,14),(44,28)])
    d.polygon(s,"#e77539",[(16,28),(30,14),(32,17),(22,28)])
    for x in (24,33):
        d.rect(s,INK,(x,34,4,6))
        d.rect(s,"#acdfd5",(x+1,35,2,4))
    d.rect(s,INK,(25,45,11,15),border_radius=4)
    d.rect(s,"#a05d30",(26,47,9,13),border_radius=3)
    d.rect(s,"#fac355",(32,51,2,2))
    for i in range(4):
        a=(i+frame/48)*math.pi*.5
        dx,dy=math.cos(a),math.sin(a)
        def point(r,h):
            return round(30+r*dx-h*dy),round(27+r*dy+h*dx)
        d.polygon(s,"#fff0b3",[point(7,0),point(25,0),point(25,6),point(7,3)])
        for r in range(8,26,4):
            d.line(s,"#c17b40",point(r,0),point(r,2+r//6))
        d.line(s,INK,point(0,0),point(26,0),2)
        d.line(s,INK,point(7,3),point(25,6))
    d.circle(s,INK,(30,27),4)
    d.circle(s,"#e89634",(30,27),3)
    d.circle(s,"#ffe8a0",(29,26),1)
    return pg.transform.scale_by(s,3)


def flourishes(game):
    """Subtle, walk-through environmental animation below the character pass."""
    t=game.anim_t
    s=game.screen
    cx,cy=math.floor(game.cam.x),math.floor(game.cam.y)
    for kind,gx,gy in game.world.area.props:
        if kind != "windmill":
            continue
        if any(("farm",xx,yy) in game.world.tilled or (xx,yy) in game.world.farm_objects
               for xx in range(gx-2,gx+3) for yy in range(gy-3,gy+2)):
            continue
        x,y=gx*TILE-cx,gy*TILE-cy
        if -100<x<1370 and -130<y<900:
            s.blit(windmill(int(t*10)%48),(x-66,y-147))
    for gx in (12,23):
        # A short rope of pennants suspended above the walkable fence.
        if any(("farm",gx+i,10) in game.world.tilled for i in range(6)):
            continue
        x0,y0=gx*TILE-cx,10*TILE-cy-10
        for x in (x0,x0+240):
            d.rect(s,INK,(x-4,y0,9,42))
            d.rect(s,"#bd6532",(x-2,y0,5,40))
            d.rect(s,"#ffe298",(x-3,y0-3,7,6))
        points=[]
        for i in range(11):
            x=x0+i*24
            y=y0+round(12*math.sin(i*math.pi/10))
            points.append((x,y))
            if i in (0,10):
                continue
            color=("#f77844","#ffed9d","#38a88a","#e94d4f")[i%4]
            sway=round(math.sin(3*t+i)*3)
            d.polygon(s,"#774032",[(x-10,y),(x+10,y),(x+sway,y+18)])
            d.polygon(s,color,[(x-8,y+1),(x+8,y+1),(x+sway,y+15)])
        d.lines(s,"#603729",False,points,2)
    if game.time.season!="Winter" and 350<game.time.minutes<1160:
        for i in range(12):
            phase=i*8.6+t
            x=round(60+(i*353)%1790+math.cos(phase*.8)*65)-cx
            y=round(340+(i*107)%420+math.sin(phase)*40)-cy
            w=round(3+3*abs(math.sin(phase*9)))
            col=("#f7806c","#fff8a5","#ebd3ff")[i%3]
            for dx in (-w,1):
                d.ellipse(s,col,(x+dx,y-w,w,w+2))
            d.line(s,"#663631",(x,y-2),(x,y+3),2)


@lru_cache(None)
def farm_sign():
    from .wood import panel
    s=pg.Surface((106,58),pg.SRCALPHA)
    d.rect(s,INK,(48,17,10,41))
    d.rect(s,"#dc863b",(50,17,6,39))
    panel(s,(0,0,106,38),"wood")
    text(s,"奶娃农场",(53,19),17,INK,"center",True)
    return s
