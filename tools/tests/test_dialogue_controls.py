"""Dialogue pages are navigation, not a second way to trigger a field action."""
from copy import copy
from unittest.mock import Mock, patch

import pygame as pg

from src.settings import P1_KEYS, P2_KEYS
from src.ui.conversation import dialogue_controls, speech_parts


def run(g, check, H):
    def controls():
        game = copy(g)
        game.ui = ui = copy(g.ui)
        ui.dialogue_hit = None
        game.audio = Mock()
        game.state = "dialogue"
        game.dialogue_text = "Mira: " + "\n".join("第%d行" % i for i in range(11))
        canvas = pg.Surface(g.screen.get_size())

        def draw():
            canvas.fill("#c0be85")
            ui.draw_dialogue(canvas, game.dialogue_text, still=True)
            return dialogue_controls(ui.dialogue_hit[1])

        def send(typ, **attrs):
            game._state_event_dialogue(pg.event.Event(typ, **attrs))

        def click(rect):
            send(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)

        back, forward, close = draw()
        box = ui.dialogue_hit[1].copy()
        assert ui.dialogue_total == 3 and ui.dialogue_page == 0
        click(back)
        send(pg.KEYDOWN, key=P2_KEYS["action"], repeat=True)
        assert ui.dialogue_page == 0 and not game.audio.play.called
        send(pg.MOUSEMOTION, pos=forward.center)
        assert ui.dialogue_pointer == forward.center
        click(forward)
        send(pg.KEYDOWN, key=P1_KEYS["action"])
        click(forward)
        assert ui.dialogue_page == 1 and game.audio.play.call_count == 1
        assert draw() == (back, forward, close)
        send(pg.KEYDOWN, key=pg.K_RIGHT)
        assert draw() == (back, forward, close)
        assert ui.dialogue_page == 2 and ui.dialogue_hit[1] == box
        send(pg.MOUSEWHEEL, y=-1)
        assert game.state == "dialogue" and ui.dialogue_page == 2
        click(back)
        draw()
        assert ui.dialogue_page == 1
        send(pg.KEYDOWN, key=pg.K_LEFT)
        draw()
        assert ui.dialogue_page == 0
        with patch.dict(P1_KEYS, action=pg.K_v):
            send(pg.KEYDOWN, key=pg.K_v)
            draw()
            assert ui.dialogue_page == 1
        click(close)
        assert game.state == "play" and ui.dialogue_hit is None
        game.state = "dialogue"
        draw()
        assert ui.dialogue_page == 0
        game.dialogue_text = "奶茶：我们再聊一会儿。"
        click(forward)
        assert game.state == "dialogue"
        _, _, close = draw()
        first = pg.image.tobytes(canvas, "RGB")
        draw()
        assert first == pg.image.tobytes(canvas, "RGB")
        click(ui.dialogue_hit[1])
        assert game.state == "play"

    def speaker():
        assert speech_parts("奶茶：碰面时间：12:30") == ("奶茶", "碰面时间：12:30", "naicha")
        assert speech_parts("Mira: 地点：村口。") == ("Mira", "地点：村口。", "naitu")
        assert speech_parts("Mira：来啦！") == ("Mira", "来啦！", "naitu")
        for message in ("提示：下雨了。", "12:30 去散步", "HTTP://test", ""):
            assert speech_parts(message) == (None, message, None)

    def keyboard_focus():
        game = copy(g)
        game.ui = ui = copy(g.ui)
        ui.dialogue_hit = None
        game.state = "dialogue"
        game.dialogue_text = "奶茶：" + "\n".join(f"第 {i} 句" for i in range(11))
        game.audio = Mock()

        def render():
            from src.ui.conversation import action_keys
            ui.draw_dialogue(game.screen, game.dialogue_text, still=True, keys=action_keys(game))

        def press(k, mod=0, repeat=False):
            game._state_event_dialogue(pg.event.Event(pg.KEYDOWN, key=k, mod=mod, repeat=repeat))

        render()
        with patch.dict(P2_KEYS, action=pg.K_k):
            press(pg.K_TAB)
            assert ui.dialogue_focus == "forward"
            press(pg.K_TAB, repeat=True)
            assert ui.dialogue_focus == "forward"
            press(pg.K_k)
            assert ui.dialogue_page == 1
            render()
            press(pg.K_TAB)
            press(pg.K_TAB, pg.KMOD_SHIFT)
            assert ui.dialogue_focus == "back"
            press(pg.K_k)
            assert ui.dialogue_page == 0
            render()
            press(pg.K_TAB, pg.KMOD_SHIFT)
            assert ui.dialogue_focus == "close"
            press(pg.K_k)
            assert game.state == "play"

    check("dialogue: keyboard can focus each real button and follow P2 rebinding", keyboard_focus)
    check("dialogue: stable controls, no burst skips, rebound keys and still frames", controls)
    check("dialogue: Chinese and English names preserve times and inner punctuation", speaker)
