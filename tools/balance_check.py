"""Play every mission with the test autopilot and print the results.

This is a balance smell test, not a test suite: it runs the real game loop
headlessly, with the bot at the controls, and reports whether the one minute
mission clock leaves room for a normal player to clear each level.

    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
        .venv/bin/python tools/balance_check.py

Two passes are printed: a fresh save (no upgrades) and a fully upgraded
ship, because enemies get quicker and shoot more as you buy upgrades.
"""

import os
import sys
import tempfile
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

import pygame  # noqa: E402

import levels  # noqa: E402
import main as game_module  # noqa: E402
import progress  # noqa: E402

STEP = 1.0 / 60


def upgraded_save(share):
    """A save with every hangar bay bought up to `share` of its max."""
    save = progress.blank_save()
    for key, info in progress.UPGRADES.items():
        save["upgrades"][key] = int(round(info["max"] * share))
    return save


def play(level_id, save):
    game = game_module.Game()
    game.save = save
    game.upgrade_power = progress.upgrade_power(save)
    game.autopilot = True
    game.start_level(level_id)
    elapsed = 0.0
    while game.state == "playing" and elapsed < 70:
        game.update(STEP)
        elapsed += STEP
    return game, elapsed


def main():
    # the bot must never write to the player's real progress file
    folder = tempfile.TemporaryDirectory()
    patcher = mock.patch.object(
        progress, "SAVE_PATH", os.path.join(folder.name, "progress.json"))
    patcher.start()
    rows = []
    passes = (("FRESH", upgraded_save(0.0)), ("MID", upgraded_save(0.5)),
              ("MAXED", upgraded_save(1.0)))
    for label, save in passes:
        for level in levels.LEVELS:
            game, elapsed = play(level["id"], save)
            cleared = game.state == "levelcomplete"
            stars = levels.stars_for(level, game.score) if cleared else 0
            rows.append((label, level["id"], cleared, elapsed,
                         game.score, stars, game.fail_reason))
    header = "{:<6}{:>4} {:>7} {:>6} {:>6} {:>5}  {}".format(
        "SHIP", "LVL", "RESULT", "TIME", "SCORE", "STARS", "REASON")
    print(header)
    report = [header]
    for label, level_id, cleared, elapsed, score, stars, reason in rows:
        line = "{:<6}{:>4} {:>7} {:>6.1f} {:>6} {:>5}  {}".format(
            label, level_id, "CLEAR" if cleared else "FAIL", elapsed,
            round(score), stars, "" if cleared else reason)
        print(line)
        report.append(line)
    clears = sum(1 for row in rows if row[2])
    summary = "cleared {}/{} runs".format(clears, len(rows))
    print()
    print(summary)
    report.extend(("", summary))
    path = os.path.join(BASE_DIR, "test-results", "balance.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(report) + "\n")
    print("report: test-results/balance.txt")
    patcher.stop()
    folder.cleanup()
    return 0 if clears else 1


if __name__ == "__main__":
    pygame.init()
    sys.exit(main())
