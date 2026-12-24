import pygame
import random
import json
import os
import math
import glob
import sys
from enum import Enum
from typing import List, Optional, Tuple


# Packaged resources live beside __file__; saves belong beside the executable.
RESOURCE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_DIR = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else RESOURCE_DIR


def resource_path(*parts):
    return os.path.join(RESOURCE_DIR, *parts)


# 初期化
CHECK_ASSETS = __name__ == "__main__" and "--check-assets" in sys.argv
if CHECK_ASSETS:
    # ビルド時はウィンドウや音声デバイスを使わずに実行ファイルを検査する。
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"

pygame.init()
try:
    pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
except pygame.error:
    # 音声出力先のない環境では SoundManager が音声を無効にする。
    pass

# 日本語フォントを取得する関数
def get_japanese_font(size, bold=False):
    """日本語対応フォントを取得"""
    # Windowsで利用可能な日本語フォントを順に試す
    font_names = ['meiryo', 'msgothic', 'ms pgothic', 'yugothic', 'yu gothic']
    for font_name in font_names:
        try:
            font = pygame.font.SysFont(font_name, size, bold=bold)
            # テスト用の文字列で日本語が表示できるか確認
            test_surface = font.render('あ', True, (255, 255, 255))
            if test_surface.get_width() > 0:
                return font
        except:
            continue
    # フォールバック: デフォルトフォント
    return pygame.font.Font(None, size)

# 定数
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60
RESULT_DURATION_MS = 5_000
REWIND_HALF_MS = 500  # リザルトと再出発の両側に半秒ずつ
INITIAL_OBSTACLE_SPEED = 3.0
SPEED_UP_INTERVAL = 20 * FPS
HARD_MODE_LEVEL = 6
HARD_MODE_SCORE_MULTIPLIER = 4  # ハードモードで時間経過によって入る得点の倍率
HARD_MODE_LABEL = "HARD"
OPENING_SECONDS = 10
OPENING_SPAWN_INTERVAL = round(2.5 * FPS)

# 色
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BLUE = (0, 100, 255)
RED = (255, 50, 50)
GREEN = (50, 255, 50)
YELLOW = (255, 255, 0)
PURPLE = (172, 74, 255)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
DARK_GRAY = (64, 64, 64)

# UI用の色（参考コードから）
BG_DARK = (2, 6, 23)  # #020617
BG_DARKER = (5, 8, 20)  # #050814
BG_DARKEST = (0, 0, 0)
TEXT_LIGHT = (229, 231, 235)  # #e5e7eb
TEXT_GRAY = (156, 163, 175)  # #9ca3af
BORDER_COLOR = (148, 163, 184)  # #94a3b8
BUTTON_BLUE_START = (29, 78, 216)  # #1d4ed8
BUTTON_BLUE_END = (15, 23, 42)  # #0f172a
BUTTON_HOVER_START = (37, 99, 235)  # #2563eb
BUTTON_HOVER_END = (17, 24, 39)  # #111827

# ゲーム説明テキスト（定数）
INSTRUCTIONS_TEXT = [
    "【ルール】",
    "とにかくよけ続けろ！",
    "移動は上下のみ！アイテムとってパワーアップだ！",
    "ハイスコアをねらえ！！！",
    "",
    "【アイテム】",
    "・青アイテム：移動速度が上がる",
    "・赤アイテム：プレイヤーが小さくなる",
    "・緑アイテム：障害物が小さくなる",
    "・黄アイテム：障害物の速度が遅くなる",
    "・紫の星（再挑戦時のみ）：ハードモードに突入！",
    f"障害物が増えて加速！ 時間で入る得点は{HARD_MODE_SCORE_MULTIPLIER}倍！",
]

# テキストレンダラークラス（かっこいいUI用）
class TextRenderer:
    @staticmethod
    def draw_title(screen, text, x, y, size=80, color=TEXT_LIGHT, center=True):
        """タイトル用テキスト（グロー効果、影付き）"""
        font = get_japanese_font(size, bold=True)
        
        # グロー効果（複数層の影で表現）
        glow_color = (96, 165, 250)  # 青系のグロー
        for i in range(8):
            offset = i * 1.5
            alpha = int(200 * (1 - i / 8))
            # 透明度は色の明度で表現
            glow_rgb = tuple(int(c * (alpha / 255)) for c in glow_color[:3])
            glow_surf = font.render(text, True, glow_rgb)
            glow_rect = glow_surf.get_rect()
            if center:
                glow_rect.center = (x + offset, y + offset)
            else:
                glow_rect.topleft = (x + offset, y + offset)
            screen.blit(glow_surf, glow_rect)
        
        # 影（黒）
        shadow = font.render(text, True, (0, 0, 0))
        shadow_rect = shadow.get_rect()
        if center:
            shadow_rect.center = (x + 3, y + 3)
        else:
            shadow_rect.topleft = (x + 3, y + 3)
        screen.blit(shadow, shadow_rect)
        
        # メインテキスト
        text_surface = font.render(text, True, color)
        text_rect = text_surface.get_rect()
        if center:
            text_rect.center = (x, y)
        else:
            text_rect.topleft = (x, y)
        screen.blit(text_surface, text_rect)
        
        return text_rect
    
    @staticmethod
    def draw_effect(screen, text, x, y, size=60, color=YELLOW, center=True):
        """演出用テキスト（派手なグロー効果）"""
        font = get_japanese_font(size, bold=True)
        
        # 強いグロー効果
        for i in range(10):
            offset = i * 2
            alpha = int(150 * (1 - i / 10))
            glow_color = tuple(min(255, c + i * 15) for c in color[:3])
            # 透明度は色の明度で表現
            glow_rgb = tuple(int(c * (alpha / 255)) for c in glow_color[:3])
            glow_surf = font.render(text, True, glow_rgb)
            glow_rect = glow_surf.get_rect()
            if center:
                glow_rect.center = (x + offset, y + offset)
            else:
                glow_rect.topleft = (x + offset, y + offset)
            screen.blit(glow_surf, glow_rect)
        
        # 影
        shadow = font.render(text, True, (0, 0, 0))
        shadow_rect = shadow.get_rect()
        if center:
            shadow_rect.center = (x + 4, y + 4)
        else:
            shadow_rect.topleft = (x + 4, y + 4)
        screen.blit(shadow, shadow_rect)
        
        # メインテキスト
        text_surface = font.render(text, True, color)
        text_rect = text_surface.get_rect()
        if center:
            text_rect.center = (x, y)
        else:
            text_rect.topleft = (x, y)
        screen.blit(text_surface, text_rect)
        
        return text_rect
    
    @staticmethod
    def draw_normal(screen, text, x, y, size=32, color=TEXT_LIGHT, center=False):
        """通常テキスト（見やすく、シンプルな影）"""
        font = get_japanese_font(size)
        
        # シンプルな影（見やすさ重視）
        shadow = font.render(text, True, (0, 0, 0))
        shadow_rect = shadow.get_rect()
        if center:
            shadow_rect.center = (x + 2, y + 2)
        else:
            shadow_rect.topleft = (x + 2, y + 2)
        screen.blit(shadow, shadow_rect)
        
        # メインテキスト
        text_surface = font.render(text, True, color)
        text_rect = text_surface.get_rect()
        if center:
            text_rect.center = (x, y)
        else:
            text_rect.topleft = (x, y)
        screen.blit(text_surface, text_rect)
        
        return text_rect
    
    @staticmethod
    def draw_subtitle(screen, text, x, y, size=16, color=TEXT_GRAY, center=True):
        """サブタイトル用テキスト（控えめ）"""
        font = get_japanese_font(size)
        
        text_surface = font.render(text, True, color)
        text_rect = text_surface.get_rect()
        if center:
            text_rect.center = (x, y)
        else:
            text_rect.topleft = (x, y)
        screen.blit(text_surface, text_rect)
        
        return text_rect

# ゲーム状態
class GameState(Enum):
    START = 1
    PLAYING = 2
    PAUSED = 3
    RESULT = 4

