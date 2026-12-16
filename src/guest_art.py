"""Keep the F9 portrait API while sharing the map's character catalogue."""
from .character_images import portrait


def sprite(key, size, t=0.0, night=False):
    from .guests import GUESTS
    return portrait(GUESTS[key]["asset"], size)
