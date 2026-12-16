r"""JSON save/load for game progress and settings -- crash-safe and update-safe.

WHERE SAVES LIVE
----------------
Saves are stored in a stable per-user folder OUTSIDE the game directory:
  Windows : %APPDATA%\NaiwaValley-0.5\
  Linux   : ~/.local/share/NaiwaValley-0.5/   (or $XDG_DATA_HOME)
This is the important fix: updating or replacing the game folder can no longer
wipe your progress, because the save isn't inside the game folder anymore.
First launch imports a copy of the previous Naiwa Valley farm.

FILES
-----
  savegame.json      : full game state (slot 1, unchanged for existing farms)
  savegame.bak       : the PREVIOUS good save, kept automatically on every write
  savegame.corrupt   : a copy of a save that failed to load (kept for recovery)
  savegame_error.txt : traceback of the last failed load (for diagnosis)
  savegame-2.* / savegame-3.* : independent farms with the same recovery policy
  last_slot.json     : last successfully opened slot, not the menu cursor
  settings.json      : audio, keys and fullscreen shared by all slots

Farm and preference writes use a same-directory temporary file, fsync and os.replace.
Loading falls back to .bak if the main file is missing or invalid. A newer
schema is not corruption: keep the file and refuse to overwrite it.
"""
from hashlib import sha256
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
    d = os.path.join(base, "NaiwaValley-0.5")
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        # Never fall back to writing the working directory on a permissions error.
        pass
    return d


_DIR = _user_dir()
SETTINGS_PATH = os.path.join(_DIR, "settings.json")
SLOT_IDS = (1, 2, 3)


def _slot_paths(slot):
    """Slot IDs are fixed integers; never turn a player-supplied name into a path."""
    if type(slot) is not int or slot not in SLOT_IDS:
        raise ValueError("invalid save slot")
    stem = os.path.join(_DIR, "savegame" if slot == 1 else f"savegame-{slot}")
    return stem + ".json", stem + ".bak", stem + ".corrupt", stem + "_error.txt"


def _migrate_once():
    """Copy the newest available farm without sharing a writable slot."""
    marker = os.path.join(_DIR, ".migrated")
    if os.path.exists(marker):
        return
    base = os.path.dirname(_DIR)
    try:
        # Opening settings alone does not start a farm. Select their sources
        # independently, but never mix one farm's primary with another's backup.
        groups = [_slot_paths(slot)[:2] for slot in SLOT_IDS]
        groups.extend([(SETTINGS_PATH,), (os.path.join(_DIR, "last_slot.json"),)])
        for group in groups:
            # A group's last file marks it complete. In particular, never
            # hide an existing backup-only farm with an older primary.
            if os.path.exists(group[-1]):
                continue
            for version in ("NaiwaValley-0.4", "NaiwaValley-0.3", "NaiwaValley"):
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


def _publish_empty(staged, path, companion):
    """Publish a new slot without ever replacing an existing primary."""
    # Check for a backup-only farm after staging. Permission errors must abort.
    try:
        os.lstat(companion)
    except FileNotFoundError:
        pass
    else:
        raise FileExistsError(companion)
    if os.name == "nt":
        os.rename(staged, path)  # Windows refuses an existing destination
    else:
        # POSIX rename replaces a concurrent writer. Link from the *temporary*
        # inode instead, never the original player's farm.
        os.link(staged, path)
        try:
            os.unlink(staged)
        except OSError:
            pass  # the complete destination is already committed


def _atomic_write(path, raw, *, backup=None, empty_companion=None):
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
            target, staged, previous = backup
            _atomic_write(target, staged)
        try:
            if empty_companion is None:
                os.replace(temp.name, path)
            else:
                _publish_empty(temp.name, path, empty_companion)
        except OSError:
            # A lock on the primary can reject only the final rename. The
            # current farm is intact; restore its *distinct* previous backup.
            if backup is not None and previous is not None and previous != staged:
                _atomic_write(target, previous)
            raise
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
    if "style" in look:
        _check(type(look["style"]) is int and 0 <= look["style"] <= 3)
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


