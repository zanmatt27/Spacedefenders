"""
Permanent progress: stars, credits, ship upgrades and the battle pass.

Everything is stored in progress.json next to the game, so closing the game
keeps your unlocks. Delete that file to start from scratch.
"""

import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_PATH = os.path.join(BASE_DIR, "progress.json")

SEASON = "SEASON 1  -  ION STORM"

# Ship upgrades you buy with credits. Each one can be levelled up.
UPGRADES = {
    "hull": {
        "name": "HULL PLATING",
        "line": "+1 starting life per level",
        "costs": (300, 800),
        "max": 2,
    },
    "rate": {
        "name": "COOLANT LINES",
        "line": "cannon fires faster",
        "costs": (250, 550, 950),
        "max": 3,
    },
    "damage": {
        "name": "PLASMA CORE",
        "line": "+1 damage per shot",
        "costs": (450, 1000),
        "max": 2,
    },
    "wingmen": {
        "name": "HANGAR BAY",
        "line": "start each level with a wingman",
        "costs": (600, 1300),
        "max": 2,
    },
    "shield": {
        "name": "DEFLECTOR",
        "line": "start each level with a shield charge",
        "costs": (500, 1100),
        "max": 2,
    },
}

UPGRADE_ORDER = ("hull", "rate", "damage", "wingmen", "shield")

# Battle pass: earn XP by playing, unlock each tier in order.
BATTLE_PASS = (
    {"tier": 1, "xp": 0, "label": "RECRUIT", "credits": 100},
    {"tier": 2, "xp": 250, "label": "PILOT", "credits": 150},
    {"tier": 3, "xp": 600, "label": "ACE", "credits": 200},
    {"tier": 4, "xp": 1100, "label": "VETERAN", "credits": 250},
    {"tier": 5, "xp": 1800, "label": "SQUADRON", "credits": 300,
     "upgrade": "rate"},
    {"tier": 6, "xp": 2700, "label": "COMMANDER", "credits": 350},
    {"tier": 7, "xp": 3800, "label": "CAPTAIN", "credits": 400},
    {"tier": 8, "xp": 5200, "label": "STAR LORD", "credits": 500,
     "upgrade": "damage"},
    {"tier": 9, "xp": 7000, "label": "LEGEND", "credits": 600},
    {"tier": 10, "xp": 9500, "label": "DEFENDER", "credits": 1000,
     "upgrade": "hull"},
)

MAX_TIER = len(BATTLE_PASS)


DEFAULT_DRONE = "swift"
DEFAULT_PAINT = "#3FA9FF"

# Which wingman model sits in the launch bay. The stats live in main.WINGMEN.
DRONES = ("swift", "gunner", "tank")

PAINT_PRESETS = (
    ("CYAN", "#3FA9FF"),
    ("EMBER", "#FF7043"),
    ("MINT", "#4FE0A8"),
    ("VIOLET", "#B388FF"),
    ("GOLD", "#FFC94A"),
    ("ROSE", "#FF6FA5"),
)


def blank_save():
    return {
        "version": 3,
        "credits": 0,
        "xp": 0,
        "levels": {},
        "upgrades": {key: 0 for key in UPGRADES},
        "claimed": [],
        "drone": DEFAULT_DRONE,
        "paint": DEFAULT_PAINT,
    }


def load(path=None):
    """Read progress.json, repairing anything missing or malformed."""
    path = path or SAVE_PATH
    data = blank_save()
    try:
        with open(path, "r") as f:
            stored = json.load(f)
    except (OSError, ValueError):
        return data
    if not isinstance(stored, dict):
        return data
    data["credits"] = max(0, int(stored.get("credits", 0) or 0))
    data["xp"] = max(0, int(stored.get("xp", 0) or 0))
    levels = stored.get("levels")
    if isinstance(levels, dict):
        for key, value in levels.items():
            try:
                level_id = int(key)
            except (TypeError, ValueError):
                continue
            if not isinstance(value, dict):
                continue
            earned = max(0, min(3, int(value.get("stars", 0) or 0)))
            data["levels"][str(level_id)] = {
                "stars": earned,
                "best": max(0, int(value.get("best", 0) or 0)),
                # saves written before this flag existed treated a star as
                # proof of a clear
                "cleared": bool(value.get("cleared", earned > 0)),
            }
    upgrades = stored.get("upgrades")
    if isinstance(upgrades, dict):
        for key in UPGRADES:
            level = int(upgrades.get(key, 0) or 0)
            data["upgrades"][key] = max(0, min(UPGRADES[key]["max"], level))
    drone = stored.get("drone")
    if isinstance(drone, str) and drone in DRONES:
        data["drone"] = drone
    paint = stored.get("paint")
    if isinstance(paint, str) and valid_hex(paint):
        data["paint"] = paint.upper()
    claimed = stored.get("claimed")
    if isinstance(claimed, list):
        data["claimed"] = sorted({
            int(tier) for tier in claimed
            if isinstance(tier, (int, float)) and 1 <= int(tier) <= MAX_TIER
        })
    return data


def save(data, path=None):
    path = path or SAVE_PATH
    try:
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# reading progress
# ---------------------------------------------------------------------------

def stars(data, level_id):
    return data["levels"].get(str(level_id), {}).get("stars", 0)


def best(data, level_id):
    return data["levels"].get(str(level_id), {}).get("best", 0)


def total_stars(data):
    return sum(entry.get("stars", 0) for entry in data["levels"].values())


