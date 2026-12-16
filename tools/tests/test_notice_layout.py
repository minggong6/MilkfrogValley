"""Safe, real-game checks for the shared upper-middle notification lane."""
from unittest.mock import patch

import pygame as pg

from src import farm_hud
from src.notice_layout import BOTTOM, TOP, NoticeLane, message_card
from src.ui.meme_overlay import MemeOverlay


def run(g, check, H):
    def balanced():
        with patch.object(g, "state", "play"), patch.object(g, "meme", MemeOverlay()), \
                patch.object(g, "inv_screen", None), \
                patch.object(g, "toasts", []), patch.object(g.ui, "messages", []), \
                patch.object(g, "reduce_motion", True, create=True), \
                patch.object(g, "_almanac_open", True, create=True), \
                patch.object(g, "_hud_res_cur", [], create=True), \
                patch.object(g, "_hud_res", [], create=True), \
                patch.object(g, "_seltag_last", [], create=True), \
                patch.object(g, "_prompt_rects_last", [], create=True), \
                patch.object(g, "_popup_rects_last", [], create=True), \
                patch.object(g, "_toast_rects_last", [], create=True), \
                patch.object(g, "_feed_rects_last", [], create=True):
            g.toast("委托已完成！", "金币 +200", "carp")
            g.toast("小麦的新发现", "农场图鉴新增了一种鱼", "carp")
            g.ui.log("松子收获了 2 条鲤鱼")
            g.ui.log("小麦种下了胡萝卜")
            records = g.ui.messages[:]
            with patch.object(farm_hud, "strip", wraps=farm_hud.strip) as help_card:
                g.draw()
                assert help_card.call_count == 1  # static game controls stay in their original strip
            H.shot(g, "upper_middle_notices")
            screen = g.screen.get_rect()
            reserved = g.hud_reserved()
            rects = g._toast_rects_last + g._feed_rects_last
            assert g._toast_rects_last and g._feed_rects_last, rects
            assert all(screen.contains(r) and len(r.collidelistall(rects)) == 1 for r in rects)
            assert all(round(screen.h*TOP) <= r.top < r.bottom <= round(screen.h*BOTTOM) for r in rects)
            assert all(abs(r.centerx-screen.centerx) <= screen.w//8 for r in rects)
            assert all(r.collidelist(reserved) == -1 for r in rects)
            assert all(r in g._popup_avoid_rects() for r in rects)
            assert records == g.ui.messages and all(t[4] == t[5] for t in g.toasts)
            g.state = "inventory"
            g._open_inventory()
            before = len(g.toasts)
            g._on_update_ui_toasts(1.0)
            g.draw()
            assert len(g.toasts) == before and all(t[4] == t[5] for t in g.toasts)
            g.state = "play"
            g._on_update_ui_toasts(.5)
            assert all(t[5]-t[4] == .5 for t in g.toasts)

    def collision():
        for dims in ((1280, 720), (1024, 576), (854, 480), (640, 360)):
            view = pg.Rect(0, 0, *dims)
            centre = pg.Rect(view.w//2-60, view.h//12, 120, view.h//8)
            corners = (pg.Rect(0, 0, view.w//5, view.h//3),
                       pg.Rect(view.w*4//5, 0, view.w//5, view.h//3))
            avoid = (centre, *corners)
            lane = NoticeLane(view, avoid)
            for i in range(3):
                r = lane.place(max(190, view.w//3), max(24, view.h//11))
                if r is not None:
                    assert view.contains(r) and r.collidelist(avoid) == -1
            assert len(lane.reserved) > len(avoid)
            blocked = NoticeLane(view, [view])
            assert not blocked.place(190, 44)
            assert not blocked.place(view.w+10, 44)
            assert not blocked.place(190, view.h)
        text = "春天到了，" + "这是一行足够长的中英文混排提醒 Milkfrog Valley " * 10
        card = message_card(text, 425)
        assert 40 < card.get_width() <= 425 and card.get_height() == 60

    check("upper notifications share a clear lane; controls and modal wait are unchanged", balanced)
    check("notice layout avoids blocked bands and handles long CJK text on narrow views", collision)
