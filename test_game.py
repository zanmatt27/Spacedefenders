"""
A handful of headless checks for Space Defenders.

Run with:
    python -m unittest -v test_game.py
"""

import math
import os
import random
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import main  # noqa: E402


class FakeStick:
    """Stands in for a real controller so the input code can be tested."""

    def __init__(self, axes=(0,) * 6, buttons=(0,) * 10,
                 hat=(0, 0), name="Test Pad"):
        self.axes = list(axes)
        self.buttons = list(buttons)
        self.hat = hat
        self._name = name

    def get_numaxes(self):
        return len(self.axes)

    def get_axis(self, index):
        return self.axes[index]

    def get_numbuttons(self):
        return len(self.buttons)

    def get_button(self, index):
        return self.buttons[index]

    def get_numhats(self):
        return 1

    def get_hat(self, index):
        return self.hat

    def get_name(self):
        return self._name

    def press(self, button):
        self.buttons[button] = 1

    def release(self, button):
        self.buttons[button] = 0


class GameTestBase(unittest.TestCase):
    """Shared setup: a real Game object on SDL's dummy drivers."""

    def setUp(self):
        random.seed(1234)
        self.game = main.Game()
        self.game.start_game()

    def tearDown(self):
        pygame.quit()

    def add_enemy(self, kind="raider", x=450, y=200, hp=None):
        enemy = main.Enemy(self.game, kind, x, 1)
        enemy.x, enemy.y = x, y
        enemy.base_x = x
        if hp is not None:
            enemy.hp = hp
        self.game.enemies.append(enemy)
        return enemy


class GameTest(GameTestBase):
    def test_assets_are_present_and_correctly_sized(self):
        expected = [
            "player_ship.png", "enemy_raider.png", "enemy_interceptor.png",
            "enemy_juggernaut.png", "player_bolt.png", "enemy_bolt.png",
            "prize_shield.png", "prize_triple.png", "prize_rapid.png",
            "prize_repair.png", "nebula.png", "music.wav",
        ]
        for name in expected:
            self.assertTrue(os.path.exists(main.asset_path(name)), name)
        self.assertEqual(self.game.images["player"].get_size(), (64, 64))
        self.assertEqual(self.game.images["player_bolt"].get_size(), (14, 26))
        self.assertEqual(len(self.game.prize_images), 4)

    def test_new_game_has_three_lives_and_a_wave_running(self):
        self.assertEqual(self.game.player.lives, 3)
        self.assertEqual(self.game.state, "playing")
        self.assertEqual(self.game.wave, 1)
        self.assertGreater(self.game.spawn_left, 0)

    def test_shooting(self):
        self.game.player.cool = 0
        self.game.player.try_shoot(True, 0.016)
        self.assertEqual(len(self.game.bullets), 1)
        self.assertTrue(self.game.bullets[0].friendly)
        self.game.bullets.clear()
        self.game.player.triple_until = self.game.time + 10
        self.game.player.cool = 0
        self.game.player.try_shoot(True, 0.016)
        self.assertEqual(len(self.game.bullets), 3)

    def test_bullet_kills_raider_and_scores(self):
        enemy = self.add_enemy(hp=1)
        self.game.bullets.append(main.Bullet(
            enemy.x, enemy.y, 0, -720, self.game.images["player_bolt"], True))
        self.game.check_collisions()
        self.assertEqual(self.game.enemies, [])
        self.assertEqual(self.game.streak, 1)
        self.assertEqual(self.game.score, 10)

    def test_five_kills_drop_a_streak_prize(self):
        self.game.next_prize = 5
        for _ in range(5):
            self.game.kill_enemy(self.add_enemy())
        self.assertEqual(self.game.streak, 5)
        self.assertEqual(len(self.game.prizes), 1)
        self.assertIn("STREAK", self.game.banner)

    def test_touching_a_prize_turns_on_the_shield(self):
        prize = main.Prize(self.game, "shield",
                           self.game.player.x, self.game.player.y)
        self.game.prizes.append(prize)
        self.game.update_prizes(0.016)
        self.assertGreater(self.game.player.shield_until, self.game.time)
        self.assertEqual(self.game.prizes, [])

    def test_hit_costs_a_life_and_then_grants_invulnerability(self):
        self.game.streak = 7
        self.game.player_hit()
        self.assertEqual(self.game.player.lives, 2)
        self.assertEqual(self.game.streak, 0)
        second_life = self.game.player.lives
        self.game.player_hit()
        self.assertEqual(self.game.player.lives, second_life)
        # a shield takes the next hit instead of a life
        self.game.player.invuln_until = 0
        self.game.player.shield_until = self.game.time + 5
        self.game.player_hit()
        self.assertEqual(self.game.player.lives, second_life)
        self.assertEqual(self.game.player.shield_until, 0)

    def test_running_out_of_lives_ends_the_game(self):
        with mock.patch("main.save_best"):
            for _ in range(3):
                self.game.player.invuln_until = 0
                self.game.player.shield_until = 0
                self.game.player_hit()
        self.assertEqual(self.game.state, "gameover")
        self.assertEqual(self.game.player.lives, 0)

    def test_clearing_a_wave_starts_the_next_one(self):
        self.game.spawn_left = 0
        self.game.enemies = []
        self.game.wave_pause = 0.01
        self.game.update(0.05)
        self.assertEqual(self.game.wave, 2)

    def test_autopilot_plays_for_twenty_seconds(self):
        self.game.autopilot = True
        fired = False
        for _ in range(60 * 20):
            self.game.update(1 / 60)
            fired = fired or bool(self.game.bullets)
            self.assertTrue(0 < self.game.player.x < main.WIDTH)
            self.assertTrue(0 < self.game.player.y < main.HEIGHT)
            if self.game.state == "gameover":
                break
        self.assertGreater(self.game.score, 0)
        self.assertTrue(fired)
        self.assertGreaterEqual(self.game.best_streak, 1)
        self.assertTrue(math.isfinite(self.game.player.x))


