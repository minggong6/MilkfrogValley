"""Shared shipping/shop panel geometry for drawing and pointer actions."""
import pygame as pg

from .settings import SCREEN_H, SCREEN_W

VISIBLE, PITCH, ROW_H = 9, 30, 26
PANEL = pg.Rect((SCREEN_W - 540) // 2, (SCREEN_H - 420) // 2, 540, 420)
CLOSE = pg.Rect(PANEL.right - 49, PANEL.top + 12, 32, 28)
CONFIRM = pg.Rect(PANEL.right - 154, PANEL.bottom - 69, 134, 34)
BACK = pg.Rect(PANEL.right - 259, PANEL.bottom - 69, 95, 34)
SALE = pg.Rect((SCREEN_W-500)//2, (SCREEN_H-238)//2, 500, 238)
SALE_CANCEL = pg.Rect(SALE.x + 48, SALE.bottom - 60, 160, 37)
SALE_CONFIRM = pg.Rect(SALE.right - 208, SALE.bottom - 60, 160, 37)


def rows(shop):
    from .ui import scroll_window

    total = len(shop.options)
    start, end = scroll_window(total, VISIBLE, shop.sel % max(1, total))
    return start, end, tuple((i, pg.Rect(PANEL.x + 20, PANEL.y + 46 + (i-start)*PITCH,
                                     PANEL.w - 50, ROW_H)) for i in range(start, end))
