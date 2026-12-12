"""Small pixel art fallback set for a source checkout without media files."""
import math
import pygame as pg


def meadow():
    s=pg.Surface((320,180))
    s.fill("#73d8f0")
    d=pg.draw
    for i in range(20):
        d.circle(s, "#fffbce", (i*19,83-i%4*3),16)
    for i in range(9):
        x=i*43
        d.polygon(s,"#539791",[(x-46,123),(x,70+i%3*10),(x+46,123)])
        d.circle(s,"#558635",(x,114),17)
    d.rect(s,"#a9cc52",(0,117,320,64))
    d.polygon(s,"#ffd078",[(163,117),(174,117),(240,180),(130,180)])
    for i in range(350):
        x,y=i*47%320,120+(i*17)%61
        if abs(x-169)<(y-115)*.9:
            continue
        d.rect(s,("#fff9e2","#ff9466","#6da048","#7eb257")[i%4],(x,y,2,2))
    return s


def trinket(s, name):
    d = pg.draw
    ink = "#572e22"
    if name == "naishi":
        from .character_images import portrait
        s.blit(portrait("naishi", s.get_width()), (0, 0))
    elif name=="loofah_soup":
        d.ellipse(s, ink,(1,9,26,15))
        d.ellipse(s,"#a7dff5",(2,9,24,13))
        d.ellipse(s,"#fff5c8",(1,7,26,10))
        d.ellipse(s,"#98ba56",(4,8,20,7))
        for x in (6,11,17):
            d.circle(s,"#317850",(x,11),2)
            d.line(s,"#fff6da",(x,5),(x+2,2))
    else:
        for x,y in ((2,10),(9,5),(17,4),(26,10)):
            pts=[(13,24),(x,y),(min(27,x+6),y+4),(16,24)]
            d.polygon(s,"#7fba55",pts)
            d.polygon(s,"#325733",pts,1)
        d.rect(s,"#a67542",(8,21,13,4))
