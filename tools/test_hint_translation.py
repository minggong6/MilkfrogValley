"""Validate localized UI notices without changing saved or wire messages."""
import os
import pathlib
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import pygame as pg
from src.farm_hud import message_text
from src.hint_translation import display_hint
from src.ui import UI


def main():
    pg.font.init()
    raw = "Sleeping... a new day begins."
    translated = "\u6b63\u5728\u4f11\u606f\uff0c\u65b0\u7684\u4e00\u5929\u5373\u5c06\u5f00\u59cb\u3002"
    assert message_text(raw) == display_hint(raw) == translated
    assert display_hint("Find 8 eggs around town in 60 seconds!").count("8") == 1
    assert display_hint("Find 8 eggs around town in 60 seconds!").count("60") == 1
    assert display_hint("WASD / F11") == "WASD / F11"
    assert display_hint("P2 \u65e9\u4e0a\u597d") == "P2 \u65e9\u4e0a\u597d"
    ui = UI()
    ui.log(raw)
    assert ui.messages[0][0] == raw
    actual = ui._msg_surf(raw, 360)
    expected = ui._msg_surf(translated, 360)
    assert actual.get_size() == expected.get_size()
    assert pg.image.tobytes(actual, "RGBA") == pg.image.tobytes(expected, "RGBA")
    pg.quit()
    print("PASS: translated notices and numeric values; raw LAN text preserved")


if __name__ == "__main__":
    main()
