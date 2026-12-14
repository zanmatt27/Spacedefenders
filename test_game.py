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
        self._save_dir = tempfile.TemporaryDirectory()
        self._save_patch = mock.patch.object(
            main.progress, "SAVE_PATH",
            os.path.join(self._save_dir.name, "progress.json"))
        self._save_patch.start()
        self.game = main.Game()
        self.game.start_game()

    def tearDown(self):
        pygame.quit()
        self._save_patch.stop()
        self._save_dir.cleanup()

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
            "prize_wingman.png", "prize_repair.png", "wingman_ship.png",
            "nebula.png", "music.wav",
        ]
        for name in expected:
            self.assertTrue(os.path.exists(main.asset_path(name)), name)
        self.assertEqual(self.game.images["player"].get_size(), (64, 64))
        self.assertEqual(self.game.images["player_bolt"].get_size(), (14, 26))
        self.assertEqual(len(self.game.prize_images), len(main.PRIZES))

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
        self.game.player.triple = True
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
        self.assertEqual(self.game.player.shield_charges, 1)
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
        self.game.player.shield_charges = 1
        self.game.player_hit()
        self.assertEqual(self.game.player.lives, second_life)
        self.assertEqual(self.game.player.shield_charges, 0)

    def test_running_out_of_lives_ends_the_game(self):
        with mock.patch("main.save_best"):
            for _ in range(3):
                self.game.player.invuln_until = 0
                self.game.player.shield_charges = 0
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
        self.assertEqual(self.game.state, "map")
        pygame.event.post(pygame.event.Event(
            pygame.JOYBUTTONDOWN, {"button": 0, "joy": 0}))
        self.game.handle_events()
        self.assertEqual(self.game.state, "playing")

    def test_back_returns_to_the_level_map(self):
        self.game.state = "gameover"
        pygame.event.post(pygame.event.Event(
            pygame.JOYBUTTONDOWN, {"button": 1, "joy": 0}))
        self.game.handle_events()
        self.assertEqual(self.game.state, "map")
        pygame.event.post(pygame.event.Event(
            pygame.JOYBUTTONDOWN, {"button": 1, "joy": 0}))
        self.game.handle_events()
        self.assertEqual(self.game.state, "title")


class RewardTest(GameTestBase):
    def finish_run(self):
        with mock.patch("main.save_best"):
            for _ in range(3):
                self.game.player.invuln_until = 0
                self.game.player.shield_charges = 0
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