def _validate_tile(key):
    """Check every plot before choosing a candidate, not just planted ones."""
    _check(isinstance(key, str))
    area, x, y = key.split("|")
    _check(area and x.isdecimal() and y.isdecimal())
    # Match the loader's integer conversion (including its length limit).
    _validate_cell(int(x), int(y))


def _validate_cell(x, y):
    _check(type(x) is int and type(y) is int and x >= 0 and y >= 0)


def _validate_farm_tiles(data):
    for field in ("tilled", "watered"):
        tiles = data.get(field, [])
        _check(isinstance(tiles, list))
        for key in tiles:
            _validate_tile(key)
    idle = data.get("tilled_idle", {})
    _check(isinstance(idle, dict))
    for key, days in idle.items():
        _validate_tile(key)
        # A malformed counter can survive loading and crash the next dawn.
        _check(type(days) is int and days >= 0)
    objects = data.get("farm_objects", [])
    _check(isinstance(objects, list))
    for obj in objects:
        _check(isinstance(obj, list) and len(obj) == 3)
        x, y, kind = obj
        _validate_cell(x, y)
        _check(isinstance(kind, str) and kind)


def _validate_json_numbers(tree):
    """Reject numbers that a later strict write cannot represent."""
    if isinstance(tree, dict):
        for value in tree.values():
            _validate_json_numbers(value)
    elif isinstance(tree, list):
        for value in tree:
            _validate_json_numbers(value)
    elif type(tree) is float:
        _check(math.isfinite(tree))


def _decode(raw):
    """Validate disk-only metadata; network snapshots keep their old shape."""
    data = json.loads(raw.decode("utf-8"))
    _check(isinstance(data, dict))
    version = data.pop("save_schema", 0)
    _check(type(version) is int and version >= 0)
    if version > 1:
        raise UnsupportedVersion("save requires a newer build")
    # Python's JSON decoder accepts NaN and Infinity and may overflow a large
    # exponent to infinity. No supported farm can round-trip these values.
    _validate_json_numbers(data)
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
        _validate_tile(crop["k"])
    _validate_farm_tiles(data)
    return data


