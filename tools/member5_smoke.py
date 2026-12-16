"""Exercise the actual Pygame member-5 flow with a throw-away profile.

    python tools/member5_smoke.py [--shots DIR]
"""
import argparse
import os
from pathlib import Path
import sys
import tempfile


def run(shots, profile):
    os.environ.update(
        HOME=str(profile), APPDATA=str(profile), XDG_DATA_HOME=str(profile),
        XDG_CACHE_HOME=str(profile / "cache"), SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy", HD_NO_EXTERNAL="1", HD_STRICT_HOOKS="1",
    )
    import pygame as pg
    from src.game import Game
    from src import farm_hud, savegame, wood
    from src.guests import GUESTS
    from src.villagers import VILLAGERS

    def key(g, code):
        pg.event.post(pg.event.Event(pg.KEYDOWN, key=code, unicode="", mod=0))
        g.handle_events()

    def shot(g, stem):
        g.draw()
        if shots is not None:
            shots.mkdir(parents=True, exist_ok=True)
            pg.image.save(g.screen, str(shots / (stem + ".png")))

    game = Game()
    try:
        assert Path(savegame.SAVE_PATH).is_relative_to(profile)
        assert not game.has_save and game.state == "menu"
        shot(game, "01-title")
        for size in (14, 18, 36):
            if wood._chinese_face() is not None:
                font = wood.font(size)
                assert all(m is not None for m in font.metrics("奶娃谷物语：金币、日期、返回"))
        game.new_game()
        assert game.state == "play" and len(game.players) == 2
        for _ in range(24):
            game.step(0.05)
        game.gold = 836
        shot(game, "02-farm")
        world_clicks = []
        player_action = game.player_action
        game.player_action = world_clicks.append
        try:
            for side in (0, 1):
                for pos in (farm_hud.slot_rect(side, 1, False).center,
                            farm_hud.hotbar_rect(side).topleft):
                    pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=pos))
                    game.handle_events()
                assert game.players[side].inv.selected == 1
            assert not world_clicks
            pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=(600, 340)))
            game.handle_events()
            assert world_clicks == [0], "farm clicks outside the HUD must remain usable"
        finally:
            game.player_action = player_action
        key(game, pg.K_i)
        assert game.state == "inventory" and game.inv_screen is not None
        shot(game, "03-inventory")
        key(game, pg.K_ESCAPE)
        assert game.state == "play"
        key(game, pg.K_h)
        assert game.state == "valley"
        key(game, pg.K_RIGHT)
        key(game, pg.K_RIGHT)
        assert game.book_page == 2
        shot(game, "04-quests")
        key(game, pg.K_ESCAPE)
        assert game.state == "play"
        game.start_guest(next(iter(GUESTS)))
        assert game.state == "guest"
        shot(game, "05-guest")
        key(game, pg.K_ESCAPE)
        assert game.state == "play" and game.gold == 836
        game._start_skit(VILLAGERS[0], 0)
        assert game.state == "village"
        shot(game, "06-villager")
        key(game, pg.K_ESCAPE)
        assert game.state == "play" and game.gold == 836
        key(game, pg.K_F5)
        assert savegame.load_game()["gold"] == 836
        game.gold = 951
        key(game, pg.K_F5)
        assert savegame.load_game()["gold"] == 951
        game.gold = 100
        key(game, pg.K_F6)
        assert game.state == "play" and game.gold == 951
        key(game, pg.K_ESCAPE)
        assert game.state == "menu" and game.has_save
        shot(game, "07-paused")
        print("PASS: title, farm, two-player inventory, quest book, NPC dialogue, pause and quick saves")
    finally:
        game.net_stop()
        pg.quit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shots", type=Path)
    opts = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    with tempfile.TemporaryDirectory(prefix="member5-ui-") as temp:
        run(opts.shots, Path(temp).resolve())
