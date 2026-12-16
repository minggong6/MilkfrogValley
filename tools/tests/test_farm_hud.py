"""Safe smoke checks: use the real co-op screen with temporary inventories."""
from contextlib import contextmanager
from unittest.mock import patch

import pygame as pg

from src import farm_hud as hud
from src.inventory import HOTBAR_SIZE, Inventory
from src.inventory_screen import CLOSE, ROWS, InventoryScreen
from src.settings import P1_KEYS, P2_KEYS
from src.timesystem import TimeSystem
from src.ui.meme_overlay import MemeOverlay


def run(g, check, H):
    @contextmanager
    def fresh():
        original = [p.inv for p in g.players]
        old = g.state, g.inv_screen, g.gold, g.net_mode, g.time, g.weather
        try:
            g.state, g.net_mode, g.time, g.weather = "play", None, TimeSystem(), "sunny"
            for player in g.players:
                player.inv = Inventory()
            g.inv_screen = InventoryScreen(g)
            # Other domains can leave a sleep cut-in over the world. Start with
            # a fresh overlay so draw() actually renders these screens.
            with patch.object(g, "meme", MemeOverlay()):
                yield g.inv_screen
        finally:
            g.state, g.inv_screen, g.gold, g.net_mode, g.time, g.weather = old
            for player, inv in zip(g.players, original):
                player.inv = inv

    def press(screen, key, repeat=False):
        screen.handle_event(pg.event.Event(pg.KEYDOWN, key=key, repeat=repeat))

    def click(screen, rect, button=1):
        screen.handle_event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=button, pos=rect.center))
        screen.handle_event(pg.event.Event(pg.MOUSEBUTTONUP, button=button, pos=rect.center))

    def trays():
        with fresh():
            for i, player in enumerate(g.players):
                other = g.players[1-i].inv
                previous = other.selected
                assert hud.click_hotbar(g, hud.slot_rect(i, 3, False).center)
                assert player.inv.selected == 3 and other.selected == previous
                assert hud.click_hotbar(g, hud.slot_rect(i, 3, True).midtop)
                assert hud.click_hotbar(g, hud.slot_rect(i, HOTBAR_SIZE-1, False).center)
                assert hud.click_hotbar(g, hud.hotbar_rect(i).topleft)
                assert player.inv.selected == 3
                x, y = hud.slot_rect(i, 3, True).midtop
                with patch.object(g, "player_action") as action:
                    pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=(x, y-12)))
                    g.handle_events()
                    action.assert_not_called()
            assert not hud.click_hotbar(g, g.screen.get_rect().center)
            pos = hud.slot_rect(0, 2, False).center
            g.state = "inventory"
            assert not hud.click_hotbar(g, pos)
            g.state = "play"
            for mode in ("host", "client"):
                g.net_mode = mode
                assert not hud.click_hotbar(g, pos)
                assert g.players[0].inv.selected == 3

    def full_bar_cycle():
        with fresh():
            inv = g.players[0].inv
            for key, expected in (
                (pg.K_4, ["seed:carrot", "seed:strawberry", "seed:sunflower", "seed:potato",
                          "seed:pepper", "seed:corn", "seed:tomato", "seed:starfruit"]),
                (pg.K_5, ["carrot", "tomato", "potato", "corn"]),
                (pg.K_6, ["wood", "stone", "iron", "weed"]),
            ):
                for item in expected:
                    if not inv.count(item):
                        inv.add(item, 2)
                before = inv.items.copy()
                seen = []
                for _ in range(len(expected)+1):
                    g.on_keydown(key)
                    seen.append(inv.selected_entry()[1])
                assert seen == expected + expected[:1], seen
                assert inv.items == before
            assert hud.message_text("Harvested corn!").startswith("收获玉米")
            assert hud.message_text("Player 1 sold 3 x Potato (+240g)") == "售出 土豆 × 3，金币 +240"

    def keyboard_and_preview():
        with fresh() as scr:
            p = g.players[0]
            for item in ("wood", "seed:pepper", "corn", "potato", "stone"):
                p.inv.add(item)
            g._open_inventory()
            left, right = scr.panes
            press(scr, P1_KEYS["down"])
            press(scr, P1_KEYS["down"], repeat=True)
            assert left.cursor == ("bp", 0)
            press(scr, P1_KEYS["action"])
            pos = left.slot_rect("bp", 2).center
            scr.handle_event(pg.event.Event(pg.MOUSEMOTION, pos=pos))
            with patch("pygame.mouse.get_pos", return_value=pos), \
                    patch.object(left, "_entry_info", wraps=left._entry_info) as info:
                g.draw()
                info.assert_called_with(("item", "potato"))
                H.shot(g, "farm_inventory_preview")
                assert left.held == left.cursor == ("bp", 0)
                assert right.cursor == ("hot", 0)
                press(scr, P1_KEYS["right"])
                g.draw()
                info.assert_called_with(("item", "corn"))
                assert left.held == ("bp", 0) and left.cursor == ("bp", 1)

    def co_op():
        with fresh() as scr:
            g._open_inventory()
            left, right = scr.panes
            for p in g.players:
                for key in ("tomato", "strawberry", "wood", "carrot"):
                    p.inv.add(key, 5)
            before = [p.inv.hotbar() + p.inv.backpack() for p in g.players]
            press(scr, P1_KEYS["right"])
            press(scr, P1_KEYS["down"])
            press(scr, P1_KEYS["action"])
            press(scr, P1_KEYS["action"], repeat=True)
            press(scr, P2_KEYS["action"])
            assert left.held == ("bp", 1) and right.held == ("hot", 0)
            press(scr, P1_KEYS["up"])
            assert left.cursor == ("hot", 1)
            scr.update(0.1)
            g.draw()
            H.shot(g, "farm_inventory_coop")
            press(scr, P1_KEYS["action"])
            click(scr, right.slot_rect("bp", 2))
            for i, (src, dst) in enumerate(((1, HOTBAR_SIZE+1), (0, HOTBAR_SIZE+2))):
                expected = before[i]
                expected[src], expected[dst] = expected[dst], expected[src]
                inv = g.players[i].inv
                assert inv.hotbar() + inv.backpack() == expected
                assert inv.count("wood") == 5
            assert left.held is right.held is None

    def cancel():
        with fresh() as scr:
            g._open_inventory()
            left, right = scr.panes
            with patch.dict(P2_KEYS, {"action": pg.K_z}):
                press(scr, pg.K_z)
                click(scr, left.slot_rect("hot", 3))
                click(scr, right.bounds, button=3)
                assert left.held == ("hot", 3) and right.held is None
                press(scr, pg.K_z)
            press(scr, pg.K_ESCAPE)
            assert g.state == "inventory" and left.held is right.held is None
            click(scr, CLOSE)
            assert g.state == "play"
            g._open_inventory()
            press(scr, pg.K_i)
            assert g.state == "play"

    def scroll():
        with fresh() as scr:
            g._open_inventory()
            left, right = scr.panes
            for i in range((ROWS + 1) * HOTBAR_SIZE + 4):
                left.inv.add(f"sample_{i}", i+1)
            press(scr, P1_KEYS["down"])
            with patch("pygame.mouse.get_pos", return_value=left.bounds.center):
                scr.handle_event(pg.event.Event(pg.MOUSEWHEEL, y=-99))
            assert left.bp_top == 2 and right.bp_top == 0
            assert left.cursor == ("bp", 2 * HOTBAR_SIZE)
            click(scr, left.slot_rect("bp", 2 * HOTBAR_SIZE))
            click(scr, left.slot_rect("bp", 2 * HOTBAR_SIZE + 1))
            assert left.inv.backpack()[2 * HOTBAR_SIZE] == ("item", "sample_22")
            g.draw()
            press(scr, pg.K_ESCAPE)
            g.players[0].inv = Inventory()
            g._open_inventory()
            g.draw()
            assert left.bp_top == 0 and left.cursor[0] == "hot"
            assert left._entry(left.cursor)

    def gold():
        with fresh():
            g.time.minutes = 24*60 + 10.0
            g.time.season_idx = 3
            g.gold = 1234567890123456789
            g.players[0].inv.add("seed:carrot", 10000)
            g.draw()
            assert g.ui._gold_disp == g.gold
            H.shot(g, "farm_hud_late")
            g.gold = 970
            g._open_inventory()
            g.draw()
            assert g.ui._gold_disp == 970
            press(g.inv_screen, pg.K_ESCAPE)
            g.gold = 219
            g.journal_open()
            g.draw()
            assert g.ui._gold_disp == 219

    def controls():
        with fresh():
            old = g.__dict__.get("_controls_expanded", True)
            try:
                g._controls_expanded = True
                open_rect = hud.controls_rect(g)
                g.draw()
                assert open_rect in g.hud_reserved()
                H.shot(g, "farm_controls_open")
                with patch.dict(P1_KEYS, {"action": pg.K_z}), \
                        patch.dict(P2_KEYS, {"up": pg.K_p}), \
                        patch.object(hud, "_keycap", wraps=hud._keycap) as drawn:
                    hud.controls_card(g, g.screen, open_rect)
                    codes = [call.args[0] for call in drawn.call_args_list]
                    assert pg.K_z in codes and pg.K_p in codes and pg.K_SPACE not in codes
                with patch.object(g, "player_action") as action:
                    def click_world(pos):
                        pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=pos))
                        g.handle_events()

                    # The card consumes clicks but only the header toggles it.
                    click_world(open_rect.center)
                    assert g._controls_expanded
                    click_world((open_rect.centerx, open_rect.top+17))
                    assert not g._controls_expanded
                    action.assert_not_called()
                    g.draw()
                    H.shot(g, "farm_controls_closed")
                    click_world(open_rect.center)
                    action.assert_called_once_with(0)

                    g.on_keydown(hud.CONTROLS_KEY)
                    assert g._controls_expanded
                    action.reset_mock()
                    with patch.dict(P1_KEYS, {"action": hud.CONTROLS_KEY}):
                        g.on_keydown(hud.CONTROLS_KEY)
                        action.assert_called_once_with(0)
                        assert g._controls_expanded

                for mode in ("host", "client"):
                    g.net_mode = mode
                    assert not hud.controls_key(g, hud.CONTROLS_KEY)
                    assert not hud.click_hotbar(g, open_rect.center)
            finally:
                g._controls_expanded = old

    def live_controls():
        from src.input_state import MovementInput
        with fresh(), patch.object(g, "_controls_expanded", True, create=True), \
                patch.object(g, "movement", MovementInput()):
            card = hud.controls_rect(g)
            assert card.bottom <= 339 and card.right <= g.screen.get_width()
            canvas = pg.Surface(card.size)
            local = canvas.get_rect()

            def draw():
                canvas.fill("black")
                hud.controls_card(g, canvas, local)
                return pg.image.tobytes(canvas, "RGB")

            with patch("pygame.key.get_pressed", return_value=H.Keys()):
                idle = draw()
                key = P1_KEYS["up"]
                g.movement.handle(pg.event.Event(pg.KEYDOWN, key=key), True, (P1_KEYS, P2_KEYS))
                held = draw()
                assert held != idle
                with patch("pygame.key.get_pressed", return_value=H.Keys([P2_KEYS["right"]])):
                    assert draw() not in (held, idle)
                    g.movement.handle(pg.event.Event(pg.WINDOWFOCUSLOST), True, (P1_KEYS, P2_KEYS))
                    assert draw() == idle
            assert pg.image.tobytes(hud._keycap(pg.K_PAGEUP, 0, False, 30), "RGB") != \
                pg.image.tobytes(hud._keycap(pg.K_PAGEDOWN, 0, False, 30), "RGB")

    def hud_profiles():
        first, second = g.players
        name = "小麦农场里的第一位居民"
        with fresh(), patch.object(g, "_controls_expanded", True, create=True), \
                patch.object(first, "appearance", {"naiwa": 1, "style": 2}), \
                patch.object(first, "name", name), patch.object(second, "name", "松子"), \
                patch.object(hud, "portrait", wraps=hud.portrait) as portraits, \
                patch.object(hud, "text", wraps=hud.text) as labels:
            hud.status(g, g.screen)
            hud.controls_card(g, g.screen, hud.controls_rect(g))
            assert portraits.call_args_list[0].args == ("naimao", 44)
            drawn = [call.args[1] for call in labels.call_args_list]
            assert "松子" in drawn and "P2 · 松子" in drawn
            player = next(label for label in drawn if label.startswith("小麦"))
            heading = next(label for label in drawn if label.startswith("P1 · "))
            assert player.endswith("…") and heading.endswith("…")
            assert hud.font(17, True).size(player)[0] <= 90
            assert hud.font(14, True).size(heading)[0] <= 78
            assert first.name == name

    check("hotbar consumes tray clicks only during local play", trays)
    check("number keys cycle every stack despite a full hotbar", full_bar_cycle)
    check("last-row navigation and hover preview preserve co-op selections", keyboard_and_preview)
    check("simultaneous co-op swaps reach exactly the requested slots", co_op)
    check("rebinding and per-pane cancel before closing", cancel)
    check("scroll, swap and reopen after the backpack shrinks", scroll)
    check("late clock, large stack and exact shared balance", gold)
    check("control card tracks rebindings, collapses and consumes only UI clicks", controls)
    check("control card shows simultaneous input and clears pressed keys on focus loss", live_controls)
    check("HUD portraits and player names follow the active profile without overwriting it", hud_profiles)
