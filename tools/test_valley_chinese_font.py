"""Regressions for the CJK type used by the valley HUD and menu."""
import os
import pathlib
import sys
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import pygame as pg
from src import naiwa_art, wood


def main():
    pg.font.init()
    real_face = wood._chinese_face()
    # Bundled SDL face reports metrics for the replacement box even though
    # its glyph is absent. Such a candidate must not hide a later CJK face.
    latin_only = pg.font.Font(None, 20)
    assert all(metric is not None for metric in latin_only.metrics(wood._CJK_PROBE))
    assert wood._glyph_shape(latin_only, wood._CJK_PROBE[0]) == wood._glyph_shape(
        latin_only, wood._MISSING_GLYPH
    )
    wood._chinese_face.cache_clear()
    candidates = [None, real_face] if real_face else [None]
    with patch.object(wood, "_font_candidates", return_value=iter(candidates)):
        assert wood._chinese_face() == real_face
    wood._chinese_face.cache_clear()
    assert naiwa_art.font is wood.font
    if real_face:
        face = wood.font(22)
        missing = wood._glyph_shape(face, wood._MISSING_GLYPH)
        assert all(wood._glyph_shape(face, ch) != missing for ch in wood._CJK_PROBE)
        surface = pg.Surface((340, 48), flags=pg.SRCALPHA)
        rect = wood.text(surface, wood._CJK_PROBE, (170, 24), 22, anchor="center")
        assert surface.get_rect().contains(rect)
        assert surface.get_bounding_rect().width > 100
        assert not face.get_bold()
        assert wood.font(22, True).get_bold()
        assert not face.get_bold()
        print("PASS: actual CJK raster, shared font, fallback, and menu/HUD geometry")
    else:
        print("PASS: missing glyph fallthrough; actual CJK raster skipped (no system CJK face)")


if __name__ == "__main__":
    main()
