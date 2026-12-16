"""Run python tools/test_slot_copy.py; add --shots DIR for isolated SDL captures."""
import argparse
import json
import os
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
    from src.wood import font

    home = Path(savegame.save_location())
    if not home.is_relative_to(harness._TMP):
        raise RuntimeError("Refusing to test on a real farm")
    main = home / "savegame.json"
    two, three = [home / f"savegame-{i}.json" for i in (2, 3)]
    g = harness.s_boot()
    m = g.menu
    pg.event.clear()

    def event(kind, **args):
        pg.event.post(pg.event.Event(kind, **args))
        g.handle_events()
        g.step(harness.DT)
        g.draw()
        rows = m.layout()
        for row in rows:
            rect = row["hit"]
            assert g.screen.get_rect().contains(rect)
            assert sum(r["hit"].colliderect(rect) for r in rows) == 1
            if "card" not in row and m.page == "slot_confirm":
                assert font(20, True).size(row["label"])[0] <= rect.w - 48

    def click(action):
        pos = next(r["hit"].center for r in m.layout() if r["action"] == action)
        event(pg.MOUSEBUTTONDOWN, button=1, pos=pos)
        return pos

    def key(code):
        event(pg.KEYDOWN, key=code, unicode="", scancode=0, mod=0)

    def snapshot():
        return {p.name: p.read_bytes() for p in home.iterdir() if p.is_file()}

    click("start")
    g.gold, g.time.day = 8325, 14
    key(pg.K_ESCAPE)
    source = json.loads(main.read_bytes())
    source["extension"] = {"note": "保留未知模块"}
    raw = json.dumps(source, indent=1, ensure_ascii=False).encode()
    main.write_bytes(raw)
    g.gold = 10001  # copy the confirmed checkpoint, not unsaved memory
    world = g.world
    before = snapshot()
    click("slots")
    harness.shot(g, "copy-slots")
    click("slot_2")
    harness.shot(g, "copy-choice")
    pos = click("copy")
    assert m.slots.copying and m.sel == 0
    harness.shot(g, "copy-confirm")
    event(pg.MOUSEBUTTONDOWN, button=1, pos=pos)
    assert m.slots.copying and snapshot() == before
    key(pg.K_ESCAPE)
    assert not m.slots.copying
    key(pg.K_UP)
    key(pg.K_RETURN)
    assert m.slots.copying and m.sel == 0
    key(pg.K_RETURN)
    assert not m.slots.copying and snapshot() == before
    key(pg.K_ESCAPE)
    print("PASS  mouse and keyboard preview, double click, cancel and unchanged source")

    click("slot_2")
    click("copy")
    key(pg.K_RIGHT)
    key(pg.K_RETURN)
    assert m.page == "slots" and m.sel == 1 and "已复制" in m.notice
    assert snapshot() == {**before, two.name: raw}
    assert g.world is world and g.gold == 10001
    assert savegame.active_slot() == savegame._last_slot() == 1
    assert not main.samefile(two)
    harness.shot(g, "copy-result")
    click("slot_2")
    assert not any(r["action"] == "copy" for r in m.layout())
    click("cancel")
    print("PASS  byte-exact snapshot, custom data and active writer preserved")

    click("slot_3")
    click("copy")
    main.write_bytes(json.dumps({**source, "gold": 587}).encode())
    click("accept")
    assert not three.exists() and "未能复制" in m.notice
    assert two.read_bytes() == raw
    click("slot_3")
    click("copy")
    three.write_bytes(b'{"gold":42}')
    click("accept")
    assert m.layout()[2]["card"]["gold"] == 42 and "未能复制" in m.notice
    three.unlink()
    print("PASS  stale checkpoint and changed destination are refused")

    preview = savegame.slot_info(1)
    for test in (b'{"gold":455}', b'{"save_schema":2}', b"broken"):
        for path in (three, three.with_suffix(".bak")):
            path.write_bytes(test)
            before = snapshot()
            assert not savegame.copy_to_empty(preview, 3)
            assert before == snapshot()
            path.unlink()
    before = snapshot()
    companion = main.with_suffix(".bak")
    previous = companion.read_bytes() if companion.exists() else None
    companion.write_bytes(b'{"save_schema":999}')
    assert not savegame.copy_to_empty(preview, 3) and not three.exists()
    if previous is None:
        companion.unlink()
    else:
        companion.write_bytes(previous)
    for operation in ("fsync", "rename" if os.name == "nt" else "link"):
        with patch.object(os, operation, side_effect=OSError("disk unavailable")):
            assert not savegame.copy_to_empty(preview, 3)
        assert before == snapshot()
    method = "rename" if os.name == "nt" else "link"
    publish = getattr(os, method)

    def race(src, dst):
        three.write_bytes(b'{"gold":234}')
        publish(src, dst)

    with patch.object(os, method, side_effect=race):
        assert not savegame.copy_to_empty(preview, 3)
    assert snapshot() == {**before, three.name: b'{"gold":234}'}
    three.unlink()
    print("PASS  valid, corrupt and future files, backup-only, disk failure and create race")

    click("back")
    click("slots")
    click("slot_3")
    click("copy")
    with patch.object(g, "net_mode", "host"):
        click("accept")
    assert m.page == "main" and snapshot() == before
    assert not savegame.copy_to_empty(preview, 1)
    assert not savegame.copy_to_empty(dict(preview, id=True), 3)
    assert not savegame.copy_to_empty(dict(preview, revision=""), 3)
    assert not savegame.copy_to_empty(savegame.slot_info(2), 3)
    print("PASS  LAN guard, inactive source and same-slot copy")

    # A valid JSON primary can still fail a game hook; copy the file *played*.
    main.with_suffix(".bak").write_bytes(raw)
    primary = json.dumps({**source, "guests": "invalid", "gold": 1}).encode()
    main.write_bytes(primary)
    g = Game()
    m = g.menu
    assert g.save_recovered and g.gold == 8325
    before = snapshot()
    click("slots")
    assert m.layout()[0]["card"]["status"] == "backup"
    click("slot_3")
    click("copy")
    harness.shot(g, "copy-recovery")
    key(pg.K_y)
    assert snapshot() == {**before, three.name: raw}
    assert g.save_recovered and savegame.active_slot() == 1
    assert g.switch_slot(3) and g.gold == 8325
    g.gold = 200
    assert g._save()
    assert main.read_bytes() == primary and main.with_suffix(".bak").read_bytes() == raw
    assert two.read_bytes() == raw and Game().gold == 200
    print("PASS  recovered source, independent play, restart and no backup loss")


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