class ControllerTest(GameTestBase):
    def setUp(self):
        super().setUp()
        self.stick = FakeStick()
        self.game.gamepad.sticks = [self.stick]

    def test_stick_moves_the_ship_and_a_fires(self):
        self.assertTrue(self.game.gamepad.connected)
        self.assertEqual(self.game.gamepad.name(), "Test Pad")
        self.stick.axes = [1.0, 0.0, 0, 0, 0, 0]
        dx, _, firing = self.game.read_input()
        self.assertEqual(dx, 1.0)
        self.assertFalse(firing)
        start_x = self.game.player.x
        self.game.update(0.1)
        self.assertGreater(self.game.player.x, start_x)
        self.stick.press(0)
        self.assertTrue(self.game.read_input()[2])
        self.game.player.cool = 0
        self.game.player.try_shoot(True, 0.016)
        self.assertEqual(len(self.game.bullets), 1)

    def test_small_stick_wobble_is_ignored_and_the_dpad_works(self):
        self.stick.axes = [0.2, -0.2, 0, 0, 0, 0]
        self.assertEqual(self.game.gamepad.move(), (0.0, 0.0))
        self.stick.hat = (-1, 1)          # left + up on the d-pad
        self.assertEqual(self.game.gamepad.move(), (-1.0, -1.0))

    def test_triggers_and_bumper_fire(self):
        self.stick.axes = [0, 0, 0, 0, 0, 0.9]
        self.assertTrue(self.game.gamepad.fire())
        self.stick.axes = [0, 0, 0, 0, 0, 0]
        self.stick.press(5)
        self.assertTrue(self.game.gamepad.fire())

    def test_start_pauses_and_confirm_launches(self):
        pygame.event.post(pygame.event.Event(
            pygame.JOYBUTTONDOWN, {"button": 7, "joy": 0}))
        self.game.handle_events()
        self.assertEqual(self.game.state, "paused")
        pygame.event.post(pygame.event.Event(
            pygame.JOYBUTTONDOWN, {"button": 7, "joy": 0}))
        self.game.handle_events()
        self.assertEqual(self.game.state, "playing")

        self.game.state = "title"
        self.game.reset()
        pygame.event.post(pygame.event.Event(
            pygame.JOYBUTTONDOWN, {"button": 0, "joy": 0}))
        self.game.handle_events()
        self.assertEqual(self.game.state, "playing")

    def test_back_returns_to_the_title(self):
        self.game.state = "gameover"
        pygame.event.post(pygame.event.Event(
            pygame.JOYBUTTONDOWN, {"button": 1, "joy": 0}))
        self.game.handle_events()
        self.assertEqual(self.game.state, "title")


