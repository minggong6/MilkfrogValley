"""Localize real HUD, toast and popup output without mutating saved or wire text."""
import argparse
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness


def _pixels(surface):
    return surface.get_size(), harness.pygame.image.tobytes(surface, "RGBA")


def _surface_tests():
    pg = harness.pygame
    from src.farm_hud import message_text
    from src.hint_translation import display_hint
    from src.ui import UI

    pg.font.init()
    cases = {
        "Sleeping... a new day begins.": "正在休息，新的一天即将开始。",
        "Find 8 eggs around town in 60 seconds!": "在 60 秒内到镇上找到 8 枚彩蛋！",
        "Say hi to everyone in town. New friends appear in Journal (J) > Friends":
            "跟镇上的居民打个招呼。打开日志（J），在「好友」页查看新朋友。",
        "Fah, Grandpa Somchai, Kai and Luna have moved in. See Journal (J) > Friends":
            "Fah、Somchai 爷爷、Kai 和 Luna 搬来了。打开日志（J）查看「好友」。",
        "Bring goods to the board in the town square to restore the valley":
            "把物资送到小镇广场的公告板，帮助重建山谷。",
        "1 achievement from earlier play recorded in the Journal (no reward).":
            "日志已补记 1 项以往成就，不重复发放奖励。",
        "Your artisan machines finished 23 batches overnight!": "加工机器昨夜完成了 23 批产品。",
        "Artisan  (+100g)": "初露手艺（+100 金币）",
        "Achievement unlocked! Artisan (+100g)": "解锁成就：初露手艺（+100 金币）",
        "Untitled story  (+100g)": "Untitled story  (+100g)",
        "Honey tomorrow": "蜂蜜 · 明天可取",
        "Melon Wine in 2 days": "甜瓜酒 · 2 天后可取",
        "Cheese Wheel in 3h 09m": "圆奶酪 · 3 小时 9 分钟后可取",
        "Cheese Wheel in ~3h": "圆奶酪 · 约 3 小时后可取",
        "Mayonnaise in 9m": "蛋黄酱 · 9 分钟后可取",
        "Melon Jam: ready tomorrow": "甜瓜果酱 · 明天可取",
        "Cheese Wheel: 3h 20m left": "圆奶酪 · 3 小时 20 分钟后可取",
        "Fill: Melon Jam": "投料制作：甜瓜果酱",
        "Collect Cheese Wheel!": "收取：圆奶酪",
        "Picked up the Preserves Jar.": "已收回腌制罐。",
        "Quality fertilizer: chance of a double harvest!": "已施优质肥料，有机会获得双倍收成！",
        "Auto-Collector gathered 2 duck egg, 1 goat milk from your animals! (1 large!)":
            "收集器已收取：鸭蛋 ×2、羊奶 ×1。双份加成额外获得 1 份。",
        "The Cow is loved by you both today! (bonus affection)": "你们今天都摸了摸奶牛，额外提高了好感！",
        "The Cow nuzzles Ceeyu. (already petted today)": "奶牛蹭了蹭Ceeyu。（今天已抚摸过）",
        "Clock pet in 3m": "Clock pet in 3m",
        "Alex loves you!": "Alex loves you!",
        "+42g": "+42 金币",
        "WASD / F11": "WASD / F11",
        "P2 早上好": "P2 早上好",
    }
    ui = UI()
    for raw, zh in cases.items():
        assert display_hint(raw) == message_text(raw) == zh, (raw, display_hint(raw))
        ui.log(raw)
        assert ui.messages[-1][0] == raw
        assert _pixels(ui._msg_surf(raw, 360)) == _pixels(ui._msg_surf(zh, 360))
    from src.progress import ACH

    for data in ACH.values():
        title, gold = data["title"], data["gold"]
        raw = f"{title}  (+{gold}g)"
        observed = display_hint(raw)
        assert title not in observed and f"+{gold} 金币" in observed, (raw, observed)
    print(f"PASS  {len(cases)} 短提示、{len(ACH)} 个成就展示名、动态占位、字体像素和原始消息保留。")


