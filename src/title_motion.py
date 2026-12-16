"""Quiet, foot-planted animation for the two characters on the title meadow."""
from functools import lru_cache
from math import sin, tau

from PIL import Image
import pygame as pg

from .character_images import sprite
from .assets.hud import soft_shadow

GREETING_SECONDS = 2.4


def _ease(x):
    """Smoothstep with zero velocity and acceleration at both ends."""
    x = max(0., min(1., x))
    return x*x*x * (10 + x * (6*x - 15))


def _gesture(t, start, peak, hold, end):
    return _ease((t-start) / (peak-start)) * _ease((end-t) / (end-hold))


def _pose(side, t, expiry):
    # All tracks use the menu clock: no frame counts, RNG or sudden pose swaps.
    sign = 1 - 2 * side
    phase = tau * t / (4.1 + .41*side) + 1.7*side
    breath = sin(phase) - .16*sin(2*phase)
    weight = sin(.91*t + 1.4*side) + .31*sin(1.71*t + side)
    glance = _gesture((t + 5.7*side) % 12.7, .6, 1.67, 2.25, 3.78)
    look = _gesture((t + 5.7*side) % 12.7, 5.52, 6.29, 6.95, 8.17)

    # Anticipate, acknowledge, then settle. The second partner answers with
    # a softer double nod. Both ease back into the *current* idle pose.
    age = GREETING_SECONDS - (expiry - t)
    ready = _gesture(age, 0, .19, .21, .49)
    bow = _gesture(age, .19, .55, .61, 1.14)
    nod = _gesture(age, 1.04, 1.33, 1.39, 1.84)
    lean = _gesture(age, .08, .63, 1.28, 2.25)
    return (breath, .021*weight + .035*sign*lean,
            sign * (.032*glance - .022*look + .017*lean),
            sign * (.069*glance - .055*look + .095*lean) + .021*weight,
            .074*bow + (.042 if side else -.011)*nod - .016*ready)


@lru_cache(maxsize=12)
def _cutout(key, size):
    # A premultiplied source keeps the cutout's soft outline clean when sampled.
    # Cache only one source per model, never an ever-growing list of frames.
    from .naiwa_poses import _title_pixel
    from .player_profiles import MODELS
    art = _title_pixel(MODELS.index(key), "down") if key in MODELS else None
    height = round(size*.81)*2
    if art is None:
        art = sprite(key, height=height)
    else:
        art = pg.transform.scale(art, (round(art.width * height / art.height), height))
    image = Image.frombytes("RGBA", art.get_size(), pg.image.tobytes(art, "RGBA"))
    scale = max(2., image.width / (size*.82))
    return image.convert("RGBa"), scale


# Eye sockets on the two front portraits, in the original 396-high source
# coordinates. Fold only these small patches; never draw over the original art.
_EYES = {
    "naiwa": ((87, 18, 109, 41), (133, 18, 155, 41)),
    "naifen": ((58, 13, 73, 40), (95, 18, 119, 44)),
}


def _blink(source, key, side, t):
    if key not in _EYES:
        return source
    beat = (t + 2.3*side) % (10.7 + .43*side)
    amount = sum(_gesture(beat, at, at+.071, at+.096, at+.209)
                 for at in (1.3, 4.9, 5.24, 9.1))
    if amount < .01:
        return source
    result = source.copy()
    for box in _EYES[key]:
        x0, y0, x1, y1 = (round(v*source.height/396) for v in box)
        # Upper lid travels farther than the lower one.
        seam = y0 + .59*(y1-y0)
        a = round(y0 + (seam-y0)*amount)
        b = max(a+2, round(y1 - (y1-seam)*amount))
        if key == "naifen" and box == _EYES[key][0]:
            # The far eye is on the silhouette. Preserve its contour instead
            # of pulling the transparent sky into the side of the head.
            rim = source.crop((x0, y0, x1, y1))
            skin = source.resize(rim.size, Image.Resampling.BILINEAR, (x1, y0, x1+2, y1))
            rim.paste(skin, (0, 0), rim.getchannel("a"))
            result.paste(rim, (x0, y0))
            lid = source.resize((x1-x0, b-a), Image.Resampling.BILINEAR, (x0, y0, x1, y1))
            result.paste(lid, (x0, a))
            continue
        pad = max(2, round((y1-y0)*.26))
        for u, v, lo, hi in ((y0-pad, a, y0-pad, y0), (a, b, y0, y1), (b, y1+pad, y1, y1+pad)):
            if v > u:
                band = source.resize((x1-x0, v-u), Image.Resampling.BILINEAR,
                                     (x0, lo, x1, hi))
                result.paste(band, (x0, u))
    return result


def _frame(side, key, t, size, expiry=0):
    """Bend the existing cutout along the spine, with both feet locked in place."""
    source, scale = _cutout(key, size)
    source = _blink(source, key, side, round(t, 8))
    h = source.height / scale
    w = source.width / scale
    margin = round(.13*h)
    width = round(w) + 2*margin
    height = round(h) + margin
    breath, weight, glance, tilt, bow = _pose(side, round(t, 8), round(expiry, 8))

    def row(y):
        v = (height-y)/h  # feet = 0, crown = 1
        body = _ease((v - .11) / .71)
        head = _ease((v - .57) / .37)
        chest = body * (1-head)
        # Shoulders follow the hips, head leads the glance. At the knee and
        # below we ease the shift back to zero so the feet do not slide.
        dx = h * (body * weight + head * glance)
        lift = h * (.012*breath*body - bow*(.32*body + .68*head))
        sx = width/2 * (1 - .012*chest*breath)
        sy = width/2 * head*tilt
        x0, y0 = w/2 - dx, h*(1-v) + lift
        if not side and key != "naiwa":  # Both portraits look into the meadow.
            x0, sx = w - x0, -sx
        return ((x0 - sx)*scale, (y0 - sy)*scale), ((x0 + sx)*scale, (y0 + sy)*scale)

    # Each adjacent strip shares its endpoints. Sub-pixel sampling avoids the
    # one-pixel jitter from changing the size/rotation of a whole sprite.
    mesh = []
    top = 0
    a, b = row(top)
    for i in range(1, 15):
        bottom = round(i * height / 14)
        c, d = row(bottom)
        mesh.append(((0, top, width, bottom), a + c + d + b))
        top, a, b = bottom, c, d
    layer = source.transform((width, height), Image.Transform.MESH, mesh,
                             Image.Resampling.BILINEAR)
    return pg.image.frombuffer(layer.tobytes(), layer.size, "RGBA")


@lru_cache(maxsize=4)
def _resting_frame(side, key, size):
    # Reduced motion should not rebuild the same Pillow mesh every frame.
    return _frame(side, key, 0., size)


def draw_mascot(surface, side, key, t, x, floor, size, expiry):
    shadow = soft_shadow(int(size*.68), int(size*.115), 110)
    surface.blit(shadow, shadow.get_rect(center=(x, floor-4)))
    frame = (_resting_frame(side, key, size) if not t and not expiry
             else _frame(side, key, t, size, expiry))
    surface.blit(frame, frame.get_rect(midbottom=(x, floor)), special_flags=pg.BLEND_PREMULTIPLIED)
