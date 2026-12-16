"""Movement, inventory actions and sprite rendering for both local players."""
import math
import pygame
from ..settings import TILE, PLAYER_SPEED, MAX_ENERGY, MAX_HEALTH
from .. import assets

_DIR = {(0, 1): "down", (0, -1): "up", (-1, 0): "left", (1, 0): "right"}

# how far (radians, screen space) the tool head sweeps from 'up' to the strike,
# chosen per facing so it always arcs toward the side we're facing
_SWING_DELTA = {(0, 1): math.pi, (1, 0): math.pi / 2, (-1, 0): -math.pi / 2, (0, -1): 0.0}


def _swing_theta(prog, fx, fy):
    """Tool head angle over a use-swing: starts overhead, sweeps to the facing side."""
    k = prog * prog * (3 - 2 * prog)               # smoothstep
    return -math.pi / 2 + _SWING_DELTA[(fx, fy)] * k


class Player:
    def __init__(self, name, keys, appearance, gx, gy):
        self.name = name
        self.keys = keys
        self.appearance = dict(appearance)
        self.x = gx * TILE + TILE / 2
        self.y = gy * TILE + TILE / 2
        self.fx, self.fy = 0, 1
        self.energy = MAX_ENERGY
        self.health = MAX_HEALTH
        self.inv = None
        self.skills = None             # progress.Skills, attached by Game
        self.tool_tiers = {}           # tool -> tier index, attached by Game
        self.hurt_cd = 0.0
        # timed buffs (food, perks, events): kind -> [amount, seconds_left, label]
        # kinds used across the game: "speed" (+fraction move speed), "luck",
        # "mining", "fishing", "farming", "combat" (+fraction damage),
        # "defense" (fraction damage taken removed), "regen" (energy/sec)
        self.buffs = {}
        # animation
        self.frames = assets.frames_for(self.appearance, arms=False)
        self.dirname = "down"
        self.anim_t = 0.0
        self.frame = 0
        self.idle_t = 0.0
        self.moving = False
        self.swing = 0.0           # >0 while a tool swing animation plays
        self.step_acc = 0.0        # footstep dust timer
        self.emit_step = False     # flag read by game to spawn dust
        # item-use animation (eat / drink / sow / place / generic)
        self.item_use = 0.0        # seconds remaining
        self.item_use_dur = 0.0    # total duration of the current item-use
        self.item_use_kind = None  # "eat" | "drink" | "sow" | "place" | "generic"
        self.item_use_name = None  # item id being animated (kept past stack-empty)
        # happy little hop (emotes / gifts / love boost); ticked by CoopMixin
        self.hop_t = 0.0
        self.hop_dur = 0.3

    def hop(self, dur=0.3):
        """Start a small cosmetic jump (drawn by draw(); no gameplay effect)."""
        self.hop_t = self.hop_dur = max(0.05, dur)

    def set_appearance(self, appearance, name=None):
        self.appearance = dict(appearance)
        if name:
            self.name = name
        self.frames = assets.frames_for(self.appearance, arms=False)

    # ---- buffs (see self.buffs) ----
    def add_buff(self, kind, seconds, amount, label=None):
        """Grant/refresh a timed buff. Re-applying keeps the stronger amount and
        the longer remaining time."""
        cur = self.buffs.get(kind)
        if cur:
            cur[0] = max(cur[0], amount)
            cur[1] = max(cur[1], seconds)
            cur[2] = label or cur[2]
        else:
            self.buffs[kind] = [amount, seconds, label or kind.title()]

    def buff(self, kind):
        """Current amount of a buff (0.0 when inactive)."""
        b = self.buffs.get(kind)
        return b[0] if b else 0.0

    def _tick_buffs(self, dt):
        if not self.buffs:
            return
        for k in list(self.buffs):
            self.buffs[k][1] -= dt
            if self.buffs[k][1] <= 0:
                del self.buffs[k]
        regen = self.buff("regen")
        if regen:
            self.energy = min(MAX_ENERGY, self.energy + regen * dt)

    @property
    def max_health(self):
        bonus = self.skills.max_hp_bonus if self.skills else 0
        return MAX_HEALTH + bonus

    def rect(self):
        return pygame.Rect(self.x - 12, self.y - 6, 24, 18)

    def target_tile(self):
        gx = int(self.x // TILE) + self.fx
        gy = int(self.y // TILE) + self.fy
        return gx, gy

    def update(self, dt, pressed, area):
        self._tick_buffs(dt)
        if self.hurt_cd > 0:
            self.hurt_cd -= dt
        if self.swing > 0:
            self.swing -= dt
        if self.item_use > 0:
            self.item_use -= dt
            if self.item_use <= 0:
                self.item_use = 0.0
                self.item_use_kind = self.item_use_name = None
        self.idle_t += dt
        self.emit_step = False

        dx = dy = 0
        if pressed[self.keys["left"]]:
            dx -= 1
        if pressed[self.keys["right"]]:
            dx += 1
        if pressed[self.keys["up"]]:
            dy -= 1
        if pressed[self.keys["down"]]:
            dy += 1

        self.moving = bool(dx or dy)
        if self.moving:
            self.fx, self.fy = (dx, 0) if dx else (0, dy)
            self.dirname = _DIR.get((self.fx, self.fy), self.dirname)
            mag = (dx * dx + dy * dy) ** 0.5
            spd = PLAYER_SPEED * (0.55 if self.energy <= 0 else 1.0) * (1.0 + self.buff("speed"))
            self._move(dx / mag * spd * dt, 0, area)
            self._move(0, dy / mag * spd * dt, area)
            # walk-cycle animation
            self.anim_t += dt * (spd / 26)
            self.frame = int(self.anim_t) % 4
            # footstep dust cadence
            self.step_acc += dt
            if self.step_acc > 0.28:
                self.step_acc = 0.0
                self.emit_step = True
        else:
            self.frame = 0
            self.anim_t = 0.0

    def _move(self, ddx, ddy, area):
        self.x += ddx
        r = self.rect()
        for gx in range(int(r.left // TILE), int(r.right // TILE) + 1):
            for gy in range(int(r.top // TILE), int(r.bottom // TILE) + 1):
                if area.is_solid(gx, gy):
                    tr = pygame.Rect(gx * TILE, gy * TILE, TILE, TILE)
                    if r.colliderect(tr):
                        if ddx > 0:
                            self.x = tr.left - 12
                        elif ddx < 0:
                            self.x = tr.right + 12
                        r = self.rect()
        self.y += ddy
        r = self.rect()
        for gx in range(int(r.left // TILE), int(r.right // TILE) + 1):
            for gy in range(int(r.top // TILE), int(r.bottom // TILE) + 1):
                if area.is_solid(gx, gy):
                    tr = pygame.Rect(gx * TILE, gy * TILE, TILE, TILE)
                    if r.colliderect(tr):
                        if ddy > 0:
                            self.y = tr.top - 12
                        elif ddy < 0:
                            self.y = tr.bottom + 6
                        r = self.rect()

    def take_damage(self, amount):
        if self.hurt_cd <= 0:
            amount = amount * max(0.0, 1.0 - min(0.8, self.buff("defense")))
            self.health = max(0, self.health - max(1, int(round(amount))))
            self.hurt_cd = 1.0

    def trigger_swing(self):
        self.swing = 0.28

    def trigger_item_use(self, name, kind="generic", dur=0.6):
        """Start an item-use animation (raise-to-mouth, sow, place, ...). Purely
        cosmetic — the game has already applied the item's effect."""
        self.item_use_name = name
        self.item_use_kind = kind
        self.item_use_dur = dur
        self.item_use = dur

    def draw(self, surf, cam):
        from ..naiwa_poses import draw_player
        draw_player(self, surf, cam)
