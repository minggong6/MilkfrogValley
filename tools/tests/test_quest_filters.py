"""The town board filters views, never the game-owned arrays or LAN packets."""
from copy import copy
from types import SimpleNamespace
from unittest.mock import Mock

import pygame as pg

from src.inventory import Inventory
from src.quests import QUEST_FRIEND_PTS, QuestMenu


def run(g, check, H):
    def fixture():
        # Keep the smoke runner's actual inventories, events and rewards intact.
        game = copy(g)
        game.players = [copy(p) for p in g.players]
        for p, count in zip(game.players, (1, 5)):
            p.inv = Inventory()
            p.inv.add("wood", count)
        game.active_quests = [dict(npc=name, item="wood", qty=n, reward=120)
                              for name, n in (("Kai", 6), ("Fah", 8), ("Mira", 6))]
        game.quest_offers = [dict(npc="Elya", item="stone", qty=9, reward=88)]
        game.gold = 30
        game.net_mode = None
        game.world = SimpleNamespace(friend={})
        game.ui = copy(g.ui)
        game.ui.messages = []
        game.parts = None
        game._popup = Mock()
        game.emit = Mock()
        game.state = "quest"
        game.quest = QuestMenu(game, game.players[0])
        return game, game.quest

    def click(game, rect):
        game._state_event_quest(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center))

    def press(game, key):
        game._state_event_quest(pg.event.Event(pg.KEYDOWN, key=key))

    def filters_and_transactions():
        game, board = fixture()
        kai, fah, mira = game.active_quests
        original = list(game.active_quests)
        board.draw(game.screen)
        tabs = board._tabs(board._layout(4)[0])
        assert [len(rows) for rows in board._groups()] == [4, 2, 1, 1]
        click(game, tabs[1])
        assert board._rows() == [("turnin", kai), ("turnin", mira)]
        _, _, submit, _, rows = board._layout(2)
        click(game, rows[1])
        assert game.active_quests == original
        click(game, submit)
        assert game.active_quests == [kai, fah]
        assert game.world.friend == {"Mira": QUEST_FRIEND_PTS}
        assert game.gold == 150 and game._count_all("wood") == 0
        game.emit.assert_called_once_with("quest_done", p=game.players[0], quest=mira)
        assert not board._rows() and "Mira" in board.msg
        board.draw(game.screen)
        # Both rows used the same live stock. The other one is no longer ready.
        click(game, board._layout(0)[2])
        assert board.filter == 0 and game.gold == 150
        press(game, pg.K_LEFT)
        assert board._rows() == [("accept", game.quest_offers[0])]
        press(game, pg.K_RETURN)
        assert not game.quest_offers and not board._rows() and len(game.active_quests) == 3
        press(game, pg.K_LEFT)
        assert board._rows()[0][1] == kai
        press(game, pg.K_RETURN)
        assert "还差 6" in board.msg and game.gold == 150
        click(game, board._layout(3)[3])
        assert game.quest_offers == [kai] and len(game.active_quests) == 2
        press(game, pg.K_TAB)
        assert board._rows() == [("accept", kai)]
        assert game.gold == 150 and game.emit.call_count == 1

    def network_refresh():
        game, board = fixture()
        game.net_mode = "client"
        game.net = SimpleNamespace(send=Mock(), connected=True, error=None)
        press(game, pg.K_RIGHT)
        press(game, pg.K_DOWN)
        board.draw(game.screen)
        kai, fah, mira = game.active_quests
        game.active_quests = [dict(mira), dict(fah), dict(kai)]
        press(game, pg.K_RETURN)
        game.net.send.assert_called_once_with({"t": "menu", "m": "quest", "op": "turnin", "q": mira})
        assert board.sel == 0
        game.active_quests = [dict(kai)]
        press(game, pg.K_RETURN)
        assert game.net.send.call_count == 1 and "重新选择" in board.msg
        game.net.connected = False
        board.cancel()
        game.net = None
        board.confirm()
        assert game.active_quests == [kai] and game.gold == 30
        assert game._count_all("wood") == 6 and not game.emit.called and "未连接" in board.msg

    check("quest: shared stock, filters, receipts, withdrawal and empty states", filters_and_transactions)
    check("quest: stable request on LAN reorder; no stale or offline hand-in", network_refresh)
