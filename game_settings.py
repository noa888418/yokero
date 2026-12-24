"""settings.toml を起動時に読み、ゲーム内で使う単位に変換する。"""
import math
from pathlib import Path
import sys

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 以前
    import tomli as tomllib


def settings_path():
    """EXEの隣に設定があれば優先し、単体配布時は同梱版を使う。"""
    if getattr(sys, "frozen", False):
        external = Path(sys.executable).with_name("settings.toml")
        if external.is_file():
            return external
    return Path(__file__).resolve().with_name("settings.toml")


SETTINGS_PATH = settings_path()
_data = tomllib.loads(SETTINGS_PATH.read_text(encoding="utf-8-sig"))


def _value(section, key):
    group = _data.get(section)
    if not isinstance(group, dict) or key not in group:
        raise ValueError(f"[{section}] に {key} がありません。")
    return group[key]


def _number(section, key, *, integer=False, minimum=None, maximum=None):
    value = _value(section, key)
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{key} には数値を指定してください。")
    if integer and type(value) is not int:
        raise ValueError(f"{key} には整数を指定してください。")
    if minimum is None and value <= 0:
        raise ValueError(f"{key} は0より大きくしてください。")
    if minimum is not None and value < minimum:
        raise ValueError(f"{key} は {minimum} 以上にしてください。")
    if maximum is not None and value > maximum:
        raise ValueError(f"{key} は {maximum} 以下にしてください。")
    return value


def _text(section, key):
    value = _value(section, key)
    if not isinstance(value, str):
        raise ValueError(f"{key} には文字列を指定してください。")
    return value


def _integers(value, key, length, minimum, maximum):
    if (not isinstance(value, list) or len(value) != length
            or not all(type(n) is int and minimum <= n <= maximum for n in value)):
        raise ValueError(f"{key} は {minimum}～{maximum} の整数を{length}個並べてください。")
    return tuple(value)


def _frames(section, key):
    return max(1, round(_number(section, key) * FPS))


def _color(key):
    return _integers(_value("colors", key), key, 3, 0, 255)


def _obstacle_types():
    rows = _value("obstacles", "OBSTACLE_TYPES")
    if not isinstance(rows, list) or not rows:
        raise ValueError("OBSTACLE_TYPES には1種類以上の形状が必要です。")
    shapes = []
    for row in rows:
        width, low, high = _integers(row, "OBSTACLE_TYPES", 3, 1, max(SCREEN_WIDTH, SCREEN_HEIGHT))
        if not (low <= high <= SCREEN_HEIGHT and width <= SCREEN_WIDTH):
            raise ValueError(f"OBSTACLE_TYPES の幅または高さの範囲が不正です。{row}")
        shapes.append((width, low, high))
    return shapes


def _spawn_stages():
    rows = _value("obstacles", "SPAWN_STAGES")
    if not isinstance(rows, list):
        raise ValueError("SPAWN_STAGES には出現段階を配列で指定してください。")
    stages = [(0, OPENING_SECONDS, 0.0, 0.0)]
    start = OPENING_SECONDS
    for row in rows:
        if (not isinstance(row, list) or len(row) != 3
                or not all(type(n) in (int, float) and math.isfinite(n) for n in row)
                or row[0] <= start or not (0 <= row[1] <= 1 and 0 <= row[2] <= 1)):
            raise ValueError(f"SPAWN_STAGES の各行は [前の段階より遅い終了秒, 開始確率, 終了確率] です。{row}")
        end, low, high = row
        stages.append((start, end, low, high))
        start = end
    return stages


SCREEN_WIDTH = _number("game", "SCREEN_WIDTH", integer=True)
SCREEN_HEIGHT = _number("game", "SCREEN_HEIGHT", integer=True)
FPS = _number("game", "FPS", integer=True)
RESULT_DURATION_MS = _number("game", "RESULT_DURATION_MS", integer=True)
REWIND_HALF_MS = _number("game", "REWIND_HALF_MS", integer=True)
GAME_OVER_FRAMES = _frames("game", "GAME_OVER_SECONDS")
SCORE_INTERVAL = _frames("game", "SCORE_INTERVAL_SECONDS")

HARD_MODE_LEVEL = _number("hard_mode", "HARD_MODE_LEVEL", integer=True, minimum=0)
HARD_MODE_SCORE_MULTIPLIER = _number("hard_mode", "HARD_MODE_SCORE_MULTIPLIER", integer=True)
HARD_MODE_LABEL = _text("hard_mode", "HARD_MODE_LABEL")
HARD_MODE_START_TEXT = _text("hard_mode", "HARD_MODE_START_TEXT")
STAR_SIZE = _number("hard_mode", "STAR_SIZE", integer=True, maximum=min(SCREEN_WIDTH, SCREEN_HEIGHT))
HARD_SPAWN_STEP = _number("hard_mode", "HARD_SPAWN_STEP", minimum=0, maximum=1)
HARD_SPAWN_LIMIT = _number("hard_mode", "HARD_SPAWN_LIMIT", minimum=0, maximum=1)