def _read_bytes(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return None


def _last_slot():
    """A missing or damaged preference must never hide an existing farm."""
    try:
        raw = _read_bytes(os.path.join(_DIR, "last_slot.json"))
    except OSError:
        raw = None
    occupied = [slot for slot in SLOT_IDS if any(map(os.path.exists, _slot_paths(slot)[:2]))]
    for slot in occupied:
        if raw == str(slot).encode("ascii"):
            return slot
    return occupied[0] if occupied else SLOT_IDS[0]


def active_slot():
    return _active_slot


def remember_slot(slot):
    """Commit the resume preference only after a farm was successfully opened."""
    _slot_paths(slot)  # Validate independently from select_slot.
    try:
        _atomic_write(os.path.join(_DIR, "last_slot.json"), str(slot).encode("ascii"))
        return True
    except OSError:
        return False


def select_slot(slot, *, persist=False):
    """Switch the I/O target, not the farm in memory. Browsing never calls this."""
    global _active_slot, SAVE_PATH, BAK_PATH, CORRUPT_PATH, ERROR_LOG
    paths = _slot_paths(slot)
    if persist and not remember_slot(slot):
        return False
    _active_slot = slot
    SAVE_PATH, BAK_PATH, CORRUPT_PATH, ERROR_LOG = paths
    return True


_migrate_once()
select_slot(_last_slot())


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


def _read_pair(main, backup):
    # A newer backup also prevents saving. Check the pair before offering
    # an apparently playable but unwritable farm, even if its primary is valid.
    raw, old = _read_bytes(main), _read_bytes(backup)
    if raw is None and old is None:
        return None
    return (_candidate(raw), raw), (_candidate(old), old)


def slot_info(slot, *, prefer_backup=False):
    """Read a menu preview without changing slots, applying hooks or writing files."""
    main, backup, _, _ = _slot_paths(slot)
    info = dict(id=slot, status="empty", season=SEASONS[0], season_idx=0,
                day=1, year=1, gold=0, mtime=0.0, players=[])
    try:
        pair = _read_pair(main, backup)
        if pair is None:
            return info
        # A hook may have rejected a superficially valid primary at startup.
        # Show the actual recovered checkpoint, not a farm that never opened.
        recovered = prefer_backup or pair[0][0] is None
        data, raw = pair[int(recovered)]
        if data is None:
            info["status"] = "corrupt"
            return info
        t = data.get("time", {})
        season_idx = t.get("season_idx", 0)
        info.update(status="backup" if recovered else "valid", revision=sha256(raw).hexdigest(),
                    season=SEASONS[season_idx], season_idx=season_idx,
                    day=t.get("day", 1), year=t.get("year", 1), gold=data["gold"],
                    mtime=os.path.getmtime(backup if recovered else main))
        for i, player in enumerate(data.get("players", [])):
            look = player.get("look", {})
            name = player.get("name") or look.get("name", "")
            name = "".join(c for c in name if c.isprintable()).strip()[:12]
            profile = dict(name=name or f"P{i + 1}", avatar=look.get("naiwa", i),
                           style=look.get("style", 0))
            if look.get("custom_name") is True:
                profile["custom_name"] = True
            info["players"].append(profile)
    except UnsupportedVersion:
        info["status"] = "future"
    except OSError:
        # An unreadable slot is not an empty slot.
        info["status"] = "corrupt"
    return info


def inspect_slot(slot):
    """Read a structural status for each file independently. Never open a farm."""
    files = []
    for role, path in zip(("primary", "backup", "archive"), _slot_paths(slot)[:3]):
        info = dict(role=role, status="missing", mtime=None, size=None)
        try:
            with open(path, "rb") as file:
                stat = os.fstat(file.fileno())
                info.update(mtime=stat.st_mtime, size=stat.st_size)
                if role == "archive":
                    info["status"] = "archived"
                else:
                    raw = file.read()
                    info["status"] = "valid" if _candidate(raw) is not None else "corrupt"
        except FileNotFoundError:
            pass
        except UnsupportedVersion:
            info["status"] = "future"
        except OSError:
            info["status"] = "unreadable"
        files.append(info)
    return {"id": slot, "files": files}


def copy_to_empty(source, destination):
    """Copy exactly the previewed checkpoint. Never change the active writer."""
    main, backup, _, _ = _slot_paths(destination)
    if (not isinstance(source, dict) or type(source.get("id")) is not int
            or source["id"] != active_slot() or destination == active_slot()
            or source.get("status") not in ("backup", "valid")):
        return False
    try:
        pair = _read_pair(SAVE_PATH, BAK_PATH)
        if not pair:
            return False
        data, raw = pair[int(source["status"] == "backup")]
        if data is None or sha256(raw).hexdigest() != source.get("revision"):
            return False
        _atomic_write(main, raw, empty_companion=backup)
        return True
    except (OSError, UnsupportedVersion):
        return False


def candidates():
    """Try both files in turn, including when a domain cannot apply valid JSON."""
    for backup, (data, _) in enumerate(_read_pair(SAVE_PATH, BAK_PATH) or ()):
        if data is not None:
            yield data, bool(backup)


def load_game():
    """Best structurally valid farm, or None. Game also checks its load hooks."""
    try:
        return next((data for data, _ in candidates()), None)
    except (OSError, UnsupportedVersion):
        return None


def save_game(data, *, preserve_primary=False, require_empty=False):
    """Save a complete farm, optionally claiming an empty slot without replacement."""
    try:
        raw = json.dumps(dict(data, save_schema=1), allow_nan=False,
                         ensure_ascii=False).encode("utf-8")
        _decode(raw)
        if require_empty:
            # The read-only slot preview is not a reservation. Another process
            # may have created this farm while the new world was generated.
            _atomic_write(SAVE_PATH, raw, empty_companion=BAK_PATH)
            return True
        old = _read_bytes(SAVE_PATH)
        # The only remaining copy of a newer save may be the backup. Don't
        # replace it on the next autosave after a confirmed new game.
        previous = _read_bytes(BAK_PATH)
        _candidate(previous)
        if old == raw:
            return True
        backup = None
        if old is not None:
            invalid = _candidate(old) is None
            if preserve_primary or invalid:
                backup = (CORRUPT_PATH, old, _read_bytes(CORRUPT_PATH))
            else:
                backup = (BAK_PATH, old, previous)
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
