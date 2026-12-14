"""
Renders every screen of the game to PNG files.
Used to make preview images for the project (and to eyeball the layout).

    python capture_screens.py
"""

import os
import tempfile
from unittest import mock

import pygame

import main
import progress

OUT = os.path.join(main.BASE_DIR, "screenshots")


def save(game, name, surface=None):
    game.draw()
    path = os.path.join(OUT, name)
    pygame.image.save(surface or game.screen, path)
    print("wrote", os.path.relpath(path, main.BASE_DIR))


def stage_gameplay(game):
    game.start_level(4)
    game.time = 24.0
    game.score = 2480
    game.streak = 12
    game.best_streak = 14
    game.best = 12480
    game.next_prize = 20
    game.wave = 2
    game.wave_index = 1
    game.time_left = 34.0
    game.spawn_left = 0
    game.banner_timer = 0
    game.shake = 0
    game.player.x, game.player.y = 430, 496
    game.player.lives = 3
    game.player.triple = True
    game.player.shield_charges = 1
    game.player.rapid = False
    game.player.invuln_until = 0
    game.player.add_wingman()
    for wingman in game.player.wingmen:
        wingman.x = game.player.x + wingman.side * 46
        wingman.y = game.player.y + 18
        wingman.cool = 9.0

    game.enemies = []
    positions = [("raider", 176, 200), ("interceptor", 443, 120),
                 ("raider", 660, 214), ("juggernaut", 736, 306)]
    for kind, x, y in positions:
        enemy = main.Enemy(game, kind, x, 4)
        enemy.base_x, enemy.x, enemy.y = x, x, y
        enemy.t = 0.8
        enemy.fire_cool = 99
        game.enemies.append(enemy)

    game.bullets = [
        main.Bullet(408, 372, 0, -720, game.images["player_bolt"], True),
        main.Bullet(463, 420, 0, -720, game.images["player_bolt"], True),
        main.Bullet(382, 300, 0, -720, game.images["player_bolt"], True),
        main.Bullet(330, 292, 40, 250, game.images["enemy_bolt"], False),
        main.Bullet(556, 352, -70, 260, game.images["enemy_bolt"], False),
    ]
    game.prizes = [main.Prize(game, "triple", 596, 408)]
    game.prizes[0].t = 0.4
    game.particles = []
    game.spawn_explosion(286, 262, (255, 96, 84), 28)
    game.spawn_explosion(612, 168, (206, 128, 255), 20)
    for particle in game.particles:
        for _ in range(4):
            particle.update(1 / 60)
    game.popups = [main.Popup("+50", 300, 228, (255, 130, 110),
                              game.fonts["small"], 0.7)]


def stage_campaign_progress(game):
    """Pretend the player has cleared a few missions and earned rewards."""
    save = game.save
    save["credits"] = 1240
    save["xp"] = 620
    save["levels"] = {
        "1": {"stars": 3, "best": 1840, "cleared": True},
        "2": {"stars": 2, "best": 1720, "cleared": True},
        "3": {"stars": 1, "best": 1310, "cleared": True},
        "4": {"stars": 0, "best": 980, "cleared": True},
        "5": {"stars": 2, "best": 5120, "cleared": True},
        "6": {"stars": 1, "best": 1460, "cleared": True},
        "7": {"stars": 1, "best": 1520, "cleared": True},
        "8": {"stars": 0, "best": 700, "cleared": True},
    }
    save["upgrades"] = {"hull": 1, "rate": 1, "damage": 0,
                        "wingmen": 1, "shield": 1}
    save["drone"] = "gunner"
    save["paint"] = "#FF7043"
    save["claimed"] = [1, 2, 3]


