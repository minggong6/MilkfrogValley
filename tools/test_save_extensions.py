"""Drive F5/F6 and slot navigation with orphaned module data in a temporary profile."""
import json
from pathlib import Path

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness


def main():
    pg = harness.pygame
    from src import savegame

    home = Path(savegame.save_location())
    if not home.is_relative_to(harness._TMP):
        raise RuntimeError("Refusing to test a real farm")
    game = harness.s_boot()
    menu = game.menu
    pg.event.clear()
    one, two, three = [Path(savegame._slot_paths(i)[0]) for i in savegame.SLOT_IDS]
    ext1 = {"地图": ["海边小路", {"水井": True}], "coins": 170, "unknown": None}
    ext2 = {"地图": ["另一座山谷"], "coins": 20}
    ext = "absent_extension"

    def send(kind, **args):
        pg.event.post(pg.event.Event(kind, **args))
        game.handle_events()
        game.step(harness.DT)
        game.draw()

    def key(code):
        send(pg.KEYDOWN, key=code, mod=0, scancode=0, unicode="")

    def click(action):
        rect = next(r["hit"] for r in menu.layout() if r["action"] == action)
        send(pg.MOUSEBUTTONDOWN, button=1, pos=rect.center)

    def read(path):
        return json.loads(path.read_bytes())

    def write(path, data):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        path.write_bytes(raw)
        return raw

    def open_slot(n):
        key(pg.K_ESCAPE)
        click("slots")
        click(f"slot_{n}")
        click("accept")
        assert savegame.active_slot() == n and game.state == "play"

    click("start")
    write(one, dict(read(one), gold=7315, **{ext: ext1}))
    key(pg.K_F6)
    assert game.gold == 7315
    for amount in (7351, 7352):
        game.gold = amount
        key(pg.K_F5)
        assert read(one)[ext] == ext1 and read(one)["gold"] == amount
        assert read(one.with_suffix(".bak"))[ext] == ext1
    assert ext not in game._collect_save(), "disk-only extensions leaked into LAN snapshots"
    assert set(game._disk_extensions) == {ext}, "kept entire decoded snapshot after the save"

    key(pg.K_F9)
    assert game.demo
    key(pg.K_F6)
    assert not game.demo and game.gold == 7352
    game.gold = 7353
    key(pg.K_F5)
    assert read(one)[ext] == ext1 and read(one)["gold"] == 7353

    write(two, {"gold": 5202, ext: ext2})
    open_slot(2)
    assert game.gold == 5202
    key(pg.K_F5)
    assert read(two)[ext] == ext2
    open_slot(3)
    assert ext not in read(three)
    key(pg.K_F5)
    open_slot(1)
    assert game.gold == 7353
    assert read(one)[ext] == ext1 and read(two)[ext] == ext2 and ext not in read(three)
    print("PASS  首次旧档、连续保存、演示往返和跨槽隔离")

    # The main file decodes but its installed domain fails to apply. Preserve
    # extension fields from the actual loaded backup, never the failed primary.
    valid_backup = write(one.with_suffix(".bak"), dict(read(one), gold=7318))
    bad_primary = write(one, dict(read(one), gold=1, guests="broken",
                                  **{ext: {"foreign": "not the loaded farm"}}))
    key(pg.K_F6)
    assert game.save_recovered and game.gold == 7318
    key(pg.K_F5)
    assert read(one)[ext] == ext1
    assert one.with_suffix(".bak").read_bytes() == valid_backup
    assert one.with_suffix(".corrupt").read_bytes() == bad_primary

    open_slot(2)
    key(pg.K_ESCAPE)
    click("new")
    key(pg.K_y)
    assert game.gold == 200 and ext not in read(two)
    assert read(two.with_suffix(".bak"))[ext] == ext2
    assert read(one)[ext] == ext1
    print("PASS  恢复应用失败的主档、保留原文件，以及明确重新开局时不继承扩展数据")


if __name__ == "__main__":
    try:
        main()
    finally:
        harness.pygame.quit()
