import os
import tempfile
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
import main


class GameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = main.Game()

    def setUp(self):
        self.game.reset_game()
        self.game.state = main.GameState.PLAYING
        # テスト中に実際のランキングを書き換えない。
        save = patch.object(self.game.score_manager, "save_score")
        save.start()
        self.addCleanup(save.stop)

    def test_title_instructions_button_uses_the_drawn_position(self):
        game = self.game
        with patch.object(game, "start_screen_selection", 0), patch.object(game, "show_window", None):
            with patch.object(game, "draw_button") as draw:
                game.draw_start_screen()
            buttons = draw.call_args_list
            self.assertEqual([call.args[4] for call in buttons], list(main.START_MENU_LABELS))
            button = pygame.Rect(*buttons[2].args[:4])
            self.assertEqual(button.centerx, main.SCREEN_WIDTH // 2)
            game.handle_start_screen(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=button.center))
            with patch.object(game, "draw_window") as window:
                game.draw_start_screen()
            window.assert_called_once_with(main.START_MENU_LABELS[2], main.INSTRUCTIONS_TEXT)

    def test_high_score_below_current_score(self):
        game = self.game
        game.game_started = True
        with patch.object(game.score_manager, "scores", [1234]):
            for score, best in [(300, 1234), (1300, 1300)]:
                game.score = score
                with patch.object(main.TextRenderer, "draw_normal", wraps=main.TextRenderer.draw_normal) as draw:
                    game.draw_playing_screen()
                current, high = draw.call_args_list
                self.assertEqual(current.args[1], f"スコア: {score}")
                self.assertEqual(high.args[1], f"ハイスコア: {best}")
                self.assertEqual(high.args[2], current.args[2])
                self.assertGreater(high.args[3], current.args[3])
                self.assertLess(high.kwargs["size"], current.kwargs["size"])
            game.score_manager.save_score.assert_not_called()

    def test_player_matches_rendered_pixels_and_keeps_center(self):
        player = self.game.player
        screen = pygame.Surface(self.game.screen.get_size(), pygame.SRCALPHA)
        center = player.get_rect().center
        for scale, size in [(1, (32, 41)), (0.6, (19, 25)), (0.6, (19, 25)), (1, (32, 41))]:
            player.apply_size_reduction(scale)
            screen.fill((0, 0, 0, 0))
            player.draw(screen)
            rect = player.get_rect()
            self.assertEqual(rect.size, size)
            self.assertEqual(rect.center, center)
            self.assertEqual(screen.get_bounding_rect(min_alpha=128), rect)
            rendered = pygame.mask.from_surface(screen)
            self.assertEqual(rendered.count(), player.mask.count())
            self.assertEqual(rendered.overlap_area(player.mask, rect.topleft), rendered.count())

    def test_shrink_expires_at_screen_edges(self):
        player = self.game.player
        for edge in ("top", "bottom"):
            player.apply_size_reduction(0.6)
            player.y = 0 if edge == "top" else main.SCREEN_HEIGHT - player.height
            player.reset_effects()
            self.assertTrue(self.game.screen.get_rect().contains(player.get_rect()))
            self.assertEqual(getattr(player.get_rect(), edge), 0 if edge == "top" else main.SCREEN_HEIGHT)

    def test_transparent_obstacle_edge_is_safe(self):
        player = self.game.player
        panel = pygame.Surface((40, 60), pygame.SRCALPHA)
        panel.fill("white", (4, 0, 36, 60))
        with patch.object(main.Obstacle, "panel_images", [panel]):
            obstacle = main.Obstacle(player.get_rect().right - 4, player.y, 40, 60, 3)
            self.assertTrue(player.get_rect().colliderect(obstacle.get_rect()))
            self.assertFalse(player.collides_with(obstacle))
            obstacle.x -= 1
            self.assertTrue(player.collides_with(obstacle))
            for scale in (0.7, 1):
                obstacle.apply_size_reduction(scale)
                self.assertEqual(obstacle.mask.get_size(), obstacle.get_rect().size)
                self.assertEqual(obstacle.image.get_size(), obstacle.get_rect().size)

    def test_first_obstacle_gives_three_seconds_to_dodge(self):
        game = self.game
        game.update_game()
        self.assertFalse(game.obstacles)
        game.handle_playing_screen(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        for _ in range(3 * main.FPS):
            game.update_game()
        self.assertTrue(game.game_started)
        game.update_game()
        self.assertGreater(game.game_over_effect_timer, 0)
        final_score = game.score
        with patch.object(pygame.time, "get_ticks", return_value=12_000) as ticks:
            for _ in range(game.game_over_effect_timer):
                game.update_game()
            self.assertEqual(game.state, main.GameState.RESULT)
            restart_at = game.result_started_ms + main.RESULT_DURATION_MS
            ticks.return_value = restart_at - 1
            game.update_result_screen()
            self.assertEqual(game.state, main.GameState.RESULT)
            self.assertEqual(game.score, final_score)
            ticks.return_value = restart_at
            game.update_result_screen()
        self.assertEqual(game.state, main.GameState.PLAYING)
        self.assertTrue(game.game_started)
        self.assertEqual(game.score, 0)
        game.score_manager.save_score.assert_called_once_with(final_score)

    def test_results_show_only_scores_and_keep_best_across_retries(self):
        game = self.game
        with tempfile.TemporaryDirectory() as directory, patch.object(main, "SAVE_DIR", directory):
            with patch.object(game, "score_manager", main.ScoreManager()):
                for score in (1234, 300):
                    game.score = score
                    game.end_game()
                    with patch.object(main.TextRenderer, "draw_normal") as draw, patch.object(game, "draw_button") as button:
                        game.draw_result_screen()
                    self.assertEqual([call.args[1] for call in draw.call_args_list],
                                     [f"スコア: {score}", "ハイスコア: 1234"])
                    button.assert_not_called()
                    self._finish_result()
                    self.assertTrue(game.game_started)
                    self.assertEqual(game.score_manager.get_high_score(), 1234)
            self.assertEqual(main.ScoreManager().scores, [1234, 300])

    def _finish_result(self):
        game = self.game
        restart_at = game.result_started_ms + main.RESULT_DURATION_MS
        with patch.object(pygame.time, "get_ticks", return_value=restart_at):
            game.update_result_screen()
        self.assertEqual(game.state, main.GameState.PLAYING)

    def _retry_with_star(self):
        game = self.game
        game.end_game()
        self._finish_result()
        self.assertEqual([item.type for item in game.items], ["hard_mode"])
        return game.items[0]

    def test_star_only_appears_on_retry_and_can_be_skipped(self):
        game = self.game
        game.launch_player()
        game.update_game()
        self.assertFalse(game.items)
        star = self._retry_with_star()
        normal = main.Item(0, 0, "speed")
        self.assertGreaterEqual(star.width, 2 * normal.width)
        self.assertEqual(star.speed, normal.speed)
        keys = {pygame.K_UP: False, pygame.K_DOWN: False}
        with patch.object(pygame.key, "get_pressed", return_value=keys):
            for frame in range(4 * main.FPS):
                keys[pygame.K_UP] = 2 * main.FPS <= frame < 2 * main.FPS + 16
                game.update_game()
        self.assertTrue(game.game_started)
        self.assertNotIn(star, game.items)
        self.assertFalse(game.hard_mode)
        self.assertEqual(game.score, game.game_time // main.SCORE_INTERVAL)

    def _collect_star(self):
        game = self.game
        star = self._retry_with_star()
        for _ in range(main.FPS):
            game.update_game()
        game.player.y = star.get_rect().centery - game.player.height // 2
        star.x = game.player.get_rect().centerx - star.width // 2
        game.update_game()
        self.assertTrue(game.hard_mode)
        self.assertNotIn(star, game.items)

    def test_star_starts_in_center_without_a_label(self):
        star = self._retry_with_star()
        self.assertEqual(star.get_rect().center, self.game.screen.get_rect().center)
        screen = pygame.Surface(self.game.screen.get_size(), pygame.SRCALPHA)
        star.draw(screen)
        self.assertTrue(screen.get_bounding_rect())
        self.assertTrue(star.get_rect().contains(screen.get_bounding_rect()))
        star.update()
        self.assertEqual(star.get_rect().centerx, main.SCREEN_WIDTH // 2 - star.speed)

    def test_star_reaches_player_before_first_obstacle(self):
        game = self.game
        star = self._retry_with_star()
        self.assertEqual(star.color, main.PURPLE)
        self.assertFalse(star.mask.get_at((0, 0)))
        self.assertTrue(star.mask.get_at((star.width // 2, star.height // 2)))
        keys = {pygame.K_UP: False, pygame.K_DOWN: False}
        with patch.object(pygame.key, "get_pressed", return_value=keys):
            game.update_game()
            self.assertLess(star.get_rect().right, game.obstacles[0].get_rect().left)
            for _ in range(3 * main.FPS - 1):
                game.update_game()
        self.assertTrue(game.game_started)
        self.assertTrue(game.hard_mode)
        speed = main.INITIAL_OBSTACLE_SPEED + main.HARD_MODE_LEVEL * main.OBSTACLE_SPEED_STEP
        self.assertEqual(game.obstacle_speed, speed)
        self.assertAlmostEqual(game.hard_mode_started_at / main.FPS, 2.6, delta=0.1)
        with patch.object(main.TextRenderer, "draw_effect") as draw:
            game.draw_playing_screen()
        lines = draw.call_args_list
        self.assertEqual([call.args[1] for call in lines], main.HARD_MODE_START_TEXT.splitlines())
        for line in lines:
            self.assertEqual(line.kwargs["color"], main.PURPLE)
            self.assertEqual(line.args[2], main.SCREEN_WIDTH // 2)
        for top, bottom in zip(lines, lines[1:]):
            self.assertLess(top.args[3], bottom.args[3])
        # 星を取ってから動き始めても、加速した最初の障害物を避けられる。
        with patch.object(pygame.key, "get_pressed", return_value=keys):
            for frame in range(main.FPS):
                keys[pygame.K_DOWN] = frame < 16
                game.update_game()
        self.assertTrue(game.game_started)

    def test_star_changes_time_score_without_a_pickup_bonus(self):
        game = self.game
        with patch.object(game.sound_manager, "play") as play:
            self._collect_star()
        self.assertEqual(game.game_time, main.FPS + 1)
        normal_ticks = game.game_time // main.SCORE_INTERVAL
        self.assertEqual(game.score, normal_ticks)
        self.assertEqual([effect.text for effect in game.effects], [main.HARD_MODE_START_TEXT])
        play.assert_any_call("speed_up")
        self.assertTrue(game.wind_effect.active)
        self.assertFalse(game.wind_effect.rewinding)
        for _ in range(main.FPS):
            game.update_game()
        hard_ticks = game.game_time // main.SCORE_INTERVAL - normal_ticks
        expected = normal_ticks + hard_ticks * main.HARD_MODE_SCORE_MULTIPLIER
        self.assertEqual(game.score, expected)
        game.items.append(main.Item(game.player.x, game.player.y, "speed"))
        game.update_game()
        if game.game_time % main.SCORE_INTERVAL == 0:
            expected += main.HARD_MODE_SCORE_MULTIPLIER
        self.assertEqual(game.score, expected + main.ITEM_SCORE)
        self._retry_with_star()
        self.assertFalse(game.hard_mode)
        self.assertEqual(game.difficulty_time, 0)
        self.assertEqual(game.obstacle_speed, main.INITIAL_OBSTACLE_SPEED)
        self.assertEqual(game.score, 0)

    def test_hard_mode_label_omits_score_multiplier(self):
        self._collect_star()
        with patch.object(main.TextRenderer, "draw_normal", wraps=main.TextRenderer.draw_normal) as draw:
            self.game.draw_playing_screen()
        current, label, high = draw.call_args_list
        self.assertEqual(label.args[1], main.HARD_MODE_LABEL)
        self.assertGreater(label.args[2], current.args[2])
        self.assertLess(label.args[3], high.args[3])

    @patch.object(main, "HARD_MODE_LEVEL", 6)
    @patch.object(main, "SPEED_UP_INTERVAL", 20 * main.FPS)
    def test_hard_mode_starts_at_sixth_speed_up_then_progresses(self):
        game = self.game
        self._collect_star()
        speed = main.INITIAL_OBSTACLE_SPEED + 6 * main.OBSTACLE_SPEED_STEP
        self.assertEqual(game.difficulty_time, 6 * main.SPEED_UP_INTERVAL)
        self.assertEqual(game.get_spawn_probability(game.difficulty_time), 0.1)
        self.assertEqual(game.get_spawn_count_weights(game.difficulty_time), [10, 60, 30])
        self.assertEqual([obj.speed for obj in game.obstacles], [speed, speed])
        # 序盤の固定スケジュールを飛ばし、次のフレームから高難度の抽選を使う。
        with patch("random.random", return_value=0.09), patch("random.choices", return_value=[2]):
            game.update_game()
        self.assertEqual([obj.speed for obj in game.obstacles], [speed] * 4)
        game.obstacles.clear()
        with patch.object(game, "_update_obstacle_spawns"), patch.object(game, "spawn_item"):
            for _ in range(main.SPEED_UP_INTERVAL - 2):
                game.update_game()
            self.assertEqual(game.obstacle_speed, speed)
            game.update_game()
        self.assertAlmostEqual(game.obstacle_speed, speed + main.OBSTACLE_SPEED_STEP)
        self.assertGreater(game.get_spawn_probability(game.difficulty_time), 0.1)

    def test_rewind_lines_move_right_across_the_restart(self):
        game = self.game
        game.end_game()
        restart_at = game.result_started_ms + main.RESULT_DURATION_MS
        layer = pygame.Surface(game.screen.get_size(), pygame.SRCALPHA)
        # 線を1本に絞り、切り替えの前後で描画位置と明るい先端を追う。
        game.wind_effect.particles = [main.WindParticle(600, 180, 40, 12, main.WHITE)]

        def wind_bounds():
            layer.fill((0, 0, 0, 0))
            game.wind_effect.draw(layer)
            return layer.subsurface((0, 180, main.SCREEN_WIDTH, 1)).get_bounding_rect()

        with patch.object(pygame.time, "get_ticks", return_value=restart_at - main.REWIND_HALF_MS) as ticks:
            game.update_result_screen()
            self.assertFalse(wind_bounds())
            ticks.return_value = restart_at - main.REWIND_HALF_MS // 5
            game.update_result_screen()
            before = wind_bounds()
            self.assertGreater(before.width, 0)
            self.assertEqual(game.state, main.GameState.RESULT)
            ticks.return_value = restart_at
            game.update_result_screen()

        peak = wind_bounds()
        self.assertGreater(peak.right, before.right)
        self.assertGreater(peak.width, before.width)
        self.assertGreater(layer.get_at((peak.right - 1, 180)).a, layer.get_at((peak.left, 180)).a)
        self.assertEqual(game.state, main.GameState.PLAYING)
        self.assertTrue(game.game_started)
        self.assertFalse(game.anime_bursts)
        game.update_game()
        self.assertGreater(wind_bounds().right, peak.right)
        for _ in range(round(main.REWIND_HALF_MS * main.FPS / 1000) - 1):
            game.update_game()
        self.assertFalse(game.wind_effect.rewinding)
        self.assertFalse(game.wind_effect.particles)

    def test_initial_launch_and_speed_up_keep_forward_wind(self):
        game = self.game
        game.handle_playing_screen(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        self.assertEqual(game.anime_bursts[0].effect_type, "start")
        for frame in (0, main.SPEED_UP_INTERVAL - 1):
            game.game_time = frame
            game.update_game()
            self.assertFalse(game.wind_effect.rewinding)
            self.assertLess(game.wind_effect.particles[-1].x, main.SCREEN_WIDTH)

    @patch.object(main, "REWIND_HALF_MS", 500)
    def test_rewind_sound_plays_once_per_retry_even_if_a_frame_is_late(self):
        game = self.game
        sound = game.sound_manager.sounds["rewind"]
        self.assertAlmostEqual(sound.get_length(), 2 * main.REWIND_HALF_MS / 1000, places=3)
        with patch.object(game.sound_manager, "play") as play:
            game.launch_player()
            play.assert_not_called()
            for delay in (0, 37, 500):
                game.end_game()
                restart_at = game.result_started_ms + main.RESULT_DURATION_MS
                cue_at = restart_at - main.REWIND_HALF_MS
                with patch.object(pygame.time, "get_ticks", return_value=cue_at - 1) as ticks:
                    game.update_result_screen()
                    play.assert_not_called()
                    ticks.return_value = cue_at + delay
                    game.update_result_screen()
                    play.assert_called_once_with("rewind", offset_ms=delay)
                    if delay < main.REWIND_HALF_MS:
                        for remaining in (100, 1, 0):
                            ticks.return_value = restart_at - remaining
                            game.update_result_screen()
                    self.assertEqual(game.state, main.GameState.PLAYING)
                    self.assertEqual(play.call_count, 1)
                play.reset_mock()

    def test_late_rewind_keeps_the_original_volume_and_sample_alignment(self):
        audio = self.game.sound_manager
        sound = audio.sounds["rewind"]
        with patch.object(pygame.mixer, "Sound") as create:
            audio.play("rewind", offset_ms=500)
        samples = sound.get_raw()
        create.assert_called_once_with(buffer=samples[len(samples) // 2:])
        create.return_value.set_volume.assert_called_once_with(sound.get_volume())
        create.return_value.play.assert_called_once()

    def test_first_obstacle_can_be_dodged_in_either_direction(self):
        game = self.game
        for key in (pygame.K_UP, pygame.K_DOWN):
            with self.subTest(key=key):
                game.reset_game()
                game.game_started = True
                keys = {pygame.K_UP: False, pygame.K_DOWN: False}
                with patch.object(pygame.key, "get_pressed", return_value=keys):
                    game.update_game()
                    first = game.obstacles[0]
                    for frame in range(1, 4 * main.FPS):
                        # 2秒待ってから0.25秒だけ移動する。
                        keys[key] = 2 * main.FPS <= frame < 2 * main.FPS + main.FPS // 4
                        game.update_game()
                self.assertTrue(game.game_started)
                self.assertNotIn(first, game.obstacles)

    def test_opening_schedule_then_random_spawns(self):
        game = self.game
        spawns = []
        opening = int(main.OPENING_SECONDS * main.FPS)
        for frame in range(1, opening + 1):
            before = len(game.obstacles)
            game.game_time = frame
            game._update_obstacle_spawns()
            spawns.extend([frame] * (len(game.obstacles) - before))
        expected = [1, *range(1, opening + 1, main.OPENING_SPAWN_INTERVAL)]
        self.assertEqual(spawns, expected)
        self.assertEqual(game.obstacles[1].x, main.SCREEN_WIDTH)
        game.game_time += 1
        with patch("random.random", return_value=0), patch("random.choices", return_value=[2]):
            game._update_obstacle_spawns()
        self.assertEqual(len(game.obstacles), len(expected) + 2)

    def test_speed_progression_and_retry(self):
        game = self.game
        game.game_started = True
        speed = main.INITIAL_OBSTACLE_SPEED
        self.assertEqual(game.obstacle_speed, speed)
        with patch.object(game, "_update_obstacle_spawns"), patch.object(game, "spawn_item"):
            for _ in range(3):
                for _ in range(main.SPEED_UP_INTERVAL - 1):
                    game.update_game()
                self.assertAlmostEqual(game.obstacle_speed, speed)
                game.update_game()
                speed += main.OBSTACLE_SPEED_STEP
                self.assertAlmostEqual(game.obstacle_speed, speed)
        game.item_effects["slow"]["active"] = True
        game.end_game()
        self._finish_result()
        self.assertEqual(game.game_time, 0)
        self.assertEqual(game.obstacle_speed, main.INITIAL_OBSTACLE_SPEED)
        self.assertFalse(game.item_effects["slow"]["active"])
        game.update_game()
        self.assertEqual([obj.speed for obj in game.obstacles], [main.INITIAL_OBSTACLE_SPEED] * 2)

    def test_speed_up_during_slow_item(self):
        game = self.game
        game.game_started = True
        game.game_time = main.SPEED_UP_INTERVAL - 1
        game.spawn_random_obstacle()
        obstacle = game.obstacles[0]
        slow = game.item_effects["slow"]
        slow.update(active=True, timer=slow["duration"] - 2)
        game.update_game()
        speed = main.INITIAL_OBSTACLE_SPEED + main.OBSTACLE_SPEED_STEP
        self.assertAlmostEqual(obstacle.speed, speed * main.SLOW_MULTIPLIER)
        game.update_game()
        self.assertEqual(obstacle.speed, speed)

    def test_asset_check_detects_missing_sound(self):
        audio = self.game.sound_manager
        with patch.dict(audio.sounds):
            del audio.sounds["item_get"]
            with self.assertRaisesRegex(ValueError, "効果音"):
                main.check_assets(self.game)
