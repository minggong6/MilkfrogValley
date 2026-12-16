"""奶娃谷物语. Run with python main.py or check packaged media with --check-assets."""
import sys


def check_assets():
    """Verify the decoder and packaged media without opening a window or save."""
    from src.showcase import CLIPS
    from src.ui.meme_overlay import Clips
    media = Clips()
    from src.character_images import check_textures, REACTIONS
    valid = check_textures()
    missing = set(REACTIONS.values()) - {row[0] for row in CLIPS}
    if missing:
        print("缺少角色反应", sorted(missing))
        valid = False
    total = 0
    for stem, *_ in CLIPS:
        clip = media.load(stem)
        if not clip:
            print(stem, "未找到可播放的动图")
            valid = False
        else:
            total += len(clip.frames)
            print(stem, len(clip.frames), "帧", clip.ends[-1], "ms")
    print("总帧数", total)
    return 0 if valid else 1


def main():
    if "--check-assets" in sys.argv:
        return check_assets()
    from src.game import Game
    game = Game()
    if "--cinema" in sys.argv:
        game.open_showcase(True)
    game.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
