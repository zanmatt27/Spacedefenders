"""
Missions for Space Defenders.

Four worlds, five missions each. The fifth mission of every world is a boss
fight. Every mission has a hard 60 second time limit, so a run is always
short and sharp.

Difficulty is progressive in two ways:

* later missions send more ships, faster, shooting more often;
* a heavily upgraded ship faces slightly faster and more aggressive enemies,
  so the campaign stays interesting without turning into a wall.
"""

TIME_LIMIT = 60

# Points each enemy is worth. main.ENEMIES reads these, so scoring and the
# star targets below can never drift apart.
SCORE = {"raider": 10, "interceptor": 25, "juggernaut": 60}

# A clean clear keeps a kill streak going, which multiplies points. Star
# targets are a share of that realistic best case.
STREAK_FACTOR = 1.35
STAR_SHARES = (0.45, 0.70, 0.90)

WORLDS = (
    {"key": "OUTER RIM", "boss": "DREADNOUGHT ZERO", "boss_hp": 95,
     "boss_score": 500, "colour": (112, 232, 255)},
    {"key": "DEBRIS FIELD", "boss": "SCRAP TITAN", "boss_hp": 165,
     "boss_score": 750, "colour": (120, 170, 255)},
    {"key": "ION STORM", "boss": "STORM HERALD", "boss_hp": 235,
     "boss_score": 1000, "colour": (196, 132, 255)},
    {"key": "VOID GATE", "boss": "HIVE QUEEN", "boss_hp": 310,
     "boss_score": 1300, "colour": (255, 110, 130)},
)

MISSION_NAMES = (
    "First Contact", "Scout Party", "Zig Zag", "Pressure", "Dreadnought Zero",
    "Heavy Metal", "Crossfire", "Tight Squeeze", "Shrapnel", "Scrap Titan",
    "First Blood", "Storm Front", "Break Water", "Thunderhead", "Storm Herald",
    "Gate Keeper", "Last Stand", "The Hive", "Deep Void", "Hive Queen",
)


def wave(raiders=0, interceptors=0, juggernauts=0, gap=0.9):
    return {
        "raider": raiders,
        "interceptor": interceptors,
        "juggernaut": juggernauts,
        "gap": gap,
    }


def _counts(level_id, world, stage, boss):
    """How many of each enemy a mission sends."""
    # a mission has to be clearable inside the one minute clock, so the ship
    # count grows gently: 9 on mission 1 up to 20 in the last world
    total = 6 + world if boss else 8 + world * 2 + (stage - 1)
    juggernaut = 0.0 if (world == 1 and stage < 3) else min(
        0.32, 0.07 * (world - 1) + 0.05 * (stage - 1))
    interceptor = min(0.42, 0.14 + 0.05 * (world - 1) + 0.02 * (stage - 1))
    raider = max(0.18, 1.0 - juggernaut - interceptor)
    counts = {}
    for kind, share in (("raider", raider), ("interceptor", interceptor),
                        ("juggernaut", juggernaut)):
        counts[kind] = int(round(total * share))
    if sum(counts.values()) == 0:
        counts["raider"] = 3
    return counts


def _waves(counts, gap, pieces):
    """Spread the ships of a mission over a few waves."""
    parts = [{kind: 0 for kind in SCORE} for _ in range(pieces)]
    slot = 0
    for kind in ("juggernaut", "interceptor", "raider"):
        for _ in range(counts[kind]):
            parts[slot % pieces][kind] += 1
            slot += 1
    built = []
    for part in parts:
        if sum(part.values()):
            built.append(wave(raiders=part["raider"],
                              interceptors=part["interceptor"],
                              juggernauts=part["juggernaut"],
                              gap=gap))
    return built


def _build():
    missions = []
    for world_index, world in enumerate(WORLDS, start=1):
        for stage in range(1, 6):
            level_id = (world_index - 1) * 5 + stage
            boss = stage == 5
            gap = max(0.5, round(1.0 - 0.022 * level_id, 2))
            counts = _counts(level_id, world_index, stage, boss)
            waves = _waves(counts, gap, 2 if boss else 3)
            mission = {
                "id": level_id,
                "world": world["key"],
                "world_index": world_index,
                "stage": stage,
                "name": MISSION_NAMES[level_id - 1],
                "waves": waves,
                "boss": None,
                "time": TIME_LIMIT,
            }
            if boss:
                mission["boss"] = {
                    "name": world["boss"],
                    "hp": world["boss_hp"],
                    "score": world["boss_score"],
                    "world": world_index,
                }
            missions.append(mission)
    return missions


LEVELS = _build()
LEVEL_BY_ID = {level["id"]: level for level in LEVELS}
MAX_LEVEL = len(LEVELS)


def get(level_id):
    """Return a level, clamping the id into the valid range."""
    level_id = max(1, min(MAX_LEVEL, int(level_id)))
    return LEVEL_BY_ID[level_id]


def is_boss(level_id):
    return bool(get(level_id)["boss"])


def enemy_points(level):
    """Everything in the mission, before any streak multipliers."""
    total = 0
    for spec in level["waves"]:
        for kind, count in spec.items():
            if kind != "gap":
                total += SCORE[kind] * int(count)
    if level.get("boss"):
        total += level["boss"]["score"]
    return total


def par(level):
    """A realistic perfect score, used to set the three star targets."""
    return max(1, round(enemy_points(level) * STREAK_FACTOR))


def star_targets(level):
    """The 1, 2 and 3 star score marks for a mission."""
    best = par(level)
    marks, last = [], 0
    for share in STAR_SHARES:
        mark = max(last + 1, int(round(best * share / 5.0)) * 5)
        marks.append(mark)
        last = mark
    return tuple(marks)


def stars_for(level, score):
    """How many stars a score earns in this level (0, 1, 2 or 3)."""
    earned = 0
    for threshold in star_targets(level):
        if score >= threshold:
            earned += 1
    return earned


def next_star_threshold(level, score):
    """The next star mark still ahead of you, or None when all are earned."""
    for threshold in star_targets(level):
        if score < threshold:
            return threshold
    return None


# ---------------------------------------------------------------------------
# difficulty
# ---------------------------------------------------------------------------

def hp_scale(level_id):
    """Enemy hit points grow slowly: they must stay killable in 60 seconds."""
    return 1.0 + 0.04 * (level_id - 1)


def speed_scale(level_id, upgrades=0):
    """How much faster ships fly. A stronger ship faces quicker enemies."""
    pressure = min(0.16, 0.022 * upgrades)
    return 1.0 + 0.05 * (level_id - 1) + pressure


def fire_scale(level_id, upgrades=0):
    """How much more often enemies shoot."""
    pressure = min(0.20, 0.03 * upgrades)
    return 1.0 + 0.04 * (level_id - 1) + pressure


def difficulty(level_id, upgrades=0):
    """One number describing how hard a mission is (used by tests/balance)."""
    return (hp_scale(level_id) + speed_scale(level_id, upgrades)
            + fire_scale(level_id, upgrades)) / 3.0


def concurrency(level_id):
    """How many enemies may be on screen at once."""
    return min(11, 7 + level_id // 4)