class RewardTest(GameTestBase):
    def finish_run(self):
        with mock.patch("main.save_best"):
            for _ in range(3):
                self.game.player.invuln_until = 0
                self.game.player.shield_until = 0
                self.game.player_hit()
            for _ in range(int(60 * 1.1)):
                self.game.update(1 / 60)

    def test_placeholder_photo_and_card_are_ready(self):
        self.assertTrue(os.path.exists(
            main.asset_path("reward_placeholder.png")))
        self.assertIsNotNone(self.game.reward_photo)
        self.assertEqual(self.game.reward_card.get_size(), (780, 520))
        self.assertLessEqual(self.game.reward_photo.get_width(),
                             main.REWARD_PHOTO_BOX[0])
        self.assertLessEqual(self.game.reward_photo.get_height(),
                             main.REWARD_PHOTO_BOX[1])

    def test_reward_pops_up_after_a_run_and_any_key_closes_it(self):
        self.finish_run()
        self.assertEqual(self.game.state, "reward")
        self.assertTrue(self.game.reward_shown)
        self.game.draw()
        self.assertGreater(self.game.reward_time, 0)
        # the pop-up ignores keys until it has finished sliding in
        self.game.reward_time = 0.2
        pygame.event.post(pygame.event.Event(
            pygame.KEYDOWN, {"key": pygame.K_x}))
        self.game.handle_events()
        self.assertEqual(self.game.state, "reward")
        self.game.reward_time = 0.8
        pygame.event.post(pygame.event.Event(
            pygame.KEYDOWN, {"key": pygame.K_x}))
        self.game.handle_events()
        self.assertEqual(self.game.state, "gameover")
        self.game.draw()
        # it only appears once per run
        for _ in range(60):
            self.game.update(1 / 60)
        self.assertEqual(self.game.state, "gameover")
        self.game.start_game()
        self.assertFalse(self.game.reward_shown)

    def test_controller_button_also_closes_the_popup(self):
        self.finish_run()
        self.game.reward_time = 0.8
        pygame.event.post(pygame.event.Event(
            pygame.JOYBUTTONDOWN, {"button": 0, "joy": 0}))
        self.game.handle_events()
        self.assertEqual(self.game.state, "gameover")

    def test_drag_and_drop_sets_a_custom_photo(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "friend.png")
            pygame.image.save(
                pygame.Surface((400, 300)), path)
            store = os.path.join(folder, "photo.json")
            with mock.patch.object(main, "REWARD_PHOTO_STORE", store):
                self.assertTrue(self.game.set_reward_photo(path))
                self.assertTrue(os.path.exists(store))
                self.assertTrue(self.game.reward_photo_path.endswith("friend.png"))
                self.assertLessEqual(self.game.reward_photo.get_width(), 288)
                pygame.event.post(pygame.event.Event(
                    pygame.DROPFILE, {"file": path}))
                self.game.handle_events()
                self.assertIn("REWARD", self.game.notice)
                self.assertFalse(self.game.set_reward_photo("not-a-picture.txt"))
                self.assertFalse(self.game.set_reward_photo(
                    os.path.join(folder, "missing.png")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
