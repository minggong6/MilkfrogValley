r"""JSON save/load for game progress and settings -- crash-safe and update-safe.

WHERE SAVES LIVE
----------------
Saves are stored in a stable per-user folder OUTSIDE the game directory:
  Windows : %APPDATA%\NaiwaValley-0.4\
  Linux   : ~/.local/share/NaiwaValley-0.4/   (or $XDG_DATA_HOME)
This is the important fix: updating or replacing the game folder can no longer
wipe your progress, because the save isn't inside the game folder anymore.
First launch imports a copy of the previous Naiwa Valley farm.

FILES
-----
  savegame.json      : full game state
  savegame.bak       : the PREVIOUS good save, kept automatically on every write
  savegame.corrupt   : a copy of a save that failed to load (kept for recovery)
  savegame_error.txt : traceback of the last failed load (for diagnosis)
  settings.json      : audio volumes + fullscreen

Both writes use a same-directory temporary file, fsync and os.replace.
Loading falls back to .bak if the main file is missing or invalid. A newer
schema is not corruption: keep the file and refuse to overwrite it.
"""
import json
import math
import os
import tempfile

from .settings import DAYS_PER_SEASON, DAY_END_MIN, SEASONS


def _user_dir():
    """A stable folder that survives game-folder updates."""
    base = os.environ.get("APPDATA")                       # Windows
    if not base:
        base = os.environ.get("XDG_DATA_HOME") or \
            os.path.join(os.path.expanduser("~"), ".local", "share")
    d = os.path.join(base, "NaiwaValley-0.4")
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        # Never fall back to writing the working directory on a permissions error.
        pass
    return d


_DIR = _user_dir()
SAVE_PATH = os.path.join(_DIR, "savegame.json")
BAK_PATH = os.path.join(_DIR, "savegame.bak")
CORRUPT_PATH = os.path.join(_DIR, "savegame.corrupt")
ERROR_LOG = os.path.join(_DIR, "savegame_error.txt")
SETTINGS_PATH = os.path.join(_DIR, "settings.json")


def _migrate_once():
    """Copy the newest available farm without sharing a writable slot."""
    marker = os.path.join(_DIR, ".migrated")
    if os.path.exists(marker):
        return
    base = os.path.dirname(_DIR)
    try:
        # Opening settings alone does not start a farm. Select their sources
        # independently, but never mix one farm's primary with another's backup.
        for group in ((SAVE_PATH, BAK_PATH), (SETTINGS_PATH,)):
            # A group's last file marks it complete. In particular, never
            # hide an existing backup-only farm with an older primary.
            if os.path.exists(group[-1]):
                continue
            for version in ("NaiwaValley-0.3", "NaiwaValley"):
                previous = [(os.path.join(base, version, os.path.basename(dst)), dst)
                            for dst in group]
                if not any(os.path.isfile(old) for old, _ in previous):
                    continue
                for old, dst in previous:
                    if os.path.exists(dst):
                        # Interrupted after the first copy? Only resume if
                        # the current farm still matches the source exactly.
                        if _read_bytes(old) != _read_bytes(dst):
                            break
                    elif os.path.isfile(old):
                        with open(old, "rb") as source:
                            _atomic_write(dst, source.read())
                break
        with open(marker, "w", encoding="utf-8") as f:
            f.write("ok")
    except OSError:
        pass


def _sync_directory(directory):
    """Some platforms (notably Windows) cannot fsync an open directory."""
    if not hasattr(os, "O_DIRECTORY"):
        return
    try:
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        # Rename has already committed; do not report it as a failed write.
        pass


def _atomic_write(path, raw, *, backup=None):
    directory = os.path.dirname(path)
    temp = tempfile.NamedTemporaryFile(dir=directory, prefix=".naiwa-", suffix=".tmp",
                                       delete=False)
    try:
        with temp as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        # Stage the new farm before touching either of the existing files.
        # Windows needs the temporary file closed before the replacement.
        if backup is not None:
            _atomic_write(*backup)
        os.replace(temp.name, path)
    except BaseException:
        try:
            os.unlink(temp.name)
        except FileNotFoundError:
            pass
        raise
    _sync_directory(directory)


class UnsupportedVersion(ValueError):
    """Do not roll a future farm back to this build's older backup."""


def _finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _check(condition):
    if not condition:
        raise ValueError("invalid save field")


def _validate_player(player):
    _check(isinstance(player, dict))
    _check(isinstance(player.get("name", ""), str))
    for key in ("x", "y", "energy", "health"):
        _check(_finite_number(player.get(key, 0)))
    for key in ("look", "skills", "tiers", "inv"):
        _check(isinstance(player.get(key, {}), dict))
    look = player.get("look", {})
    _check(isinstance(look.get("name", ""), str))
    if "naiwa" in look:
        _check(type(look["naiwa"]) is int and look["naiwa"] in (0, 1))
    inv = player.get("inv", {})
    items = inv.get("items", {})
    _check(isinstance(items, dict))
    _check(all(type(n) is int and n >= 0 for n in items.values()))
    _check(type(inv.get("selected", 0)) is int)
    order = inv.get("order", list(items))
    _check(isinstance(order, list) and all(isinstance(i, str) for i in order))
    _check(len(order) == len(items) and set(order) == set(items))
    hotbar = inv.get("hotbar", [])
    _check(isinstance(hotbar, list))
    for entry in hotbar:
        _check(isinstance(entry, list) and len(entry) == 2
               and entry[0] in ("item", "tool") and isinstance(entry[1], str))


