"""Read-only save diagnostics through the same mouse/keyboard path as players."""
import argparse
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness


def main():
    from src import savegame
    from src.farm_save_check import _slot_summary

    pg = harness.pygame
    home = Path(savegame.save_location())
    if not home.is_relative_to(harness._TMP):
        raise RuntimeError("Refusing to test a real farm")
    main1, main2, main3 = (Path(savegame._slot_paths(n)[0]) for n in savegame.SLOT_IDS)
    main1.write_bytes(b'{"gold":121}')
    main1.with_suffix(".bak").write_bytes(b'{"save_schema":999}')
    main1.with_suffix(".corrupt").write_bytes(b"original malformed data")
    main2.write_bytes(b'{"gold":')
    main2.with_suffix(".bak").write_bytes(b'{"gold":298}')
    game = harness.s_boot()
    menu = game.menu
    check = menu.slots.check
    pg.event.clear()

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

    def snapshot():
        return {p.name: p.read_bytes() for p in home.iterdir() if p.is_file()}

    def states():
        return [[item["status"] for item in slot["files"]] for slot in check.slots]

    before = snapshot()
    checks = [["valid", "future", "archived"], ["corrupt", "valid", "missing"], ["missing"]*3]
    with patch.object(game, "switch_slot", side_effect=AssertionError("audit must not load")), \
         patch.object(game, "_save", side_effect=AssertionError("audit must not save")), \
         patch.object(savegame, "inspect_slot", wraps=savegame.inspect_slot) as scan:
        click("slots")
        for _ in range(3):
            key(pg.K_RIGHT)
        assert menu.layout()[menu.sel]["action"] == "inspect"
        key(pg.K_RETURN)
        assert check.opened and menu.sel == 0 and states() == checks
        assert [_slot_summary(k["files"])[0] for k in check.slots] == [
            "此槽需要新版游戏", "可尝试从备份恢复", "尚未创建农场"]
        assert scan.call_count == 3
        assert check.slots[0]["files"][0]["size"] == main1.stat().st_size
        assert check.slots[0]["files"][2]["mtime"] == main1.with_suffix(".corrupt").stat().st_mtime
        for _ in range(12):
            game.draw()
        assert scan.call_count == 3 and snapshot() == before
        assert savegame.active_slot() == 1 and game.load_failed
        harness.shot(game, "slots-audit-mixed")

        key(pg.K_y)
        assert check.opened and scan.call_count == 3
        key(pg.K_TAB)
        assert menu.sel == 1
        main3.write_bytes(b'{"gold":888}')
        expected = snapshot()
        key(pg.K_RETURN)
        checks[-1][0] = "valid"
        assert check.opened and scan.call_count == 6 and states() == checks

        original_open = open

        def denied(path, *a, **k):
            if Path(path) == main2:
                raise PermissionError("file locked")
            return original_open(path, *a, **k)

        with patch.object(savegame, "open", side_effect=denied, create=True):
            click("inspect_refresh")
        checks[1][0] = "unreadable"
        assert scan.call_count == 9 and states() == checks
        assert all(game.screen.get_rect().contains(r["hit"]) for r in menu.layout())
        harness.shot(game, "slots-audit-locked")
        key(pg.K_ESCAPE)
        assert menu.page == "slots" and not check.opened
        click("inspect")
        assert check.opened and states()[1][0] == "corrupt"
        click("inspect_back")
        assert menu.page == "slots" and snapshot() == expected

        click("inspect")
        with patch.object(game, "net_mode", "client"):
            click("inspect_refresh")
        assert menu.page == "main" and snapshot() == expected
    print("PASS  真实键盘/鼠标打开、混合存档、未来版本、只读刷新、锁文件、退出和联机防护")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots", type=Path)
    shots = parser.parse_args().shots
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
        harness.SHOTS = str(shots)
    try:
        main()
    finally:
        harness.pygame.quit()