# プレイヤークラス
class Player:
    MAX_SIZE = (32, 48)

    def __init__(self):
        self._source = self._load_image()
        w, h = self._source.get_size()
        scale = min(self.MAX_SIZE[0] / w, self.MAX_SIZE[1] / h)
        self.base_width = max(1, round(w * scale))
        self.base_height = max(1, round(h * scale))
        self._set_size(self.base_width, self.base_height)
        self.x = 50
        self.y = SCREEN_HEIGHT // 2 - self.height // 2
        self.base_speed = 7
        self.speed = self.base_speed

    def _load_image(self):
        # 外側の透明な余白を除いてから、機体の縦横比を求める。
        try:
            source = pygame.image.load(resource_path("images", "pod.png")).convert_alpha()
            bounds = source.get_bounding_rect(min_alpha=128)
            if bounds:
                return source.subsurface(bounds).copy()
        except (pygame.error, OSError):
            pass

        # 画像がない場合も、代替画像から同じ方法で当たり判定を作る。
        image = pygame.Surface(self.MAX_SIZE, pygame.SRCALPHA)
        w, h = self.MAX_SIZE
        for y in range(h):
            color = tuple(int(c * (1 - 0.3 * y / h)) for c in BLUE)
            pygame.draw.line(image, color, (0, y), (w - 1, y))
        highlight = pygame.Surface((w, h // 3), pygame.SRCALPHA)
        highlight.fill((*WHITE, 50))
        image.blit(highlight, (0, 0))
        return image

    def _set_size(self, width, height):
        self.width, self.height = width, height
        self.image = pygame.transform.smoothscale(self._source, (width, height))
        self.mask = pygame.mask.from_surface(self.image)
        
    def update(self, keys):
        # 滑らかな移動（キーが押されている間、毎フレーム移動）
        # 画面の上下の壁をなくし、端で反対側にワープ
        if keys[pygame.K_UP]:
            self.y -= self.speed
            # 上端を超えたら下端から上に移動
            if self.y < 0:
                self.y = SCREEN_HEIGHT - self.height
                
        if keys[pygame.K_DOWN]:
            self.y += self.speed
            # 下端を超えたら上端から下に移動
            if self.y > SCREEN_HEIGHT - self.height:
                self.y = 0
            
    def draw(self, screen):
        screen.blit(self.image, self.get_rect())

    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)

    def collides_with(self, other):
        # 矩形が重なったときだけ、描画した画像の不透明な部分同士を調べる。
        player_rect = self.get_rect()
        other_rect = other.get_rect()
        if not player_rect.colliderect(other_rect):
            return False
        offset = (other_rect.x - player_rect.x, other_rect.y - player_rect.y)
        return self.mask.overlap(other.mask, offset) is not None
        
    def apply_speed_boost(self, multiplier):
        self.speed = self.base_speed * multiplier
        
    def apply_size_reduction(self, multiplier):
        width = max(1, round(self.base_width * multiplier))
        height = max(1, round(self.base_height * multiplier))
        if (width, height) == (self.width, self.height):
            return
        # 縮小・復帰で中心を動かさず、画面端で復帰した場合は画面内に収める。
        self.x += self.width // 2 - width // 2
        self.y += self.height // 2 - height // 2
        self.y = max(0, min(self.y, SCREEN_HEIGHT - height))
        self._set_size(width, height)

    def reset_effects(self):
        self.speed = self.base_speed
        self.apply_size_reduction(1.0)

# 障害物クラス
class Obstacle:
    panel_images = []
    
    def __init__(self, x, y, width, height, speed):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.base_width = width
        self.base_height = height
        self.speed = speed
        self.base_speed = speed
        self.color = WHITE
        self.debris_type = random.choice(["panel", "beam", "module", "pipe"])
        self.detail_seed = random.randint(0, 999999)
        self.sprite_index = random.randint(0, 9)
        
        if not Obstacle.panel_images:
            for i in range(10):
                try:
                    Obstacle.panel_images.append(pygame.image.load(resource_path("images", f"obstacle_panel_{i}.png")).convert_alpha())
                except (pygame.error, FileNotFoundError, OSError):
                    Obstacle.panel_images = []
                    break
        self._update_sprite()

    def update(self):
        self.x -= self.speed

    def draw(self, screen):
        screen.blit(self.image, self.get_rect())

    def _update_sprite(self):
        # 描画と衝突に同じ画像を使い、サイズが変わったときだけ再生成する。
        size = (self.width, self.height)
        if Obstacle.panel_images:
            source = Obstacle.panel_images[self.sprite_index % len(Obstacle.panel_images)]
            self.image = pygame.transform.smoothscale(source, size)
        else:
            self.image = pygame.Surface(size, pygame.SRCALPHA)
            self._draw_fallback(self.image)
        self.mask = pygame.mask.from_surface(self.image)

    def _draw_fallback(self, screen):
        rect = screen.get_rect()
        x, y, w, h = rect
        rng = random.Random(self.detail_seed)
        base = rng.choice([(92, 99, 112), (111, 116, 124), (72, 84, 96), (126, 101, 82)])
        dark = (24, 28, 36)
        edge = (174, 186, 202)
        scorch = (30, 18, 16)
        warning = (248, 113, 113)
        
        if self.debris_type == "beam":
            points = [(x + w // 2, y), (x + w, y + h // 8), (x + w // 2, y + h), (x, y + h * 7 // 8)]
        elif self.debris_type == "pipe":
            points = [(x + w // 3, y), (x + w, y + h // 5), (x + w * 2 // 3, y + h), (x, y + h * 4 // 5)]
        elif self.debris_type == "module":
            cut = max(4, min(w, h) // 5)
            points = [(x + cut, y), (x + w, y), (x + w, y + h - cut), (x + w - cut, y + h), (x, y + h), (x, y + cut)]
        else:
            skew = max(3, min(w, h) // 6)
            points = [(x + skew, y), (x + w, y + skew), (x + w - skew, y + h), (x, y + h - skew)]
        
        pygame.draw.polygon(screen, base, points)
        pygame.draw.polygon(screen, dark, points, 2)
        pygame.draw.line(screen, edge, points[0], points[1], 2)
        
        # 装甲パネルの継ぎ目
        if h > 30:
            for i in range(1, min(5, h // 28 + 1)):
                py = y + i * h // (min(5, h // 28 + 1) + 1)
                pygame.draw.line(screen, (42, 48, 58), (x + 4, py), (x + w - 4, py + rng.randint(-3, 3)), 2)
        if w > 36:
            for i in range(1, min(4, w // 24 + 1)):
                px = x + i * w // (min(4, w // 24 + 1) + 1)
                pygame.draw.line(screen, (36, 42, 52), (px, y + 5), (px + rng.randint(-4, 4), y + h - 5), 1)
        
        # 焼け跡と警告ライン
        burn_rect = pygame.Rect(x + rng.randint(0, max(0, w // 3)), y + rng.randint(0, max(0, h // 3)),
                                max(6, w // 2), max(6, h // 4))
        pygame.draw.ellipse(screen, scorch, burn_rect)
        if h > 38:
            stripe_y = y + h // 3
            pygame.draw.line(screen, warning, (x + 3, stripe_y), (x + w - 3, stripe_y + rng.randint(-3, 3)), 2)
            pygame.draw.line(screen, (251, 191, 36), (x + 3, stripe_y + 5), (x + w - 3, stripe_y + 5 + rng.randint(-3, 3)), 2)
        
        # 露出した配線
        for _ in range(2 if max(w, h) > 60 else 1):
            wire_color = rng.choice([(56, 189, 248), (248, 113, 113), (251, 191, 36)])
            sx = x + rng.randint(3, max(3, w - 4))
            sy = y + rng.randint(3, max(3, h - 4))
            ex = x + rng.randint(3, max(3, w - 4))
            ey = y + rng.randint(3, max(3, h - 4))
            pygame.draw.line(screen, wire_color, (sx, sy), (ex, ey), 2)
        
        # 亀裂
        if w > 18 and h > 18:
            cx = x + rng.randint(5, max(5, w - 6))
            cy = y + rng.randint(5, max(5, h - 6))
            crack = [(cx, cy)]
            for _ in range(3):
                crack.append((crack[-1][0] + rng.randint(-10, 10), crack[-1][1] + rng.randint(-10, 10)))
            pygame.draw.lines(screen, (8, 10, 15), False, crack, 2)
        
        pygame.draw.rect(screen, (255, 255, 255, 42), rect, 1)
        
    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)
        
    def apply_size_reduction(self, multiplier):
        size = (int(self.base_width * multiplier), int(self.base_height * multiplier))
        if size != (self.width, self.height):
            self.width, self.height = size
            self._update_sprite()
        
    def apply_speed_reduction(self, multiplier):
        self.speed = self.base_speed * multiplier

# アイテムクラス
class Item:
    def __init__(self, x, y, item_type):
        self.x = x
        self.y = y
        self.width = 30
        self.height = 30
        self.type = item_type
        self.speed = 3
        self.collected = False
        
        # アイテムタイプに応じた色
        self.colors = {
            'speed': BLUE,
            'shrink': RED,
            'obstacle_shrink': GREEN,
            'slow': YELLOW,
            'hard_mode': PURPLE,
        }
        self.color = self.colors.get(item_type, WHITE)
        
    def update(self):
        self.x -= self.speed

    def touches(self, player):
        return player.get_rect().colliderect(self.get_rect())
        
    def draw(self, screen):
        if not self.collected:
            GlowEffect.draw_glow_circle(screen, *self.get_rect().center, self.width // 2, self.color)
            # アイテムタイプを示す記号を描画
            font = get_japanese_font(20)
            symbols = {
                'speed': '↑',
                'shrink': '↓',
                'obstacle_shrink': '●',
                'slow': '←'
            }
            text = font.render(symbols.get(self.type, '?'), True, WHITE)
            text_rect = text.get_rect(center=(self.x + self.width // 2, self.y + self.height // 2))
            screen.blit(text, text_rect)
            
    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)

class HardModeStar(Item):
    """再挑戦時だけ画面中央から通常アイテムと同じ速さで流れる星。"""
    SIZE = 96
    LABEL_COLOR = (232, 202, 255)

    def __init__(self):
        super().__init__((SCREEN_WIDTH - self.SIZE) // 2, (SCREEN_HEIGHT - self.SIZE) // 2, 'hard_mode')
        self.width = self.height = self.SIZE
        self.image = self._make_star()
        self.mask = pygame.mask.from_surface(self.image)

    def _make_star(self):
        # 星形の面を大きく描いて縮小し、透明な部分は判定に含めない。
        size = self.width * 3
        image = pygame.Surface((size, size), pygame.SRCALPHA)
        cx, cy = size // 2, int(size * 0.55)
        points = []
        for i in range(10):
            angle = i * math.pi / 5 - math.pi / 2
            radius = size * (0.50 if i % 2 == 0 else 0.22)
            points.append((round(cx + radius * math.cos(angle)), round(cy + radius * math.sin(angle))))
        for i, point in enumerate(points):
            color = self.color if i % 2 == 0 else (108, 34, 210)
            pygame.draw.polygon(image, color, [(cx, cy), point, points[(i + 1) % 10]])
        pygame.draw.lines(image, (230, 182, 255), True, points, 7)
        pygame.draw.aalines(image, (255, 238, 255), True, points)
        return pygame.transform.smoothscale(image, (self.width, self.height))

    def touches(self, player):
        return player.collides_with(self)

    def draw(self, screen):
        screen.blit(self.image, self.get_rect())

# スコアマネージャー
class ScoreManager:
    def __init__(self):
        self.score_file = os.path.join(SAVE_DIR, 'scores.json')
        self.scores = self.load_scores()
        
    def load_scores(self):
        if os.path.exists(self.score_file):
            try:
                with open(self.score_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return []
        return []
        
    def save_score(self, score):
        self.scores.append(score)
        self.scores.sort(reverse=True)
        self.scores = self.scores[:10]  # トップ10のみ保持
        
        with open(self.score_file, 'w', encoding='utf-8') as f:
            json.dump(self.scores, f, ensure_ascii=False, indent=2)
            
    def get_high_score(self):
        if self.scores:
            return max(self.scores)
        return 0
        
    def is_new_high_score(self, score):
        return score > self.get_high_score()

# パーティクルクラス
class Particle:
    def __init__(self, x, y, color, velocity_x=0, velocity_y=0, size=3, lifetime=30, gravity=0.1):
        self.x = x
        self.y = y
        self.color = color
        self.velocity_x = velocity_x
        self.velocity_y = velocity_y
        self.size = size
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.gravity = gravity
        self.active = True
        
    def update(self):
        self.x += self.velocity_x
        self.y += self.velocity_y
        self.velocity_y += self.gravity
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.active = False
            
    def draw(self, screen):
        if self.active:
            alpha = int(255 * (self.lifetime / self.max_lifetime))
            color_with_alpha = (*self.color[:3], alpha) if len(self.color) > 3 else self.color
            size = int(self.size * (self.lifetime / self.max_lifetime))
            if size > 0:
                pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), size)

# パーティクルシステムクラス
class ParticleSystem:
    def __init__(self):
        self.particles: List[Particle] = []
        
    def add_explosion(self, x, y, color, count=20, speed=5):
        """爆発エフェクトを追加"""
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed_variation = random.uniform(0.5, speed)
            vx = math.cos(angle) * speed_variation
            vy = math.sin(angle) * speed_variation
            particle = Particle(
                x, y, color,
                velocity_x=vx,
                velocity_y=vy,
                size=random.randint(2, 5),
                lifetime=random.randint(20, 40),
                gravity=0.1
            )
            self.particles.append(particle)
    
    def add_sparkle(self, x, y, color, count=10):
        """キラキラエフェクトを追加"""
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(1, 3)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            particle = Particle(
                x, y, color,
                velocity_x=vx,
                velocity_y=vy,
                size=random.randint(1, 3),
                lifetime=random.randint(15, 30),
                gravity=-0.05
            )
            self.particles.append(particle)
    
    def add_trail(self, x, y, color):
        """軌跡エフェクトを追加"""
        for _ in range(3):
            particle = Particle(
                x + random.randint(-5, 5),
                y + random.randint(-5, 5),
                color,
                velocity_x=random.uniform(-0.5, 0.5),
                velocity_y=random.uniform(-0.5, 0.5),
                size=2,
                lifetime=10,
                gravity=0
            )
            self.particles.append(particle)
    
    def update(self):
        for particle in self.particles[:]:
            particle.update()
            if not particle.active:
                self.particles.remove(particle)
    
    def draw(self, screen):
        for particle in self.particles:
            particle.draw(screen)

# 風パーティクルクラス
class WindParticle:
    def __init__(self, x, y, length, speed, color, layer=0):
        self.x = x
        self.y = y
        self.length = length  # 線の長さ
        self.speed = speed  # 左への移動速度
        self.color = color
        self.layer = layer  # レイヤー（深度）
        self.width = random.randint(1, 3)  # 線の太さ
        self.max_x = x  # 開始位置（グラデーション用）
        self.active = True
        
    def update(self):
        self.x -= self.speed
        # 画面左端を超えたら削除
        if self.x + self.length < 0:
            self.active = False
            
    def draw(self, screen):
        if not self.active:
            return
        distance = self.max_x - self.x
        alpha = int(255 * (1 - min(distance / SCREEN_WIDTH, 1)))
        self.draw_trail(screen, int(self.x), self.length, alpha, max(0, alpha - 100))

    def draw_trail(self, screen, x, length, head_alpha, tail_alpha, reverse=False):
        """明るい先端から尾に向けて薄くする。巻き戻しでは先端を右に向ける。"""
        if head_alpha <= 0:
            return
        trail = pygame.Surface((length, self.width + 2), pygame.SRCALPHA)
        segments = max(5, length // 10)
        for i in range(segments):
            start = i * length // segments
            end = (i + 1) * length // segments
            alpha = int(head_alpha + (tail_alpha - head_alpha) * i / segments)
            left = length - end if reverse else start
            trail.fill((*self.color, alpha), (left, 0, end - start, trail.get_height()))
        screen.blit(trail, (x, int(self.y) - self.width // 2))

# 風エフェクトクラス
class WindEffect:
    def __init__(self):
        self.particles: List[WindParticle] = []
        self.active = False
        self.rewinding = False
        self.duration = 0
        self.timer = 0
        self.spawn_timer = 0
        self.spawn_interval = 3  # 連続生成の間隔（フレーム）
        self.density = 1.0  # 密度（速度に応じて変わる）
        self.layers = 3  # レイヤー数（奥行き感）
        
    def start(self, duration=90, density=1.0):
        """風エフェクトを開始"""
        self.active = True
        self.rewinding = False
        self.duration = duration
        self.timer = 0
        self.spawn_timer = 0
        self.density = density
        # バースト生成（開始時に一度に大量生成）
        self.burst_spawn()

    def start_rewind(self):
        """加速時と同じ3層の線を画面全体に散らし、切り替え時を時刻0とする。"""
        self.stop()
        self.start(duration=round(REWIND_HALF_MS * FPS / 1000), density=2.4)
        self.rewinding = True
        self.timer = -self.duration
        self.particles.sort(key=lambda p: p.layer, reverse=True)
        for particle in self.particles:
            particle.x = random.randrange(SCREEN_WIDTH)

    def sync_rewind(self, remaining_ms):
        """リザルト側の前半は表示の残り時間に合わせる。"""
        remaining = min(REWIND_HALF_MS, max(0, remaining_ms))
        self.timer = -self.duration * remaining / REWIND_HALF_MS
        
    def stop(self):
        """風エフェクトを停止"""
        self.active = False
        self.rewinding = False
        self.particles.clear()
        
    def burst_spawn(self):
        """バースト生成（一度に大量生成）"""
        count = int(30 * self.density)  # 密度に応じた数
        for _ in range(count):
            self.spawn_particle(use_random=True)
            
    def spawn_particle(self, use_random=True):
        """パーティクルを生成"""
        if use_random:
            # ランダム配置
            y = random.randint(0, SCREEN_HEIGHT)
            length = random.randint(20, 60)
            speed = random.uniform(8, 12) * self.density  # 速度を上げる（3-6 → 8-12）
            layer = random.randint(0, self.layers - 1)
        else:
            # グリッド配置
            grid_y = random.randint(0, SCREEN_HEIGHT // 20) * 20
            y = grid_y + random.randint(-5, 5)
            length = random.randint(30, 50)
            speed = random.uniform(9, 12) * self.density  # 速度を上げる（4-6 → 9-12）
            layer = random.randint(0, self.layers - 1)
            
        # レイヤーに応じた色と速度の調整
        if layer == 0:  # 前景（速く、濃い）
            color = (255, 255, 255)  # 白
            speed *= 1.5  # 速度倍率を上げる（1.2 → 1.5）
        elif layer == 1:  # 中景
            color = (200, 220, 255)  # 薄い青
            speed *= 1.2  # 速度倍率を上げる（1.0 → 1.2）
        else:  # 背景（遅く、薄い）
            color = (150, 170, 200)  # グレー
            speed *= 1.0  # 速度倍率を上げる（0.8 → 1.0）
            
        particle = WindParticle(SCREEN_WIDTH, y, length, speed, color, layer)
        self.particles.append(particle)
        
    def update(self):
        """風エフェクトを更新"""
        self.timer += 1
        if self.rewinding:
            if self.timer >= self.duration:
                self.stop()
            return
        
        # アクティブな時のみ新しいパーティクルを生成
        if self.active:
            self.spawn_timer += 1
            
            # 連続生成（一定間隔で右端に生成）
            if self.spawn_timer >= self.spawn_interval:
                # ランダム配置とグリッド配置を混在
                if random.random() < 0.7:  # 70%がランダム
                    self.spawn_particle(use_random=True)
                else:  # 30%がグリッド
                    self.spawn_particle(use_random=False)
                self.spawn_timer = 0
                
            # 持続時間が終わったら新しい生成を停止
            if self.timer >= self.duration:
                self.active = False
                # パーティクルは自然に消えるまで残す（削除しない）
            
        # パーティクルの更新（activeがFalseでも既存のパーティクルは更新し続ける）
        for particle in self.particles[:]:
            particle.update()
            # 画面左端に消えたら削除（フェードアウト完了）
            if not particle.active:
                self.particles.remove(particle)
            
    def draw(self, screen):
        """風エフェクトを描画（レイヤー順に）"""
        if self.rewinding:
            self._draw_rewind(screen)
            return
        # パーティクルが存在する限り描画（activeがFalseでも既存のパーティクルは表示）
        # レイヤーごとに描画（背景から前景へ）
        for layer in range(self.layers):
            for particle in self.particles:
                if particle.layer == layer:
                    particle.draw(screen)

    def _draw_rewind(self, screen):
        # -1 → 0 → 1。切り替え時に速度と残像の長さが最大になるようにする。
        t = self.timer / self.duration
        strength = 1 - t * t
        if strength <= 0:
            return
        # 速度 1 - t² を積分し、フレーム間隔によらず同じ軌跡をたどる。
        travel = (t - t ** 3 / 3) * self.duration * 1.5
        for particle in self.particles:
            length = round(particle.length * (1 + 3 * strength))
            head = (particle.x + particle.speed * travel) % (SCREEN_WIDTH + 4 * particle.length)
            alpha = (200 - 50 * particle.layer) * strength
            # 画面中央のリザルトと左上のスコアの周辺では光を抑える。
            if t < 0 and abs(particle.y - SCREEN_HEIGHT // 2) < 105:
                distance = abs(head - length / 2 - SCREEN_WIDTH // 2)
                alpha *= min(1, max(0.15, (distance - 250) / 160))
            elif t >= 0 and particle.y < 150:
                alpha *= min(1, max(0.15, (head - length - 340) / 160))
            particle.draw_trail(screen, round(head) - length, length, round(alpha), 0, reverse=True)

        if t > 0:
            self._draw_rewind_mark(screen, t)

    def _draw_rewind_mark(self, screen, t):
        """出発時に短い光の線で巻き戻しの合図を描く。"""
        mark = pygame.Surface((200, 100), pygame.SRCALPHA)
        for offset in (72, 0):
            for y in range(-48, 49, 4):
                x = offset + abs(y)
                pygame.draw.line(mark, (56, 189, 248, 65), (x + 24, y + 50), (x + 65, y + 50), 2)
                pygame.draw.line(mark, (56, 189, 248), (x, y + 50), (x + 24, y + 50), 3)
                pygame.draw.line(mark, (224, 249, 255), (x, y + 50), (x + 12, y + 50), 3)
        mark.set_alpha(round(255 * math.sin(math.pi * t)))
        center_x = SCREEN_WIDTH // 2 + round(70 * (1 - 2 * t))
        screen.blit(mark, mark.get_rect(center=(center_x, SCREEN_HEIGHT // 3)))

# 画面シェイクエフェクト
class ScreenShake:
    def __init__(self):
        self.shake_intensity = 0
        self.shake_duration = 0
        self.offset_x = 0
        self.offset_y = 0
        
    def shake(self, intensity=10, duration=10):
        self.shake_intensity = intensity
        self.shake_duration = duration
        
    def update(self):
        if self.shake_duration > 0:
            self.offset_x = random.randint(-self.shake_intensity, self.shake_intensity)
            self.offset_y = random.randint(-self.shake_intensity, self.shake_intensity)
            self.shake_duration -= 1
            if self.shake_duration <= 0:
                self.offset_x = 0
                self.offset_y = 0
        else:
            self.offset_x = 0
            self.offset_y = 0

# グロー効果クラス
class GlowEffect:
    @staticmethod
    def draw_glow_circle(screen, x, y, radius, color, intensity=3):
        """グロー効果付き円を描画"""
        for i in range(intensity):
            alpha = max(0, 50 - i * 15)
            size = radius + i * 3
            glow_surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            glow_color = (*color[:3], alpha) if len(color) > 3 else color
            pygame.draw.circle(glow_surf, glow_color, (size, size), size)
            try:
                screen.blit(glow_surf, (x - size, y - size), special_flags=pygame.BLEND_ALPHA_SDL2)
            except:
                screen.blit(glow_surf, (x - size, y - size))
        pygame.draw.circle(screen, color, (int(x), int(y)), radius)
    
    @staticmethod
    def draw_glow_rect(screen, rect, color, intensity=3):
        """グロー効果付き矩形を描画"""
        x, y, w, h = rect
        for i in range(intensity):
            alpha = max(0, 50 - i * 15)
            offset = i * 2
            glow_rect = pygame.Rect(x - offset, y - offset, w + offset * 2, h + offset * 2)
            glow_surf = pygame.Surface((glow_rect.width, glow_rect.height), pygame.SRCALPHA)
            glow_color = (*color[:3], alpha) if len(color) > 3 else color
            pygame.draw.rect(glow_surf, glow_color, (0, 0, glow_rect.width, glow_rect.height))
            try:
                screen.blit(glow_surf, glow_rect.topleft, special_flags=pygame.BLEND_ALPHA_SDL2)
            except:
                screen.blit(glow_surf, glow_rect.topleft)
        pygame.draw.rect(screen, color, rect)

# エネルギーパーティクルクラス（背景用）
class EnergyParticle:
    def __init__(self, x, y, color, speed=1.0, size=2, lifetime=200):
        self.x = x
        self.y = y
        self.color = color
        self.speed = speed
        self.size = size
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.angle = random.uniform(0, 2 * math.pi)
        self.radius = random.uniform(50, 200)
        self.center_x = x
        self.center_y = y
        self.rotation_speed = random.uniform(0.005, 0.015)  # 0.01-0.03 → 0.005-0.015（より滑らかに）
        
    def update(self):
        self.lifetime -= 1
        # 渦巻き運動
        self.angle += self.rotation_speed
        self.radius += self.speed
        self.x = self.center_x + math.cos(self.angle) * self.radius
        self.y = self.center_y + math.sin(self.angle) * self.radius
        
    def draw(self, screen):
        if self.lifetime > 0:
            alpha = int(255 * (self.lifetime / self.max_lifetime))
            color_with_alpha = (*self.color[:3], alpha)
            particle_surf = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
            pygame.draw.circle(particle_surf, color_with_alpha, (self.size, self.size), self.size)
            screen.blit(particle_surf, (int(self.x - self.size), int(self.y - self.size)))

# タイトル画面背景クラス
class TitleBackground:
    def __init__(self):
        self.time = 0
        self.base_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)).convert()
        self.spark_particles = []
        self.smoke_particles = []
        self.space_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)).convert()
        self.shutter_rect = pygame.Rect(432, 276, 338, 326)
        self.left_shutter_image = None
        self.right_shutter_image = None
        self.shutter_frames = []
        self.shutter_opening = False
        self.shutter_progress = 0.0
        self._create_escape_hatch_scene()
        self._init_spark_particles()
        self._init_smoke_particles()
        
    def _create_escape_hatch_scene(self):
        """生成画像をタイトル用背景として読み込み、画面サイズにクロップする"""
        try:
            source = pygame.image.load(resource_path("images", "title_escape_bay_anime.png")).convert()
            scale = max(SCREEN_WIDTH / source.get_width(), SCREEN_HEIGHT / source.get_height())
            scaled = pygame.transform.smoothscale(source, (int(source.get_width() * scale), int(source.get_height() * scale)))
            crop_x = max(0, (scaled.get_width() - SCREEN_WIDTH) // 2)
            crop_y = max(0, (scaled.get_height() - SCREEN_HEIGHT) // 2)
            self.base_surface.blit(scaled, (-crop_x, -crop_y))
        except (pygame.error, FileNotFoundError, OSError):
            self.base_surface.fill((4, 6, 12))
        
        self._load_shutter_frames()
        
        self.space_surface.fill((0, 0, 10))
        for _ in range(180):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            brightness = random.randint(120, 255)
            pygame.draw.circle(self.space_surface, (brightness, brightness, brightness), (x, y), random.choice([1, 1, 1, 2]))
        for _ in range(18):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            pygame.draw.circle(self.space_surface, (40, 90, 180), (x, y), random.randint(18, 48), 1)
        
        self._cache_shutter_images()
    
    def _scale_title_frame(self, source):
        """タイトル背景差分を画面サイズに合わせてクロップする"""
        scale = max(SCREEN_WIDTH / source.get_width(), SCREEN_HEIGHT / source.get_height())
        scaled = pygame.transform.smoothscale(source, (int(source.get_width() * scale), int(source.get_height() * scale)))
        crop_x = max(0, (scaled.get_width() - SCREEN_WIDTH) // 2)
        crop_y = max(0, (scaled.get_height() - SCREEN_HEIGHT) // 2)
        frame = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)).convert()
        frame.blit(scaled, (-crop_x, -crop_y))
        return frame
    
    def _load_shutter_frames(self):
        """シャッター開放差分画像を連番で読み込む"""
        frame_paths = []
        for path in sorted(glob.glob(resource_path("images", "title_escape_bay_open_*.png"))):
            suffix = os.path.splitext(os.path.basename(path))[0].replace("title_escape_bay_open_", "")
            if suffix.isdigit():
                frame_paths.append(path)
        self.shutter_frames = []
        for path in frame_paths:
            try:
                source = pygame.image.load(path).convert()
                self.shutter_frames.append(self._scale_title_frame(source))
            except (pygame.error, FileNotFoundError, OSError):
                continue
    
    def _cache_shutter_images(self):
        """背景画像に描かれているシャッターを左右に分けて切り出す"""
        left_rect = pygame.Rect(
            self.shutter_rect.left,
            self.shutter_rect.top,
            self.shutter_rect.width // 2,
            self.shutter_rect.height
        )
        right_rect = pygame.Rect(
            self.shutter_rect.centerx,
            self.shutter_rect.top,
            self.shutter_rect.width - self.shutter_rect.width // 2,
            self.shutter_rect.height
        )
        self.left_shutter_image = self.base_surface.subsurface(left_rect).copy()
        self.right_shutter_image = self.base_surface.subsurface(right_rect).copy()
    
    def _init_spark_particles(self):
        """火花を軽量な点情報として初期化する"""
        for _ in range(34):
            self.spark_particles.append({
                'x': random.choice([random.randint(80, 320), random.randint(860, 1120), random.randint(420, 780)]),
                'y': random.choice([random.randint(70, 240), random.randint(520, 740)]),
                'vx': random.uniform(-0.5, 0.5),
                'vy': random.uniform(1.0, 2.8),
                'life': random.randint(20, 80),
                'max_life': random.randint(45, 90),
            })
    
    def _init_smoke_particles(self):
        """煙を軽量な点情報として初期化する"""
        for _ in range(28):
            self.smoke_particles.append({
                'x': random.choice([random.randint(40, 260), random.randint(880, 1160)]),
                'y': random.randint(500, 780),
                'vx': random.uniform(-0.35, 0.35),
                'vy': random.uniform(-0.7, -0.18),
                'radius': random.randint(18, 46),
                'life': random.randint(55, 150),
                'max_life': random.randint(120, 190),
            })
    
    def start_escape_sequence(self):
        """スタート時にシャッターを開く"""
        self.shutter_opening = True
        self.shutter_progress = 0.0
    
    def reset_escape_sequence(self):
        """タイトルに戻ったときにシャッターを閉じる"""
        self.shutter_opening = False
        self.shutter_progress = 0.0
    
    def update(self):
        """背景を更新"""
        self.time += 1
        
        for spark in self.spark_particles:
            spark['x'] += spark['vx']
            spark['y'] += spark['vy']
            spark['life'] -= 1
            if spark['life'] <= 0 or spark['y'] > SCREEN_HEIGHT - 80:
                spark['x'] = random.choice([random.randint(80, 320), random.randint(860, 1120), random.randint(420, 780)])
                spark['y'] = random.choice([random.randint(70, 240), random.randint(520, 720)])
                spark['vx'] = random.uniform(-0.5, 0.5)
                spark['vy'] = random.uniform(0.8, 2.2)
                spark['life'] = random.randint(25, spark['max_life'])
        
        for smoke in self.smoke_particles:
            smoke['x'] += smoke['vx']
            smoke['y'] += smoke['vy']
            smoke['radius'] += 0.05
            smoke['life'] -= 1
            if smoke['life'] <= 0 or smoke['y'] < 260:
                smoke['x'] = random.choice([random.randint(40, 260), random.randint(880, 1160)])
                smoke['y'] = random.randint(570, 790)
                smoke['vx'] = random.uniform(-0.35, 0.35)
                smoke['vy'] = random.uniform(-0.7, -0.18)
                smoke['radius'] = random.randint(18, 46)
                smoke['life'] = random.randint(80, smoke['max_life'])
        
        if self.shutter_opening:
            self.shutter_progress = min(1.0, self.shutter_progress + 0.035)
    
    def _draw_shutter(self, screen):
        if not self.left_shutter_image or not self.right_shutter_image:
            return
        
        space_view = self.space_surface.subsurface(self.shutter_rect).copy()
        screen.blit(space_view, self.shutter_rect)
        
        max_half_width = self.shutter_rect.width // 2
        opening = int(max_half_width * self.shutter_progress)
        
        if self.shutter_progress < 1:
            left_pos = (self.shutter_rect.left - opening, self.shutter_rect.top)
            right_pos = (self.shutter_rect.centerx + opening, self.shutter_rect.top)
            screen.blit(self.left_shutter_image, left_pos)
            screen.blit(self.right_shutter_image, right_pos)
            
            seam_alpha = max(0, int(180 * (1 - self.shutter_progress)))
            seam_surf = pygame.Surface((6, self.shutter_rect.height), pygame.SRCALPHA)
            seam_surf.fill((56, 189, 248, seam_alpha))
            screen.blit(seam_surf, (self.shutter_rect.centerx - opening - 3, self.shutter_rect.top))
            screen.blit(seam_surf, (self.shutter_rect.centerx + opening - 3, self.shutter_rect.top))
    
    def draw(self, screen):
        """タイトル画面背景を描画"""
        if self.shutter_frames and (self.shutter_opening or self.shutter_progress > 0):
            frame_index = min(
                len(self.shutter_frames) - 1,
                int(self.shutter_progress * len(self.shutter_frames))
            )
            screen.blit(self.shutter_frames[frame_index], (0, 0))
        else:
            screen.blit(self.base_surface, (0, 0))
            if self.shutter_opening or self.shutter_progress > 0:
                self._draw_shutter(screen)
        
        # 煙
        for smoke in self.smoke_particles:
            alpha = max(0, int(92 * (smoke['life'] / smoke['max_life'])))
            radius = int(smoke['radius'])
            smoke_surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(smoke_surf, (90, 94, 104, alpha), (radius, radius), radius)
            screen.blit(smoke_surf, (int(smoke['x'] - radius), int(smoke['y'] - radius)))
        
        # 火花
        for spark in self.spark_particles:
            alpha = max(35, int(255 * (spark['life'] / spark['max_life'])))
            color = (255, min(220, alpha), 80)
            pygame.draw.circle(screen, color, (int(spark['x']), int(spark['y'])), 2)
            pygame.draw.line(screen, color, (int(spark['x']), int(spark['y'])), (int(spark['x'] - spark['vx'] * 8), int(spark['y'] - spark['vy'] * 5)), 1)

# ゲーム画面背景クラス
class GameBackground:
    def __init__(self):
        self.time = 0
        self.stars: List[Tuple[float, float, float, float]] = []  # x, y, size, brightness
        self.nebula_particles: List[Tuple[float, float, Tuple[int, int, int], float]] = []  # x, y, color, alpha
        self.base_color = BG_DARK
        self.target_color = BG_DARK
        self.current_color = BG_DARK
        self.color_transition_speed = 0.1
        self.item_effect_timer = 0
        self.item_effect_color = None
        
        # 星を初期化
        self._init_stars()
        self._init_nebula()
        
        # 地球の画像を読み込む
        try:
            original_image = pygame.image.load(resource_path("images", "earth.png")).convert_alpha()
            # 画像を拡大（1.3倍）して見切れるようにする
            scale_factor = 1.3
            original_width = original_image.get_width()
            original_height = original_image.get_height()
            new_width = int(original_width * scale_factor)
            new_height = int(original_height * scale_factor)
            self.earth_image = pygame.transform.scale(original_image, (new_width, new_height))
        except (pygame.error, FileNotFoundError, OSError):
            # 画像が見つからない場合はNoneに設定
            self.earth_image = None
            print("警告: images/earth.pngが見つかりません")
    
    def _init_stars(self):
        """星を初期化"""
        for _ in range(150):
            x = random.uniform(0, SCREEN_WIDTH)
            y = random.uniform(0, SCREEN_HEIGHT)
            size = random.uniform(0.5, 2.0)
            brightness = random.uniform(0.3, 1.0)
            self.stars.append((x, y, size, brightness))
    
    def _init_nebula(self):
        """星雲パーティクルを初期化"""
        for _ in range(20):
            x = random.uniform(0, SCREEN_WIDTH)
            y = random.uniform(0, SCREEN_HEIGHT)
            color = random.choice([
                (29, 78, 216, 30),  # 青
                (37, 99, 235, 25),  # 明るい青
                (96, 165, 250, 20),  # 薄い青
                (147, 197, 253, 15),  # 非常に薄い青
            ])
            alpha = random.uniform(10, 40)
            self.nebula_particles.append((x, y, color[:3], alpha))
    
    def update(self, score=0, obstacle_speed=INITIAL_OBSTACLE_SPEED, item_effect=None):
        """背景を更新"""
        self.time += 1
        
        # スコアに応じて色を変化（明るく/派手に）
        score_factor = min(1.0, score / 10000.0)  # スコア10000で最大
        base_r, base_g, base_b = BG_DARK
        # スコアが高いほど明るく、青みが強くなる
        target_r = int(base_r + score_factor * 20)
        target_g = int(base_g + score_factor * 15)
        target_b = int(base_b + score_factor * 50)
        self.target_color = (target_r, target_g, target_b)
        
        # アイテム効果に応じた色の変化
        if item_effect:
            self.item_effect_timer = 30  # 0.5秒間
            if item_effect == 'speed':
                self.item_effect_color = (59, 130, 246)  # 明るい青
            elif item_effect == 'shrink':
                self.item_effect_color = (255, 50, 50)  # 赤
            elif item_effect == 'obstacle_shrink':
                self.item_effect_color = (50, 255, 50)  # 緑
            elif item_effect == 'slow':
                self.item_effect_color = (255, 255, 0)  # 黄
        
        # 色の遷移
        if self.item_effect_timer > 0:
            # アイテム効果中は一時的に色を変化
            effect_factor = self.item_effect_timer / 30.0
            if self.item_effect_color:
                r = int(self.target_color[0] * (1 - effect_factor * 0.3) + self.item_effect_color[0] * effect_factor * 0.3)
                g = int(self.target_color[1] * (1 - effect_factor * 0.3) + self.item_effect_color[1] * effect_factor * 0.3)
                b = int(self.target_color[2] * (1 - effect_factor * 0.3) + self.item_effect_color[2] * effect_factor * 0.3)
                self.current_color = (r, g, b)
            self.item_effect_timer -= 1
        else:
            # 通常時はスムーズに色を遷移
            r = int(self.current_color[0] + (self.target_color[0] - self.current_color[0]) * self.color_transition_speed)
            g = int(self.current_color[1] + (self.target_color[1] - self.current_color[1]) * self.color_transition_speed)
            b = int(self.current_color[2] + (self.target_color[2] - self.current_color[2]) * self.color_transition_speed)
            self.current_color = (r, g, b)
        
        # 星の移動（速度に応じて加速）
        speed_factor = obstacle_speed / INITIAL_OBSTACLE_SPEED
        for i, (x, y, size, brightness) in enumerate(self.stars):
            # 右から左へ移動（障害物と同じ方向）
            new_x = x - 0.3 * speed_factor
            if new_x < -10:
                new_x = SCREEN_WIDTH + 10
                y = random.uniform(0, SCREEN_HEIGHT)
            self.stars[i] = (new_x, y, size, brightness)
        
        # 星雲パーティクルの移動
        for i, (x, y, color, alpha) in enumerate(self.nebula_particles):
            new_x = x - 0.15 * speed_factor  # 星よりゆっくり
            if new_x < -50:
                new_x = SCREEN_WIDTH + 50
                y = random.uniform(0, SCREEN_HEIGHT)
                alpha = random.uniform(10, 40)
            self.nebula_particles[i] = (new_x, y, color, alpha)
    
    def draw_radial_gradient_with_noise(self, screen, center_x, center_y, colors, radius):
        """ノイズテクスチャ付き放射状グラデーション"""
        step = 5  # パフォーマンスのため5ピクセルごと（3→5に変更）
        for i in range(0, radius, step):
            ratio = i / radius
            # 複数色のグラデーション
            if ratio < 0.5:
                local_ratio = ratio / 0.5
                r = int(colors[0][0] * (1 - local_ratio) + colors[1][0] * local_ratio)
                g = int(colors[0][1] * (1 - local_ratio) + colors[1][1] * local_ratio)
                b = int(colors[0][2] * (1 - local_ratio) + colors[1][2] * local_ratio)
            else:
                local_ratio = (ratio - 0.5) / 0.5
                r = int(colors[1][0] * (1 - local_ratio) + self.current_color[0] * local_ratio)
                g = int(colors[1][1] * (1 - local_ratio) + self.current_color[1] * local_ratio)
                b = int(colors[1][2] * (1 - local_ratio) + self.current_color[2] * local_ratio)
            
            # ノイズを追加（位置ベースで固定シード）
            noise_seed = int(center_x + center_y + i + self.time * 0.1) % 7 - 3
            r = max(0, min(255, r + noise_seed))
            g = max(0, min(255, g + noise_seed))
            b = max(0, min(255, b + noise_seed))
            
            color = (r, g, b)
            pygame.draw.circle(screen, color, (int(center_x), int(center_y)), radius - i)
    
    def draw(self, screen):
        """ゲーム画面背景を描画"""
        # ベース背景（動的な色）
        screen.fill(self.current_color)
        
        # 地球の画像を描画（背景レイヤーの一番下、星雲や星よりも後ろ）
        if self.earth_image:
            # 地球の位置（右下、見切れるように配置）
            # 右端と下端にピッタリ合わせる（余白なし）
            earth_x = SCREEN_WIDTH - self.earth_image.get_width()
            earth_y = SCREEN_HEIGHT - self.earth_image.get_height()
            screen.blit(self.earth_image, (earth_x, earth_y))
        
        # 星雲パーティクルを描画
        for x, y, color, alpha in self.nebula_particles:
            nebula_surf = pygame.Surface((100, 100), pygame.SRCALPHA)
            nebula_color = (*color, int(alpha))
            pygame.draw.circle(nebula_surf, nebula_color, (50, 50), 50)
            screen.blit(nebula_surf, (int(x - 50), int(y - 50)))
        
        # 星を描画
        for x, y, size, brightness in self.stars:
            star_color = (int(255 * brightness), int(255 * brightness), int(255 * brightness))
            pygame.draw.circle(screen, star_color, (int(x), int(y)), int(size))

# エフェクトクラス（演出用、改良版）
class Effect:
    def __init__(self, text, x, y, duration=60, color=YELLOW, scale_effect=True, center=False):
        self.text = text
        self.x = x
        self.y = y
        self.duration = duration
        self.timer = 0
        self.active = True
        self.color = color
        self.scale_effect = scale_effect
        self.center = center
        self.rotation = 0
        
    def update(self):
        self.timer += 1
        if self.timer >= self.duration:
            self.active = False
        self.y -= 2  # 上に移動
        self.rotation += 2  # 回転効果
        
    def draw(self, screen):
        if self.active:
            # 派手な演出
            progress = self.timer / self.duration
            alpha = int(255 * (1 - progress))
            
            if self.scale_effect:
                size = int(60 + math.sin(progress * math.pi) * 20)
            else:
                size = 60 + int(self.timer * 0.5)
            
            lines = self.text.splitlines()
            y = self.y - (len(lines) - 1) * size // 2 if self.center else self.y
            for line in lines:
                TextRenderer.draw_effect(screen, line, self.x, y, size=size, color=self.color, center=self.center)
                y += size

class AnimeBurst:
    def __init__(self, effect_type, x, y, color=YELLOW, duration=60):
        self.effect_type = effect_type
        self.x = x
        self.y = y
        self.color = color
        self.duration = duration
        self.timer = 0
        self.active = True
        self.ray_angles = [random.uniform(0, math.pi * 2) for _ in range(28)]
        
    def update(self):
        self.timer += 1
        if self.timer >= self.duration:
            self.active = False
    
    def draw(self, screen):
        if not self.active:
            return
        
        progress = self.timer / self.duration
        alpha = max(0, int(210 * (1 - progress)))
        
        if self.effect_type == "start":
            self._draw_start_cut(screen, progress, alpha)
        elif self.effect_type == "item":
            self._draw_item_burst(screen, progress, alpha)
        elif self.effect_type == "impact":
            self._draw_impact_cut(screen, progress, alpha)
    
    def _draw_speed_lines(self, screen, center_x, center_y, alpha, reverse=False):
        line_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        for angle in self.ray_angles:
            length = random.randint(180, 420)
            inner = 80 + int(self.timer * 4)
            if reverse:
                sx = center_x + math.cos(angle) * (inner + length)
                sy = center_y + math.sin(angle) * (inner + length)
                ex = center_x + math.cos(angle) * inner
                ey = center_y + math.sin(angle) * inner
            else:
                sx = center_x + math.cos(angle) * inner
                sy = center_y + math.sin(angle) * inner
                ex = center_x + math.cos(angle) * (inner + length)
                ey = center_y + math.sin(angle) * (inner + length)
            pygame.draw.line(line_surf, (*self.color[:3], max(0, alpha // 2)), (sx, sy), (ex, ey), 3)
        screen.blit(line_surf, (0, 0))
    
    def _draw_start_cut(self, screen, progress, alpha):
        sweep_x = int(SCREEN_WIDTH * min(1, progress * 1.4))
        cut_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        pygame.draw.polygon(cut_surf, (56, 189, 248, alpha // 2), [
            (0, 0), (sweep_x, 0), (max(0, sweep_x - 180), SCREEN_HEIGHT), (0, SCREEN_HEIGHT)
        ])
        pygame.draw.line(cut_surf, (255, 255, 255, alpha), (sweep_x, 0), (max(0, sweep_x - 180), SCREEN_HEIGHT), 5)
        screen.blit(cut_surf, (0, 0))
        self._draw_speed_lines(screen, self.x, self.y, alpha)
    
    def _draw_item_burst(self, screen, progress, alpha):
        radius = int(22 + progress * 150)
        ring_surf = pygame.Surface((radius * 2 + 12, radius * 2 + 12), pygame.SRCALPHA)
        pygame.draw.circle(ring_surf, (*self.color[:3], alpha), (radius + 6, radius + 6), radius, 5)
        pygame.draw.circle(ring_surf, (255, 255, 255, alpha), (radius + 6, radius + 6), max(4, radius // 3), 2)
        screen.blit(ring_surf, (int(self.x - radius - 6), int(self.y - radius - 6)))
        for i in range(10):
            angle = i * math.pi * 2 / 10 + self.timer * 0.18
            sx = self.x + math.cos(angle) * (radius * 0.45)
            sy = self.y + math.sin(angle) * (radius * 0.45)
            ex = self.x + math.cos(angle) * radius
            ey = self.y + math.sin(angle) * radius
            pygame.draw.line(screen, self.color, (sx, sy), (ex, ey), 2)
    
    def _draw_impact_cut(self, screen, progress, alpha):
        impact_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        impact_surf.fill((248, 113, 113, alpha // 3))
        screen.blit(impact_surf, (0, 0))
        self._draw_speed_lines(screen, self.x, self.y, alpha, reverse=True)
        radius = int(40 + progress * 360)
        pygame.draw.circle(screen, (255, 255, 255), (int(self.x), int(self.y)), max(2, 14 - int(progress * 12)))
        pygame.draw.circle(screen, (248, 113, 113), (int(self.x), int(self.y)), radius, 6)
    

class PodExplosion:
    def __init__(self, x, y, duration=90):
        self.x = x
        self.y = y
        self.duration = duration
        self.timer = 0
        self.active = True
        self.fragments = []
        self.smoke = []
        palette = [
            (248, 113, 113),
            (251, 191, 36),
            (249, 115, 22),
            (226, 232, 240),
            (100, 116, 139),
        ]
        for i in range(24):
            angle = (math.pi * 2 * i / 24) + random.uniform(-0.18, 0.18)
            speed = random.uniform(4.0, 11.5)
            self.fragments.append({
                "angle": angle,
                "speed": speed,
                "size": random.randint(4, 11),
                "spin": random.uniform(-0.22, 0.22),
                "color": random.choice(palette),
                "delay": random.randint(0, 8),
            })
        for _ in range(16):
            self.smoke.append({
                "angle": random.uniform(0, math.pi * 2),
                "speed": random.uniform(1.1, 3.8),
                "size": random.randint(14, 34),
                "delay": random.randint(8, 24),
            })

    def update(self):
        self.timer += 1
        if self.timer >= self.duration:
            self.active = False

    def draw(self, screen):
        if not self.active:
            return

        progress = self.timer / self.duration
        burst_alpha = max(0, int(255 * (1 - progress)))
        core_radius = int(16 + math.sin(min(1, progress * 2.4) * math.pi) * 58)
        glow_radius = int(52 + progress * 130)

        glow = pygame.Surface((glow_radius * 2 + 8, glow_radius * 2 + 8), pygame.SRCALPHA)
        pygame.draw.circle(glow, (248, 113, 113, max(0, burst_alpha // 5)), (glow_radius + 4, glow_radius + 4), glow_radius)
        pygame.draw.circle(glow, (251, 191, 36, max(0, burst_alpha // 3)), (glow_radius + 4, glow_radius + 4), max(4, core_radius))
        pygame.draw.circle(glow, (255, 255, 255, max(0, burst_alpha // 2)), (glow_radius + 4, glow_radius + 4), max(2, core_radius // 3))
        screen.blit(glow, (int(self.x - glow_radius - 4), int(self.y - glow_radius - 4)))

        ring_radius = int(28 + progress * 240)
        ring_alpha = max(0, int(190 * (1 - progress)))
        if ring_alpha > 0:
            ring = pygame.Surface((ring_radius * 2 + 10, ring_radius * 2 + 10), pygame.SRCALPHA)
            pygame.draw.circle(ring, (255, 255, 255, ring_alpha), (ring_radius + 5, ring_radius + 5), ring_radius, 4)
            pygame.draw.circle(ring, (248, 113, 113, ring_alpha // 2), (ring_radius + 5, ring_radius + 5), max(4, ring_radius - 10), 3)
            screen.blit(ring, (int(self.x - ring_radius - 5), int(self.y - ring_radius - 5)))

        for puff in self.smoke:
            age = self.timer - puff["delay"]
            if age <= 0:
                continue
            puff_progress = min(1, age / max(1, self.duration - puff["delay"]))
            px = self.x + math.cos(puff["angle"]) * puff["speed"] * age
            py = self.y + math.sin(puff["angle"]) * puff["speed"] * age - puff_progress * 18
            radius = int(puff["size"] * (0.8 + puff_progress * 1.8))
            alpha = max(0, int(120 * (1 - puff_progress)))
            smoke_surf = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(smoke_surf, (71, 85, 105, alpha), (radius + 2, radius + 2), radius)
            screen.blit(smoke_surf, (int(px - radius - 2), int(py - radius - 2)))

        for fragment in self.fragments:
            age = self.timer - fragment["delay"]
            if age <= 0:
                continue
            frag_progress = min(1, age / max(1, self.duration - fragment["delay"]))
            distance = fragment["speed"] * age
            px = self.x + math.cos(fragment["angle"]) * distance
            py = self.y + math.sin(fragment["angle"]) * distance + frag_progress * 42
            size = fragment["size"]
            alpha = max(0, int(240 * (1 - frag_progress)))
            color = (*fragment["color"], alpha)
            tail_x = self.x + math.cos(fragment["angle"]) * max(0, distance - 24)
            tail_y = self.y + math.sin(fragment["angle"]) * max(0, distance - 24)
            pygame.draw.line(screen, (*fragment["color"], max(0, alpha // 2)), (tail_x, tail_y), (px, py), max(2, size // 2))
            points = []
            rotation = fragment["angle"] + fragment["spin"] * age
            for i in range(4):
                corner_angle = rotation + math.pi / 2 * i + math.pi / 4
                points.append((px + math.cos(corner_angle) * size, py + math.sin(corner_angle) * size))
            frag_surf = pygame.Surface((size * 4, size * 4), pygame.SRCALPHA)
            local_points = [(p[0] - px + size * 2, p[1] - py + size * 2) for p in points]
            pygame.draw.polygon(frag_surf, color, local_points)
            pygame.draw.polygon(frag_surf, (255, 255, 255, max(0, alpha // 2)), local_points, 1)
            screen.blit(frag_surf, (int(px - size * 2), int(py - size * 2)))


class SoundManager:
    def __init__(self):
        self.enabled = pygame.mixer.get_init() is not None
        self.sounds = {}
        self.current_bgm = None
        if not self.enabled:
            return
        
        self.sound_paths = {
            'button_hover': resource_path('sounds', 'button_hover.wav'),
            'button_press': resource_path('sounds', 'button_press.wav'),
            'item_get': resource_path('sounds', 'item_get.wav'),
            'speed_up': resource_path('sounds', 'speed_up.wav'),
            'rewind': resource_path('sounds', 'rewind.wav'),
            'obstacle_hit': resource_path('sounds', 'obstacle_hit.wav'),
            'high_score': resource_path('sounds', 'high_score.wav'),
        }
        self.bgm_paths = {
            GameState.START: resource_path('sounds', 'title_bgm.wav'),
            'game_intro': resource_path('sounds', 'game_bgm_intro.wav'),
            'game_climax': resource_path('sounds', 'game_bgm.wav'),
            GameState.RESULT: resource_path('sounds', 'result_bgm.wav'),
        }
        
        for name, path in self.sound_paths.items():
            try:
                sound = pygame.mixer.Sound(path)
                sound.set_volume(0.65)
                self.sounds[name] = sound
            except (pygame.error, FileNotFoundError, OSError):
                pass
    
    def play(self, name, *, offset_ms=0):
        if not self.enabled:
            return
        sound = self.sounds.get(name)
        if not sound:
            return
        if offset_ms <= 0:
            sound.play()
            return

        # フレーム落ちで再生が遅れた分を、ミキサーのサンプル単位で飛ばす。
        rate, bits, channels = pygame.mixer.get_init()
        frame_bytes = channels * (abs(bits) // 8)
        start = (rate * offset_ms // 1000) * frame_bytes
        remaining = sound.get_raw()[start:]
        if remaining:
            clip = pygame.mixer.Sound(buffer=remaining)
            clip.set_volume(sound.get_volume())
            clip.play(fade_ms=5)
    
    def update_bgm(self, state, score=0):
        if not self.enabled:
            return
        bgm_state = GameState.PLAYING if state == GameState.PAUSED else state
        if bgm_state == GameState.PLAYING:
            path = self.bgm_paths['game_climax'] if score >= 2000 else self.bgm_paths['game_intro']
        else:
            path = self.bgm_paths.get(bgm_state)
        if not path or path == self.current_bgm:
            return
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(0.38)
            pygame.mixer.music.play(-1)
            self.current_bgm = path
        except (pygame.error, FileNotFoundError, OSError):
            self.current_bgm = None

# ゲームクラス
class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("yokero")
        self.button_surface_cache = {}
        self.window_surface_cache = {}
        
        # ウィンドウのファビコンを設定
        try:
            icon_image = pygame.image.load(resource_path("images", "pod.png")).convert_alpha()
            original_width = icon_image.get_width()
            original_height = icon_image.get_height()
            aspect_ratio = original_width / original_height
            
            # 全体が収まるギリギリまで拡大（256x256を最大サイズとして、アスペクト比を保つ）
            max_size = 256
            if aspect_ratio >= 1:
                # 横長の場合：幅を最大サイズに
                icon_width = max_size
                icon_height = int(max_size / aspect_ratio)
            else:
                # 縦長の場合：高さを最大サイズに
                icon_height = max_size
                icon_width = int(max_size * aspect_ratio)
            
            icon_image = pygame.transform.scale(icon_image, (icon_width, icon_height))
            pygame.display.set_icon(icon_image)
        except (pygame.error, FileNotFoundError, OSError):
            # アイコンが見つからない場合はスキップ
            pass
        
        self.clock = pygame.time.Clock()
        self.state = GameState.START
        self.sound_manager = SoundManager()
        self.button_sound_states = {}
        self.score_manager = ScoreManager()
        
        # キー状態を保持
        self.keys = {
            pygame.K_UP: False,
            pygame.K_DOWN: False
        }
        
        # 背景Surfaceをキャッシュ（パフォーマンス向上）- 使用しない（GameBackgroundを使用）
        self.bg_surface = None
        # self._create_bg_surface()  # GameBackgroundを使用するため無効化
        
        # タイトル画面専用の背景
        self.title_background = TitleBackground()
        
        # ゲーム画面専用の背景
        self.game_background = GameBackground()
        
        # 遷移アニメーション
        self.is_transitioning = False
        self.transition_duration = 0
        self.transition_alpha = 0
        self.transition_max_duration = 50  # シャッター演出を見せるため少し長めにする
        
        # タイトル画面のウインドウ表示状態
        self.show_window = None  # None, 'scores', 'instructions'
        
        # キーボード操作用の選択インデックス
        self.start_screen_selection = 0  # タイトル画面の選択（0-3）
        self.paused_screen_selection = 0  # 一時停止画面の選択（0-1）
        self.reset_game()
        self.sound_manager.update_bgm(self.state, self.score)
    
    def _create_bg_surface(self):
        """背景Surfaceを作成（一度だけ）"""
        self.bg_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        for i in range(SCREEN_HEIGHT):
            ratio = i / SCREEN_HEIGHT
            r = int(BG_DARK[0] * (1 - ratio) + BG_DARKEST[0] * ratio)
            g = int(BG_DARK[1] * (1 - ratio) + BG_DARKEST[1] * ratio)
            b = int(BG_DARK[2] * (1 - ratio) + BG_DARKEST[2] * ratio)
            pygame.draw.line(self.bg_surface, (r, g, b), (0, i), (SCREEN_WIDTH, i))
        
    def handle_start_screen(self, event):
        # 遷移アニメーション中は処理をスキップ
        if self.is_transitioning:
            return True
        
        # ウインドウが開いている場合の処理
        if self.show_window:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.show_window = None
                    self.sound_manager.play('button_press')
                    return True
                elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                    # エンターキーまたはスペースキーで閉じる
                    self.show_window = None
                    self.sound_manager.play('button_press')
                    return True
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_x, mouse_y = pygame.mouse.get_pos()
                window_width = int(600)
                window_height = int(600)
                window_x = (SCREEN_WIDTH - window_width) // 2
                window_y = (SCREEN_HEIGHT - window_height) // 2
                close_button_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, window_y + window_height - 70, 200, 45)
                # 閉じるボタンをクリックした場合
                if close_button_rect.collidepoint(mouse_x, mouse_y):
                    self.show_window = None
                    self.sound_manager.play('button_press')
                    return True
                # ウインドウ外をクリックしたら閉じる
                elif not (window_x <= mouse_x <= window_x + window_width and window_y <= mouse_y <= window_y + window_height):
                    self.show_window = None
                    self.sound_manager.play('button_press')
                    return True
            return True
        
        # キーボード操作
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                # 上キーで選択を上に移動
                self.start_screen_selection = (self.start_screen_selection - 1) % 4
            elif event.key == pygame.K_DOWN:
                # 下キーで選択を下に移動
                self.start_screen_selection = (self.start_screen_selection + 1) % 4
            elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                # エンターキーまたはスペースキーで決定
                self.sound_manager.play('button_press')
                if self.start_screen_selection == 0:
                    # ゲームスタート
                    self.title_background.start_escape_sequence()
                    self.is_transitioning = True
                    self.transition_duration = 0
                    self.transition_alpha = 0
                elif self.start_screen_selection == 1:
                    # スコア
                    self.show_window = 'scores'
                elif self.start_screen_selection == 2:
                    # 説明
                    self.show_window = 'instructions'
                elif self.start_screen_selection == 3:
                    # 終了
                    return False
        
        # マウス操作
        if event.type == pygame.MOUSEBUTTONDOWN:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            
            # ゲームスタートボタン
            if 450 <= mouse_x <= 750 and 280 <= mouse_y <= 330:
                # 遷移アニメーションを開始
                self.sound_manager.play('button_press')
                self.title_background.start_escape_sequence()
                self.is_transitioning = True
                self.transition_duration = 0
                self.transition_alpha = 0
                self.start_screen_selection = 0
                
            # スコアボタン
            elif 450 <= mouse_x <= 750 and 360 <= mouse_y <= 410:
                self.sound_manager.play('button_press')
                self.show_window = 'scores'
                self.start_screen_selection = 1
                
            # 説明ボタン
            elif 450 <= mouse_x <= 750 and 440 <= mouse_y <= 490:
                self.sound_manager.play('button_press')
                self.show_window = 'instructions'
                self.start_screen_selection = 2
                
            # 終了ボタン
            elif 450 <= mouse_x <= 750 and 520 <= mouse_y <= 570:
                self.sound_manager.play('button_press')
                return False
                
        return True
        
    def launch_player(self):
        """再挑戦では巻き戻しに通常の出発演出を重ねない。"""
        self.game_started = True
        if self.wind_effect.rewinding:
            return
        self.effects.append(Effect("Go!!!", SCREEN_WIDTH // 2 - 90, SCREEN_HEIGHT // 3 - 30, 90, color=YELLOW))
        self.anime_bursts.append(AnimeBurst("start", SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, (56, 189, 248), duration=44))
        self.particle_system.add_explosion(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, YELLOW, count=50, speed=10)
        self.wind_effect.start(duration=70, density=1.4)

    def handle_playing_screen(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE and not self.game_started and not self.game_over_effect_timer:
                self.launch_player()
            elif event.key == pygame.K_ESCAPE and self.game_started:
                self.state = GameState.PAUSED
            # キー状態を更新
            if event.key in self.keys:
                self.keys[event.key] = True
        elif event.type == pygame.KEYUP:
            if event.key in self.keys:
                self.keys[event.key] = False
                
    def handle_paused_screen(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.state = GameState.PLAYING
            elif event.key == pygame.K_UP:
                # 上キーで選択を上に移動
                self.paused_screen_selection = (self.paused_screen_selection - 1) % 2
            elif event.key == pygame.K_DOWN:
                # 下キーで選択を下に移動
                self.paused_screen_selection = (self.paused_screen_selection + 1) % 2
            elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                # エンターキーまたはスペースキーで決定
                self.sound_manager.play('button_press')
                if self.paused_screen_selection == 0:
                    # 再開
                    self.state = GameState.PLAYING
                elif self.paused_screen_selection == 1:
                    # ゲーム終了
                    self.state = GameState.START
                    self.reset_game()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            
            box_width, box_height = 400, 250
            box_x = (SCREEN_WIDTH - box_width) // 2
            box_y = (SCREEN_HEIGHT - box_height) // 2
            
            # 再開ボタン
            if box_x + 50 <= mouse_x <= box_x + box_width - 50 and box_y + 120 <= mouse_y <= box_y + 165:
                self.sound_manager.play('button_press')
                self.state = GameState.PLAYING
                self.paused_screen_selection = 0
                
            # ゲーム終了ボタン
            elif box_x + 50 <= mouse_x <= box_x + box_width - 50 and box_y + 180 <= mouse_y <= box_y + 225:
                self.sound_manager.play('button_press')
                self.state = GameState.START
                self.reset_game()
                self.paused_screen_selection = 1
                
    def reset_game(self, *, wind_effect=None):
        """初回プレイもリトライも同じ条件から始める。"""
        self.player = Player()
        self.obstacles: List[Obstacle] = []
        self.items: List[Item] = []
        self.effects: List[Effect] = []
        self.anime_bursts: List[AnimeBurst] = []
        self.pod_explosions: List[PodExplosion] = []
        self.particle_system = ParticleSystem()
        self.screen_shake = ScreenShake()
        self.wind_effect = wind_effect if wind_effect is not None else WindEffect()
        self.flash_alpha = 0
        self.game_over_effect_timer = 0
        self.result_started_ms = 0
        self.rewind_sound_pending = False
        self.score = 0
        self.score_timer = 0
        self.game_started = False
        self.game_time = 0
        self.hard_mode_started_at = None
        self.last_item_spawn = 0
        self.item_spawn_interval = 5 * FPS
        self.obstacle_speed = INITIAL_OBSTACLE_SPEED
        self.obstacle_spawn_count = 1
        self.item_effects = {
            name: {'active': False, 'timer': 0, 'duration': 10 * FPS}
            for name in ('speed', 'shrink', 'obstacle_shrink', 'slow')
        }
        self.title_background.reset_escape_sequence()
            
    def spawn_obstacle(self):
        """障害物を生成（複数生成可能、バリエーションあり、必ず隙間を確保）"""
        # 通常サイズのプレイヤー1.3人分の隙間を確保
        required_gap = int(self.player.base_height * 1.3)
        
        obstacle_types = [
            # タイプ1: 縦長の長方形（従来型）
            {'width': 40, 'height_range': (80, 200)},
            # タイプ2: 正方形
            {'width': 60, 'height_range': (60, 60)},
            # タイプ3: 横長の長方形
            {'width': 80, 'height_range': (40, 60)},
            # タイプ4: 細長い縦長
            {'width': 30, 'height_range': (100, 180)},
            # タイプ5: 中サイズの正方形
            {'width': 50, 'height_range': (50, 50)},
        ]
        
        # 現在の障害物の位置を取得（同じX座標付近の障害物を考慮）
        current_obstacles = [obs for obs in self.obstacles if obs.x > SCREEN_WIDTH - 100]
        
        for _ in range(self.obstacle_spawn_count):
            # ランダムにタイプを選択
            obstacle_type = random.choice(obstacle_types)
            width = obstacle_type['width']
            min_height, max_height = obstacle_type['height_range']
            height = random.randint(min_height, max_height)
            
            # 隙間を確保しながら障害物を配置
            y = self._find_valid_position(height, required_gap, current_obstacles)
            
            obstacle = Obstacle(SCREEN_WIDTH, y, width, height, self.obstacle_speed)
            self.obstacles.append(obstacle)
            current_obstacles.append(obstacle)
    
    def _find_valid_position(self, obstacle_height, required_gap, existing_obstacles):
        """隙間を確保できる位置を見つける"""
        max_attempts = 50  # 最大試行回数
        
        for attempt in range(max_attempts):
            # ランダムな位置を試す
            y = random.randint(0, SCREEN_HEIGHT - obstacle_height)
            obstacle_top = y
            obstacle_bottom = y + obstacle_height
            
            # 既存の障害物との重複をチェック
            overlaps = False
            for existing in existing_obstacles:
                existing_top = existing.y
                existing_bottom = existing.y + existing.height
                
                # 障害物が重なっているかチェック
                if not (obstacle_bottom < existing_top or obstacle_top > existing_bottom):
                    overlaps = True
                    break
            
            if not overlaps:
                # 隙間が確保できているかチェック
                # 画面全体をスキャンして、required_gap以上の隙間があるか確認
                if self._has_sufficient_gap(obstacle_top, obstacle_bottom, required_gap, existing_obstacles):
                    return y
        
        # ランダム配置で見つからない場合、隙間を確保できる位置を探す
        return self._find_gap_position(obstacle_height, required_gap, existing_obstacles)
    
    def _has_sufficient_gap(self, obstacle_top, obstacle_bottom, required_gap, existing_obstacles):
        """指定された障害物を配置しても、required_gap以上の隙間が残るかチェック"""
        # すべての障害物（既存 + 新しい）の位置を取得
        all_obstacles = existing_obstacles.copy()
        all_obstacles.append(type('obj', (object,), {'y': obstacle_top, 'height': obstacle_bottom - obstacle_top})())
        
        # 画面を縦方向にスキャンして隙間を探す
        covered_ranges = []
        for obs in all_obstacles:
            covered_ranges.append((obs.y, obs.y + obs.height))
        
        # 隙間を見つける
        covered_ranges.sort(key=lambda x: x[0])
        
        # 画面の上端から最初の障害物までの隙間
        if covered_ranges:
            first_gap = covered_ranges[0][0]
            if first_gap >= required_gap:
                return True
        
        # 障害物間の隙間
        for i in range(len(covered_ranges) - 1):
            gap = covered_ranges[i + 1][0] - covered_ranges[i][1]
            if gap >= required_gap:
                return True
        
        # 最後の障害物から画面の下端までの隙間
        if covered_ranges:
            last_gap = SCREEN_HEIGHT - covered_ranges[-1][1]
            if last_gap >= required_gap:
                return True
        else:
            # 障害物がない場合、画面全体が隙間
            if SCREEN_HEIGHT >= required_gap:
                return True
        
        return False
    
    def _find_gap_position(self, obstacle_height, required_gap, existing_obstacles):
        """隙間を確保できる位置を積極的に探す"""
        # 既存の障害物の位置を取得してソート
        covered_ranges = []
        for obs in existing_obstacles:
            covered_ranges.append((obs.y, obs.y + obs.height))
        covered_ranges.sort(key=lambda x: x[0])
        
        # 画面の上端から最初の障害物までの隙間をチェック
        if not covered_ranges or covered_ranges[0][0] >= required_gap + obstacle_height:
            # 上端に配置できる
            return 0
        
        # 障害物間の隙間をチェック
        for i in range(len(covered_ranges) - 1):
            gap_start = covered_ranges[i][1]
            gap_end = covered_ranges[i + 1][0]
            gap_size = gap_end - gap_start
            
            if gap_size >= required_gap + obstacle_height:
                # この隙間に配置できる
                return gap_start
        
        # 最後の障害物から画面の下端までの隙間をチェック
        if covered_ranges:
            gap_start = covered_ranges[-1][1]
            gap_end = SCREEN_HEIGHT
            gap_size = gap_end - gap_start
            
            if gap_size >= required_gap + obstacle_height:
                # この隙間に配置できる
                return gap_start
        
        # どうしても見つからない場合、画面の中央付近に配置（最後の手段）
        return max(0, SCREEN_HEIGHT // 2 - obstacle_height // 2)
    
    @property
    def hard_mode(self):
        return self.hard_mode_started_at is not None

    @property
    def difficulty_time(self):
        """星を取った瞬間を6回目の加速とし、実際のプレイ時間と区別する。"""
        if self.hard_mode:
            return HARD_MODE_LEVEL * SPEED_UP_INTERVAL + (self.game_time - self.hard_mode_started_at)
        return self.game_time

    def _update_obstacle_spawns(self):
        elapsed = self.difficulty_time
        if elapsed <= OPENING_SECONDS * FPS:
            if elapsed == 1:
                # 再挑戦時は中央の星と重ならず、取得後の加速にも対応できる間隔を取る。
                player = self.player.get_rect()
                lead_seconds = 4 if any(isinstance(item, HardModeStar) for item in self.items) else 3
                x = player.right + lead_seconds * FPS * self.obstacle_speed
                height = random.randint(80, 120)
                y = player.centery - height // 2 + random.randint(-20, 20)
                self.obstacles.append(Obstacle(x, y, 40, height, self.obstacle_speed))
            # 後続は右端から1個ずつ。序盤は抽選による長い空白や同時出現を避ける。
            if (elapsed - 1) % OPENING_SPAWN_INTERVAL == 0:
                self.spawn_random_obstacle()
            return

        if random.random() < self.get_spawn_probability(elapsed):
            weights = self.get_spawn_count_weights(elapsed)
            for _ in range(random.choices([0, 1, 2], weights=weights)[0]):
                self.spawn_random_obstacle()

    def get_spawn_probability(self, game_time):
        """序盤終了後のランダム生成確率を求める。"""
        game_seconds = game_time / FPS
        
        # 段階定義: (開始時間, 終了時間, 開始確率, 終了確率)
        stages = [
            (0, OPENING_SECONDS, 0.0, 0.0),
            (OPENING_SECONDS, 40, 0.008, 0.01),
            (40, 70, 0.016, 0.02),    
            (70, 90, 0.025, 0.03),   
            (90, 120, 0.05, 0.055),  
        ]
        
        # 該当する段階を見つけて線形補間
        for start_time, end_time, start_prob, end_prob in stages:
            if start_time <= game_seconds < end_time:
                progress = (game_seconds - start_time) / (end_time - start_time)
                return start_prob + (end_prob - start_prob) * progress
        
        # ハードでは通常の上限から、加速ごとに抽選確率を1ポイントずつ上げる。
        if self.hard_mode:
            extra_levels = game_time // SPEED_UP_INTERVAL - HARD_MODE_LEVEL
            return min(0.15, 0.10 + 0.01 * extra_levels)
        return 0.1
    
    def get_spawn_count_weights(self, game_time):
        """時間経過とともに生成個数の重みを変化させる"""
        # ゲーム時間（フレーム）を秒に変換
        game_seconds = game_time / FPS
        
        # 時間経過とともに、0個の確率を下げ、2個の確率を上げる
        if game_seconds < 60:
            # 0-60秒: 0個(30%), 1個(60%), 2個(10%)
            return [30, 60, 10]
        elif game_seconds < 120:
            # 60-120秒: 0個(20%), 1個(60%), 2個(20%)
            # 線形補間
            progress = (game_seconds - 60) / 60.0
            weight_0 = int(30 - 10 * progress)
            weight_2 = int(10 + 10 * progress)
            return [weight_0, 60, weight_2]
        else:
            # 120秒以降: 0個(10%), 1個(60%), 2個(30%)
            return [10, 60, 30]
    
    def spawn_random_obstacle(self):
        """完全無秩序ランダム出現モード用：1個ずつランダムに生成"""
        obstacle_types = [
            # タイプ1: 縦長の長方形（従来型）
            {'width': 40, 'height_range': (80, 200)},
            # タイプ2: 正方形
            {'width': 60, 'height_range': (60, 60)},
            # タイプ3: 横長の長方形
            {'width': 80, 'height_range': (40, 60)},
            # タイプ4: 細長い縦長
            {'width': 30, 'height_range': (100, 180)},
            # タイプ5: 中サイズの正方形
            {'width': 50, 'height_range': (50, 50)},
        ]
        
        # ランダムにタイプを選択
        obstacle_type = random.choice(obstacle_types)
        width = obstacle_type['width']
        min_height, max_height = obstacle_type['height_range']
        height = random.randint(min_height, max_height)
        
        # 完全ランダムな位置に配置（隙間確保は最小限、画面内であればOK）
        y = random.randint(0, SCREEN_HEIGHT - height)
        
        obstacle = Obstacle(SCREEN_WIDTH, y, width, height, self.obstacle_speed)
        self.obstacles.append(obstacle)
        
    def spawn_item(self):
        item_types = ['speed', 'shrink', 'obstacle_shrink', 'slow']
        item_type = random.choice(item_types)
        y = random.randint(50, SCREEN_HEIGHT - 50)
        item = Item(SCREEN_WIDTH, y, item_type)
        self.items.append(item)

    def _speed_up(self, *, hard_start=False):
        level = self.difficulty_time // SPEED_UP_INTERVAL
        self.obstacle_speed = INITIAL_OBSTACLE_SPEED + 0.5 * level
        multiplier = 0.7 if self.item_effects['slow']['active'] else 1.0
        for obstacle in self.obstacles:
            obstacle.base_speed = self.obstacle_speed
            obstacle.apply_speed_reduction(multiplier)

        if hard_start:
            message = Effect("HARD MODE\nSTART", SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, 90, color=PURPLE, center=True)
        else:
            message = Effect("Speed UP!!!", SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2, 90)
        self.effects.append(message)
        self.sound_manager.play('speed_up')
        self.particle_system.add_explosion(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, YELLOW, count=30, speed=8)
        speed_factor = self.obstacle_speed / INITIAL_OBSTACLE_SPEED
        self.wind_effect.start(duration=120, density=min(2.0, speed_factor))
        
    def update_game(self):
        # ゲームオーバー演出中は更新を続ける
        if not self.game_started and self.game_over_effect_timer == 0:
            return
            
        # ゲームオーバー演出中でない場合のみ、通常のゲーム進行を更新
        if self.game_over_effect_timer == 0:
            self.game_time += 1
            self.score_timer += 1
            
            # 背景を更新（スコア、速度、アイテム効果を渡す）
            current_item_effect = None
            for effect_name, effect_data in self.item_effects.items():
                if effect_data['active'] and effect_data['timer'] < 15:  # 効果開始直後（15フレーム間）
                    current_item_effect = effect_name
                    break
            self.game_background.update(self.score, self.obstacle_speed, current_item_effect)
            
            # スコア加算（0.1秒ごと = 6フレームごと）
            if self.score_timer >= 6:
                self.score += HARD_MODE_SCORE_MULTIPLIER if self.hard_mode else 1
                self.score_timer = 0
                
            self._update_obstacle_spawns()

            # アイテムの生成（出現頻度を少し増やす）
            if self.game_time - self.last_item_spawn >= self.item_spawn_interval:
                if random.random() < 0.4:  # 40%の確率
                    self.spawn_item()
                self.last_item_spawn = self.game_time
                
            if self.difficulty_time % SPEED_UP_INTERVAL == 0:
                self._speed_up()
                
            # プレイヤーの更新（キー状態を使用）- ゲームオーバー演出中は停止
            keys_pressed = pygame.key.get_pressed()
            # キー状態を更新（毎フレーム最新の状態を取得）
            self.keys[pygame.K_UP] = keys_pressed[pygame.K_UP]
            self.keys[pygame.K_DOWN] = keys_pressed[pygame.K_DOWN]
            self.player.update(self.keys)
        
        # アイテム効果の更新
        for effect_name, effect_data in self.item_effects.items():
            if effect_data['active']:
                effect_data['timer'] += 1
                if effect_data['timer'] >= effect_data['duration']:
                    effect_data['active'] = False
                    effect_data['timer'] = 0
                    # 効果を解除
                    if effect_name == 'speed':
                        self.player.apply_speed_boost(1.0)
                    elif effect_name == 'shrink':
                        self.player.apply_size_reduction(1.0)
                    elif effect_name == 'obstacle_shrink':
                        for obstacle in self.obstacles:
                            obstacle.apply_size_reduction(1.0)
                    elif effect_name == 'slow':
                        for obstacle in self.obstacles:
                            obstacle.apply_speed_reduction(1.0)
                            
        # アイテム効果の適用
        if self.item_effects['speed']['active']:
            self.player.apply_speed_boost(1.5)
        if self.item_effects['shrink']['active']:
            self.player.apply_size_reduction(0.6)
        if self.item_effects['obstacle_shrink']['active']:
            for obstacle in self.obstacles:
                obstacle.apply_size_reduction(0.7)
        if self.item_effects['slow']['active']:
            for obstacle in self.obstacles:
                obstacle.apply_speed_reduction(0.7)
                
        # 障害物の更新（ゲームオーバー演出中は停止）
        if self.game_over_effect_timer == 0:
            for obstacle in self.obstacles[:]:
                obstacle.update()
                if obstacle.x + obstacle.width < 0:
                    self.obstacles.remove(obstacle)
                # 衝突判定
                if self.player.collides_with(obstacle):
                    # 衝突時の派手な演出を開始
                    player_rect = self.player.get_rect()
                    collision_x = player_rect.centerx
                    collision_y = player_rect.centery
                    self.pod_explosions.append(PodExplosion(collision_x, collision_y, duration=90))
                    self.particle_system.add_explosion(collision_x, collision_y, (248, 113, 113), count=92, speed=13)
                    self.particle_system.add_sparkle(collision_x, collision_y, (251, 191, 36), count=34)
                    self.anime_bursts.append(AnimeBurst("impact", collision_x, collision_y, (248, 113, 113), duration=74))
                    self.sound_manager.play('obstacle_hit')
                    self.screen_shake.shake(intensity=22, duration=72)  # 長めのシェイク
                    self.flash_alpha = 240  # 強いフラッシュ
                    self.game_over_effect_timer = 90  # 1.5秒（90フレーム）の演出時間
                    # ゲームを停止（プレイヤーと障害物の移動を停止）
                    self.game_started = False
                    return
                
        # アイテムの更新（ゲームオーバー演出中は停止）
        if self.game_over_effect_timer == 0:
            for item in self.items[:]:
                if not item.collected:
                    item.update()
                    if item.x + item.width < 0:
                        self.items.remove(item)
                    # 取得判定
                    elif item.touches(self.player):
                        item.collected = True
                        self.items.remove(item)
                        if item.type == 'hard_mode':
                            self.hard_mode_started_at = self.game_time
                            self._speed_up(hard_start=True)
                            continue

                        self.score += 100
                        # 効果を適用
                        self.item_effects[item.type]['active'] = True
                        self.item_effects[item.type]['timer'] = 0
                        
                        # 派手な演出
                        item_x = item.x + item.width // 2
                        item_y = item.y + item.height // 2
                        self.sound_manager.play('item_get')
                        self.particle_system.add_explosion(item_x, item_y, item.color, count=42, speed=9)
                        self.particle_system.add_sparkle(item_x, item_y, item.color, count=28)
                        self.anime_bursts.append(AnimeBurst("item", item_x, item_y, item.color, duration=44))
                        self.flash_alpha = 130  # フラッシュエフェクト
                        self.screen_shake.shake(intensity=4, duration=12)
                        
                        # スコア加算エフェクト
                        self.effects.append(Effect("+100", item_x, item_y, duration=40, color=item.color))
                        
        # エフェクトの更新
        for effect in self.effects[:]:
            effect.update()
            if not effect.active:
                self.effects.remove(effect)
        
        for burst in self.anime_bursts[:]:
            burst.update()
            if not burst.active:
                self.anime_bursts.remove(burst)

        for explosion in self.pod_explosions[:]:
            explosion.update()
            if not explosion.active:
                self.pod_explosions.remove(explosion)
        
        # パーティクルシステムの更新
        self.particle_system.update()
        
        # 画面シェイクの更新
        self.screen_shake.update()
        
        # 風エフェクトの更新
        self.wind_effect.update()
        
        # フラッシュエフェクトの減衰
        if self.flash_alpha > 0:
            self.flash_alpha = max(0, self.flash_alpha - 5)
        
        # ゲームオーバー演出の処理
        if self.game_over_effect_timer > 0:
            self.game_over_effect_timer -= 1
            # 演出が終わったらリザルト画面に移行
            if self.game_over_effect_timer <= 0:
                self.end_game()
                
    def end_game(self):
        is_new_high = self.score_manager.is_new_high_score(self.score)
        self.score_manager.save_score(self.score)
        if is_new_high:
            self.sound_manager.play('high_score')
        self.state = GameState.RESULT
        self.wind_effect.start_rewind()
        self.rewind_sound_pending = True
        self.result_started_ms = pygame.time.get_ticks()

    def update_result_screen(self):
        remaining_ms = RESULT_DURATION_MS - (pygame.time.get_ticks() - self.result_started_ms)
        # リザルトでは実時間に同期し、出発後はプレイと一緒に進める。
        self.wind_effect.sync_rewind(remaining_ms)
        if self.rewind_sound_pending and remaining_ms <= REWIND_HALF_MS:
            self.rewind_sound_pending = False
            self.sound_manager.play('rewind', offset_ms=REWIND_HALF_MS - max(0, remaining_ms))
        if remaining_ms <= 0:
            self.reset_game(wind_effect=self.wind_effect)
            self.state = GameState.PLAYING
            self.items.append(HardModeStar())
            self.launch_player()
        
    def draw_gradient_background(self):
        """グラデーション背景を描画（キャッシュを使用）"""
        if self.bg_surface:
            self.screen.blit(self.bg_surface, (0, 0))
        else:
            # フォールバック
            self.screen.fill(BG_DARK)
    
    def draw_gradient_rect(self, surface, rect, color1, color2, direction='vertical', radius=0):
        """グラデーション矩形を描画"""
        x, y, w, h = rect
        if radius > 0:
            # 角丸の場合は複数の線で描画
            for i in range(h):
                ratio = i / h if direction == 'vertical' else 0.5
                if direction == 'horizontal':
                    ratio = i / w
                r = int(color1[0] * (1 - ratio) + color2[0] * ratio)
                g = int(color1[1] * (1 - ratio) + color2[1] * ratio)
                b = int(color1[2] * (1 - ratio) + color2[2] * ratio)
                pygame.draw.line(surface, (r, g, b), (x, y + i), (x + w, y + i))
        else:
            # 通常の矩形
            for i in range(h):
                ratio = i / h if direction == 'vertical' else 0.5
                if direction == 'horizontal':
                    ratio = i / w
                r = int(color1[0] * (1 - ratio) + color2[0] * ratio)
                g = int(color1[1] * (1 - ratio) + color2[1] * ratio)
                b = int(color1[2] * (1 - ratio) + color2[2] * ratio)
                pygame.draw.line(surface, (r, g, b), (x, y + i), (x + w, y + i))
    
    def draw_rounded_rect(self, surface, rect, color, radius=10, border_width=0, border_color=None):
        """角丸矩形を描画（改善版）"""
        x, y, w, h = rect
        if radius <= 0:
            if border_width > 0 and border_color:
                pygame.draw.rect(surface, border_color, rect, border_width)
            else:
                pygame.draw.rect(surface, color, rect)
            return
        
        # 角丸矩形を描画
        # メインの矩形（角を除く）
        pygame.draw.rect(surface, color, (x + radius, y, w - radius * 2, h))
        pygame.draw.rect(surface, color, (x, y + radius, w, h - radius * 2))
        
        # 角の円
        if radius > 0:
            pygame.draw.circle(surface, color, (x + radius, y + radius), radius)
            pygame.draw.circle(surface, color, (x + w - radius, y + radius), radius)
            pygame.draw.circle(surface, color, (x + radius, y + h - radius), radius)
            pygame.draw.circle(surface, color, (x + w - radius, y + h - radius), radius)
        
        # ボーダー（角丸対応）
        if border_width > 0 and border_color:
            # 上下の線
            pygame.draw.line(surface, border_color, (x + radius, y), (x + w - radius, y), border_width)
            pygame.draw.line(surface, border_color, (x + radius, y + h), (x + w - radius, y + h), border_width)
            # 左右の線
            pygame.draw.line(surface, border_color, (x, y + radius), (x, y + h - radius), border_width)
            pygame.draw.line(surface, border_color, (x + w, y + radius), (x + w, y + h - radius), border_width)
            # 角の円弧（簡易版：円で表現）
            if radius > border_width:
                pygame.draw.arc(surface, border_color, (x, y, radius * 2, radius * 2), math.pi / 2, math.pi, border_width)
                pygame.draw.arc(surface, border_color, (x + w - radius * 2, y, radius * 2, radius * 2), 0, math.pi / 2, border_width)
                pygame.draw.arc(surface, border_color, (x, y + h - radius * 2, radius * 2, radius * 2), math.pi, 3 * math.pi / 2, border_width)
                pygame.draw.arc(surface, border_color, (x + w - radius * 2, y + h - radius * 2, radius * 2, radius * 2), 3 * math.pi / 2, 2 * math.pi, border_width)
    
    def draw_button(self, x, y, width, height, text, font, hover=False, clicked=False):
        """脱出ポッド端末風のボタンを描画（背景はキャッシュ）"""
        state = "clicked" if clicked else "hover" if hover else "normal"
        scale = 1.02 if hover else 1.0
        if clicked:
            scale = 0.985
        scaled_width = int(width * scale)
        scaled_height = int(height * scale)
        scaled_x = x + (width - scaled_width) // 2
        scaled_y = y + (height - scaled_height) // 2 + (2 if clicked else -1 if hover else 0)
        
        button_key = (x, y, width, height, text)
        previous_state = self.button_sound_states.get(button_key, (False, False))
        if hover and not previous_state[0]:
            self.sound_manager.play('button_hover')
        self.button_sound_states[button_key] = (hover, clicked)
        
        cache_key = (scaled_width, scaled_height, state)
        button_surf = self.button_surface_cache.get(cache_key)
        if button_surf is None:
            button_surf = pygame.Surface((scaled_width, scaled_height), pygame.SRCALPHA)
            cut = max(10, min(18, scaled_height // 3))
            body = [
                (cut, 0),
                (scaled_width - 1, 0),
                (scaled_width - 1, scaled_height - cut),
                (scaled_width - cut, scaled_height - 1),
                (0, scaled_height - 1),
                (0, cut),
            ]
            if state == "hover":
                top_color = (22, 57, 83, 238)
                bottom_color = (8, 18, 32, 242)
                border_color = (125, 211, 252)
                accent_color = (248, 113, 113)
                glow_alpha = 76
            elif state == "clicked":
                top_color = (14, 23, 38, 245)
                bottom_color = (5, 10, 20, 248)
                border_color = (248, 113, 113)
                accent_color = (251, 191, 36)
                glow_alpha = 45
            else:
                top_color = (16, 30, 48, 228)
                bottom_color = (5, 11, 23, 236)
                border_color = (94, 116, 142)
                accent_color = (56, 189, 248)
                glow_alpha = 32
            
            glow = pygame.Surface((scaled_width, scaled_height), pygame.SRCALPHA)
            pygame.draw.polygon(glow, (*border_color, glow_alpha), body)
            button_surf.blit(glow, (0, 0))
            
            body_surf = pygame.Surface((scaled_width, scaled_height), pygame.SRCALPHA)
            for py in range(scaled_height):
                ratio = py / max(1, scaled_height - 1)
                r = int(top_color[0] * (1 - ratio) + bottom_color[0] * ratio)
                g = int(top_color[1] * (1 - ratio) + bottom_color[1] * ratio)
                b = int(top_color[2] * (1 - ratio) + bottom_color[2] * ratio)
                a = int(top_color[3] * (1 - ratio) + bottom_color[3] * ratio)
                pygame.draw.line(body_surf, (r, g, b, a), (0, py), (scaled_width, py))
            mask = pygame.Surface((scaled_width, scaled_height), pygame.SRCALPHA)
            pygame.draw.polygon(mask, (255, 255, 255, 255), body)
            body_surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            button_surf.blit(body_surf, (0, 0))
            
            pygame.draw.polygon(button_surf, border_color, body, 2)
            pygame.draw.line(button_surf, accent_color, (cut + 6, 5), (scaled_width - 16, 5), 2)
            pygame.draw.line(button_surf, accent_color, (10, scaled_height - 7), (scaled_width // 3, scaled_height - 7), 2)
            pygame.draw.rect(button_surf, (*accent_color, 110), (scaled_width - 28, 10, 12, scaled_height - 20))
            for px in range(cut + 14, scaled_width - 42, 22):
                pygame.draw.line(button_surf, (148, 163, 184, 35), (px, 12), (px + 9, scaled_height - 12), 1)
            
            self.button_surface_cache[cache_key] = button_surf
        
        shadow = pygame.Surface((scaled_width, scaled_height), pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 72 if hover else 48))
        self.screen.blit(shadow, (scaled_x + 5, scaled_y + 6))
        self.screen.blit(button_surf, (scaled_x, scaled_y))
        
        text_surface = font.render(text, True, TEXT_LIGHT)
        text_rect = text_surface.get_rect(center=(scaled_x + scaled_width // 2, 
                                                  scaled_y + scaled_height // 2))
        shadow_text = font.render(text, True, (0, 0, 0))
        self.screen.blit(shadow_text, (text_rect.x + 2, text_rect.y + 2))
        if hover:
            glow_text = font.render(text, True, (125, 211, 252))
            self.screen.blit(glow_text, (text_rect.x, text_rect.y))
        self.screen.blit(text_surface, text_rect)
        
        return pygame.Rect(scaled_x, scaled_y, scaled_width, scaled_height)
    
    def draw_window(self, title, content_lines, close_button_text="閉じる"):
        """宇宙船端末風のテキストウインドウを描画"""
        window_width = int(600 * 1.3)  # 780
        window_height = int(500 * 1.3)  # 650
        window_x = (SCREEN_WIDTH - window_width) // 2
        window_y = (SCREEN_HEIGHT - window_height) // 2
        
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 198))
        for scan_y in range(0, SCREEN_HEIGHT, 6):
            pygame.draw.line(overlay, (56, 189, 248, 18), (0, scan_y), (SCREEN_WIDTH, scan_y), 1)
        self.screen.blit(overlay, (0, 0))
        
        cache_key = (window_width, window_height)
        window_surf = self.window_surface_cache.get(cache_key)
        if window_surf is None:
            window_surf = pygame.Surface((window_width, window_height), pygame.SRCALPHA)
            cut = 34
            panel = [
                (cut, 0),
                (window_width - cut, 0),
                (window_width - 1, cut),
                (window_width - 1, window_height - cut),
                (window_width - cut, window_height - 1),
                (cut, window_height - 1),
                (0, window_height - cut),
                (0, cut),
            ]
            shadow_panel = [(px + 10, py + 12) for px, py in panel]
            pygame.draw.polygon(window_surf, (0, 0, 0, 95), shadow_panel)
            
            body = pygame.Surface((window_width, window_height), pygame.SRCALPHA)
            for py in range(window_height):
                ratio = py / max(1, window_height - 1)
                r = int(12 * (1 - ratio) + 3 * ratio)
                g = int(23 * (1 - ratio) + 8 * ratio)
                b = int(38 * (1 - ratio) + 18 * ratio)
                pygame.draw.line(body, (r, g, b, 238), (0, py), (window_width, py))
            mask = pygame.Surface((window_width, window_height), pygame.SRCALPHA)
            pygame.draw.polygon(mask, (255, 255, 255, 255), panel)
            body.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            window_surf.blit(body, (0, 0))
            
            pygame.draw.polygon(window_surf, (148, 163, 184), panel, 2)
            pygame.draw.polygon(window_surf, (56, 189, 248, 82), panel, 5)
            pygame.draw.line(window_surf, (248, 113, 113), (56, 72), (window_width - 56, 72), 3)
            pygame.draw.line(window_surf, (56, 189, 248), (56, window_height - 92), (window_width - 56, window_height - 92), 2)
            
            for corner_x, corner_y, sx, sy in [
                (30, 30, 1, 1),
                (window_width - 30, 30, -1, 1),
                (30, window_height - 30, 1, -1),
                (window_width - 30, window_height - 30, -1, -1),
            ]:
                pygame.draw.line(window_surf, (251, 191, 36), (corner_x, corner_y), (corner_x + sx * 48, corner_y), 3)
                pygame.draw.line(window_surf, (251, 191, 36), (corner_x, corner_y), (corner_x, corner_y + sy * 48), 3)
            
            for line_y in range(112, window_height - 112, 18):
                pygame.draw.line(window_surf, (148, 163, 184, 20), (64, line_y), (window_width - 64, line_y), 1)
            
            self.window_surface_cache[cache_key] = window_surf
        
        self.screen.blit(window_surf, (window_x, window_y))

        title_y = window_y + 40
        TextRenderer.draw_title(self.screen, title, SCREEN_WIDTH // 2, title_y, size=48, color=TEXT_LIGHT)
        
        content_start_y = window_y + 100
        line_index = 0
        for line in content_lines:
            if line:  # 空行はスキップ
                y = content_start_y + line_index * 35
                TextRenderer.draw_normal(self.screen, line, SCREEN_WIDTH // 2, y, 
                                       size=28, color=TEXT_LIGHT, center=True)
                line_index += 1
            else:
                # 空行の場合は間隔を空ける
                line_index += 1
        
        close_button_y = window_y + window_height - 70
        close_button_font = get_japanese_font(28)
        mouse_x, mouse_y = pygame.mouse.get_pos()
        mouse_pressed = pygame.mouse.get_pressed()[0]
        close_button_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, close_button_y, 200, 45)
        hover = close_button_rect.collidepoint(mouse_x, mouse_y)
        clicked = hover and mouse_pressed
        self.draw_button(SCREEN_WIDTH // 2 - 100, close_button_y, 200, 45, 
                        close_button_text, close_button_font, hover, clicked)
        
        return close_button_rect
    
    def draw_start_screen(self):
        # タイトル画面専用の背景を描画
        self.title_background.draw(self.screen)
        
        # タイトル（かっこよく）
        TextRenderer.draw_title(self.screen, "yokero", SCREEN_WIDTH // 2, 120, size=80, color=TEXT_LIGHT)
        
        # ボタン
        button_font = get_japanese_font(32)
        buttons = [
            ("ゲームスタート", 280),
            ("スコア", 360),
            ("説明", 440),
            ("終了", 520)
        ]
        
        mouse_x, mouse_y = pygame.mouse.get_pos()
        mouse_pressed = pygame.mouse.get_pressed()[0]  # 左クリック状態
        if not self.is_transitioning:
            for i, (text, y) in enumerate(buttons):
                hover = 450 <= mouse_x <= 750 and y <= mouse_y <= y + 50
                # キーボード選択状態も考慮
                selected = (i == self.start_screen_selection) or hover
                clicked = hover and mouse_pressed
                self.draw_button(450, y, 300, 50, text, button_font, selected, clicked)
        
        # ウインドウを表示
        if self.show_window == 'scores':
            scores = self.score_manager.scores
            if not scores:
                content_lines = ["まだスコアが記録されていません"]
            else:
                content_lines = [f"{i+1}. {score}" for i, score in enumerate(scores[:10])]
            self.draw_window("スコアランキング", content_lines)
                
        elif self.show_window == 'instructions':
            self.draw_window("説明", INSTRUCTIONS_TEXT)
            
    def draw_playing_screen(self):
        # 画面シェイクのオフセットを適用
        offset_x = self.screen_shake.offset_x
        offset_y = self.screen_shake.offset_y
        
        # 一時的なサーフェスに描画（シェイク対応）
        temp_screen = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        
        # 背景を描画（GameBackgroundを使用）
        self.game_background.draw(temp_screen)
        
        # 風エフェクトを描画（背景の上、障害物の下）
        self.wind_effect.draw(temp_screen)
        
        # パーティクルを描画
        self.particle_system.draw(temp_screen)
        
        # 障害物（グロー効果付き）
        for obstacle in self.obstacles:
            if not Obstacle.panel_images:
                GlowEffect.draw_glow_rect(temp_screen, 
                                         (obstacle.x, obstacle.y, obstacle.width, obstacle.height),
                                         obstacle.color, intensity=2)
            obstacle.draw(temp_screen)
        
        # アイテム（グロー効果付き）
        for item in self.items:
            if not item.collected:
                item.draw(temp_screen)
        
        # プレイヤー
        if not self.pod_explosions:
            self.player.draw(temp_screen)
        for explosion in self.pod_explosions:
            explosion.draw(temp_screen)
        
        # エフェクト
        for effect in self.effects:
            effect.draw(temp_screen)
        
        # シェイクオフセットを適用してメインスクリーンに描画
        self.screen.blit(temp_screen, (offset_x, offset_y))
        
        # フラッシュエフェクト
        if self.flash_alpha > 0:
            flash_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            flash_surf.set_alpha(self.flash_alpha)
            flash_surf.fill(WHITE)
            self.screen.blit(flash_surf, (0, 0))
        
        for burst in self.anime_bursts:
            burst.draw(self.screen)
        
        # スコア表示は画面の揺れに影響されないよう最後に描画する。
        score_rect = TextRenderer.draw_normal(
            self.screen, f"スコア: {self.score}", 30, 30, size=42, color=TEXT_LIGHT
        )
        if self.hard_mode:
            TextRenderer.draw_normal(
                self.screen, HARD_MODE_LABEL, score_rect.right + 16, score_rect.top + 13,
                size=24, color=HardModeStar.LABEL_COLOR
            )
        high_score = max(self.score, self.score_manager.get_high_score())
        TextRenderer.draw_normal(
            self.screen, f"ハイスコア: {high_score}", score_rect.left, score_rect.bottom,
            size=36, color=YELLOW
        )
        
        # ゲーム開始前のメッセージ（ゲームオーバー演出中は表示しない、演出用）
        if not self.game_started and self.game_over_effect_timer == 0:
            TextRenderer.draw_effect(self.screen, "スペースキーでスタート", 
                                   SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, 
                                   size=52, color=YELLOW)
            
    def draw_paused_screen(self):
        # ゲーム画面を半透明で覆う
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 210))
        for y in range(0, SCREEN_HEIGHT, 7):
            pygame.draw.line(overlay, (56, 189, 248, 14), (0, y), (SCREEN_WIDTH, y), 1)
        self.screen.blit(overlay, (0, 0))
        
        # メニューボックス
        box_width, box_height = 400, 250
        box_x = (SCREEN_WIDTH - box_width) // 2
        box_y = (SCREEN_HEIGHT - box_height) // 2
        
        # 背景
        cut = 24
        panel = [
            (box_x + cut, box_y),
            (box_x + box_width - cut, box_y),
            (box_x + box_width, box_y + cut),
            (box_x + box_width, box_y + box_height - cut),
            (box_x + box_width - cut, box_y + box_height),
            (box_x + cut, box_y + box_height),
            (box_x, box_y + box_height - cut),
            (box_x, box_y + cut),
        ]
        pygame.draw.polygon(self.screen, (4, 10, 20), [(px + 8, py + 9) for px, py in panel])
        pygame.draw.polygon(self.screen, (10, 20, 34), panel)
        pygame.draw.polygon(self.screen, BORDER_COLOR, panel, 2)
        pygame.draw.line(self.screen, (248, 113, 113), (box_x + 42, box_y + 82), (box_x + box_width - 42, box_y + 82), 2)
        pygame.draw.line(self.screen, (56, 189, 248), (box_x + 42, box_y + box_height - 28), (box_x + box_width - 42, box_y + box_height - 28), 2)
        
        # タイトル（かっこよく）
        TextRenderer.draw_title(self.screen, "一時停止", SCREEN_WIDTH // 2, box_y + 50, 
                              size=48, color=TEXT_LIGHT)
        
        button_font = get_japanese_font(32)
        buttons = [
            ("再開", box_y + 120),
            ("ゲーム終了", box_y + 180)
        ]
        
        mouse_x, mouse_y = pygame.mouse.get_pos()
        mouse_pressed = pygame.mouse.get_pressed()[0]  # 左クリック状態
        for i, (text, y) in enumerate(buttons):
            hover = box_x + 50 <= mouse_x <= box_x + box_width - 50 and y <= mouse_y <= y + 45
            # キーボード選択状態も考慮
            selected = (i == self.paused_screen_selection) or hover
            clicked = hover and mouse_pressed
            self.draw_button(box_x + 50, y, box_width - 100, 45, text, button_font, selected, clicked)
            
    def draw_result_screen(self):
        self.draw_gradient_background()
        self.wind_effect.draw(self.screen)
        center_x, center_y = self.screen.get_rect().center
        TextRenderer.draw_normal(
            self.screen, f"スコア: {self.score}", center_x, center_y - 40, size=72, center=True
        )
        TextRenderer.draw_normal(
            self.screen, f"ハイスコア: {self.score_manager.get_high_score()}",
            center_x, center_y + 55, size=44, color=YELLOW, center=True
        )

    def run(self):
        running = True
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    
                if self.state == GameState.START:
                    if not self.handle_start_screen(event):
                        running = False
                elif self.state == GameState.PLAYING:
                    self.handle_playing_screen(event)
                elif self.state == GameState.PAUSED:
                    self.handle_paused_screen(event)
            
            # 遷移アニメーションの処理
            if self.is_transitioning:
                self.transition_duration += 1
                # フェードアウト（0→255）
                if self.transition_duration < self.transition_max_duration // 2:
                    self.transition_alpha = int(255 * (self.transition_duration / (self.transition_max_duration // 2)))
                # フェードイン（255→0）
                else:
                    fade_in_progress = (self.transition_duration - self.transition_max_duration // 2) / (self.transition_max_duration // 2)
                    self.transition_alpha = int(255 * (1 - fade_in_progress))
                
                # 遷移完了
                if self.transition_duration >= self.transition_max_duration:
                    self.is_transitioning = False
                    self.transition_alpha = 0
                    self.state = GameState.PLAYING
                    self.reset_game()
            
            # ゲーム更新（PLAYING状態の時は常に更新）
            if self.state == GameState.PLAYING:
                self.update_game()
            # タイトル画面の背景を更新
            elif self.state == GameState.START:
                self.title_background.update()
            elif self.state == GameState.RESULT:
                self.update_result_screen()

            self.sound_manager.update_bgm(self.state, self.score)

            # 描画
            if self.is_transitioning:
                # 遷移アニメーション中は、フェードアウト/フェードインを描画
                if self.transition_duration < self.transition_max_duration // 2:
                    # フェードアウト中：タイトル画面を描画
                    self.draw_start_screen()
                    fade_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                    fade_surf.set_alpha(min(90, self.transition_alpha // 3))
                    fade_surf.fill(BLACK)
                    self.screen.blit(fade_surf, (0, 0))
                else:
                    # フェードイン中：ゲーム画面を描画
                    self.draw_playing_screen()
                    fade_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                    fade_surf.set_alpha(255 - self.transition_alpha)
                    fade_surf.fill(BLACK)
                    self.screen.blit(fade_surf, (0, 0))
            elif self.state == GameState.START:
                self.draw_start_screen()
            elif self.state == GameState.PLAYING:
                self.draw_playing_screen()
            elif self.state == GameState.PAUSED:
                self.draw_playing_screen()
                self.draw_paused_screen()
            elif self.state == GameState.RESULT:
                self.draw_result_screen()
                
            pygame.display.flip()
            self.clock.tick(FPS)
            
        pygame.quit()

def check_assets(game):
    """タイトルとプレイ画面を描画し、素材の欠落が代替描画で隠れていないか確認する。"""
    game.draw_start_screen()
    game.state = GameState.PLAYING
    game.handle_playing_screen(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    game.update_game()
    game.draw_playing_screen()

    for name in ("pod.png", "title_escape_bay_anime.png"):
        image = pygame.image.load(resource_path("images", name))
        if not image.get_bounding_rect(min_alpha=128):
            raise ValueError(name)
    if game.game_background.earth_image is None or len(game.title_background.shutter_frames) < 12:
        raise ValueError("背景画像またはシャッターの連番画像が不足しています")
    if not Obstacle.panel_images:
        raise ValueError("障害物の画像が不足しています")
    audio = game.sound_manager
    if not audio.enabled or audio.sounds.keys() != audio.sound_paths.keys():
        raise ValueError("効果音を読み込めません")
    for path in audio.bgm_paths.values():
        pygame.mixer.music.load(path)


if __name__ == "__main__":
    try:
        game = Game()
        if CHECK_ASSETS:
            check_assets(game)
            pygame.quit()
        else:
            game.run()
    except Exception as e:
        import traceback
        print(f"エラーが発生しました: {e}")
        traceback.print_exc()
        if CHECK_ASSETS:
            sys.exit(1)
        input("\nEnterキーを押して終了してください...")