PLAYER_MAX_SIZE = _integers(_value("player", "PLAYER_MAX_SIZE"), "PLAYER_MAX_SIZE", 2, 1, min(SCREEN_WIDTH, SCREEN_HEIGHT))
PLAYER_START_X = _number("player", "PLAYER_START_X", integer=True, minimum=0, maximum=SCREEN_WIDTH - PLAYER_MAX_SIZE[0])
PLAYER_SPEED = _number("player", "PLAYER_SPEED")

INITIAL_OBSTACLE_SPEED = _number("obstacles", "INITIAL_OBSTACLE_SPEED")
OBSTACLE_SPEED_STEP = _number("obstacles", "OBSTACLE_SPEED_STEP", minimum=0)
SPEED_UP_INTERVAL = _frames("obstacles", "SPEED_UP_SECONDS")
FIRST_OBSTACLE_SECONDS = _number("obstacles", "FIRST_OBSTACLE_SECONDS")
RETRY_OBSTACLE_SECONDS = _number("obstacles", "RETRY_OBSTACLE_SECONDS")
OPENING_SECONDS = _number("obstacles", "OPENING_SECONDS")
OPENING_SPAWN_INTERVAL = _frames("obstacles", "OPENING_SPAWN_SECONDS")
OBSTACLE_TYPES = _obstacle_types()
SPAWN_STAGES = _spawn_stages()
FINAL_SPAWN_CHANCE = _number("obstacles", "FINAL_SPAWN_CHANCE", minimum=0, maximum=1)

ITEM_SIZE = _number("items", "ITEM_SIZE", integer=True, maximum=min(SCREEN_WIDTH, SCREEN_HEIGHT))
ITEM_SPEED = _number("items", "ITEM_SPEED")
ITEM_SCORE = _number("items", "ITEM_SCORE", integer=True, minimum=0)
ITEM_SPAWN_INTERVAL = _frames("items", "ITEM_SPAWN_SECONDS")
ITEM_SPAWN_CHANCE = _number("items", "ITEM_SPAWN_CHANCE", minimum=0, maximum=1)
ITEM_DURATION = _frames("items", "ITEM_DURATION_SECONDS")
SPEED_MULTIPLIER = _number("items", "SPEED_MULTIPLIER")
SHRINK_MULTIPLIER = _number("items", "SHRINK_MULTIPLIER", maximum=1)
OBSTACLE_SHRINK_MULTIPLIER = _number("items", "OBSTACLE_SHRINK_MULTIPLIER", maximum=1)
SLOW_MULTIPLIER = _number("items", "SLOW_MULTIPLIER", maximum=1)

SOUND_VOLUME = _number("audio", "SOUND_VOLUME", minimum=0, maximum=1)
BGM_VOLUME = _number("audio", "BGM_VOLUME", minimum=0, maximum=1)
BGM_CLIMAX_SCORE = _number("audio", "BGM_CLIMAX_SCORE", integer=True, minimum=0)

WHITE = _color("WHITE")
BLACK = _color("BLACK")
BLUE = _color("BLUE")
RED = _color("RED")
GREEN = _color("GREEN")
YELLOW = _color("YELLOW")
PURPLE = _color("PURPLE")
GRAY = _color("GRAY")
LIGHT_GRAY = _color("LIGHT_GRAY")
DARK_GRAY = _color("DARK_GRAY")
HARD_MODE_LABEL_COLOR = _color("HARD_MODE_LABEL_COLOR")
BG_DARK = _color("BG_DARK")
BG_DARKER = _color("BG_DARKER")
BG_DARKEST = _color("BG_DARKEST")
TEXT_LIGHT = _color("TEXT_LIGHT")
TEXT_GRAY = _color("TEXT_GRAY")
BORDER_COLOR = _color("BORDER_COLOR")
BUTTON_BLUE_START = _color("BUTTON_BLUE_START")
BUTTON_BLUE_END = _color("BUTTON_BLUE_END")
BUTTON_HOVER_START = _color("BUTTON_HOVER_START")
BUTTON_HOVER_END = _color("BUTTON_HOVER_END")
BUTTON_CLICKED_START = _color("BUTTON_CLICKED_START")
BUTTON_CLICKED_END = _color("BUTTON_CLICKED_END")

GAME_TITLE = _text("text", "GAME_TITLE")
START_MENU_LABELS = tuple(_text("text", key) for key in (
    "START_BUTTON", "SCORES_BUTTON", "INSTRUCTIONS_BUTTON", "EXIT_BUTTON",
))
START_PROMPT = _text("text", "START_PROMPT")
LAUNCH_TEXT = _text("text", "LAUNCH_TEXT")
SPEED_UP_TEXT = _text("text", "SPEED_UP_TEXT")
_lines = _value("text", "INSTRUCTIONS_TEXT")
if not isinstance(_lines, list) or not all(isinstance(line, str) for line in _lines):
    raise ValueError("INSTRUCTIONS_TEXT は文字列の配列にしてください。")
INSTRUCTIONS_TEXT = [
    line.replace("{HARD_MODE_SCORE_MULTIPLIER}", str(HARD_MODE_SCORE_MULTIPLIER))
    for line in _lines
]
