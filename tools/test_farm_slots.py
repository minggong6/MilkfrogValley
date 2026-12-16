"""Exercise the real menu, writes and world hooks in an isolated SDL session."""
import json
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness


def main():
    pg = harness.pygame
    from src import savegame
    from src.game import Game

    root = Path(savegame.save_location())
    if not root.is_relative_to(harness._TMP):
        raise RuntimeError("Refusing to run outside the temporary save directory")
    game = harness.s_boot()
    menu = game.menu
    pg.event.clear()

    def send(kind, **values):
        pg.event.post(pg.event.Event(kind, **values))
        game.handle_events()
        game.step(harness.DT)
        game.draw()

    def key(code):
        send(pg.KEYDOWN, key=code, unicode="", mod=0, scancode=0)

    def click(action):
        rect = next(r["hit"] for r in menu.layout() if r["action"] == action)
        send(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)

    def files():
        return {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}

    def layout():
        hits = [r["hit"] for r in menu.layout()]
        for r in hits:
            assert game.screen.get_rect().contains(r)
            assert sum(r.colliderect(other) for other in hits) == 1

    assert savegame.active_slot() == 1
    before = files()
    with patch.object(savegame, "slot_info", wraps=savegame.slot_info) as read:
        click("slots")
        layout()
        for _ in range(10):
            game.step(harness.DT)
            game.draw()
        assert read.call_count == len(savegame.SLOT_IDS)
    assert all(r["card"]["status"] == "empty" for r in menu.layout() if "card" in r)
    key(pg.K_RIGHT)
    assert menu.sel == 1
    pos = menu.layout()[1]["hit"].center
    key(pg.K_RETURN)
    assert menu.page == "slot_confirm"
    layout()
    send(pg.MOUSEBUTTONDOWN, button=1, pos=pos)
    assert menu.page == "slot_confirm"
    key(pg.K_RETURN)
    assert menu.page == "slots" and menu.sel == 1
    click("slot_3")
    click("cancel")
    key(pg.K_ESCAPE)
    assert menu.page == "main" and files() == before and savegame.active_slot() == 1
    print("PASS  read-once previews, keyboard and mouse navigation, cancelled and repeated inputs")

    click("start")
    game.gold, game.time.day = 750, 8
    key(pg.K_ESCAPE)
    game.gold = 751
    click("slots")
    with patch.object(game, "_restore_farm") as restore:
        click("slot_1")
        restore.assert_not_called()
    assert game.gold == 751 and game.state == "play"
    key(pg.K_ESCAPE)
    click("slots")
    click("slot_2")
    game.gold = 752
    key(pg.K_RIGHT)
    assert menu.sel == 1
    key(pg.K_RETURN)
    assert savegame.active_slot() == savegame._last_slot() == 2
    assert game.state == "play" and game.time.day == 1
    farm_one = root / "savegame.json"
    original = farm_one.read_bytes()
    assert json.loads(original)["gold"] == 752
    game.gold = 428
    key(pg.K_ESCAPE)
    key(pg.K_F5)
    game.gold = 429
    key(pg.K_F6)
    key(pg.K_y)
    assert game.gold == 428 and game.state == "play"
    key(pg.K_ESCAPE)
    click("new")
    key(pg.K_y)
    assert game.gold != 428 and game.state == "play" and farm_one.read_bytes() == original
    assert json.loads(Path(savegame.BAK_PATH).read_bytes())["gold"] == 428
    game.gold = 316
    key(pg.K_ESCAPE)
    assert Game().gold == 316
    print("PASS  no reload on resume; autosave before exit; F5, F6 and restart affect only the chosen slot")

    click("slots")
    click("slot_1")
    before = files()
    world, players = game.world, game.players
    with patch.object(game, "_save", return_value=False):
        click("accept")
    assert menu.page == "slots" and "取消切换" in menu.notice
    assert files() == before and game.world is world and game.players is players
    assert savegame.active_slot() == savegame._last_slot() == 2
    click("slot_3")
    three = root / "savegame-3.json"
    three.write_bytes(original)  # Another process filled the selected empty slot.
    key(pg.K_y)
    assert menu.page == "slots" and "状态已变化" in menu.notice
    assert menu.layout()[2]["card"]["status"] == "valid" and three.read_bytes() == original
    broken = json.loads(original)
    broken["guests"] = "invalid"  # Decodes but fails a real load hook.
    three.write_text(json.dumps(broken), encoding="utf-8")
    click("slot_3")
    click("accept")
    assert menu.page == "slots" and menu.notice and not game.load_failed
    assert game.world is world and game.players is players and game.gold == 316
    assert savegame.active_slot() == savegame._last_slot() == 2 and game._save()
    assert json.loads(three.read_bytes())["guests"] == "invalid"
    print("PASS  failed autosave, changed destination and broken domain cannot redirect future writes")

    key(pg.K_ESCAPE)
    three.unlink()
    click("slots")
    click("slot_3")
    write = savegame.save_game

    def fail_third_slot(data, **options):
        return False if savegame.active_slot() == 3 else write(data, **options)

    with patch.object(savegame, "save_game", side_effect=fail_third_slot):
        key(pg.K_y)
    assert menu.page == "slots" and menu.notice and not three.exists()
    assert game.world is world and game.players is players and game.gold == 316
    assert savegame.active_slot() == savegame._last_slot() == 2
    click("back")
    click("slots")
    click("slot_1")
    click("accept")
    assert game.state == "play" and game.gold == 752 and game.time.day == 8
    assert savegame.active_slot() == savegame._last_slot() == 1
    key(pg.K_ESCAPE)
    print("PASS  failed creation restores source world; successful switch restores independent progress")

    for raw, status in [(b"not json", "corrupt"), (b'{"save_schema":99}', "future")]:
        three.write_bytes(raw)
        before = files()
        click("slots")
        assert menu.layout()[2]["card"]["status"] == status
        click("slot_3")
        assert menu.page == "slots" and menu.notice and files() == before
        click("back")
    three.unlink()
    (root / "savegame-3.bak").write_bytes(original)
    click("slots")
    assert menu.layout()[2]["card"]["status"] == "backup"
    click("slot_3")
    click("accept")
    assert savegame.active_slot() == 3 and game.save_recovered and game.gold == 752
    game.gold = 753
    key(pg.K_ESCAPE)
    assert json.loads(three.read_bytes())["gold"] == 753
    assert (root / "savegame-3.bak").read_bytes() == original
    print("PASS  corrupt/future are read-only; backup-only farm opens with recovery data preserved")

    before = files()
    for attr, value in (("demo", True), ("net_mode", "client"), ("net_mode", "host"),
                        ("_net_client_session", True)):
        with patch.object(game, attr, value, create=True):
            assert not any(r["action"] == "slots" for r in menu.layout())
            assert not game.switch_slot(1)
    assert files() == before and savegame.active_slot() == 3
    print("PASS  LAN and demo guards for UI and persistence")

    # Slot 3 is a modern farm; slots 1 and 2 simulate older formats.
    from src.player_profiles import apply_profiles, display_name, model_key, set_model
    looks = [dict(look) for look in game.look]
    set_model(looks[0], 6)
    looks[0].update(name="远山", custom_name=True)
    assert apply_profiles(game, looks)
    farm_one.write_bytes(b'{"gold": 19}')
    assert game.switch_slot(1)
    assert [model_key(p) for p in game.players] == ["naiwa", "naifen"]
    assert [display_name(p) for p in game.players] == ["奶娃", "奶粉"]
    assert game.switch_slot(3)
    assert display_name(game.players[0]) == "远山" and model_key(game.players[0]) == "naiyu"
    old = {"gold": 37, "players": [{"name": "杏子"}, {"name": "溪水"}]}
    (root / "savegame-2.json").write_text(json.dumps(old), encoding="utf-8")
    assert game.switch_slot(2)
    assert [display_name(p) for p in game.players] == ["杏子", "溪水"]
    assert [model_key(p) for p in game.players] == ["naiwa", "naifen"]
    print("PASS  legacy farms use their own names and never inherit another slot's model")


if __name__ == "__main__":
    try:
        main()
    finally:
        harness.pygame.quit()