def cleared(data, level_id):
    return bool(data["levels"].get(str(level_id), {}).get("cleared"))


def is_unlocked(data, level_id, max_level):
    """Level 1 is always open; the rest need a clear on the one before."""
    if level_id <= 1:
        return True
    if level_id > max_level:
        return False
    return cleared(data, level_id - 1) or stars(data, level_id - 1) >= 1


def highest_unlocked(data, max_level):
    highest = 1
    for level_id in range(2, max_level + 1):
        if is_unlocked(data, level_id, max_level):
            highest = level_id
        else:
            break
    return highest


def upgrade_level(data, key):
    return data["upgrades"].get(key, 0)


def upgrade_cost(data, key):
    """Next price for an upgrade, or None when it is maxed out."""
    info = UPGRADES[key]
    level = upgrade_level(data, key)
    if level >= info["max"]:
        return None
    return info["costs"][level]


def can_buy(data, key):
    cost = upgrade_cost(data, key)
    return cost is not None and data["credits"] >= cost


def buy(data, key):
    """Spend credits on the next upgrade level. Returns True on success."""
    cost = upgrade_cost(data, key)
    if cost is None or data["credits"] < cost:
        return False
    data["credits"] -= cost
    data["upgrades"][key] = upgrade_level(data, key) + 1
    save(data)
    return True


# ---------------------------------------------------------------------------
# battle pass
# ---------------------------------------------------------------------------

def tier_for_xp(xp):
    """Highest battle pass tier the player has reached."""
    reached = 0
    for entry in BATTLE_PASS:
        if xp >= entry["xp"]:
            reached = entry["tier"]
    return reached


def next_tier(xp):
    """The next tier to work towards, or None at the end of the season."""
    for entry in BATTLE_PASS:
        if xp < entry["xp"]:
            return entry
    return None


def xp_into_tier(data):
    """(xp earned inside the current tier, xp needed for the next one)."""
    xp = data["xp"]
    current = None
    upcoming = next_tier(xp)
    for entry in BATTLE_PASS:
        if xp >= entry["xp"]:
            current = entry
    if upcoming is None:
        return 1.0, 1.0
    start = current["xp"] if current else 0
    return xp - start, upcoming["xp"] - start


def claim_tiers(data):
    """Give out every reward the player has earned but not claimed yet.

    Returns the list of reward dictionaries awarded, newest last.
    """
    awarded = []
    reached = tier_for_xp(data["xp"])
    for entry in BATTLE_PASS:
        if entry["tier"] > reached:
            break
        if entry["tier"] in data["claimed"]:
            continue
        data["claimed"].append(entry["tier"])
        data["credits"] += entry["credits"]
        reward = {"tier": entry["tier"], "label": entry["label"],
                  "credits": entry["credits"], "upgrade": None}
        key = entry.get("upgrade")
        if key:
            if upgrade_level(data, key) < UPGRADES[key]["max"]:
                data["upgrades"][key] = upgrade_level(data, key) + 1
                reward["upgrade"] = key
            else:
                data["credits"] += 300
                reward["credits"] += 300
        data["claimed"].sort()
        awarded.append(reward)
    return awarded


# ---------------------------------------------------------------------------
# finishing a level
# ---------------------------------------------------------------------------

def finish_level(data, level_id, score, stars_earned):
    """Record a win. Returns a summary for the level-complete screen."""
    key = str(level_id)
    entry = data["levels"].setdefault(
        key, {"stars": 0, "best": 0, "cleared": False})
    new_best = score > entry["best"]
    first_clear = not entry.get("cleared", entry["stars"] > 0)
    best_stars = max(entry["stars"], stars_earned)
    entry["best"] = max(entry["best"], score)
    entry["stars"] = best_stars
    entry["cleared"] = True

    credits = stars_earned * 60 + score // 40
    if first_clear:
        credits += 100
    xp = max(20, score // 25) + stars_earned * 60

    data["credits"] += credits
    data["xp"] += xp
    rewards = claim_tiers(data)
    save(data)

    return {
        "credits": credits,
        "xp": xp,
        "new_best": new_best,
        "best": entry["best"],
        "stars": best_stars,
        "awarded": rewards,
        "first_clear": first_clear,
    }


def reset(path=None):
    save(blank_save(), path)


# ---------------------------------------------------------------------------
# ship personalisation
# ---------------------------------------------------------------------------

def valid_hex(text):
    """True for #RRGGBB (the # is optional)."""
    if not isinstance(text, str):
        return False
    text = text.lstrip("#")
    return len(text) == 6 and all(c in "0123456789ABCDEFabcdef" for c in text)


def normalise_hex(text):
    """Turn '3fa9ff', '#3FA9FF' or '3FA9FF' into '#3FA9FF' (or None)."""
    if not valid_hex(text):
        return None
    return "#" + text.lstrip("#").upper()


def drone(data):
    return data.get("drone", DEFAULT_DRONE)


def set_drone(data, kind, path=None):
    if kind not in DRONES:
        return False
    data["drone"] = kind
    save(data, path)
    return True


def paint(data):
    return data.get("paint", DEFAULT_PAINT)


def set_paint(data, colour, path=None):
    colour = normalise_hex(colour)
    if colour is None:
        return False
    data["paint"] = colour
    save(data, path)
    return True


def upgrade_power(data):
    """Total upgrade levels bought, used for enemy pressure scaling."""
    return sum(upgrade_level(data, key) for key in UPGRADES)
