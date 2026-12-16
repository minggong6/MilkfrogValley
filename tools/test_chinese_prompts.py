"""Headless smoke: common gameplay prompts render in Chinese on normal game screens."""
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch


def run():
    import pygame as pg
    from src import cooking, craft, storage, ui_kit
    from src.fishing import FishingState
    from src.game import Game
    from src.local_text import uses_cjk
    from src.settings import SCREEN_W, SCREEN_H

    game = Game()
    game.begin_play()
    p = game.players[0]

    def check_draw(draw, texts):
        with patch.object(ui_kit, "blit_text", wraps=ui_kit.blit_text) as blit:
            draw()
        for expected in texts:
            matches = [c.args for c in blit.call_args_list if expected in c.args[2]]
            assert matches, expected
            for _, face, value, _, pos in matches:
                metrics = face.metrics(value)
                assert all(m is not None for c, m in zip(value, metrics) if uses_cjk(c)), value
                assert 0 <= pos[0] < SCREEN_W and 0 <= pos[1] < SCREEN_H, (value, pos)

    try:
        game.shop.build(game.time.season, title="General Store")
        check_draw(lambda: game.ui.draw_shop(game.screen, game.shop), ("杂货店", "种子", "确认"))
        game.shop.build(game.time.season, allow_buy=False, title="Shipping Bin")
        check_draw(lambda: game.ui.draw_shop(game.screen, game.shop), ("出货箱", "一键出售"))
        p.inv.add("tomato", 2)
        game.shop.build_sell(p)
        check_draw(lambda: game.ui.draw_shop(game.screen, game.shop), ("出售物品", "番茄", "卖一组"))

        kitchen = cooking.CookingMenu(game, p)
        check_draw(lambda: kitchen.draw(game.screen), ("厨房", "煎蛋", "体力", "烹饪"))
        p.inv.add("egg", 1)
        kitchen.confirm()
        assert p.inv.count("fried_egg") == 1 and kitchen.msg == "已完成煎蛋！"

        workbench = craft.UpgradeMenu(game, p)
        check_draw(lambda: workbench.draw(game.screen), ("工作台", "工具升级", "道具制作", "锄头"))
        workbench.switch_tab()
        check_draw(lambda: workbench.draw(game.screen), ("巨型炸弹", "需要：", "制作"))

        chest = storage.StorageMenu(game, p, SimpleNamespace(store={}), title="FRIDGE")
        check_draw(lambda: chest.draw(game.screen), ("冰箱", "背包", "空空的", "搬整组"))
        chest.transfer()
        assert chest.msg.startswith("已存入") and sum(chest.chest.store.values()) == 1

        from src.wood import font
        face = font(15)
        long_word = "山羊奶与奶娃谷物语晚餐eeeeeeeeeeeeee"
        wrapped = game.ui._wrap(face, long_word, 95, max_lines=99)
        assert "".join(wrapped) == long_word and all(face.size(line)[0] <= 95 for line in wrapped)

        game.ui.log("已抛竿，等鱼上钩…")
        check_draw(lambda: game.ui.draw_messages(game.screen), ("等鱼上钩",))
        with patch.object(ui_kit, "outlined", wraps=ui_kit.outlined) as outlined:
            assert game._popup_surf("好感 +25", (255, 214, 140)).get_width() > 0
            assert all(outlined.call_args.args[0].metrics("好感"))
            game._popup_surf("+25", (255, 214, 140))
            assert outlined.call_args.args[0] is ui_kit.font(15, True)

        fish = FishingState()
        fish.cast()
        assert "抛竿" in fish.message
        with patch("src.fishing.random_fish", return_value="sardine"):
            fish.update(10)
        assert "上钩" in fish.message and fish.try_hook() == "sardine"
        assert "沙丁鱼" in fish.message

        print("PASS: shop, shipping bin, cooking, workbench, storage, CJK prompts and fishing")
    finally:
        game.net_stop()
        pg.quit()


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    with tempfile.TemporaryDirectory(prefix="milk-prompts-") as temp:
        os.environ.update(APPDATA=temp, XDG_DATA_HOME=temp, HOME=temp, HD_NO_EXTERNAL="1",
                          SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", HD_STRICT_HOOKS="1")
        run()