def stage_boss(game):
    """The capital ship fight that ends every world."""
    game.apply_paint("#FF7043", remember=False)
    game.start_level(5)
    game.time_left = 21.0
    game.score = 4800
    game.streak = 6
    game.best_streak = 12
    game.best = 12480
    game.next_prize = 9
    game.wave_index = len(game.level["waves"]) - 1
    game.wave = len(game.level["waves"])
    game.spawn_left = 0
    game.banner = "WARNING  -  " + game.level["boss"]["name"]
    game.banner_timer = 0.0
    game.player.x, game.player.y = 470, 470
    game.player.add_wingman()
    for wingman in game.player.wingmen:
        wingman.x = game.player.x + wingman.side * 48
        wingman.y = game.player.y + 18
        wingman.cool = 9.0
    game.boss = main.Boss(game, game.level["boss"], game.level_id,
                          game.level["world_index"], 2)
    game.boss.x, game.boss.y = 460, 185
    game.boss.enter = 1.0
    game.boss.hp = int(game.boss.max_hp * 0.42)
    game.boss.fire_cool = 99
    game.boss.minion_cool = 99
    game.boss.t = 1.4
    game.enemies = []
    for kind, x, y in (("raider", 190, 214), ("interceptor", 742, 190)):
        enemy = main.Enemy(game, kind, x, 5)
        enemy.base_x, enemy.x, enemy.y = x, x, y
        enemy.fire_cool = 99
        game.enemies.append(enemy)
    game.bullets = [
        main.Bullet(440, 318, 0, -740, game.images["player_bolt"], True),
        main.Bullet(478, 372, 0, -740, game.images["player_bolt"], True),
        main.Bullet(392, 258, 60, 300, game.images["enemy_bolt"], False),
        main.Bullet(556, 300, -50, 320, game.images["enemy_bolt"], False),
    ]
    game.prizes = [main.Prize(game, "shield", 612, 392)]
    game.prizes[0].t = 0.3
    game.particles = []
    game.spawn_explosion(360, 214, (255, 190, 120), 24)
    game.spawn_explosion(560, 178, (255, 120, 110), 18)
    for particle in game.particles:
        for _ in range(4):
            particle.update(1 / 60)


def stage_gameover(game):
    game.start_game()
    game.score = 12480
    game.best = 18420
    game.wave = 7
    game.best_streak = 31
    game.player.lives = 0
    game.state = "gameover"
    game.game_over_time = 1.1
    game.player.x, game.player.y = 452, 508
    game.particles = []
    game.spawn_explosion(452, 508, (130, 225, 255), 44)
    for particle in game.particles:
        for _ in range(7):
            particle.update(1 / 60)


def stage_reward(game):
    game.start_level(4)
    game.best = 18420
    game.score = main.levels.star_targets(game.level)[2]
    game.best_streak = 31
    game.complete_level()
    for _ in range(150):
        game.update(1 / 60)
    game.reward_time = 1.4
    for sparkle in game.sparkles:
        sparkle["y"] = max(80, sparkle["y"] - 30)
    save(game, "reward.png")


def main_capture():
    os.makedirs(OUT, exist_ok=True)
    # screenshots stage fake progress, so never touch the real save file
    folder = tempfile.TemporaryDirectory()
    patcher = mock.patch.object(
        progress, "SAVE_PATH", os.path.join(folder.name, "progress.json"))
    patcher.start()
    game = main.Game()
    game.best = 12480
    game.title_time = 2.4
    save(game, "title.png")

    stage_campaign_progress(game)
    game.state = "map"
    game.map_index = 5
    game.hover = "level:5"
    save(game, "map.png")

    game.upgrade_index = 2
    game.state = "upgrades"
    game.hover = "upgrade:2"
    save(game, "hangar.png")

    game.state = "battlepass"
    save(game, "battlepass.png")

    stage_gameplay(game)
    save(game, "gameplay.png")

    stage_boss(game)
    save(game, "boss.png")

    game.state = "drones"
    game.drone_index = 1
    game.hover = "drone:1"
    game.draw()
    save(game, "drones.png")

    game.open_paint("title")
    game.apply_paint("#FF7043", remember=False)
    game.draw()
    save(game, "paint.png")

    game.start_level(4)
    game.score = main.levels.star_targets(game.level)[2]
    game.best_streak = 12
    game.complete_level()
    for _ in range(80):
        game.update(1 / 60)
    save(game, "levelcomplete.png")

    stage_gameover(game)
    save(game, "gameover.png")

    stage_reward(game)
    pygame.quit()
    patcher.stop()
    folder.cleanup()


if __name__ == "__main__":
    main_capture()