class PowerUpTest(GameTestBase):
    """Power-ups are permanent until something specific takes them away."""

    def hit(self):
        self.game.player.invuln_until = 0
        self.game.player_hit()

    def test_shield_lasts_until_a_hit_breaks_it(self):
        self.game.collect_prize("shield")
        self.assertEqual(self.game.player.shield_charges, 1)
        # time alone never removes a shield
        for _ in range(60 * 30):
            self.game.time += 1 / 60
        self.assertEqual(self.game.player.shield_charges, 1)
        lives = self.game.player.lives
        self.hit()
        self.assertEqual(self.game.player.shield_charges, 0)
        self.assertEqual(self.game.player.lives, lives)
        # the next hit costs a life, because the shield is gone
        self.hit()
        self.assertEqual(self.game.player.lives, lives - 1)

    def test_two_shields_hold_two_hits(self):
        self.game.collect_prize("shield")
        self.game.collect_prize("shield")
        self.assertEqual(self.game.player.shield_charges, main.MAX_SHIELDS)
        self.game.collect_prize("shield")
        self.assertEqual(self.game.player.shield_charges, main.MAX_SHIELDS)
        lives = self.game.player.lives
        self.hit()
        self.assertEqual(self.game.player.shield_charges, 1)
        self.hit()
        self.assertEqual(self.game.player.shield_charges, 0)
        self.assertEqual(self.game.player.lives, lives)

    def test_weapon_upgrades_never_expire_but_die_with_a_life(self):
        self.game.collect_prize("triple")
        self.game.collect_prize("rapid")
        self.assertTrue(self.game.player.triple)
        self.assertTrue(self.game.player.rapid)
        # 45 quiet seconds: no spawns, no hits, just time passing
        self.game.spawn_left = 0
        self.game.enemies = []
        self.game.wave_pause = 10 ** 6
        for _ in range(60 * 45):
            self.game.update(1 / 60)
        self.assertEqual(self.game.state, "playing")
        self.assertTrue(self.game.player.triple)
        self.assertTrue(self.game.player.rapid)
        self.hit()
        self.assertFalse(self.game.player.triple)
        self.assertFalse(self.game.player.rapid)
        self.game.draw()          # the "LOST" pop-up renders cleanly

    def test_upgrades_survive_shield_breaks(self):
        self.game.collect_prize("shield")
        self.game.collect_prize("triple")
        self.hit()                       # shield takes it
        self.assertTrue(self.game.player.triple)

    def test_wingmen_are_permanent_for_the_run(self):
        for _ in range(3):
            self.game.collect_prize("wingman")
        self.assertEqual(len(self.game.player.wingmen), main.MAX_WINGMEN)
        sides = sorted(w.side for w in self.game.player.wingmen)
        self.assertEqual(sides, [-1, 1])
        lives = self.game.player.lives
        self.hit()
        self.assertEqual(self.game.player.lives, lives - 1)
        self.assertEqual(len(self.game.player.wingmen), main.MAX_WINGMEN)
        self.game.wave = 4
        self.game.begin_wave()
        self.assertEqual(len(self.game.player.wingmen), main.MAX_WINGMEN)
        self.game.start_game()
        self.assertEqual(self.game.player.wingmen, [])

    def test_wingmen_follow_and_fire(self):
        self.game.collect_prize("wingman")
        wingman = self.game.player.wingmen[0]
        self.game.player.x, self.game.player.y = 300, 480
        for _ in range(30):
            self.game.update(1 / 60)
        self.assertAlmostEqual(wingman.x, self.game.player.x + wingman.side * 46,
                               delta=12)
        self.assertTrue(any(b.friendly for b in self.game.bullets))

    def test_prizes_only_offer_what_you_can_use(self):
        self.game.collect_prize("triple")
        self.game.collect_prize("rapid")
        self.game.collect_prize("shield")
        self.game.collect_prize("shield")
        self.game.player.lives = 5
        kinds = self.game.available_prizes()
        self.assertNotIn("triple", kinds)
        self.assertNotIn("rapid", kinds)
        self.assertNotIn("shield", kinds)
        self.assertNotIn("repair", kinds)
        self.assertEqual(kinds, ["wingman"])
        self.game.collect_prize("wingman")
        self.game.collect_prize("wingman")
        self.assertEqual(self.game.available_prizes(), [])

    def test_full_hull_repair_pays_points_instead(self):
        self.game.player.lives = 5
        before = self.game.score
        self.game.collect_prize("repair")
        self.assertEqual(self.game.player.lives, 5)
        self.assertGreater(self.game.score, before)

    def test_dropped_prizes_never_duplicate_an_active_upgrade(self):
        self.game.player.triple = True
        for _ in range(40):
            self.game.prizes.clear()
            self.game.drop_prize()
            self.assertNotEqual(self.game.prizes[0].kind, "triple")


