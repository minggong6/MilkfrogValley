"""Harvest Duo menu and house adapters for the original 2D character set."""
from ..naiwa_art import frames
from ..naiwa_poses import seated
from ..player_profiles import model_index

SEATED_HIP_Y = 45


def player_frames(skin, style, hair, shirt, arms=True):
    return frames(0, arms)


def frames_for(appearance, arms=True):
    return frames(model_index(appearance), arms)


def player_sprite(appearance):
    return frames_for(appearance)["down"][0]


def seated_frames(appearance):
    return seated(model_index(appearance))
