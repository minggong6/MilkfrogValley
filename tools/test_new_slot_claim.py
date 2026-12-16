"""Exercise first launch and slot switching when another game claims the slot."""
import argparse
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

    home = Path(savegame.save_location())
    if not home.is_relative_to(harness._TMP):
        raise RuntimeError("Refusing to test outside the isolated profile")
    game = harness.s_boot()
    menu = game.menu
    pg.event.clear()
    winner = b'{"gold":1729,"addon":{"name":"first writer"}}'
    publish = savegame._publish_empty

    def action(event_type, **values):
        pg.event.post(pg.event.Event(event_type, **values))
        game.handle_events()
        game.step(harness.DT)
        game.draw()

    def click(name):
        rect = next(r["hit"] for r in menu.layout() if r["action"] == name)
        action(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)

    def key(code):
        action(pg.KEYDOWN, key=code, mod=0, scancode=0, unicode="")

    def race(slot, *, backup=False, record=winner):
        primary, companion, _, _ = map(Path, savegame._slot_paths(slot))

        def competing_writer(staged, path, backup_path):
            if Path(path) == primary:
                (companion if backup else primary).write_bytes(record)
            return publish(staged, path, backup_path)

        return patch.object(savegame, "_publish_empty", side_effect=competing_writer)

    one, two, three = (Path(savegame._slot_paths(i)[0]) for i in savegame.SLOT_IDS)
    with race(1):
        click("start")
    assert one.read_bytes() == winner and not one.with_suffix(".bak").exists()
    assert game.state == "menu" and not game.started and "空存档已被占用" in menu.notice
    assert not list(home.glob(".naiwa-*"))
    harness.shot(game, "slot-occupied-start")

    click("slots")
    click("slot_1")
    assert game.state == "play" and game.gold == 1729 and savegame.active_slot() == 1
    key(pg.K_ESCAPE)
    click("slots")
    click("slot_2")
    old_world, old_players = game.world, game.players
    with race(2):
        key(pg.K_y)
    assert menu.page == "slots" and "空存档已被占用" in menu.notice
    assert menu.layout()[1]["card"]["gold"] == 1729 and two.read_bytes() == winner
    assert not two.with_suffix(".bak").exists()
    assert game.world is old_world and game.players is old_players and game.gold == 1729
    assert savegame.active_slot() == savegame._last_slot() == 1
    harness.shot(game, "slot-occupied-switch")

    click("slot_3")
    future = b'{"save_schema":999}'
    with race(3, backup=True, record=future):
        click("accept")
    assert not three.exists() and three.with_suffix(".bak").read_bytes() == future
    assert menu.layout()[2]["card"]["status"] == "future"
    assert not list(home.glob("*_error.txt")) and not list(home.glob(".naiwa-*"))

    # Explicit replacement of a previously opened slot can still be confirmed.
    assert game._save()
    before_new = one.read_bytes()
    click("back")
    click("new")
    assert menu.page == "confirm"
    key(pg.K_y)
    assert game.state == "play" and game.gold == 200
    assert one.with_suffix(".bak").read_bytes() == before_new
    assert json.loads(two.read_bytes())["gold"] == 1729
    assert three.with_suffix(".bak").read_bytes() == future
    print("PASS: 标题首次创建、键盘和鼠标确认并发抢占、未来版备份、恢复源世界、明确重新开局。")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--shots", type=Path)
    shots = args.parse_args().shots
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
        harness.SHOTS = str(shots)
    try:
        main()
    finally:
        harness.pygame.quit()
