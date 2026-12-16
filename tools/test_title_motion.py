"""Run with python tools/test_title_motion.py. Isolated, no player saves."""
from types import SimpleNamespace

if __package__:
    from . import smoke_test as harness
else:
    import smoke_test as harness


def main():
    pg = harness.pygame
    pg.init()
    pg.display.set_mode((1, 1))
    from src.character_images import HEROES
    from src.menu import Menu
    from src.title_motion import GREETING_SECONDS, _blink, _cutout, _frame

    def pixels(frame):
        return pg.image.tobytes(frame, "RGBA")

    for side, key in enumerate(HEROES):
        source, _ = _cutout(key, 245)
        original = source.tobytes()
        assert _blink(source, key, 0, 1.39).tobytes() != original
        assert _blink(source, key, 0, 1.6).tobytes() == original
        assert source.tobytes() == original

        def render(t, expiry=0):
            return _frame(side, key, t, 245, expiry)

        # Both ends of the click reaction blend into exactly that time's idle.
        end = 1.2 + GREETING_SECONDS
        for t in (1.2, end):
            assert pixels(render(t)) == pixels(render(t, end))
        assert pixels(render(1.77)) != pixels(render(1.77, end))
        for fps in (15, 30, 60, 120):
            for stamp in (1.4, 1.8, 3.6, 7.2, 12.6, 12.8):
                dt = sum(1 / fps for _ in range(round(stamp * fps)))
                assert pixels(render(dt, end)) == pixels(render(stamp, end))

        # Check a full look-around, a click, and the old hard-cut boundaries.
        # The lower strip remains pixel-identical even while bowing.
        first = render(0)
        foot = pg.Rect(0, first.height-12, first.width, 12)
        anchor = pixels(first.subsurface(foot))
        assert pg.mask.from_surface(first.subsurface(foot)).count() > 0
        last = first.get_bounding_rect(128)
        for tick in range(1, 391):
            frame = render(tick/30, GREETING_SECONDS)
            bounds = frame.get_bounding_rect(128)
            assert 0 < bounds.left < bounds.right < frame.width and bounds.top > 0
            assert pixels(frame.subsurface(foot)) == anchor
            assert abs(bounds.top-last.top) <= 5 and abs(bounds.left-last.left) <= 3
            last = bounds
        print(f"PASS  {key}: blink, continuous 13 s, planted feet, matched 15-120 fps")

    played = []
    menu = Menu(SimpleNamespace(net_mode=None, audio=SimpleNamespace(play=played.append)))
    for t, x in ((0, 308), (.3, 308), (.6, 972), (.9, 972), (GREETING_SECONDS, 308)):
        menu.t = t
        menu.handle_event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=(x, 410)))
    assert menu.greet == [2*GREETING_SECONDS, .6+GREETING_SECONDS]
    assert played == ["emote"]*3
    print("PASS  rapid clicks preserve each bow and do not stack audio")
    pg.quit()


if __name__ == "__main__":
    main()