def _integration():
    from src import savegame
    from src.animals import Animal
    from src.hint_translation import display_hint
    from src.settings import AREA_FARM, AREA_COOP
    from src.systems.artisan_system import _ks
    from tests.test_farming import _face, _free_tiles, _select, _select_tool

    home = Path(savegame.save_location())
    assert home.is_relative_to(harness._TMP)
    g = harness.s_boot()
    assert g.new_game()
    g.warp(AREA_FARM, (12, 12))
    p = g.players[0]
    p.name = "青禾"
    tile = _free_tiles(g, 1)[0]
    kind = "machine_cheese_press"
    gx, gy = tile
    _face(harness, g, p, *tile)
    g.fade = 0.0
    g._update_camera(g.world.area)

    def line(raw, localized):
        record = g.ui.messages[-1][0]
        assert record == raw, (record, raw)
        assert display_hint(record) == localized, (record, display_hint(record))
        assert _pixels(g.ui._msg_surf(record, 360)) == _pixels(g.ui._msg_surf(localized, 360))

    def float_text(raw, localized):
        record = next((r for r in reversed(g.popups) if r[2] == raw), None)
        assert record is not None, g.popups
        assert _pixels(g._popup_surf(raw, record[3])) == _pixels(g._popup_surf(localized, record[3]))

    # Use the game action path and actual inventory, jobs and contextual text.
    p.inv.add(kind, 1)
    _select(harness, p, kind)
    g.player_action(0)
    assert g.world.farm_objects[tile] == kind
    line("Placed a Cheese Press. Face it and press Action holding milk or goat milk.",
         "已放置压奶酪机。手持牛奶或羊奶，面向它按使用键。")
    _select_tool(harness, p, "hoe")
    g.player_action(0)
    float_text("Needs milk or goat milk", "需要牛奶或羊奶")
    p.inv.add("milk", 1)
    _select(harness, p, "milk")
    g.player_action(0)
    line("青禾 put Milk in the Cheese Press: Cheese Wheel ready in ~3h.",
         "青禾把牛奶放进压奶酪机，约 3 小时后可取圆奶酪。")
    assert g.artisan_jobs[_ks(gx, gy)]["out"] == "cheese_wheel"
    _select_tool(harness, p, "hoe")
    g.player_action(0)
    float_text("Cheese Wheel in 3h 20m", "圆奶酪 · 3 小时 20 分钟后可取")
    hinted, tint = g._art_prompt_text(p, kind, g.artisan_jobs[_ks(gx, gy)])
    assert hinted == "Cheese Wheel: 3h 20m left"
    assert _pixels(g._art_pill(hinted, tint)) == _pixels(
        g._art_pill("圆奶酪 · 3 小时 20 分钟后可取", tint))
    g.draw()
    harness.shot(g, "hint-processing")
    g._on_new_day_artisan()
    line("Your artisan machines finished 1 batch overnight!", "加工机器昨夜完成了 1 批产品。")
    g.player_action(0)
    assert p.inv.count("cheese_wheel") == 1
    line("青禾 collected 1 Cheese Wheel from the Cheese Press.", "青禾从压奶酪机收取了圆奶酪 ×1。")
    float_text("+1 Cheese Wheel", "圆奶酪 +1")
    toast = next(entry for entry in g.toasts if entry[0] == "New artisan good!")
    assert toast[:3] == ["New artisan good!", "Cheese Wheel  -  sells for 230g", "cheese_wheel"]
    translated = ["获得新的加工品！", "圆奶酪，售价 230 金币", *toast[2:]]
    assert _pixels(g._toast_card(toast)) == _pixels(g._toast_card(translated))
    g._on_update_ui_toasts(0.24)
    g.draw()
    harness.shot(g, "hint-produced")

    g.animals = [Animal("cow", 8, 7, 35), Animal("duck", 9, 8, 100)]
    g.warp(AREA_COOP, harness.spawns_by_area(g)[AREA_COOP])
    cow, duck = g.animals
    with patch.object(cow, "produce_qty", return_value=1):
        g._farm_animal_press(p, cow)
    line("Collected 1 milk from the Cow!", "从奶牛身上收取了牛奶 ×1。")
    g._farm_animal_press(p, cow)
    line("青禾 pets the Cow. It looks happy! (1.2/5 hearts)",
         "青禾摸了摸奶牛，它看起来很开心！（好感 1.2 / 5 心）")
    cow.has_produce = True
    with patch.object(cow, "produce_qty", return_value=1), patch.object(duck, "produce_qty", return_value=2):
        g._collect_all_produce(0, p)
    line("Auto-Collector gathered 1 milk, 2 duck egg from your animals! (1 large!)",
         "收集器已收取：牛奶 ×1、鸭蛋 ×2。双份加成额外获得 1 份。")
    g._collect_all_produce(0, p)
    line("The collector whirs... no produce ready right now.", "收集器转了一圈，暂时没有可收取的产物。")
    assert "milk" in p.inv.items and "duck_egg" in p.inv.items
    saved = g._collect_save(disk=True)
    assert saved["animals"][0]["kind"] == "cow"
    assert saved["players"][0]["inv"]["items"]["milk"] == 2

    # The partner receives original text for old installations. Translation is
    # applied by this client's rendering after receiving a message.
    from src.systems.areactx_system import _UIRelay

    with patch.object(g, "_net_toast") as send:
        _UIRelay(g.ui, g).log("Your artisan machines finished 2 batches overnight!")
        send.assert_called_once_with("Your artisan machines finished 2 batches overnight!")
    print("PASS  真实加工、跨日、畜牧、收集、右侧卡片、场景浮字和联机兼容。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots", type=Path)
    target = parser.parse_args().shots
    if target:
        target.mkdir(parents=True, exist_ok=True)
        harness.SHOTS = str(target)
    try:
        _surface_tests()
        _integration()
    finally:
        harness.pygame.quit()
