"""Saved farmer identity, shared by the field, portraits and slot summaries.

Keep the legacy 0/1 `naiwa` colour channel for older clients.  `style` selects
one ordered pair of local cutouts, never an arbitrary file name from a save.
"""
import pygame as pg

from .character_images import HEROES

MODELS = (*HEROES, "naidan", "naishu", "naigou", "naimao", "naiyu", "naitianshi")
LABELS = ("奶娃", "奶粉", "奶蛋", "奶鼠", "奶狗", "奶猫", "奶鱼", "奶天使")
NAME_MAX = 12
_DEFAULTS = ("Naiwa", "Naifen", "Nuomi", "Player 1", "Player 2", "Farmer")


def model_index(profile):
    look = getattr(profile, "appearance", profile)
    side = look.get("naiwa", look.get("avatar", 0))
    style = look.get("style", 0)
    if type(style) is not int or not 0 <= style < len(MODELS) // 2:
        style = 0
    return style * 2 + int(side == 1)


def model_key(profile):
    """Accept a Player, a persisted appearance or a compact slot summary."""
    return MODELS[model_index(profile)]


def display_name(profile):
    look = getattr(profile, "appearance", profile)
    name = getattr(profile, "name", None) or look.get("name", "")
    name = "".join(c for c in str(name) if c.isprintable()).strip()[:NAME_MAX]
    if name and (name not in _DEFAULTS or look.get("custom_name")):
        return name
    return LABELS[model_index(profile)]


def short_name(profile, width, size=18, bold=True):
    """Truncate only the painted label. Never change data to fit a narrow HUD."""
    from .wood import font
    name = display_name(profile)
    face = font(size, bold)
    if face.size(name)[0] <= width:
        return name
    while name and face.size(name + "…")[0] > width:
        name = name[:-1]
    return name + "…"


def name_char_ok(char):
    """Limit input to glyphs covered by the Chinese interface font."""
    return (len(char) == 1 and (
        "一" <= char <= "\u9fff" or "㐀" <= char <= "\u4dbf" or
        char.isascii() and char.isalnum() or char in " _-·"
    ))


def set_model(look, index):
    """The automatic nickname follows the model until explicitly edited."""
    automatic = (not look.get("custom_name") and
                 look.get("name", "") in (*_DEFAULTS, "", LABELS[model_index(look)]))
    look["style"], look["naiwa"] = divmod(index % len(MODELS), 2)
    if automatic:
        look["name"] = LABELS[model_index(look)]


def _save_profiles_at_title(game, looks):
    # Do not start a farm just to change a name. Preserve even unknown system
    # fields verbatim in the selected candidate, including a recovered backup.
    from . import savegame

    try:
        data = next((record for record, is_backup in savegame.candidates()
                     if is_backup == game.save_recovered), None)
        if data is None or len(data.get("players", ())) != 2:
            return False
        for player, look in zip(data["players"], looks):
            player["name"] = look["name"]
            player["look"] = dict(look)
        if savegame.save_game(data, preserve_primary=game.save_recovered):
            game.save_error = ""
            game.save_recovered = False
            return True
    except (OSError, savegame.UnsupportedVersion):
        pass
    return False


def apply_profiles(game, looks):
    """Edit the two existing players without swapping controls or resetting a farm."""
    from .title_valley import can_use_slots

    if not can_use_slots(game) or game.load_failed:
        return False
    if looks == game.look:
        return True
    before = game.look
    current = [(p.appearance, p.name, p.frames) for p in game.players]
    ok = False
    try:
        game.look = [dict(look) for look in looks]
        for player, look in zip(game.players, game.look):
            player.set_appearance(look, look["name"])
        if game.started:
            ok = game._save()
        else:
            ok = not game.has_save or _save_profiles_at_title(game, game.look)
        return ok
    except (OSError, pg.error):
        # A missing or damaged cutout may fail when rebuilding P2's frames
        # after P1 has already changed. Keep the draft available for retry.
        return False
    finally:
        if not ok:
            game.look = before
            for player, old in zip(game.players, current):
                player.appearance, player.name, player.frames = old