class CampaignTest(GameTestBase):
    """Discrete missions, stars, hangar upgrades and the battle pass."""

    def test_twenty_missions_with_reachable_star_targets(self):
        self.assertEqual(len(main.levels.LEVELS), 20)
        worlds = {}
        for level in main.levels.LEVELS:
            worlds.setdefault(level["world"], []).append(level)
        self.assertEqual(len(worlds), 4)
        for levels_in_world in worlds.values():
            self.assertEqual(len(levels_in_world), 5)
            self.assertTrue(levels_in_world[-1]["boss"])
            self.assertFalse(any(l["boss"] for l in levels_in_world[:-1]))
        for level in main.levels.LEVELS:
            marks = main.levels.star_targets(level)
            self.assertEqual(len(marks), 3)
            self.assertEqual(list(marks), sorted(set(marks)))
            # even a sloppy clear earns a star, a clean sweep earns three
            self.assertLessEqual(marks[0], main.levels.par(level))
            self.assertLessEqual(marks[2], main.levels.par(level))
            self.assertGreaterEqual(len(level["waves"]), 2)
            self.assertEqual(level["time"], 60)
        self.assertEqual(main.levels.stars_for(main.levels.get(1), 0), 0)
        self.assertEqual(main.levels.stars_for(
            main.levels.get(1),
            main.levels.star_targets(main.levels.get(1))[2]), 3)
        self.assertEqual(main.levels.stars_for(
            main.levels.get(1), main.levels.par(main.levels.get(1))), 3)
        self.assertGreater(main.levels.difficulty(12),
                           main.levels.difficulty(1))
        # boss levels are the big ones of every world
        self.assertTrue(main.levels.get(5)["boss"])
        self.assertTrue(main.levels.get(20)["boss"])
        self.assertGreater(main.levels.enemy_points(main.levels.get(20)),
                           main.levels.enemy_points(main.levels.get(1)))

    def test_clearing_a_level_awards_progress_and_unlocks_the_next(self):
        self.game.start_level(1)
        self.game.score = main.levels.par(self.game.level)
        self.game.complete_level()
        self.assertEqual(self.game.state, "levelcomplete")
        self.assertEqual(main.progress.stars(self.game.save, 1), 3)
        self.assertTrue(main.progress.cleared(self.game.save, 1))
        self.assertTrue(main.progress.is_unlocked(
            self.game.save, 2, main.levels.MAX_LEVEL))
        self.assertGreater(self.game.save["credits"], 0)
        self.assertGreater(self.game.save["xp"], 0)
        self.assertEqual(self.game.result["best"],
                         main.levels.par(self.game.level))

    def test_clearing_the_last_wave_wins_the_level(self):
        self.game.start_level(1)
        self.game.wave_index = len(self.game.level["waves"]) - 1
        self.game.spawn_left = 0
        self.game.enemies = []
        self.game.wave_pause = 0.001
        self.game.update(0.01)
        self.assertEqual(self.game.state, "levelcomplete")

    def test_awarded_stars_are_the_best_you_have_done(self):
        self.game.start_level(1)
        self.game.score = 600
        self.game.complete_level()
        self.assertEqual(main.progress.stars(self.game.save, 1), 3)
        self.game.start_level(1)
        self.game.score = 20
        self.game.complete_level()
        self.assertEqual(main.progress.stars(self.game.save, 1), 3)
        self.assertEqual(main.progress.best(self.game.save, 1), 600)

    def test_a_starless_clear_still_unlocks_the_next_mission(self):
        self.game.start_level(1)
        self.game.score = 0
        self.game.complete_level()
        self.assertEqual(main.progress.stars(self.game.save, 1), 0)
        self.assertTrue(main.progress.is_unlocked(
            self.game.save, 2, main.levels.MAX_LEVEL))
        # clearing the same mission again does not pay the first-clear bonus
        self.game.start_level(1)
        self.game.score = 0
        self.game.complete_level()
        self.assertFalse(self.game.result["first_clear"])

    def test_hangar_upgrades_cost_credits_and_cap_out(self):
        save = self.game.save
        save["credits"] = 10000
        self.assertTrue(main.progress.buy(save, "damage"))
        self.assertEqual(main.progress.upgrade_level(save, "damage"), 1)
        self.game.player = main.Player(self.game)
        self.assertEqual(self.game.player.damage, 2)
        for _ in range(5):
            main.progress.buy(save, "damage")
        self.assertEqual(main.progress.upgrade_level(save, "damage"), 2)
        self.assertIsNone(main.progress.upgrade_cost(save, "damage"))
        self.assertFalse(main.progress.buy(save, "damage"))

    def test_hangar_upgrades_change_the_ship(self):
        save = self.game.save
        save["upgrades"] = {"hull": 2, "rate": 3, "damage": 2,
                            "wingmen": 2, "shield": 2}
        player = main.Player(self.game)
        self.assertEqual(player.lives, 5)
        self.assertEqual(player.shield_charges, 2)
        self.assertEqual(len(player.wingmen), 2)
        self.assertEqual(player.damage, 3)
        self.assertLess(player.fire_cool, 0.2)

    def test_battle_pass_tiers_pay_out_only_once(self):
        save = self.game.save
        save["xp"] = 600
        awarded = main.progress.claim_tiers(save)
        self.assertEqual([r["tier"] for r in awarded], [1, 2, 3])
        self.assertEqual(save["credits"], 450)
        self.assertEqual(main.progress.claim_tiers(save), [])
        save["xp"] = 1800
        extra = main.progress.claim_tiers(save)
        self.assertEqual([r["tier"] for r in extra], [4, 5])
        self.assertEqual(extra[-1]["upgrade"], "rate")
        self.assertEqual(save["upgrades"]["rate"], 1)

    def test_mission_complete_shows_the_reward_card_then_next_mission(self):
        self.game.start_level(1)
        self.game.score = main.levels.star_targets(self.game.level)[1]
        self.game.complete_level()
        for _ in range(120):
            self.game.update(1 / 60)
        self.assertEqual(self.game.state, "reward")
        self.assertEqual(self.game.stars_shown, 2)
        self.game.draw()
        self.game.reward_time = 0.8
        pygame.event.post(pygame.event.Event(
            pygame.KEYDOWN, {"key": pygame.K_x}))
        self.game.handle_events()
        self.assertEqual(self.game.state, "levelcomplete")
        self.game.next_level_or_map()
        self.assertEqual(self.game.state, "playing")
        self.assertEqual(self.game.level_id, 2)

    def test_map_only_moves_to_unlocked_levels(self):
        self.game.state = "map"
        self.game.map_index = 1
        self.game.move_menu(1)
        self.assertEqual(self.game.map_index, 1)
        self.game.save["levels"]["1"] = {"stars": 2, "best": 900}
        self.game.move_menu(1)
        self.assertEqual(self.game.map_index, 2)
        self.game.move_menu(1)
        self.assertEqual(self.game.map_index, 2)
        self.game.move_menu(-1)
        self.assertEqual(self.game.map_index, 1)

    def test_enemies_are_tougher_later_in_the_campaign(self):
        early = main.Enemy(self.game, "interceptor", 450, 1)
        late = main.Enemy(self.game, "interceptor", 450, 20)
        self.assertGreater(late.hp, early.hp)
        self.assertGreater(late.speed, early.speed)
        # a heavily upgraded ship faces quicker, more aggressive enemies
        self.assertGreater(main.levels.speed_scale(10, 8),
                           main.levels.speed_scale(10, 0))

    def test_fullscreen_scales_the_fixed_canvas(self):
        self.assertTrue(self.game.set_fullscreen(True))
        self.assertTrue(self.game.fullscreen)
        rect = self.game.viewport()
        self.assertAlmostEqual(rect.width / rect.height, main.WIDTH / main.HEIGHT,
                               places=2)
        self.assertTrue(self.game.window.get_rect().contains(rect))
        self.assertFalse(self.game.set_fullscreen(False))
        self.assertEqual(self.game.window.get_size(), (main.WIDTH, main.HEIGHT))
        # mouse positions map back into canvas space
        self.assertEqual(self.game.to_canvas((0, 0)), (0, 0))

    def test_music_folder_playlist_replaces_the_generated_track(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("one.mp3", "two.ogg", "notes.txt"):
                with open(os.path.join(folder, name), "w") as f:
                    f.write("x")
            with mock.patch.object(main, "MUSIC_DIR", folder):
                songs = main.Audio.scan_music()
        self.assertEqual(len(songs), 2)
        self.assertTrue(all(os.path.basename(p) != "notes.txt" for p in songs))

    def test_every_screen_draws_without_errors(self):
        for state in ("title", "map", "upgrades", "battlepass", "drones",
                      "paint", "playing", "paused", "gameover"):
            self.game.state = state
            if state == "gameover":
                self.game.game_over_time = 1.0
            self.game.draw()
        self.game.start_level(3)
        self.game.score = 500
        self.game.complete_level()
        self.game.draw()
        self.game.enter_reward("levelcomplete")
        self.game.reward_time = 0.8
        self.game.draw()



class ShipChoiceTest(GameTestBase):
    """Drone models and the hull paint shop."""

    def test_drone_models_fight_differently(self):
        swift = main.Wingman(self.game, -1, "swift")
        gunner = main.Wingman(self.game, 1, "gunner")
        tank = main.Wingman(self.game, -1, "tank")
        self.assertEqual(swift.info["damage"], 1)
        self.assertEqual(gunner.info["damage"], 2)
        self.assertLess(swift.info["cool"], gunner.info["cool"])
        self.assertGreater(tank.info["shield"], 0)

    def test_tank_drone_shoots_down_enemy_bolts(self):
        tank = main.Wingman(self.game, 1, "tank")
        tank.x, tank.y = 450, 400
        bolt = main.Bullet(455, 405, 0, 200,
                           self.game.images["enemy_bolt"], False)
        self.game.bullets.append(bolt)
        tank.shield_cool = 0
        tank.update(0.016)
        self.assertNotIn(bolt, self.game.bullets)
        friendly = main.Bullet(455, 405, 0, -200,
                               self.game.images["player_bolt"], True)
        self.game.bullets.append(friendly)
        tank.shield_cool = 0
        tank.update(0.016)
        self.assertIn(friendly, self.game.bullets)

    def test_equipped_drone_is_used_by_new_wingmen(self):
        self.game.open_drones("title")
        self.game.equip_drone(main.DRONE_ORDER.index("gunner"))
        self.assertEqual(main.progress.drone(self.game.save), "gunner")
        self.game.player.wingmen = []
        self.game.player.add_wingman()
        self.assertEqual(self.game.player.wingmen[0].kind, "gunner")
        self.assertEqual(main.progress.load()["drone"], "gunner")

    def test_paint_shop_repaints_the_ship_and_saves(self):
        self.game.apply_paint("#FF7043")
        self.assertEqual(self.game.paint_hex, "#FF7043")
        self.assertEqual(main.progress.load()["paint"], "#FF7043")
        # the drawn ship really changed colour
        before = self.game.raw_player.get_at((32, 20))
        after = self.game.images["player"].get_at((32, 20))
        self.assertNotEqual(tuple(before), tuple(after))
        self.assertGreater(after[0], after[2])
        self.game.open_paint("title")
        self.assertEqual(self.game.state, "paint")
        self.game.apply_paint("not a colour")
        self.assertEqual(self.game.paint_hex, main.progress.DEFAULT_PAINT)

    def test_typing_six_hex_digits_sets_the_colour(self):
        self.game.open_paint("title")
        for char in "20C080":
            pygame.event.post(pygame.event.Event(
                pygame.KEYDOWN, {"key": pygame.K_a, "unicode": char}))
        self.game.handle_events()
        self.assertEqual(self.game.paint_hex, "#20C080")

    def test_paint_screen_has_a_wheel_and_a_brightness_slider(self):
        self.game.open_paint("title")
        self.assertIsNotNone(self.game.ensure_wheel())
        spots = self.game.hotspots()
        self.assertIn("action:wheel", spots)
        self.assertIn("action:value", spots)
        self.game.draw()
        self.game.pick_from_wheel((self.game.wheel_centre()[0] + 60,
                                   self.game.wheel_centre()[1]))
        self.assertTrue(main.progress.valid_hex(self.game.paint_hex))


class BossAndTimeTest(GameTestBase):
    """One minute missions and the boss ship at the end of every world."""

    def test_every_mission_starts_with_a_one_minute_clock(self):
        self.game.start_level(3)
        self.assertEqual(self.game.time_left, main.levels.TIME_LIMIT)
        self.game.update(1.0)
        self.assertLess(self.game.time_left, main.levels.TIME_LIMIT)
        self.assertGreater(self.game.time_left, 50)

    def test_running_out_of_time_ends_the_mission(self):
        self.game.start_level(1)
        self.game.time_left = 0.01
        self.game.update(0.05)
        self.assertEqual(self.game.state, "gameover")
        self.assertEqual(self.game.fail_reason, "TIME UP")

    def test_boss_spawns_on_the_last_wave_of_a_boss_mission(self):
        self.game.start_level(5)
        self.assertTrue(self.game.level["boss"])
        self.game.wave_index = len(self.game.level["waves"]) - 1
        self.game.begin_wave()
        self.assertTrue(self.game.boss_pending)
        self.game.spawn_left = 0
        self.game.enemies = []
        self.game.boss_timer = 0
        self.game.update(0.02)
        self.assertIsNotNone(self.game.boss)
        self.assertEqual(self.game.boss.name, self.game.level["boss"]["name"])
        self.assertGreater(self.game.boss.max_hp, 60)
        self.assertEqual(self.game.boss.max_hp,
                         self.game.level["boss"]["hp"])

    def test_boss_takes_damage_and_winning_pays_out(self):
        self.game.start_level(5)
        self.game.wave_index = len(self.game.level["waves"]) - 1
        self.game.begin_wave()
        self.game.spawn_left = 0
        self.game.boss_timer = 0
        self.game.update(0.02)
        boss = self.game.boss
        boss.y = 150
        boss.hp = 1
        self.game.bullets.append(main.Bullet(
            boss.x, boss.y, 0, -720, self.game.images["player_bolt"], True))
        before = self.game.score
        self.game.check_collisions()
        self.assertIsNone(self.game.boss)
        self.assertGreater(self.game.score, before)
        self.game.update(0.5)
        self.game.update(3.0)
        self.assertEqual(self.game.state, "levelcomplete")

    def test_map_shows_all_twenty_missions(self):
        self.game.state = "map"
        spots = self.game.hotspots()
        for level_id in range(1, 21):
            self.assertIn("level:%d" % level_id, spots)
        self.game.draw()
        self.game.save["levels"]["1"] = {"stars": 2, "best": 300,
                                         "cleared": True}
        self.game.save["levels"]["2"] = {"stars": 0, "best": 0,
                                         "cleared": True}
        self.game.map_index = 2
        self.game.draw()

    def test_drone_and_paint_screens_draw(self):
        for state, opener in (("drones", self.game.open_drones),
                              ("paint", self.game.open_paint)):
            opener("title")
            self.assertEqual(self.game.state, state)
            self.game.draw()
            self.game.present()
            self.game.handle_action("back")
            self.assertEqual(self.game.state, "title")


class MenuTest(GameTestBase):
    def test_title_has_an_exit_button_that_quits(self):
        self.assertIn("EXIT", self.game.title_options)
        self.game.state = "title"
        self.game.menu_index = self.game.title_options.index("EXIT")
        self.game.choose_title_option()
        self.assertTrue(self.game.request_quit)
        self.assertFalse(self.game.handle_events())

    def test_clicking_exit_quits(self):
        self.game.state = "title"
        index = self.game.title_options.index("EXIT")
        self.game.click("title:%d" % index)
        self.assertTrue(self.game.request_quit)

    def test_fullscreen_uses_the_monitors_own_resolution(self):
        desktop = self.game.native_size()
        self.assertTrue(self.game.set_fullscreen(True))
        self.assertEqual(self.game.window.get_size(), desktop)
        rect = self.game.viewport()
        self.assertTrue(self.game.window.get_rect().contains(rect))
        self.assertAlmostEqual(rect.width / rect.height,
                               main.WIDTH / main.HEIGHT, places=2)
        self.game.draw()
        self.game.present()
        self.assertFalse(self.game.set_fullscreen(False))
        self.assertEqual(self.game.window.get_size(),
                         (main.WIDTH, main.HEIGHT))


class MenuNavigationTest(GameTestBase):
    """Every menu screen must be able to hand control back.

    A regression suite: opening the drone bay from the hangar used to make
    the hangar its own return target, so Back (and Esc) re-opened the hangar
    forever.
    """

    def enter(self, label):
        self.game.state = "title"
        self.game.menu_stack = []
        self.game.menu_index = self.game.title_options.index(label)
        self.game.choose_title_option()
        return self.game.state

    def test_every_title_screen_leaves_with_escape(self):
        for label in ("HANGAR", "BATTLE PASS", "DRONES", "PAINT SHOP"):
            entered = self.enter(label)
            self.assertNotEqual(entered, "title")
            pygame.event.post(pygame.event.Event(
                pygame.KEYDOWN, {"key": pygame.K_ESCAPE}))
            self.game.handle_events()
            self.assertEqual(self.game.state, "title",
                             "Esc did not leave the {} screen".format(label))
            self.assertEqual(self.game.menu_stack, [])

    def test_hangar_leaves_after_visiting_the_drone_bay(self):
        self.enter("HANGAR")
        self.game.click("action:drones")
        self.assertEqual(self.game.state, "drones")
        self.game.click("action:back")
        self.assertEqual(self.game.state, "upgrades")
        # this is the reported bug: the hangar used to be its own way back
        self.game.handle_action("back")
        self.assertEqual(self.game.state, "title")

    def test_hangar_leaves_after_visiting_the_paint_shop(self):
        self.enter("HANGAR")
        self.game.click("action:paint")
        self.assertEqual(self.game.state, "paint")
        self.game.click("action:back")
        self.assertEqual(self.game.state, "upgrades")
        self.game.handle_action("back")
        self.assertEqual(self.game.state, "title")

    def test_map_round_trip_through_hangar_and_paint(self):
        self.game.state = "map"
        self.game.menu_stack = []
        self.game.click("action:upgrades")
        self.game.click("action:paint")
        self.game.click("action:back")
        self.assertEqual(self.game.state, "upgrades")
        self.game.click("action:back")
        self.assertEqual(self.game.state, "map")
        self.game.click("action:battlepass")
        self.game.handle_action("back")
        self.assertEqual(self.game.state, "map")

    def test_back_from_battle_pass_returns_to_where_it_opened(self):
        self.enter("BATTLE PASS")
        self.game.handle_action("back")
        self.assertEqual(self.game.state, "title")
        self.game.state = "map"
        self.game.menu_stack.clear()
        self.game.click("action:battlepass")
        self.game.handle_action("back")
        self.assertEqual(self.game.state, "map")

    def test_menu_stack_cannot_grow_forever(self):
        self.enter("HANGAR")
        for _ in range(40):
            self.game.open_paint(self.game.state)
            self.game.open_drones(self.game.state)
            self.game.open_upgrades(self.game.state)
        self.assertLessEqual(len(self.game.menu_stack), 8)
        for _ in range(8):
            self.game.handle_action("back")
        self.assertIn(self.game.state, ("title", "map", "upgrades", "drones",
                                        "paint", "battlepass"))

    def test_starting_a_mission_clears_the_menu_history(self):
        self.enter("HANGAR")
        self.game.start_level(1)
        self.assertEqual(self.game.menu_stack, [])
        self.game.state = "gameover"
        self.game.handle_action("back")
        self.assertEqual(self.game.state, "map")
        self.assertEqual(self.game.menu_stack, [])



if __name__ == "__main__":
    unittest.main(verbosity=2)
