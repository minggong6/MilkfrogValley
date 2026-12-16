"""Seasonal festivals: one festival day per season with a town reward stall."""

from .settings import DAYS_PER_SEASON, SEASONS

FEST_DAY = 14   # mid-season

NAMES = {"Spring": "Flower Festival", "Summer": "Summer Luau",
         "Fall": "Harvest Fair", "Winter": "Star Festival"}

# one-time reward per festival: gold + a seasonal gift item
REWARD = {
    "Spring": (300, "cauliflower", 2),
    "Summer": (300, "blueberry", 3),
    "Fall":   (300, "pumpkin", 2),
    "Winter": (300, "snow_yam", 2),
}


# the mini-game each festival hosts (run by systems/story_restore.py)
ACTIVITY = {"Spring": "Egg Hunt", "Summer": "Luau Potluck",
            "Fall": "Best in Show", "Winter": "Lantern Night"}
# where / how to join, for banners and hints
ACTIVITY_HINT = {
    "Spring": "Talk to the festival stall in town to start a 60 s egg hunt!",
    "Summer": "Each farmer holds an ingredient at the stall to add it to the pot.",
    "Fall": "Hold your best produce at the stall to enter Best in Show.",
    "Winter": "After 5 PM, both farmers press Action together at the beach pier.",
}


# Player-facing short descriptions; the numerical date and winter start
# time are shared with the activities, not repeated in the calendar renderer.
LANTERN_START_MIN = 17 * 60
CALENDAR_DETAILS = {
    "Spring": ("花卉节", "小镇节庆摊位", "两人到场，一起参加寻蛋比赛", "story_egg_hunts"),
    "Summer": ("夏日海滩宴会", "小镇节庆摊位", "两人各带一份食材，到摊位入锅", "story_potlucks"),
    "Fall": ("丰收展", "小镇节庆摊位", "带上你最满意的收成，到摊位参赛", "story_fairs"),
    "Winter": ("星空节", "海滩码头", "两人一起放花灯", "story_lantern_nights"),
}


def upcoming_festival(time):
    """Next festival (including today), plus exact waiting days and year."""
    year, index = time.year, time.season_idx
    delta = FEST_DAY - time.day
    if delta < 0:
        delta += DAYS_PER_SEASON
        index += 1
        if index >= len(SEASONS):
            index, year = 0, year + 1
    return SEASONS[index], FEST_DAY, year, delta


def is_festival_day(time):
    return time.day == FEST_DAY


def activity(season):
    return ACTIVITY.get(season, "")


def name(season):
    return NAMES.get(season, "Festival")


def key(time):
    return f"{time.year}-{time.season_idx}"
