"""Settings + game-state persistence (collect / apply / save).

Owner: "Core & Save/Load" chat.
Related modules: savegame.py (disk I/O, corruption guard).
IMPORTANT: when any other system adds new persistent state, both
``_collect_save`` and ``_apply_save`` must be updated together, and
``_apply_save`` must tolerate older saves that lack the new keys.
PREFERRED since 2026-09: don't edit this file -- define ``_on_save_<domain>()``
(returns a dict with uniquely-named keys) and ``_on_load_<domain>(d)`` (reads
them back with ``d.get(key, default)``) in your own mixin; see systems/hooks.py.
"""
from collections import Counter
import traceback

from ..settings import P1_KEYS, P2_KEYS, AREA_FARM
from .. import savegame, quests, weather, animals
from ..crops import Crop, CROPS
from .. import furniture as F
from ..animals import Animal


class SaveMixin:
    """Round-trips settings and the full game state to/from disk."""

    # This is a device preference, not part of a farm or a LAN snapshot.
    reduce_motion = False

    # ---------- settings persistence ----------
    def _settings_dict(self):
        return {"master": self.audio.master, "sfx": self.audio.sfx_vol,
                "music": self.audio.music_vol, "fullscreen": self.fullscreen,
                "reduce_motion": self.reduce_motion,
                "keys": {"p1": dict(P1_KEYS), "p2": dict(P2_KEYS)}}

    def _apply_settings(self, s):
        # Don't enable a preference from a malformed value such as "false".
        self.reduce_motion = s.get("reduce_motion") is True
        self.audio.set_master(s.get("master", self.audio.master))
        self.audio.set_sfx(s.get("sfx", self.audio.sfx_vol))
        self.audio.set_music(s.get("music", self.audio.music_vol))
        if s.get("fullscreen") and not self.fullscreen:
            self.toggle_fullscreen(persist=False)
        keys = s.get("keys", {})
        from ..settings import DEFAULT_P1_KEYS, DEFAULT_P2_KEYS, KEY_ACTIONS
        control_label = dict(KEY_ACTIONS)
        from ..menu import _reserved_keys
        import pygame as _pg
        # Older settings may predate the current shortcut and rebinding rules.
        reserved = _reserved_keys() | {_pg.K_ESCAPE, _pg.K_UNKNOWN}
        bindings = ((P1_KEYS, keys.get("p1", {}), DEFAULT_P1_KEYS, "P1"),
                    (P2_KEYS, keys.get("p2", {}), DEFAULT_P2_KEYS, "P2"))
        for dst, src, dflt, who in bindings:
            for act, code in src.items():
                if act not in dflt or type(code) is not int:
                    continue
                # SDL keycodes are signed 32-bit. An arbitrary JSON integer
                # can overflow pygame.key.name or get_pressed on Windows.
                name = _pg.key.name(code) if 0 < code < 2**31 else ""
                if name and code not in reserved:
                    dst[act] = code
                else:
                    dst[act] = dflt[act]
                    self._settings_notes = getattr(self, "_settings_notes", [])
                    self._settings_notes.append(
                        f"按键 {name.upper() or '未知'} 不可用，"
                        f"{who} 的「{control_label[act]}」已恢复为 {_pg.key.name(dflt[act]).upper()}。")
        # Duplicate assignments can also come from old settings with no
        # reserved keys. Repair only conflicts; a reset can reveal the next
        # conflict, but each pass permanently restores at least one default.
        repaired = set()
        while True:
            counts = Counter((*P1_KEYS.values(), *P2_KEYS.values()))
            conflicts = [(dst, act, default, who) for dst, _, dflt, who in bindings
                         for act, default in dflt.items()
                         if dst[act] != default and counts[dst[act]] > 1]
            if not conflicts:
                break
            for dst, act, default, who in conflicts:
                dst[act] = default
                repaired.add(who)
        if repaired:
            self._settings_notes = getattr(self, "_settings_notes", [])
            self._settings_notes.append(
                "、".join(sorted(repaired)) + " 的冲突按键已恢复为默认值。")

    def save_settings(self):
        return savegame.save_settings(self._settings_dict())

    # ---------- game-state persistence ----------
    def _on_reset_save_disk_extensions(self):
        self._disk_extensions = {}

    def _collect_save(self, *, disk=False):
        w = self.world
        def kstr(k):
            return f"{k[0]}|{k[1]}|{k[2]}"
        players = []
        for p in self.players:
            players.append({
                "x": p.x, "y": p.y, "energy": p.energy, "health": p.health,
                "name": p.name, "look": dict(p.appearance),
                "skills": p.skills.to_dict(), "tiers": dict(p.tool_tiers),
                "inv": {"items": dict(p.inv.items), "order": list(p.inv.item_order),
                        "selected": p.inv.selected,
                        "hotbar": [list(e) for e in p.inv.hotbar_order]}})
        crops = [{"k": kstr(k), "name": c.name, "age": c.age,
                  "watered": c.watered, "dead": c.dead} for k, c in w.crops.items()]
        out = {
            "gold": self.gold,
            "time": {"minutes": self.time.minutes, "day": self.time.day,
                     "season_idx": self.time.season_idx, "year": self.time.year},
            "mine_level": w.mine_level, "current": w.current,
            "players": players,
            "tilled": sorted(kstr(k) for k in w.tilled),     # §0.3: sorted lists
            "tilled_idle": {kstr(k): v for k, v in sorted(self.tilled_idle.items(), key=lambda kv: kstr(kv[0]))},
            "watered": sorted(kstr(k) for k in w.watered),
            "crops": crops,
            "furniture": [pl.to_dict() for pl in w.home_furniture],
            "home_wall_idx": w.home_wall_idx, "home_floor_idx": w.home_floor_idx,
            "friend": dict(w.friend),
            "active_quests": [quests.to_dict(q) for q in self.active_quests],
            "quest_offers": [quests.to_dict(q) for q in self.quest_offers],
            "npc_gifted": sorted(self.npc_gifted_today, key=str),
            "weather": self.weather,
            "animals": [a.to_dict() for a in self.animals],
            "farm_objects": [[gx, gy, k] for (gx, gy), k in w.farm_objects.items()],
            "claimed_festivals": sorted(self.claimed_festivals, key=str),
        }
        if disk:
            # Unlike live LAN snapshots, an incomplete snapshot must never
            # commit. The hook bus normally suppresses individual exceptions.
            for name in self._hook_names("_on_save_"):
                out.update(getattr(self, name)())
        else:
            out.update(self._gather_hooks("_on_save_"))
        self._keep_unloaded_domain_keys(out)
        if disk:
            # Untracked saves retain the same shape as before. Never carry a
            # cleared watch as an unknown extension from the source file.
            q = quests.watched(self)
            if q:
                out["quest_watch"] = quests.to_dict(q)
            else:
                out.pop("quest_watch", None)
            # Only the writer knows every key this build can serialize. Reduce
            # the source snapshot to unrecognized fields after the first write
            # attempt, then carry those through only on the same farm's disk.
            self._disk_extensions = {key: value for key, value in self._disk_extensions.items()
                                     if key not in out and key != "quest_watch"}
            out.update(self._disk_extensions)
        else:
            out.pop("quest_watch", None)
        return out

    def _keep_unloaded_domain_keys(self, out):
        """A domain whose ``_on_load_*`` hook failed this session is running on
        reset defaults. Write the values we originally LOADED for that domain's
        keys back instead, so one hook bug can never wipe saved progress."""
        raw = getattr(self, "_load_raw", None)
        failed = getattr(self, "_load_failed_hooks", None)
        if not raw or not failed:
            return
        for name in failed:
            f = getattr(self, "_on_save_" + name[len("_on_load_"):], None)
            keys = ()
            if f is not None:
                try:
                    keys = tuple((f() or {}).keys())
                except Exception:
                    keys = ()
            for k in keys:
                if k in raw:
                    out[k] = raw[k]
        for k, v in raw.items():            # keys no hook produced at all
            if k not in out:
                out[k] = v

    def _apply_save(self, d, respawn=True, *, disk=False):
        w = self.world
        self.gold = d.get("gold", self.gold)
        t = d.get("time", {})
        self.time.minutes = t.get("minutes", self.time.minutes)
        self.time.day = t.get("day", self.time.day)
        self.time.season_idx = t.get("season_idx", self.time.season_idx)
        self.time.year = t.get("year", self.time.year)
        lvl = d.get("mine_level", 1)
        if lvl != 1:
            w.regen_mine(lvl)

        def parse(s):
            a, gx, gy = s.split("|")
            return (a, int(gx), int(gy))

        w.tilled = set(parse(s) for s in d.get("tilled", []))
        # idle-tilled counters; .get(...,{}) tolerates older saves without the key
        self.tilled_idle = {parse(s): v for s, v in d.get("tilled_idle", {}).items()}
        w.watered = set(parse(s) for s in d.get("watered", []))
        w.crops = {}
        for cd in d.get("crops", []):
            if cd.get("name") not in CROPS:        # skip crops a newer build renamed/removed
                continue
            try:
                c = Crop(cd["name"])
                c.age = cd.get("age", 0)
                c.watered = cd.get("watered", False)
                c.dead = cd.get("dead", False)
                w.crops[parse(cd["k"])] = c
            except Exception:
                pass
        w.home_furniture = []
        for fd in d.get("furniture", []):
            if fd.get("kind") not in F.CAT:        # skip unknown furniture kinds
                continue
            args = {k: fd[k] for k in ("kind", "gx", "gy", "rot", "ci", "level",
                                       "store", "ox", "oy", "on", "data") if k in fd}
            try:
                w.home_furniture.append(F.Placed(**args))
            except Exception:
                pass
        # migration: old saves had a FIXED bed at (2,2) that was never in the
        # furniture list -- give them the same bed as a movable piece
        if not any(pl.kind == "bed" for pl in w.home_furniture):
            w.home_furniture.append(F.Placed("bed", 2, 2, 0, 9))
        w.home_wall_idx = d.get("home_wall_idx", 0)
        w.home_floor_idx = d.get("home_floor_idx", 0)
        w.friend = dict(d.get("friend", {}))
        self.active_quests = [dict(q) for q in d.get("active_quests", [])]
        if disk:
            self.quest_watch = quests.restore_watch(self.active_quests, d.get("quest_watch"))
        # an EMPTY board is legit (all of today's offers taken) -- only a save
        # that lacks the key gets a fresh roll; on_new_day refills each morning
        if "quest_offers" in d:
            self.quest_offers = [dict(q) for q in (d.get("quest_offers") or [])]
        else:
            self.quest_offers = [quests.generate() for _ in range(3)]
        self.npc_gifted_today = set(d.get("npc_gifted", []))
        self.weather = d.get("weather", weather.pick(self.time.season))
        self.animals = []
        for a in d.get("animals", []):
            if a.get("kind") not in animals.ANIMALS:   # skip unknown livestock kinds
                continue
            self.animals.append(Animal(a["kind"], a.get("gx", 34), a.get("gy", 16),
                                       a.get("friend", 0), a.get("has_produce", True)))
        w.farm_objects = {(o[0], o[1]): o[2] for o in d.get("farm_objects", [])}
        self.claimed_festivals = set(d.get("claimed_festivals", []))
        w.refresh_home_solids()
        for i, pd in enumerate(d.get("players", [])[:2]):
            p = self.players[i]
            if disk and not pd.get("look") and pd.get("name"):
                # Older farmers could have a name but no appearance yet.
                self.look[i]["name"] = pd["name"]
                p.set_appearance(self.look[i], pd["name"])
            elif "look" in pd:
                self.look[i] = dict(pd["look"])
                p.set_appearance(pd["look"], pd.get("name"))
            p.x, p.y = pd.get("x", p.x), pd.get("y", p.y)
            p.energy = pd.get("energy", p.energy)
            p.health = pd.get("health", p.health)
            p.skills.load(pd.get("skills", {}))
            for t, tier in pd.get("tiers", {}).items():
                if t in p.tool_tiers:
                    p.tool_tiers[t] = int(tier)
            iv = pd.get("inv", {})
            p.inv.items = dict(iv.get("items", {}))
            p.inv.item_order = list(iv.get("order", list(p.inv.items.keys())))
            p.inv.selected = iv.get("selected", 0)
            # restore the player's hotbar arrangement; old saves without the key
            # keep the default order. reconcile() heals either against contents.
            saved_hot = iv.get("hotbar")
            if saved_hot:
                p.inv.hotbar_order = [tuple(e) for e in saved_hot if len(e) == 2]
            p.inv.reconcile()
        w.current = d.get("current", AREA_FARM)
        # domain state; must tolerate old saves. A failing hook is remembered so
        # _collect_save keeps that domain's ORIGINAL keys (see below).
        failed = self._run_hooks_tracked("_on_load_", d)
        if disk and failed:
            raise ValueError("Could not restore domain(s): " + ", ".join(failed))
        if not getattr(self, "_net_applying_world", False):
            self._load_failed_hooks = failed
            self._load_raw = d if failed else None
            if failed:
                self._report_failed_load_hooks(failed)
        if respawn:
            self._spawn_area_entities()
        self._update_camera(self.world.area)
        if disk:
            self._disk_extensions = d.copy()

    def _report_failed_load_hooks(self, failed):
        """Keep a copy of the save, note why, and tell the player once."""
        try:
            savegame.preserve_corrupt()
            savegame.log_error("load hooks failed: " + ", ".join(failed))
        except Exception:
            pass
        # a domain hook we cannot map back to its save keys: lock saving (the
        # same guard Core uses when the whole save fails to load)
        if any(getattr(self, "_on_save_" + n[len("_on_load_"):], None) is None
               for n in failed):
            self.load_failed = True
        t = getattr(self, "toast", None)
        try:
            if t:
                t("有部分进度未能读取", "原存档仍保留。",
                  color=(235, 170, 110), seconds=6.0)
            else:
                self.ui.log("部分进度暂未能读取，原存档仍保留。")
        except Exception:
            pass

    def _restore_farm(self, *, switched=False):
        """Apply the first *playable* candidate, retaining live objects on failure.

        reset() allocates new world, players, UI and domain state. Keep references
        to the running session (including transient state) and detach the shared
        appearance list before trying each candidate. No second load of the
        possibly failing domain hooks is needed for rollback.
        """
        if not savegame.has_save():
            self.save_error = "暂时没有可读的存档。"
            return False
        previous = vars(self).copy()
        error = "存档无法读取，已暂停写入。"
        try:
            for data, backup in savegame.candidates():
                try:
                    self.look = [dict(look) for look in previous["look"]]
                    if switched:
                        # No appearance in a legacy farm must mean the same
                        # thing as on a clean boot, not the last slot's skin.
                        saved = data.get("players", ())
                        for i, default in enumerate(self.default_looks()):
                            if i >= len(saved) or not saved[i].get("look"):
                                self.look[i] = default
                    self.reset()
                    self._apply_save(data, disk=True)
                except Exception:
                    savegame.log_error(traceback.format_exc())
                    vars(self).clear()
                    vars(self).update(previous)
                    continue
                self.has_save = True
                self.save_recovered = backup
                self.save_error = ""
                self.load_failed = False
                if backup:
                    savegame.preserve_corrupt()
                return True
        except savegame.UnsupportedVersion:
            error = "存档来自更新版本，已暂停写入。"
        except OSError:
            savegame.log_error(traceback.format_exc())
        self.load_failed = True
        self.save_error = error
        self.save_recovered = False
        return False

    def switch_slot(self, slot, *, create=False):
        """Open a confirmed local slot. Never use a failed target for autosaves."""
        if self.demo or self.net_mode or getattr(self, "_net_client_session", False):
            self.save_error = "请先退出演示或联机模式。"
            return False
        source = savegame.active_slot()
        status = savegame.slot_info(slot)["status"]
        # The file may have changed since the selection screen was opened.
        if status not in (("empty",) if create else ("valid", "backup")):
            self.save_error = "存档状态已变化，请重新选择。"
            return False
        if source == slot and (self.started or self.has_save) and not self.load_failed:
            if create:
                self.save_error = "当前农场仍在使用，请选择其他空档。"
                return False
            self.begin_play()  # Keep in-memory edits; only F6 requests a reload.
            return True
        if self.started:
            if (self.load_failed or savegame.slot_info(source)["status"] in ("corrupt", "future")
                    or not self._save()):
                self.save_error = "当前农场未能保存，已取消切换。"
                return False

        # Both farm constructors already roll back failed world/domain changes.
        # Also restore the source's writer, protection flags and error reporting.
        previous = vars(self).copy()
        savegame.select_slot(slot)
        try:
            self.save_recovered = self.load_failed = False
            if create:
                ok = self.new_game(require_empty=True)
            else:
                ok = self._restore_farm(switched=source != slot)
                if ok:
                    self.begin_play()
        except Exception:
            savegame.log_error(traceback.format_exc())
            self.save_error = "打开存档失败，原农场已保留。"
            ok = False
        if not ok:
            error = self.save_error
            savegame.select_slot(source)
            vars(self).clear()
            vars(self).update(previous)
            self.save_error = error or "未能切换存档，原农场已保留。"
            return False

        if not savegame.remember_slot(slot):
            self.save_error = f"存档 {slot:02} 已打开，但未能记住选择。"
            self.ui.log(self.save_error)
        else:
            action = "已从备份恢复" if self.save_recovered else ("已新建" if create else "已打开")
            self.ui.log(f"{action}存档 {slot:02}。")
        return True

    def _new_farm(self, looks, *, require_empty=False):
        """Confirmed replacement: publish the new farm before discarding the old."""
        if self.demo or self.net_mode or getattr(self, "_net_client_session", False):
            self.save_error = "请先退出演示或联机模式。"
            return False
        previous = vars(self).copy()
        try:
            self.look = [dict(look) for look in looks]
            self.reset()
            data = self._collect_save(disk=True)
            if not savegame.save_game(data, require_empty=require_empty,
                                      preserve_primary=self.save_recovered or self.load_failed):
                raise OSError("new farm was not committed")
        except Exception:
            if not require_empty:  # Do not write diagnostics into a competing farmer's slot.
                savegame.log_error(traceback.format_exc())
            vars(self).clear()
            vars(self).update(previous)
            self.save_error = ("空存档已被占用或无法写入，原进度已保留。"
                               if require_empty else "新建失败，原进度已保留。")
            return False
        self.has_save = True
        self.save_recovered = self.load_failed = False
        self.save_error = ""
        self.begin_play()
        return True

    def _save(self):
        if (getattr(self, "demo", False) or getattr(self, "net_mode", None) == "client"
                or getattr(self, "_net_client_session", False)
                or not self.started or self.load_failed):
            return False
        try:
            with self._unparked():                # never persist off-map parked players
                data = self._collect_save(disk=True)
            if self.independent():
                data["current"] = self.view_area()
            if savegame.save_game(data, preserve_primary=self.save_recovered):
                self.has_save = True
                self.save_error = ""
                self.save_recovered = False
                return True
        except Exception:
            savegame.log_error(traceback.format_exc())
        self.save_error = "保存失败，原进度已保留。"
        self.has_save = savegame.has_save()
        return False
