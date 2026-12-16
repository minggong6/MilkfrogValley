"""Two-player input, rendering and slot isolation. Run: python tools/test_player_profiles.py"""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness


def main():
    pg = harness.pygame
    g = harness.s_boot()  # SDL dummy, throw-away APPDATA, no external applications
    from src import assets, savegame
    from src.assets.chars import seated_frames
    from src.player_profiles import (MODELS, LABELS, NAME_MAX, display_name, model_key,
                                     short_name)
    from src.profile_editor import APPLY, BACK, arrow, name_box, rename_button, tile
    from src.naiwa_poses import pose
    from src.wood import font

    def send(kind, **fields):
        pg.event.post(pg.event.Event(kind, **fields))
        g.handle_events()

    def key(k, unicode="", mod=0):
        send(pg.KEYDOWN, key=k, unicode=unicode, mod=mod, scancode=1)
        send(pg.KEYUP, key=k, mod=mod, scancode=1)

    def click(box):
        send(pg.MOUSEBUTTONDOWN, button=1, pos=box.center)
        send(pg.MOUSEBUTTONUP, button=1, pos=box.center)

    def show():
        g.step(harness.DT)
        g.draw()

    def open_editor():
        assert g.state == "menu" and g.menu.page == "main"
        click(next(row["hit"] for row in g.menu.layout() if row["action"] == "profiles"))
        assert g.state == "profiles" and g.profiles.focus is None and not g._text_input_enabled
        show()
        return g.profiles

    pg.event.clear()
    assert not savegame.has_save()
    assert [display_name(p) for p in g.players] == list(LABELS[:2])
    editor = open_editor()
    boxes = [APPLY, BACK]
    for i in (0, 1):
        boxes += [name_box(i), rename_button(i), arrow(i, -1), arrow(i, 1)]
        boxes.extend(tile(i, j) for j in range(len(MODELS)))
    assert all(g.screen.get_rect().contains(r) and len(r.collidelistall(boxes)) == 1 for r in boxes)
    seen = set()
    for i, model in enumerate(MODELS):
        click(tile(0, i))
        show()
        look = editor.looks[0]
        assert model_key(look) == model and display_name(look) == LABELS[i]
        assert model_key(editor.looks[1]) == MODELS[1]
        assert seated_frames(look)["down"].get_bounding_rect().width
        assert pose(i, "walk", .5).get_bounding_rect().height
        seen.add(pg.image.tobytes(assets.frames_for(look)["down"][0], "RGBA"))
    assert len(seen) == len(MODELS)
    key(pg.K_d)
    key(pg.K_LEFT)
    assert [model_key(p) for p in editor.looks] == [MODELS[0]] * 2
    assert [model_key(p) for p in g.players] == list(MODELS[:2])
    key(pg.K_F1)
    assert editor.focus == 0 and g._text_input_enabled
    send(pg.TEXTINPUT, text="取消测试")
    key(pg.K_ESCAPE)
    assert editor.focus is None and not g._text_input_enabled
    click(BACK)
    assert g.state == "menu" and [model_key(p) for p in g.players] == list(MODELS[:2])
    print("PASS  All eight models render; P1/P2 independent; cancel leaves the game untouched.")

    editor = open_editor()
    click(tile(0, 7))
    click(tile(1, 4))
    click(name_box(0))
    key(pg.K_m, "m")
    send(pg.TEXTEDITING, text="ming", start=0, length=4)
    show()
    assert editor.typed == LABELS[7] and editor.preedit == "ming"
    send(pg.TEXTINPUT, text="明月")
    assert editor.typed == "明月" and not editor.preedit
    key(pg.K_TAB)
    key(pg.K_b, "B")
    send(pg.TEXTINPUT, text="B")
    send(pg.TEXTINPUT, text="o2")
    key(pg.K_LEFT)
    send(pg.TEXTINPUT, text="b")
    key(pg.K_RETURN)
    assert editor.looks[1]["name"] == "Bob2"
    click(APPLY)
    assert not savegame.has_save(), "applying a look must not create an unsolicited farm"
    assert [p.name for p in g.players] == ["明月", "Bob2"]
    assert g.new_game() and g.state == "play"
    g.players[0].inv.add("wood", 3)
    g.players[1].inv.add("stone", 2)
    g.gold = 1234
    key(pg.K_ESCAPE)
    editor = open_editor()
    initial = [(p, p.inv, p.keys, dict(p.inv.items), p.x, p.y) for p in g.players]
    previous = deepcopy(g.look)
    saved = Path(savegame.SAVE_PATH).read_bytes()
    click(arrow(0, -1))
    click(rename_button(1))
    send(pg.TEXTINPUT, text="   ")
    key(pg.K_RETURN)
    assert editor.looks[1]["name"] == "Bob2"
    key(pg.K_F2)
    send(pg.TEXTINPUT, text="测试🙂\n" + "甲" * NAME_MAX)
    assert editor.typed == "测试" + "甲" * (NAME_MAX-2)
    key(pg.K_a, mod=pg.KMOD_CTRL)
    send(pg.TEXTINPUT, text="Nuomi")
    click(rename_button(1))
    assert editor.looks[1]["name"] == "Nuomi"
    for failure in (pg.error("missing cutout"), OSError("missing asset")):
        with patch.object(g.players[1], "set_appearance", side_effect=failure):
            click(APPLY)
        assert g.state == "profiles" and g.look == previous
        assert [p.appearance for p in g.players] == previous
        assert Path(savegame.SAVE_PATH).read_bytes() == saved
    with patch.object(savegame, "save_game", return_value=False):
        click(APPLY)
    assert g.state == "profiles" and g.look == previous and editor.warning
    assert [p.appearance for p in g.players] == previous
    assert Path(savegame.SAVE_PATH).read_bytes() == saved
    key(pg.K_RETURN)
    assert g.state == "menu" and g.started and g.gold == 1234
    assert initial == [(p, p.inv, p.keys, dict(p.inv.items), p.x, p.y) for p in g.players]
    assert [model_key(p) for p in g.players] == [MODELS[6], MODELS[4]]
    assert [display_name(p) for p in g.players] == ["明月", "Nuomi"]
    print("PASS  Chinese IME, no duplicate key text, length limits, keyboard, rollback and player identity.")

    assert g.switch_slot(2, create=True)
    key(pg.K_ESCAPE)
    editor = open_editor()
    click(tile(0, 3))
    click(name_box(0))
    send(pg.TEXTINPUT, text="小小农场的日出与晚霞")
    click(APPLY)
    assert g.switch_slot(1)
    assert [display_name(p) for p in g.players] == ["明月", "Nuomi"]
    assert g.gold == 1234 and g.players[0].inv.count("wood") == initial[0][3]["wood"]
    second = savegame.slot_info(2)["players"]
    assert model_key(second[0]) == "naishu" and display_name(second[0]) == "小小农场的日出与晚霞"
    assert font(18, True).size(short_name(second[0], 84, 18))[0] <= 84
    show()
    g._open_inventory()
    show()
    key(pg.K_ESCAPE)
    assert g.state == "play"
    assert g._save()
    data = savegame.load_game()
    data["future_domain"] = {"key": 7}
    assert savegame.save_game(data)
    g = harness.s_boot()
    assert not g.started and [model_key(p) for p in g.players] == ["naiyu", "naigou"]
    editor = open_editor()
    key(pg.K_RIGHT)
    click(name_box(0))
    send(pg.TEXTINPUT, text="春水")
    click(APPLY)
    assert not g.started and g.has_save and g.state == "menu"
    current = savegame.load_game()
    assert current["players"][0]["name"] == "春水"
    assert model_key(current["players"][1]["look"]) == "naimao"
    for record in (data, current):
        for entry in record["players"]:
            entry.pop("name")
            entry.pop("look")
    assert data == current, "a title edit changed non-profile save data"
    assert savegame.slot_info(2)["players"] == second
    g.menu.slots.open()
    show()
    g.menu.page = "main"
    g.net_mode = "client"
    assert not g.open_profiles()
    g.net_mode = None
    g.demo = True
    assert not g.open_profiles()
    g.demo, g.load_failed = False, True
    assert not g.open_profiles()
    print("PASS  Reboot, per-slot names, title-only patch, guarded demo/network, inventory and slot portraits.")
    pg.quit()


if __name__ == "__main__":
    main()
