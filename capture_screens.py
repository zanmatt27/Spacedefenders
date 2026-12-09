"""
Renders the title screen and two staged scenes to PNG files.
Used to make preview images for the project (and to eyeball the layout).

    python capture_screens.py
"""

import os
from unittest import mock

import pygame

import main

OUT = os.path.join(main.BASE_DIR, "screenshots")


def save(game, name):
    game.draw()
    path = os.path.join(OUT, name)
    pygame.image.save(game.screen, path)
    print("wrote", os.path.relpath(path, main.BASE_DIR))


def stage_gameplay(game):
    game.start_game()
    game.time = 24.0
    game.score = 2480
    game.streak = 12
    game.best_streak = 14
    game.best = 12480
    game.next_prize = 20
    game.wave = 3
    game.spawn_left = 0
    game.banner_timer = 0
    game.shake = 0
    game.player.x, game.player.y = 430, 496
    game.player.lives = 3
    game.player.triple_until = game.time + 7
    game.player.shield_until = game.time + 5
    game.player.rapid_until = 0
    game.player.invuln_until = 0

    game.enemies = []
    positions = [("raider", 176, 200), ("interceptor", 443, 120),
                 ("raider", 660, 214), ("juggernaut", 736, 306)]
    for kind, x, y in positions:
        enemy = main.Enemy(game, kind, x, 3)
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
    game.start_game()
    game.best = 18420
    game.score = 12480
    game.wave = 7
    game.best_streak = 31
    game.player.lives = 1
    game.player.invuln_until = 0
    game.player.shield_until = 0
    with mock.patch("main.save_best"):
        game.player_hit()
        for _ in range(int(60 * 1.1)):
            game.update(1 / 60)
    game.reward_time = 1.4
    for sparkle in game.sparkles:
        sparkle["y"] = max(80, sparkle["y"] - 30)
    save(game, "reward.png")


def main_capture():
    os.makedirs(OUT, exist_ok=True)
    game = main.Game()
    game.best = 12480
    game.title_time = 2.4
    save(game, "title.png")

    stage_gameplay(game)
    save(game, "gameplay.png")

    stage_gameover(game)
    save(game, "gameover.png")

    stage_reward(game)
    pygame.quit()


if __name__ == "__main__":
    main_capture()
