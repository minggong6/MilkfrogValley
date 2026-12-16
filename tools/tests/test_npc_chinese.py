"""Local NPC lines retain their context and route to the right farmer."""
from types import SimpleNamespace
from unittest.mock import patch

from src import story_data as SD
from src.npc import GIFT_POINTS, NPC, speaker_key
from src.ui.conversation import speech_parts


def run(g, check, H):
    def catalogue():
        def chinese(text):
            return any("\u3400" <= ch <= "\u9fff" for ch in text)

        assert set(SD.LINES) == set(SD.RESTORE_LINES) == set(SD.COUPLE_LINES) == set(SD.VILLAGERS)
        for name, groups in SD.LINES.items():
            assert groups["any"] and groups["birthday"]
            assert all(groups.get(taste) for taste in GIFT_POINTS)
            phrases = ([ln for lines in groups.values() for ln in lines] +
                       [ln for lines in SD.RESTORE_LINES[name].values() for ln in lines] +
                       SD.COUPLE_LINES[name])
            assert all(chinese(ln) for ln in phrases)
            assert len(phrases) >= 21
        assert "{p}" in SD.LINES["Mira"]["morning"][0]
        assert "{p}" in SD.COUPLE_LINES["Mira"][1] and "{q}" in SD.COUPLE_LINES["Mira"][1]

    def speaker_and_gift():
        friend = {}
        mira = NPC("Mira", 9, 9, friend)
        mira.game = SimpleNamespace(_story_talker=1,
                                    players=[SimpleNamespace(name="一号"), SimpleNamespace(name="二号")],
                                    story_talked_today=set())
        mira.couple_line = True
        with patch("src.npc.random.choice", side_effect=lambda options: options[-1]):
            name, body, asset = speech_parts(mira.talk())
            assert name == "Mira" and asset == speaker_key("Mira:") == "naitu"
            assert "二号" in body and "一号" in body and "{" not in body
            assert mira.hearts == 5
            assert "Mira" in mira.talk() and mira.hearts == 5
            item = "blueberry"
            assert mira.gift_taste(item) == "love"
            spoken = mira.give_gift(item)
            assert "（非常喜欢）" in spoken and "loves it" not in spoken
            assert mira.hearts == 5 + GIFT_POINTS["love"]
            mira.game._story_is_birthday = lambda name: True
            mira.give_gift(item)
            assert mira.hearts == 5 + 5 * GIFT_POINTS["love"]

    def world_labels():
        from copy import copy
        from src import assets, ui_kit
        from src.settings import AREA_TOWN, P1_KEYS, TILE
        from src.wood import font
        import pygame as pg

        game = copy(g)
        game.world = copy(g.world)
        game.world.current = AREA_TOWN
        game.players = [copy(p) for p in g.players]
        game.cam = SimpleNamespace(x=0, y=0)
        game._hud_res = []
        game._hud_res_cur = []
        game._interactables = lambda: [(8, 5, "quest")]
        game._prompt_extras = lambda: []
        game.players[0].x, game.players[0].y = 8.5*TILE, 5.5*TILE
        game.players[1].x, game.players[1].y = 21.5*TILE, 15.5*TILE
        with patch.dict(P1_KEYS, action=pg.K_SPACE), patch.object(ui_kit, "key_pill", wraps=ui_kit.key_pill) as pill:
            game.draw_prompts()
            assert pill.call_args.args[1] == "空格"
            assert pill.call_args.kwargs["fnt"] is font(12, True)
        names = {b[-1] for b in game.world.area.buildings}
        assert {"Shop", "Quests", "Temple"} <= names
        with patch("src.wood.font", wraps=font) as f:
            for i, name in enumerate(("Shop", "Quests", "Temple")):
                params = (240+i, 192, (126, 110, 120), (88, 20, 38), name)
                s = assets.building_sprite(*params)
                assert assets.building_sprite(*params) is s
            assert f.call_count == 3

    check("NPC Chinese: all 8 town names retain contexts and gift reactions", catalogue)
    check("Town signs: render localized glyphs and keep LAN building IDs unchanged", world_labels)
    check("NPC Chinese: second-player names interpolate and gift/date mechanics stay intact", speaker_and_gift)
