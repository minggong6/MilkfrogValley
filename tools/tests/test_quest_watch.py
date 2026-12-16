"""The visible pin follows exactly one real quest, not an array position."""
from copy import copy
from unittest.mock import Mock

import pygame as pg

from src.quests import QuestMenu, restore_watch, watched


def run(g, check, H):
    def fixture():
        game = copy(g)
        game.ui = copy(g.ui)
        game.ui.messages = []
        game.audio = Mock()
        game.world = copy(g.world)
        game.world.friend = {}
        game.parts = None
        game._popup = Mock()
        game.emit = Mock()
        game.active_quests = [dict(item="wood", qty=4, reward=70, npc=n)
                              for n in ("Mira", "Kai")]
        game.quest_offers = [dict(item="copper", qty=3, reward=100)]
        game.gold = 300
        game.net_mode = None
        game.quest_watch = None
        game._count_all = lambda _: 4
        game._remove_all = Mock()
        game.state = "quest"
        game.quest = QuestMenu(game, game.players[0])
        return game, game.quest

    def press(game, key):
        game._state_event_quest(pg.event.Event(pg.KEYDOWN, key=key))

    def pin_and_withdraw():
        game, menu = fixture()
        mira, kai = game.active_quests
        press(game, pg.K_DOWN)
        press(game, pg.K_t)
        assert watched(game) is kai and game.quest_watch == restore_watch(game.active_quests, kai)
        assert game.gold == 300 and not game._remove_all.called
        game.active_quests.reverse()
        assert watched(game) is kai
        press(game, pg.K_UP)
        menu.draw(game.screen)
        _, _, _, cancel, _ = menu._layout(len(menu._rows()))
        point = menu._track_button(cancel).center
        game._state_event_quest(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=point))
        assert watched(game) is None
        game._state_event_quest(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=point))
        assert watched(game) is kai
        press(game, pg.K_x)
        assert game.active_quests == [mira] and kai in game.quest_offers and watched(game) is None
        press(game, pg.K_t)
        assert watched(game) is mira
        press(game, pg.K_RETURN)
        assert watched(game) is None and game.gold == 370 and game.emit.called
        game._remove_all.assert_called_once_with("wood", 4)

    def metadata_only():
        game, menu = fixture()
        pin = game.active_quests[1]
        game._disk_extensions = {"quest_watch": pin, "future_pref": {"enabled": True}}
        empty = game._collect_save(disk=True)
        assert "quest_watch" not in empty and empty["future_pref"] == {"enabled": True}
        assert "future_pref" not in game._collect_save()
        assert restore_watch(game.active_quests, {**pin, "qty": True}) is None
        assert restore_watch(game.active_quests, {**pin, "npc": "Fah"}) is None
        assert restore_watch(game.active_quests, None) is None
        assert restore_watch(game.active_quests, "wood") is None
        press(game, pg.K_DOWN)
        press(game, pg.K_t)
        assert watched(game) is pin
        assert game._collect_save(disk=True)["quest_watch"] == pin
        assert "quest_watch" not in game._collect_save()
        for mode in ("host", "client"):
            game.net_mode = mode
            game.net = Mock()
            press(game, pg.K_t)
            assert watched(game) is pin and not game.net.send.called and "本地" in menu.msg

    check("quest watch: selects exact requester, pointer unpins, leaving clears objective", pin_and_withdraw)
    check("quest watch: malformed old metadata and LAN cannot mutate the farm", metadata_only)