def _decode(raw):
    """Validate disk-only metadata; network snapshots keep their old shape."""
    data = json.loads(raw.decode("utf-8"))
    _check(isinstance(data, dict))
    version = data.pop("save_schema", 0)
    _check(type(version) is int and version >= 0)
    if version > 1:
        raise UnsupportedVersion("save requires a newer build")
    # Old farms predate a number of the hook domains. New saves must carry the
    # complete core; optional extensions remain the responsibility of each hook.
    _check(type(data.get("gold")) is int and data["gold"] >= 0)
    if version:
        _check({"time", "players", "current", "crops"} <= data.keys())
    _check(isinstance(data.get("current", ""), str))
    t = data.get("time", {})
    _check(isinstance(t, dict))
    if version:
        _check({"day", "season_idx", "year", "minutes"} <= t.keys())
    for key in ("day", "season_idx", "year"):
        _check(type(t.get(key, 0)) is int)
    _check(1 <= t.get("day", 1) <= DAYS_PER_SEASON and t.get("year", 1) >= 1)
    _check(0 <= t.get("season_idx", 0) < len(SEASONS))
    _check(_finite_number(t.get("minutes", 0)) and 0 <= t.get("minutes", 0) <= DAY_END_MIN)
    # Mine generation allocates and loops in proportion to depth.
    level = data.get("mine_level", 1)
    _check(type(level) is int and 1 <= level <= 10000)
    if "players" in data:
        _check(isinstance(data["players"], list) and len(data["players"]) == 2)
        for player in data["players"]:
            if version:
                _check(isinstance(player, dict) and {"x", "y", "inv"} <= player.keys())
                _check(isinstance(player["inv"], dict) and "items" in player["inv"])
            _validate_player(player)
    for key in ("active_quests", "quest_offers", "crops", "animals", "furniture"):
        entries = data.get(key, [])
        _check(isinstance(entries, list) and all(isinstance(e, dict) for e in entries))
    for q in data.get("active_quests", []) + data.get("quest_offers", []):
        _check(isinstance(q.get("item"), str) and type(q.get("qty")) is int
               and q["qty"] > 0 and type(q.get("reward")) is int and q["reward"] >= 0)
    for crop in data.get("crops", []):
        _check(isinstance(crop.get("name"), str) and isinstance(crop.get("k"), str)
               and type(crop.get("age", 0)) is int and crop.get("age", 0) >= 0)
        area, x, y = crop["k"].split("|")
        _check(area and x.isdecimal() and y.isdecimal())
    return data


def _read_bytes(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return None


_migrate_once()


def has_save():
    return os.path.exists(SAVE_PATH) or os.path.exists(BAK_PATH)


def _candidate(raw):
    if raw is None:
        return None
    try:
        return _decode(raw)
    except UnsupportedVersion:
        raise
    except (ValueError, RecursionError, OverflowError):
        return None


def candidates():
    """Try both files in turn, including when a domain cannot apply valid JSON."""
    for path in (SAVE_PATH, BAK_PATH):
        data = _candidate(_read_bytes(path))
        if data is not None:
            yield data, path == BAK_PATH


def load_game():
    """Best structurally valid farm, or None. Game also checks its load hooks."""
    try:
        return next((data for data, _ in candidates()), None)
    except (OSError, UnsupportedVersion):
        return None


def save_game(data, *, preserve_primary=False):
    """Save a complete farm; never rotate a rejected primary over a good backup."""
    try:
        raw = json.dumps(dict(data, save_schema=1), allow_nan=False,
                         ensure_ascii=False).encode("utf-8")
        _decode(raw)
        old = _read_bytes(SAVE_PATH)
        if old == raw:
            return True
        # The only remaining copy of a newer save may be the backup. Don't
        # replace it on the next autosave after a confirmed new game.
        _candidate(_read_bytes(BAK_PATH))
        backup = None
        if old is not None:
            invalid = _candidate(old) is None
            backup = (CORRUPT_PATH if preserve_primary or invalid else BAK_PATH, old)
        _atomic_write(SAVE_PATH, raw, backup=backup)
        return True
    except (OSError, ValueError, TypeError, RecursionError, OverflowError):
        return False


def preserve_corrupt():
    """Preserve original bytes, never a re-encoded approximation."""
    try:
        raw = _read_bytes(SAVE_PATH)
        if raw is not None:
            _atomic_write(CORRUPT_PATH, raw)
    except OSError:
        pass


def log_error(text):
    """Record why a load failed, to help diagnose without losing the save."""
    try:
        with open(ERROR_LOG, "w", encoding="utf-8") as f:
            f.write(text)
    except Exception:
        pass


def save_location():
    """Where saves live (for showing the player)."""
    return _DIR


def load_settings():
    try:
        raw = _read_bytes(SETTINGS_PATH)
        if raw is None:
            return None
        settings = json.loads(raw.decode("utf-8"))
        _check(isinstance(settings, dict))
        for key in ("master", "sfx", "music"):
            v = settings.get(key, 0)
            _check(_finite_number(v) and 0 <= v <= 1)
        _check(type(settings.get("fullscreen", False)) is bool)
        keys = settings.get("keys", {})
        _check(isinstance(keys, dict))
        for side in ("p1", "p2"):
            _check(isinstance(keys.get(side, {}), dict))
        return settings
    except (OSError, ValueError, RecursionError, OverflowError):
        return None


def save_settings(data):
    try:
        _atomic_write(SETTINGS_PATH, json.dumps(data, allow_nan=False).encode("utf-8"))
        return True
    except (OSError, TypeError, ValueError, RecursionError, OverflowError):
        return False
