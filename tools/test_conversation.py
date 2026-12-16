"""Headless input and transaction regressions. Run python tools/test_conversation.py."""
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import Mock, patch


def run():
    import pygame as pg
    from src.core.content import QUESTS
    from src.farmbook import CLAIM, TAB_RECTS, rows
    from src.game import Game
    from src.guests import GUESTS
    from src.quests import QuestMenu
    from src import ui_kit, wood
    from src.ui.conversation import CHOICES, CLOSE, NEXT, dialogue_pages
    from src.villagers import VILLAGERS

    game = Game()
    game.begin_play()
    game.fade = 0
    game.player_action = Mock()  # no modal input may leak to a farm tool
    game.trigger_meme = Mock()   # tools/test_guests.py separately checks real clips
    p1, p2 = game.players

    def send(event, **kwargs):
        pg.event.post(pg.event.Event(event, **kwargs))
        game.handle_events()
        game.step(.02)
        game.draw()
        game.player_action.assert_not_called()

    def press(key, repeat=False):
        send(pg.KEYDOWN, key=key, repeat=repeat, unicode="", mod=0)

    def click(rect):
        send(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)

    try:
        guest = VILLAGERS[0]
        seed = "seed:" + guest.seed
        before = p2.inv.count(seed)
        game._start_skit(guest, 1)
        click(CLOSE)
        assert game.state == "play" and guest.key not in game.village_met
        game._start_skit(guest, 1)
        send(pg.MOUSEMOTION, pos=CHOICES[1].center)
        assert game._choice == 1
        click(CHOICES[1])
        assert game._reaction == 2 and guest.key in game.village_met
        assert p2.inv.count(seed) == before + 1
        click(NEXT)
        assert game.state == "play"
        game._start_skit(guest, 1)
        press(p2.keys["action"])
        press(pg.K_ESCAPE)
        assert game.state == "play" and p2.inv.count(seed) == before + 1

        p1.inv.add("tomato")
        count = p1.inv.count("tomato")
        game.start_guest("whale")
        click(CHOICES[0])
        assert game._guest_phase == "thinking"
        click(CLOSE)
        assert game.state == "play" and p1.inv.count("tomato") == count

        task = GUESTS["candy"]["tasks"][0]
        game.start_guest("candy")
        click(CHOICES[0])
        assert game._candy_active
        click(NEXT)
        game.valley[task["metric"]] = task["goal"]
        gold = game.gold
        game.start_guest("candy")
        press(pg.K_RETURN)
        assert game._candy_stage == 1 and game.gold == gold + task["gold"]
        press(pg.K_ESCAPE)
        assert game.state == "play"

        press(pg.K_h)
        click(TAB_RECTS[2])
        click(rows(2)[1])
        lumber = QUESTS["lumber"]
        p2.inv.add(lumber["item"], lumber["qty"])
        stock, gold = game._count_all(lumber["item"]), game.gold
        click(CLAIM)
        press(pg.K_RETURN)
        assert game.valley["wood"] and game.gold == gold + lumber["gold"]
        assert game._count_all(lumber["item"]) == stock - lumber["qty"]
        press(pg.K_ESCAPE)

        game.state = "dialogue"
        game.dialogue_text = "Mira: 今天小镇的委托已经更新啦。"
        game.draw()
        send(pg.MOUSEBUTTONDOWN, button=1, pos=(1, 1))
        assert game.state == "dialogue"
        click(game.ui.dialogue_hit[1])
        assert game.state == "play"
        game.state = "dialogue"
        press(pg.K_ESCAPE)
        assert game.state == "play"

        # A long Chinese word, blank lines and the tail survive a page turn.
        body = "奶" * 48 + "，今天天气不错。\n\n第三行\n第四行\n第五行\n最后一行，别漏掉！"
        pages = dialogue_pages(body, 18, 640, 5)
        assert len(pages) == 2
        assert "".join(line for page in pages for line in page) == body.replace("\n", "")
        assert all(wood.font(18).size(line)[0] <= 640 for page in pages for line in page)
        game.state = "dialogue"
        game.dialogue_text = "Mira: " + body
        game.draw()
        first_box = game.ui.dialogue_hit[1].copy()
        press(p1.keys["action"], repeat=True)
        assert game.state == "dialogue" and game.ui.dialogue_page == 0
        with patch.object(ui_kit, "blit_text", wraps=ui_kit.blit_text) as painted:
            click(first_box)
        assert game.state == "dialogue" and game.ui.dialogue_page == 1
        assert any("最后一行" in call.args[2] for call in painted.call_args_list)
        assert game.ui.dialogue_hit[1] == first_box
        send(pg.MOUSEWHEEL, y=-1, x=0)
        assert game.state == "dialogue" and game.ui.dialogue_page == 1
        send(pg.MOUSEWHEEL, y=1, x=0)
        assert game.ui.dialogue_page == 0
        press(pg.K_PAGEDOWN)
        assert game.ui.dialogue_page == 1
        press(pg.K_ESCAPE)
        game.state = "dialogue"
        game.draw()
        assert game.ui.dialogue_page == 0
        press(p2.keys["action"])
        assert game.ui.dialogue_page == 1
        click(first_box)
        assert game.state == "play"

        game.state = "quest"
        game.quest = board = QuestMenu(game, p1)
        game.active_quests = []
        game.quest_offers = [dict(item="wood", qty=i + 1, reward=80, npc="Mira")
                             for i in range(board.VIS + 2)]
        send(pg.MOUSEWHEEL, y=1, x=0)
        assert board.sel == len(game.quest_offers) - 1
        _, close, submit, cancel, visible = board._layout(len(game.quest_offers))
        index = min(visible)
        pick = game.quest_offers[index]
        click(visible[index])
        assert board.sel == index and not game.active_quests
        click(submit)
        assert game.active_quests == [pick] and board.sel == 0
        click(cancel)
        assert not game.active_quests and pick in game.quest_offers
        game.quest_offers = [pick]
        press(pg.K_RETURN)
        p1.inv.add("wood", pick["qty"])
        stock, gold = game._count_all("wood"), game.gold
        press(pg.K_RETURN, repeat=True)
        assert game.active_quests and game.gold == gold
        from src.npc import MAX_FRIEND
        game.world.friend[pick["npc"]] = MAX_FRIEND
        with patch.object(wood, "text", wraps=wood.text) as painted:
            press(pg.K_RETURN)
        assert game.gold == gold + pick["reward"]
        assert game._count_all("wood") == stock - pick["qty"] and not board._rows()
        assert any(f"+{pick['reward']} G" in str(call.args[1]) and
                   "好感已满" in str(call.args[1]) for call in painted.call_args_list)

        # Rolled requests can coincide. Cancelling must preserve both copies.
        game.active_quests = [pick]
        game.quest_offers = [dict(pick)]
        board.cancel()
        assert game.quest_offers == [pick, pick]

        # Same goods, different villagers: a P2 hand-in must credit the
        # selected requester, not the first matching row on the host.
        other = dict(pick, npc="Fah")
        game.quest_offers = [pick, other]
        legacy = {k: v for k, v in pick.items() if k != "npc"}
        game._net_quest_op("accept", legacy)
        assert not game.active_quests
        game._net_quest_op("accept", other)
        assert game.active_quests == [other]
        game._net_quest_op("accept", legacy)
        assert game.active_quests == [other, pick]
        game._net_quest_op("cancel", pick)
        assert game.active_quests == [other] and game.quest_offers == [pick]
        game.active_quests.insert(0, game.quest_offers.pop())
        game.world.friend["Fah"] = 0
        p2.inv.add("wood", other["qty"])
        gold = game.gold
        game._net_quest_op("turnin", other)
        assert game.world.friend["Fah"] > 0 and game.gold == gold + other["reward"]
        assert game.active_quests == [pick]
        game._net_quest_op("turnin", other)
        assert game.active_quests == [pick] and game.gold == gold + other["reward"]
        game.quest_offers.append(dict(pick))
        game._net_quest_op("cancel", pick)
        assert game.quest_offers == [pick, pick]
        click(board._layout(2)[1])
        assert game.state == "play"
        # The demo route promises F6 even inside a resident conversation.
        before_demo = game.gold, list(game.quest_offers)
        press(pg.K_F9)
        assert game.demo and game.state == "showcase"
        press(pg.K_ESCAPE)
        game._start_skit(VILLAGERS[0], 0)
        assert game.state == "village"
        press(pg.K_F6)
        assert not game.demo and game.state == "play"
        assert (game.gold, game.quest_offers) == before_demo
        print("PASS: dialogue paging, gifts, demo exit, local/LAN hand-ins and click isolation")
    finally:
        game.net_stop()
        pg.quit()


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    with tempfile.TemporaryDirectory(prefix="milk-dialogue-") as temp:
        os.environ.update(APPDATA=temp, XDG_DATA_HOME=temp, HOME=temp, HD_NO_EXTERNAL="1",
                          SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", HD_STRICT_HOOKS="1")
        run()
