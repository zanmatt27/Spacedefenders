"""
SPACE DEFENDERS
A small arcade shooter made with Python + Pygame.

Run it:
    python main.py                (window)
    python main.py --fullscreen   (start fullscreen)

Controls:
    WASD / ARROW KEYS  move
    SPACE              fire
    F11                fullscreen on / off
    P or ESC           pause / back
    R                  retry the level
    M                  mute music
    N                  next song
"""

import colorsys
import json
import math
import os
import random
import sys

try:
    import pygame
except ImportError as exc:  # a friendly nudge instead of a traceback
    # Print the interpreter that actually failed. Most install problems are
    # "pip installed it for a different Python than the one running this".
    sys.exit(
        "Pygame is not installed for THIS Python:\n"
        "    {exe}\n"
        "    Python {version}\n"
        "\n"
        "Install it for the same interpreter:\n"
        "    \"{exe}\" -m pip install -r requirements.txt\n"
        "\n"
        "If pip said \"Requirement already satisfied\", then pip and the\n"
        "launcher you used are different Pythons (common with Anaconda and\n"
        "the py launcher). In that case try:\n"
        "    py -m pip install -r requirements.txt      (or:  python main.py)\n"
        "\n"
        "(import error: {error})".format(
            exe=sys.executable,
            version=sys.version.split()[0],
            error=exc,
        )
    )

import levels
import progress

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE_DIR, "assets")
MUSIC_DIR = os.path.join(ASSETS, "music")
BEST_FILE = os.path.join(BASE_DIR, "best_score.json")

WIDTH, HEIGHT = 900, 640
FPS = 60

WHITE = (236, 246, 255)
CYAN = (112, 232, 255)
BLUE = (56, 158, 214)
ORANGE = (255, 172, 72)
RED = (255, 86, 100)
GREEN = (120, 232, 152)
PURPLE = (196, 132, 255)
YELLOW = (255, 216, 92)
GRAY = (128, 148, 170)
DARK = (8, 12, 26)

MUSIC_EXTENSIONS = (".ogg", ".mp3", ".wav", ".flac", ".mod")

# Every enemy kind: picture, size, hit points, speed, points, hit radius and
# how it moves and shoots.
ENEMIES = {
    "raider": {
        "image": "enemy_raider", "size": 58, "hp": 1, "speed": 92,
        "score": levels.SCORE["raider"], "radius": 23, "sway": 1.9, "amp": 26,
        "fire_min": 2.8, "fire_max": 4.6, "colour": (255, 96, 84),
    },
    "interceptor": {
        "image": "enemy_interceptor", "size": 60, "hp": 2, "speed": 128,
        "score": levels.SCORE["interceptor"], "radius": 23, "sway": 3.1, "amp": 62,
        "fire_min": 2.2, "fire_max": 3.8, "colour": (206, 128, 255),
    },
    "juggernaut": {
        "image": "enemy_juggernaut", "size": 88, "hp": 7, "speed": 50,
        "score": levels.SCORE["juggernaut"], "radius": 36, "sway": 0.8, "amp": 14,
        "fire_min": 2.6, "fire_max": 4.0, "colour": (118, 232, 146),
    },
}

PRIZES = {
    "shield": {"label": "SHIELD", "colour": (90, 176, 255)},
    "triple": {"label": "TRIPLE SHOT", "colour": (255, 164, 78)},
    "rapid": {"label": "RAPID FIRE", "colour": (255, 216, 92)},
    "wingman": {"label": "WINGMAN", "colour": (96, 236, 214)},
    "repair": {"label": "HULL +1", "colour": (120, 232, 152)},
}

# The wingman hangar. Each drone flies with you and fights differently:
#   swift  - quick light shots, the all rounder
#   gunner - slow heavy plasma, punches through armour
#   tank   - shoots enemy bolts out of the air near you
WINGMEN = {
    "swift": {
        "name": "SWIFT", "line": "fast light shots", "cool": 0.34,
        "damage": 1, "speed": -760, "spread": 0.0, "bolt": (14, 26),
        "colour": (120, 232, 255), "shield": 0.0, "tint": (120, 232, 255),
    },
    "gunner": {
        "name": "GUNNER", "line": "slow heavy plasma, damage 2", "cool": 0.78,
        "damage": 2, "speed": -620, "spread": 0.0, "bolt": (22, 26),
        "colour": (255, 176, 96), "shield": 0.0, "tint": (255, 176, 96),
    },
    "tank": {
        "name": "TANK", "line": "shoots down enemy bolts nearby", "cool": 0.95,
        "damage": 1, "speed": -680, "spread": 0.0, "bolt": (14, 26),
        "colour": (142, 255, 190), "shield": 92.0, "tint": (142, 255, 190),
    },
}

DRONE_ORDER = ("swift", "gunner", "tank")

MAX_SHIELDS = 2      # shield charges you can carry
MAX_WINGMEN = 2      # drones that can fly with you

SOUND_FILES = {
    "laser": ("laser.wav", 0.38),
    "enemy_laser": ("enemy_laser.wav", 0.22),
    "explosion": ("explosion.wav", 0.55),
    "hit": ("hit.wav", 0.60),
    "powerup": ("powerup.wav", 0.52),
    "streak": ("streak.wav", 0.45),
    "gameover": ("gameover.wav", 0.55),
    "wave": ("wave.wav", 0.30),
}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def asset_path(name):
    return os.path.join(ASSETS, name)


def load_best():
    try:
        with open(BEST_FILE, "r") as f:
            return int(json.load(f).get("best", 0))
    except (OSError, ValueError, TypeError):
        return 0


def save_best(score):
    try:
        with open(BEST_FILE, "w") as f:
            json.dump({"best": score}, f)
    except OSError:
        pass


def hex_rgb(text, fallback=(63, 169, 255)):
    """'#3FA9FF' -> (63, 169, 255)."""
    text = (text or "").lstrip("#")
    if len(text) != 6:
        return fallback
    try:
        return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return fallback


def rgb_hex(r, g, b):
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, int(r))), max(0, min(255, int(g))),
        max(0, min(255, int(b))))


def paint_ship(image, colour):
    """Recolour a sprite's hull while keeping all of its shading."""
    try:
        grey = pygame.transform.grayscale(image)
    except AttributeError:            # older pygame without grayscale
        grey = image.copy()
        grey.fill((90, 90, 90, 255), special_flags=pygame.BLEND_RGBA_MULT)
    tinted = grey.copy()
    tinted.fill(tuple(colour) + (255,), special_flags=pygame.BLEND_RGBA_MULT)
    # lift the darkest pixels so the hull never turns into a black blob
    tinted.fill((26, 26, 26, 0), special_flags=pygame.BLEND_RGBA_ADD)
    return tinted.convert_alpha()


def build_colour_wheel(radius):
    """A hue/saturation wheel for picking a hull colour."""
    size = radius * 2
    wheel = pygame.Surface((size, size), pygame.SRCALPHA)
    for y in range(size):
        for x in range(size):
            dx = (x - radius) / radius
            dy = (y - radius) / radius
            dist = math.hypot(dx, dy)
            if dist > 1.0:
                continue
            hue = (math.atan2(dy, dx) / math.tau) % 1.0
            r, g, b = colorsys.hsv_to_rgb(hue, min(1.0, dist), 1.0)
            wheel.set_at((x, y), (int(r * 255), int(g * 255), int(b * 255),
                                  255 if dist <= 0.985 else 140))
    pygame.draw.circle(wheel, (230, 240, 255, 90), (radius, radius),
                       radius - 1, 2)
    return wheel


def make_glow(colour, size=96):
    """A soft round glow used behind prizes."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    for r in range(c, 1, -3):
        alpha = int(80 * (1 - r / c) ** 2)
        pygame.draw.circle(surf, (*colour, alpha), (c, c), r)
    return surf


def scaled(image, width, height=None):
    if height is None:
        height = width
    return pygame.transform.smoothscale(image, (width, height))


def angle_to_rotate(vx, vy):
    """Degrees to rotate an upward-facing bolt towards (vx, vy)."""
    return -math.degrees(math.atan2(vx, -vy))


def fit_image(image, box):
    """Scale an image to fit inside a (width, height) box, keeping its shape."""
    width, height = image.get_size()
    if width <= 0 or height <= 0:
        return image
    scale = min(box[0] / width, box[1] / height)
    size = (max(1, int(width * scale)), max(1, int(height * scale)))
    return pygame.transform.smoothscale(image, size)


def wrap_text(text, font, max_width):
    """Split a sentence into lines that fit inside max_width pixels."""
    lines = []
    line = ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if line and font.size(trial)[0] > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


# ---------------------------------------------------------------------------
# controller
# ---------------------------------------------------------------------------

DEADZONE = 0.28          # ignore small stick wobble
TRIGGER_PRESSED = 0.4    # how far a trigger has to travel

# console-style button numbers: A / B / Back / Start
BUTTON_ACTIONS = {
    0: "confirm",
    1: "back",
    6: "mute",
    7: "pause",
}

KEY_ACTIONS = {
    pygame.K_RETURN: "confirm",
    pygame.K_KP_ENTER: "confirm",
    pygame.K_SPACE: "confirm",
    pygame.K_ESCAPE: "back",
    pygame.K_p: "pause",
    pygame.K_r: "restart",
    pygame.K_m: "mute",
}


class Gamepad:
    """A tiny wrapper so any plugged-in controller can drive the game.

    The left stick or the d-pad moves, A (or a trigger) fires, Start pauses
    and B goes back. Controllers can be plugged in while the game is running.
    """

    def __init__(self):
        self.sticks = []
        self.refresh()

    def refresh(self):
        if not pygame.joystick.get_init():
            pygame.joystick.init()
        self.sticks = []
        for index in range(pygame.joystick.get_count()):
            pad = pygame.joystick.Joystick(index)
            try:
                pad.init()
            except pygame.error:
                continue
            self.sticks.append(pad)
        return len(self.sticks)

    @property
    def connected(self):
        return bool(self.sticks)

    def name(self):
        return self.sticks[0].get_name() if self.sticks else ""

    def move(self):
        """Return (x, y) in the range -1..1 from the stick and the d-pad."""
        x = y = 0.0
        for pad in self.sticks:
            if pad.get_numaxes() >= 2:
                ax, ay = pad.get_axis(0), pad.get_axis(1)
                if abs(ax) > DEADZONE:
                    x += ax
                if abs(ay) > DEADZONE:
                    y += ay
            if pad.get_numhats() >= 1:
                hat_x, hat_y = pad.get_hat(0)
                x += hat_x
                y -= hat_y       # hats count up as positive
        return max(-1.0, min(1.0, x)), max(-1.0, min(1.0, y))

    def fire(self):
        for pad in self.sticks:
            if pad.get_numbuttons() > 0 and pad.get_button(0):
                return True
            if pad.get_numbuttons() > 5 and pad.get_button(5):   # right bumper
                return True
            for axis in (4, 5):                                   # triggers
                if pad.get_numaxes() > axis and pad.get_axis(axis) > TRIGGER_PRESSED:
                    return True
        return False


# ---------------------------------------------------------------------------
# reward photo (the end-of-run pop-up)
# ---------------------------------------------------------------------------

REWARD_PHOTO_NAMES = (
    "reward_photo.jpg", "reward_photo.jpeg", "reward_photo.png",
    "reward_placeholder.png",
)
REWARD_PHOTO_STORE = os.path.join(BASE_DIR, "reward_photo.json")
REWARD_PHOTO_BOX = (288, 416)
REWARD_CAPTIONS = (
    "The galaxy salutes you, defender.",
    "You held the line. Mostly.",
    "The aliens have requested a rematch.",
    "One small step for you. One giant leap backwards for them.",
    "Somewhere, a bounty hunter is updating their resume.",
    "Reward unlocked: 100% pure class.",
)


def find_reward_photo():
    """Pick the photo dropped in by the player, or the placeholder."""
    try:
        with open(REWARD_PHOTO_STORE, "r") as f:
            saved = json.load(f).get("path")
        if saved and os.path.exists(saved):
            return saved
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    for name in REWARD_PHOTO_NAMES:
        path = asset_path(name)
        if os.path.exists(path):
            return path
    return None


class Audio:
    """Sound effects plus a music playlist built from assets/music/.

    Drop your own .ogg / .mp3 / .wav files in assets/music/ and they are
    played in a shuffled loop. If that folder is empty the generated
    soundtrack is used instead. N skips to the next song, M mutes.
    """

    def __init__(self):
        self.ok = pygame.mixer.get_init() is not None
        self.sounds = {}
        self.muted = False
        self.volume = 0.30
        self.playlist = []
        self.track = -1
        self.using_folder = False
        if not self.ok:
            return
        for key, (filename, volume) in SOUND_FILES.items():
            try:
                sound = pygame.mixer.Sound(asset_path(filename))
                sound.set_volume(volume)
                self.sounds[key] = sound
            except pygame.error:
                pass
        self.playlist = self.scan_music()
        self.using_folder = bool(self.playlist)
        if not self.playlist:
            self.playlist = [asset_path("music.wav")]
        self.play_next()

    @staticmethod
    def scan_music():
        """Every playable song in assets/music/, shuffled."""
        songs = []
        try:
            names = sorted(os.listdir(MUSIC_DIR))
        except OSError:
            return songs
        for name in names:
            if name.lower().endswith(MUSIC_EXTENSIONS):
                path = os.path.join(MUSIC_DIR, name)
                if os.path.isfile(path):
                    songs.append(path)
        random.shuffle(songs)
        return songs

    def current_song(self):
        if not self.playlist:
            return ""
        name = os.path.basename(self.playlist[self.track % len(self.playlist)])
        return os.path.splitext(name)[0]

    def play_next(self):
        """Start the next song; loops forever when the list runs out."""
        if not self.ok or not self.playlist:
            return
        self.track = (self.track + 1) % len(self.playlist)
        try:
            pygame.mixer.music.load(self.playlist[self.track])
            pygame.mixer.music.set_volume(0.0 if self.muted else self.volume)
            pygame.mixer.music.play(-1 if len(self.playlist) == 1 else 0)
        except pygame.error:
            pass

    def update(self):
        """Advance to the next track when one finishes."""
        if not self.ok or self.muted or pygame.mixer.music.get_busy():
            return
        if len(self.playlist) > 1:
            self.play_next()

    def play(self, key):
        if self.ok and not self.muted and key in self.sounds:
            self.sounds[key].play()

    def toggle_mute(self):
        self.muted = not self.muted
        if self.ok:
            pygame.mixer.music.set_volume(0.0 if self.muted else self.volume)


# ---------------------------------------------------------------------------
# small objects
# ---------------------------------------------------------------------------

class Starfield:
    """Three layers of stars drifting downwards."""

    def __init__(self):
        self.stars = []
        for speed, count, size in ((14, 46, 1), (34, 26, 2), (72, 14, 2)):
            for _ in range(count):
                self.stars.append([
                    random.uniform(0, WIDTH), random.uniform(0, HEIGHT),
                    speed, size, random.randint(60, 170),
                ])

    def update(self, dt):
        for star in self.stars:
            star[1] += star[2] * dt
            if star[1] > HEIGHT:
                star[1] -= HEIGHT
                star[0] = random.uniform(0, WIDTH)

    def draw(self, surface):
        for x, y, _, size, bright in self.stars:
            colour = (bright, bright, min(255, bright + 40))
            pygame.draw.circle(surface, colour, (int(x), int(y)), size)


class Particle:
    def __init__(self, x, y, vx, vy, colour, life=0.6, size=2, gravity=90):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.colour = colour
        self.life = life
        self.max_life = life
        self.size = size
        self.gravity = gravity

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += self.gravity * dt
        self.vx *= 0.985
        self.life -= dt

    def draw(self, surface):
        k = max(0.0, self.life / self.max_life)
        if k <= 0:
            return
        colour = tuple(int(c * k) for c in self.colour)
        radius = max(1, int((self.size + 1) * k))
        pygame.draw.circle(surface, colour, (int(self.x), int(self.y)), radius)


class Popup:
    """A little piece of text that floats up and fades away."""

    def __init__(self, text, x, y, colour, font, life=0.9):
        self.image = font.render(text, True, colour)
        self.x, self.y = x, y
        self.life = life
        self.max_life = life

    def update(self, dt):
        self.y -= 42 * dt
        self.life -= dt

    def draw(self, surface):
        self.image.set_alpha(int(255 * max(0, self.life) / self.max_life))
        surface.blit(self.image, self.image.get_rect(center=(self.x, self.y)))


class Bullet:
    def __init__(self, x, y, vx, vy, base_image, friendly, damage=1,
                 tint=None):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.friendly = friendly
        self.damage = damage
        self.radius = 6
        if tint is not None:
            # drone bolts get the drone's colour, not the player's
            base_image = paint_ship(base_image, tint)
        if abs(vx) > 1:
            self.image = pygame.transform.rotate(
                base_image, angle_to_rotate(vx, vy))
        else:
            self.image = base_image

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surface):
        rect = self.image.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(self.image, rect)


class Wingman:
    """A drone that flies beside you and fights on its own.

    Wingmen are permanent for the whole run: they survive hits and waves
    and are only lost when the level ends. There are three models, see
    WINGMEN: swift (rapid light shots), gunner (slow heavy plasma) and tank
    (shoots enemy bolts out of the air around you).
    """

    def __init__(self, game, side, kind=None):
        self.game = game
        self.side = side
        self.kind = kind if kind in WINGMEN else progress.drone(game.save)
        self.info = WINGMEN[self.kind]
        self.image = game.wingman_images[self.kind]
        # wingmen are built while the player is still being built
        owner = getattr(game, "player", None)
        self.x = (owner.x if owner else WIDTH / 2) + side * 48
        self.y = (owner.y if owner else HEIGHT - 110) + 18
        self.cool = random.uniform(0.15, 0.55)
        self.trail_timer = 0.0
        self.shield_cool = 0.0

    def update(self, dt):
        player = self.game.player
        target_x = player.x + self.side * 48
        target_y = player.y + 18
        follow = min(1.0, 9 * dt)
        self.x += (target_x - self.x) * follow
        self.y += (target_y - self.y) * follow
        self.x = max(16, min(WIDTH - 16, self.x))
        self.y = max(92, min(HEIGHT - 16, self.y))

        self.cool -= dt
        if self.cool <= 0:
            self.cool = self.info["cool"]
            self.game.bullets.append(Bullet(
                self.x, self.y - 16, self.side * 30, self.info["speed"],
                self.game.images["player_bolt"], True,
                damage=self.info["damage"], tint=self.info["tint"]))

        if self.info["shield"] > 0:
            self.shield_cool -= dt
            if self.shield_cool <= 0:
                self.shield_cool = 0.4
                self.clear_enemy_fire()

        self.trail_timer -= dt
        if self.trail_timer <= 0:
            self.trail_timer = 0.07
            self.game.particles.append(Particle(
                self.x + random.uniform(-4, 4), self.y + 17,
                random.uniform(-8, 8), random.uniform(60, 120),
                self.info["colour"], random.uniform(0.12, 0.24), 1, 0))

    def clear_enemy_fire(self):
        """The tank drone swats down hostile bolts flying past it."""
        reach = self.info["shield"]
        for bullet in self.game.bullets[:]:
            if bullet.friendly:
                continue
            if math.hypot(bullet.x - self.x, bullet.y - self.y) < reach:
                self.game.bullets.remove(bullet)
                self.game.spawn_explosion(bullet.x, bullet.y,
                                          self.info["colour"], 4)
                break

    def draw(self, surface):
        surface.blit(self.image, self.image.get_rect(
            center=(int(self.x), int(self.y))))


class Player:
    def __init__(self, game):
        self.game = game
        self.image = game.images["player"]
        self.x = WIDTH / 2
        self.y = HEIGHT - 110
        self.speed = 390
        self.radius = 19
        save = game.save

        # hangar upgrades bought with credits carry into every level
        self.fire_cool = 0.2 * (1.0 - 0.13 * progress.upgrade_level(save, "rate"))
        self.damage = 1 + progress.upgrade_level(save, "damage")
        self.lives = 3 + progress.upgrade_level(save, "hull")
        self.cool = 0
        self.invuln_until = 0
        # permanent power-ups: kept until something takes them away
        self.shield_charges = progress.upgrade_level(save, "shield")
        self.triple = False         # lost when you lose a life
        self.rapid = False          # lost when you lose a life
        self.wingmen = []           # lost only when the level ends
        self.drone = progress.drone(save)
        self.trail_timer = 0
        for _ in range(progress.upgrade_level(save, "wingmen")):
            self.add_wingman()

    def add_wingman(self, kind=None):
        if len(self.wingmen) >= MAX_WINGMEN:
            return False
        side = -1 if not self.wingmen else 1
        self.wingmen.append(Wingman(self.game, side, kind or self.drone))
        return True

    def clear_bonus_weapons(self):
        """Drop the upgrades that do not survive losing a life."""
        lost = []
        if self.triple:
            lost.append("TRIPLE SHOT")
            self.triple = False
        if self.rapid:
            lost.append("RAPID FIRE")
            self.rapid = False
        return lost

    def move(self, dx, dy, dt):
        length = math.hypot(dx, dy)
        if length > 0:
            dx, dy = dx / length, dy / length
            self.x += dx * self.speed * dt
            self.y += dy * self.speed * dt
        self.x = max(30, min(WIDTH - 30, self.x))
        self.y = max(105, min(HEIGHT - 38, self.y))
        self.trail_timer -= dt
        if self.trail_timer <= 0:
            self.trail_timer = 0.035
            for _ in range(2):
                self.game.particles.append(Particle(
                    self.x + random.uniform(-11, 11), self.y + 30,
                    random.uniform(-14, 14), random.uniform(70, 150),
                    random.choice([(255, 176, 82), (96, 210, 255)]),
                    random.uniform(0.15, 0.32), random.choice([1, 2]), 0))

    def try_shoot(self, firing, dt):
        self.cool = max(0.0, self.cool - dt)
        if not firing or self.cool > 0:
            return
        self.cool = self.fire_cool * (0.45 if self.rapid else 1.0)
        offsets = (-17, 0, 17) if self.triple else (0,)
        for offset in offsets:
            self.game.bullets.append(Bullet(
                self.x + offset, self.y - 32, 0, -720,
                self.game.images["player_bolt"], True,
                damage=self.damage))
        self.game.audio.play("laser")
        for _ in range(3):
            self.game.particles.append(Particle(
                self.x + random.uniform(-18, 18), self.y - 30,
                random.uniform(-30, 30), random.uniform(-140, -60),
                (190, 250, 255), 0.16, 1, 0))

    def is_invulnerable(self):
        return self.game.time < self.invuln_until

    def draw(self, surface):
        for wingman in self.wingmen:
            wingman.draw(surface)
        if self.is_invulnerable() and int(self.game.time * 14) % 2 == 0:
            return
        if self.shield_charges > 0:
            pulse = 2 + math.sin(self.game.time * 8) * 2
            pygame.draw.circle(surface, (70, 180, 255),
                               (int(self.x), int(self.y)), int(38 + pulse), 3)
            pygame.draw.circle(surface, (180, 240, 255),
                               (int(self.x), int(self.y)), int(44 + pulse), 1)
            if self.shield_charges > 1:
                pygame.draw.circle(surface, (140, 220, 255),
                                   (int(self.x), int(self.y)),
                                   int(50 + pulse), 1)
        surface.blit(self.image, self.image.get_rect(
            center=(int(self.x), int(self.y))))


class Enemy:
    def __init__(self, game, kind, x, level_id=1):
        info = ENEMIES[kind]
        self.game = game
        self.kind = kind
        self.info = info
        self.image = game.enemy_images[kind]
        self.base_x = x
        self.x = x
        self.y = -80
        self.t = random.uniform(0, 5)
        self.phase = random.uniform(0, math.tau)
        upgrades = getattr(game, "upgrade_power", 0)
        self.speed = info["speed"] * levels.speed_scale(level_id, upgrades)
        self.hp = max(1, round(info["hp"] * levels.hp_scale(level_id)))
        self.max_hp = self.hp
        self.radius = info["radius"]
        self.flash = 0
        self.fire_cool = random.uniform(
            info["fire_min"], info["fire_max"]) / levels.fire_scale(
                level_id, upgrades)

    def update(self, dt):
        self.t += dt
        self.y += self.speed * dt
        self.x = self.base_x + math.sin(
            self.t * self.info["sway"] + self.phase) * self.info["amp"]
        self.x = max(56, min(WIDTH - 56, self.x))
        self.flash = max(0, self.flash - dt)
        if 20 < self.y < HEIGHT * 0.7:
            self.fire_cool -= dt
            if self.fire_cool <= 0:
                self.fire_cool = random.uniform(
                    self.info["fire_min"], self.info["fire_max"])
                self.game.enemy_shoot(self)

    def draw(self, surface):
        if self.flash > 0:
            glow = pygame.Surface((self.radius * 3, self.radius * 3),
                                  pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 255, 255, 90),
                               (self.radius * 3 // 2, self.radius * 3 // 2),
                               self.radius + 4)
            surface.blit(glow, glow.get_rect(
                center=(int(self.x), int(self.y))))
        surface.blit(self.image, self.image.get_rect(
            center=(int(self.x), int(self.y))))
        if self.max_hp > 2 and self.hp < self.max_hp:
            width = 54
            x = self.x - width / 2
            y = self.y - self.radius - 16
            pygame.draw.rect(surface, (30, 20, 34), (x, y, width, 5))
            pygame.draw.rect(surface, (255, 110, 96), (
                x, y, width * self.hp / self.max_hp, 5))


class Prize:
    def __init__(self, game, kind, x, y=-40):
        self.game = game
        self.kind = kind
        self.image = game.prize_images[kind]
        self.x = x
        self.y = y
        self.t = random.uniform(0, 4)
        self.vy = 72
        self.radius = 30

    def update(self, dt):
        self.t += dt
        self.y += self.vy * dt
        self.x += math.sin(self.t * 2.2) * 24 * dt

    def draw(self, surface):
        glow = self.game.prize_glows[self.kind]
        glow.set_alpha(130 + int(40 * math.sin(self.t * 6)))
        surface.blit(glow, glow.get_rect(
            center=(int(self.x), int(self.y))))
        surface.blit(self.image, self.image.get_rect(
            center=(int(self.x), int(self.y))))
        label = self.game.fonts["tiny"].render(
            PRIZES[self.kind]["label"], True, PRIZES[self.kind]["colour"])
        surface.blit(label, label.get_rect(
            center=(int(self.x), int(self.y) + 34)))


# ---------------------------------------------------------------------------
# boss ships
# ---------------------------------------------------------------------------

def build_boss_surface(world):
    """Draw a capital ship for a world, in that world's colour."""
    colour = levels.WORLDS[world - 1]["colour"]
    dark = tuple(int(c * 0.35) for c in colour)
    mid = tuple(int(c * 0.62) for c in colour)
    surf = pygame.Surface((300, 190), pygame.SRCALPHA)
    cx = 150

    # rear prongs
    for side in (-1, 1):
        pygame.draw.polygon(surf, dark, [
            (cx + side * 138, 78), (cx + side * 96, 62),
            (cx + side * 92, 116), (cx + side * 132, 128)])
        pygame.draw.polygon(surf, mid, [
            (cx + side * 120, 80), (cx + side * 98, 70),
            (cx + side * 96, 112), (cx + side * 118, 120)], 2)

    # main hull
    pygame.draw.polygon(surf, (18, 22, 34), [
        (cx, 176), (cx - 52, 120), (cx - 44, 40), (cx - 18, 8),
        (cx + 18, 8), (cx + 44, 40), (cx + 52, 120)])
    pygame.draw.polygon(surf, mid, [
        (cx, 176), (cx - 52, 120), (cx - 44, 40), (cx - 18, 8),
        (cx + 18, 8), (cx + 44, 40), (cx + 52, 120)], 3)
    pygame.draw.polygon(surf, dark, [
        (cx - 34, 118), (cx - 26, 48), (cx + 26, 48), (cx + 34, 118),
        (cx, 150)])

    # armour plates
    for y in (58, 82, 106):
        pygame.draw.line(surf, mid, (cx - 32, y), (cx + 32, y), 2)
    # cockpit eye
    pygame.draw.circle(surf, (255, 236, 190), (cx, 92), 15)
    pygame.draw.circle(surf, colour, (cx, 92), 22, 2)
    pygame.draw.circle(surf, (255, 96, 110), (cx, 92), 7)
    # turrets
    for side in (-1, 1):
        for y in (118, 140):
            pygame.draw.circle(surf, dark, (cx + side * 30, y), 9)
            pygame.draw.circle(surf, colour, (cx + side * 30, y), 9, 1)
            pygame.draw.line(surf, dark, (cx + side * 30, y),
                             (cx + side * 30, y + 14), 4)
    # engine glow
    for side in (-1, 1):
        for y in (32, 46):
            pygame.draw.circle(surf, tuple(min(255, c + 60) for c in colour),
                               (cx + side * 14, y), 6)
    for _ in range(10):
        pygame.draw.line(surf, colour,
                         (cx - 8, 150 + random.randint(0, 20)),
                         (cx + 8, 158 + random.randint(0, 20)), 1)
    return surf


class Boss:
    """A capital ship with three attack phases and a health bar."""

    def __init__(self, game, info, level_id, world, upgrades=0):
        self.game = game
        self.info = info
        self.name = info["name"]
        self.level_id = level_id
        self.world = world
        self.colour = levels.WORLDS[world - 1]["colour"]
        self.image = game.boss_images[world]
        self.full_image = game.boss_full_images[world]
        self.hp = int(round(info["hp"] * (1.0 + min(0.25, 0.04 * upgrades))))
        self.max_hp = self.hp
        self.x = WIDTH / 2
        self.y = -120
        self.radius = 62
        self.t = 0.0
        self.enter = 0.0
        self.fire_cool = 1.6
        self.pattern = 0
        self.flash = 0.0
        self.dead = False
        self.minion_cool = 5.0
        self.drift = random.choice((-1, 1))

    @property
    def phase(self):
        ratio = self.hp / max(1, self.max_hp)
        if ratio > 0.66:
            return 1
        if ratio > 0.33:
            return 2
        return 3

    def update(self, dt):
        self.t += dt
        self.flash = max(0.0, self.flash - dt)
        if self.y < 185:
            self.y = min(185.0, self.y + 130 * dt)
            return
        span = (WIDTH - 320) / 2
        self.x = WIDTH / 2 + math.sin(self.t * 0.45) * span
        self.y = 185 + math.sin(self.t * 1.3) * 8

        self.fire_cool -= dt
        if self.fire_cool <= 0:
            self.attack()
        self.minion_cool -= dt
        if self.phase >= 2 and self.minion_cool <= 0 and len(self.game.enemies) < 4:
            self.minion_cool = 8.5
            self.game.spawn_enemy(random.choice(("raider", "interceptor")))

    def attack(self):
        phase = self.phase
        self.pattern += 1
        self.fire_cool = (2.2, 1.8, 1.4)[phase - 1]
        spread = (0.20, 0.30, 0.42)[phase - 1]
        shots = (3, 5, 5)[phase - 1]
        for shot in range(shots):
            offset = (shot - (shots - 1) / 2) * spread
            self.game.boss_fire(
                self, offset, speed=min(330, 195 + 9 * self.level_id))
        if phase == 3 and self.pattern % 3 == 0:
            self.ring()
        self.game.audio.play("enemy_laser")

    def ring(self):
        count = 12
        for index in range(count):
            angle = math.tau * index / count + self.t
            self.game.bullets.append(Bullet(
                self.x, self.y + 34,
                math.cos(angle) * 190, math.sin(angle) * 190,
                self.game.images["enemy_bolt"], False,
                damage=1))

    def hit(self, damage):
        self.hp -= damage
        self.flash = 0.08
        if self.hp <= 0 and not self.dead:
            self.dead = True
            self.game.kill_boss(self)
            return True
        return False

    def draw(self, surface):
        image = self.image
        if self.flash > 0:
            image = self.full_image
        surface.blit(image, image.get_rect(
            center=(int(self.x), int(self.y))))
        if self.phase >= 2:
            pulse = int(60 + 40 * math.sin(self.t * 6))
            pygame.draw.circle(surface, (*self.colour,), (
                int(self.x), int(self.y) + 8), int(self.radius + pulse / 8), 1)


# ---------------------------------------------------------------------------
# the game
# ---------------------------------------------------------------------------

class Game:
    def __init__(self, fullscreen=None):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.fullscreen = False
        if fullscreen is None:
            fullscreen = "--fullscreen" in sys.argv
        self.window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        # The game is drawn to a fixed 900x640 canvas, which is then scaled
        # to the window. That keeps every layout identical in fullscreen.
        self.canvas = pygame.Surface((WIDTH, HEIGHT)).convert()
        self.screen = self.canvas
        pygame.display.set_caption("Space Defenders")
        self.clock = pygame.time.Clock()
        if fullscreen:
            self.set_fullscreen(True)

        if not os.path.exists(asset_path("nebula.png")):
            sys.exit("Missing assets. Run: python make_assets.py")

        self.audio = Audio()
        self.fonts = {
            "huge": pygame.font.Font(None, 112),
            "big": pygame.font.Font(None, 64),
            "mid": pygame.font.Font(None, 38),
            "small": pygame.font.Font(None, 26),
            "tiny": pygame.font.Font(None, 19),
        }
        for font in self.fonts.values():
            font.set_bold(True)

        self.raw_player = scaled(pygame.image.load(
            asset_path("player_ship.png")).convert_alpha(), 64)
        self.raw_wingman = scaled(pygame.image.load(
            asset_path("wingman_ship.png")).convert_alpha(), 38)
        self.images = {
            "player": self.raw_player,
            "wingman": self.raw_wingman,
            "player_bolt": scaled(pygame.image.load(
                asset_path("player_bolt.png")).convert_alpha(), 14, 26),
            "enemy_bolt": scaled(pygame.image.load(
                asset_path("enemy_bolt.png")).convert_alpha(), 15, 26),
        }
        self.enemy_images = {}
        for kind, info in ENEMIES.items():
            raw = pygame.image.load(
                asset_path(info["image"] + ".png")).convert_alpha()
            self.enemy_images[kind] = scaled(raw, info["size"])
        self.wingman_images = {}
        for kind, info in WINGMEN.items():
            self.wingman_images[kind] = paint_ship(
                scaled(self.raw_wingman, 36), info["tint"])
        self.boss_images = {}
        self.boss_full_images = {}
        for world in range(1, len(levels.WORLDS) + 1):
            raw = build_boss_surface(world)
            self.boss_images[world] = scaled(raw, 250)
            flash = raw.copy()
            flash.fill((90, 90, 90, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self.boss_full_images[world] = scaled(flash, 250)

        self.prize_images = {}
        self.prize_glows = {}
        self.hud_icons = {}
        self.title_prizes = {}
        for kind, info in PRIZES.items():
            raw = pygame.image.load(
                asset_path("prize_" + kind + ".png")).convert_alpha()
            self.prize_images[kind] = scaled(raw, 50)
            self.prize_glows[kind] = make_glow(info["colour"])
            self.hud_icons[kind] = scaled(raw, 26)
            self.title_prizes[kind] = scaled(raw, 46)

        self.bg = pygame.image.load(
            asset_path("nebula.png")).convert()
        self.title_player = scaled(self.images["player"], 108)
        self.title_enemies = {
            "raider": scaled(self.enemy_images["raider"], 68),
            "interceptor": scaled(self.enemy_images["interceptor"], 68),
            "juggernaut": scaled(self.enemy_images["juggernaut"], 78),
        }
        self.world = pygame.Surface((WIDTH, HEIGHT)).convert()
        self.veil = pygame.Surface((WIDTH, HEIGHT))
        self.veil.fill((2, 5, 16))
        self.veil.set_alpha(60)
        self.hud_bar = pygame.Surface((WIDTH, 70), pygame.SRCALPHA)
        self.hud_bar.fill((4, 8, 20, 170))
        pygame.draw.line(self.hud_bar, (60, 190, 220, 80),
                         (0, 69), (WIDTH, 69), 2)
        self.life_icon = scaled(self.images["player"], 26)
        self.title_player = scaled(self.images["player"], 108)
        pygame.display.set_icon(self.images["player"])
        self.wheel = None
        self.hex_input = ""
        self.paint_hex = progress.DEFAULT_PAINT

        self.stars = Starfield()
        self.best = load_best()
        self.save = progress.load()
        self.upgrade_power = progress.upgrade_power(self.save)
        self.autopilot = False
        self.gamepad = Gamepad()
        self.notice = ""
        self.notice_timer = 0.0
        if self.gamepad.connected:
            self.notice = "GAMEPAD CONNECTED"
            self.notice_timer = 4.0
        self.reward_time = 0.0
        self.reward_shown = False
        self.reward_photo = None
        self.reward_photo_path = None
        self.reward_card = None
        self.reward_caption = REWARD_CAPTIONS[0]
        self.sparkles = []
        self.load_reward_photo()
        self.bg_offset = 0.0
        self.title_time = 0.0

        # menus and level flow
        self.level_id = 1
        self.level = levels.get(1)
        self.wave_index = 0
        self.map_index = 1
        self.menu_index = 0
        self.upgrade_index = 0
        self.result = {}
        self.result_time = 0.0
        self.stars_shown = 0
        self.mouse = (0, 0)
        self.last_mouse = (0, 0)
        self.menu_stack = []        # where each sub-screen came from
        self.request_quit = False
        self.hover = None
        self.title_options = ("PLAY", "HANGAR", "BATTLE PASS",
                              "DRONES", "PAINT SHOP", "EXIT")
        self.drone_index = progress.DRONES.index(progress.drone(self.save))
        self.pick_colour = hex_rgb(progress.paint(self.save))
        self.paint_value = 1.0
        self.painting = None          # "wheel", "value" or None
        self.boss = None
        self.boss_pending = False
        self.boss_timer = 0.0
        self.fail_reason = "HULL LOST"
        self.state = "title"
        self.apply_paint(progress.paint(self.save), remember=False)
        self.reset()

    # -- setup -------------------------------------------------------------

    def apply_paint(self, hex_code, remember=True):
        """Repaint the player's ship and every screen that shows it."""
        colour = hex_rgb(hex_code, hex_rgb(progress.DEFAULT_PAINT))
        self.images["player"] = paint_ship(self.raw_player, colour)
        self.life_icon = scaled(self.images["player"], 26)
        self.title_player = scaled(self.images["player"], 108)
        if remember:
            pygame.display.set_icon(self.images["player"])
        self.paint_hex = rgb_hex(*colour)
        self.pick_colour = colour
        self.paint_value = max(
            0.35, max(colour) / 255.0 if max(colour) else 1.0)
        player = getattr(self, "player", None)
        if player is not None:
            player.image = self.images["player"]
        if remember:
            progress.set_paint(self.save, self.paint_hex)
        return True

    def reset(self):
        self.player = Player(self)
        self.bullets = []
        self.enemies = []
        self.prizes = []
        self.particles = []
        self.popups = []
        self.score = 0
        self.streak = 0
        self.best_streak = 0
        self.next_prize = 5
        self.wave = 0
        self.wave_index = 0
        self.spawn_queue = []
        self.spawn_left = 0
        self.spawn_timer = 0
        self.wave_pause = 1.5
        self.time = 0.0
        self.shake = 0.0
        self.banner = ""
        self.banner_timer = 0.0
        self.time_left = float(self.level.get("time", levels.TIME_LIMIT))
        self.boss = None
        self.boss_pending = False
        self.boss_timer = 0.0
        self.fail_reason = "HULL LOST"
        self.game_over_time = 0.0
        self.reward_shown = False
        self.reward_time = 0.0
        self.result = {}
        self.result_time = 0.0
        self.stars_shown = 0
        self.sparkles = []

    def start_level(self, level_id):
        """Load a mission and drop the player straight into its first wave."""
        self.level_id = max(1, min(levels.MAX_LEVEL, int(level_id)))
        self.level = levels.get(self.level_id)
        self.map_index = self.level_id
        self.menu_stack = []
        self.reset()
        self.state = "playing"
        self.wave = 1
        self.begin_wave()

    def start_game(self):
        """Backwards-compatible shorthand: play the current level."""
        self.start_level(self.level_id)

    def begin_wave(self):
        spec = self.level["waves"][self.wave_index]
        self.spawn_queue = []
        for kind, count in spec.items():
            if kind == "gap":
                continue
            self.spawn_queue.extend([kind] * int(count))
        random.shuffle(self.spawn_queue)
        self.spawn_left = len(self.spawn_queue)
        self.spawn_timer = 0.8
        self.wave_pause = 2.0
        last_wave = self.wave_index == len(self.level["waves"]) - 1
        if last_wave and self.level.get("boss") and self.boss is None:
            self.boss_pending = True
            self.boss_timer = 1.2
            self.banner = "WARNING  -  " + self.level["boss"]["name"]
        else:
            self.banner = "WAVE {:02d}/{:02d}".format(
                self.wave_index + 1, len(self.level["waves"]))
        self.banner_timer = 2.6
        self.audio.play("wave")

    def next_wave_or_finish(self):
        """All enemies from this wave are gone: advance or win the level."""
        self.wave_index += 1
        if self.wave_index >= len(self.level["waves"]):
            self.complete_level()
            return
        self.wave += 1
        self.begin_wave()

    # -- input -------------------------------------------------------------

    def read_input(self):
        if self.autopilot:
            return self.autopilot_input()
        keys = pygame.key.get_pressed()
        dx = int(keys[pygame.K_d] or keys[pygame.K_RIGHT])
        dx -= int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = int(keys[pygame.K_s] or keys[pygame.K_DOWN])
        dy -= int(keys[pygame.K_w] or keys[pygame.K_UP])
        firing = keys[pygame.K_SPACE]
        pad_x, pad_y = self.gamepad.move()
        if pad_x or pad_y:
            dx, dy = pad_x, pad_y
        return dx, dy, firing or self.gamepad.fire()

    def autopilot_input(self):
        """Simple bot used for testing, balance runs and screenshots.

        It tracks targets, chases prizes and strafes away from incoming
        bolts in both axes, so headless balance runs behave like a player
        who can actually dodge.
        """
        player = self.player
        dx = dy = 0.0
        target = None
        candidates = list(self.enemies)
        if self.boss is not None and not self.boss.dead:
            candidates.append(self.boss)
        for enemy in candidates:
            if target is None or enemy.y > target.y:
                target = enemy
        if target is not None:
            aim = getattr(target, "y", 200)
            if abs(target.x - player.x) > 12 and aim < player.y - 90:
                dx = 1 if target.x > player.x else -1
            if aim > 300 and player.y > 420:
                dy = -0.4               # ease up a little to close the range
            if self.boss is not None and player.y < 380:
                dy = 1                  # never drift above the capital ship
        if self.prizes:
            nearest = min(self.prizes, key=lambda p: abs(p.x - player.x))
            if abs(nearest.x - player.x) > 10:
                dx = 1 if nearest.x > player.x else -1

        # steer away from bolts that are about to arrive
        threat_x = threat_y = 0.0
        for bullet in self.bullets:
            if bullet.friendly:
                continue
            gap = player.y - bullet.y
            if not (-40 < gap < 230):
                continue
            offset_x = bullet.x - player.x
            offset_y = bullet.y - player.y
            if abs(offset_x) < 66 and abs(offset_y) < 190:
                reach = 70 - abs(offset_x)
                threat_x += (1 if offset_x > 0 else -1) * reach
                threat_y += 1 if offset_y > -60 else -1
        if threat_x:
            dx = -1 if threat_x > 0 else 1
        if threat_y:
            dy = -1 if threat_y > 0 else 1
        dy = max(-1.0, min(1.0, dy))
        return dx, dy, True

    def handle_action(self, action):
        """Run one menu action from a key or a controller button.

        Returns False when the player asked to quit the game.
        """
        if action == "mute":
            self.audio.toggle_mute()
            return True
        if action == "fullscreen":
            self.set_fullscreen(not self.fullscreen)
            return True
        if action == "nextsong":
            self.audio.play_next()
            self.notice = "NOW PLAYING: " + self.audio.current_song().upper()
            self.notice_timer = 3.0
            return True
        if action in ("menu_left", "menu_right", "menu_up", "menu_down"):
            if self.state == "drones":
                step = -1 if action in ("menu_left", "menu_up") else 1
                if action in ("menu_up", "menu_down"):
                    step *= 3
                self.drone_index = (self.drone_index + step) % len(DRONE_ORDER)
                self.equip_drone(self.drone_index)
                return True
            if action in ("menu_left", "menu_right"):
                return self.move_menu(-1 if action == "menu_left" else 1)
            step = -1 if action == "menu_up" else 1
            if self.state in ("upgrades", "title"):
                return self.move_menu(step)
            if self.state == "map":
                return self.jump_map_row(step)
            return True

        if self.state == "title":
            if action in ("confirm", "pause"):
                return self.choose_title_option()
            elif action == "back":
                return False
        elif self.state == "map":
            if action in ("confirm", "pause"):
                self.start_level(self.map_index)
            elif action == "back":
                self.state = "title"
            elif action == "upgrades":
                self.open_upgrades("map")
            elif action == "battlepass":
                self.open_battlepass("map")
            elif action == "drones":
                self.open_drones("map")
            elif action == "paint":
                self.open_paint("map")
        elif self.state == "upgrades":
            if action == "upgrades":
                self.state = "upgrades"
            elif action == "confirm":
                self.buy_selected_upgrade()
            elif action == "drones":
                self.open_drones("upgrades")
            elif action == "paint":
                self.open_paint("upgrades")
            elif action == "back":
                self.leave_screen()
        elif self.state == "battlepass":
            if action in ("battlepass", "back"):
                self.leave_screen()
        elif self.state == "drones":
            if action in ("menu_left", "menu_right"):
                pass
            elif action in ("confirm", "pause"):
                self.equip_drone(self.drone_index)
            elif action == "back":
                self.leave_screen()
        elif self.state == "paint":
            if action == "back":
                self.leave_screen()
                self.hex_input = ""
            elif action == "confirm":
                self.leave_screen()
        elif self.state == "playing":
            if action in ("pause", "back"):
                self.state = "paused"
        elif self.state == "paused":
            if action in ("pause", "confirm", "back"):
                self.state = "playing"
        elif self.state == "levelcomplete":
            if action in ("confirm", "pause"):
                self.next_level_or_map()
            elif action == "restart":
                self.retry_level()
            elif action == "back":
                self.go_to_map()
        elif self.state == "gameover":
            if action in ("confirm", "pause", "restart"):
                self.retry_level()
            elif action == "back":
                self.go_to_map()
        return True

    def choose_title_option(self):
        option = self.title_options[self.menu_index]
        if option == "EXIT":
            self.request_quit = True
            return True
        if option == "PLAY":
            self.state = "map"
            self.map_index = progress.highest_unlocked(
                self.save, levels.MAX_LEVEL)
        elif option == "HANGAR":
            self.open_upgrades("title")
        elif option == "BATTLE PASS":
            self.open_battlepass("title")
        elif option == "DRONES":
            self.open_drones("title")
        else:
            self.open_paint("title")
        return True

    def push_screen(self, source):
        """Remember which screen a sub-screen should return to.

        Screens can be opened from each other (hangar -> drones -> paint),
        so the way back is a stack. Using one "last screen" string meant
        that opening drones from the hangar made the hangar itself the
        return target, and Back then re-opened the hangar forever.
        """
        known = ("title", "map", "upgrades", "battlepass", "drones", "paint")
        if source in known and (not self.menu_stack
                                or self.menu_stack[-1] != source):
            self.menu_stack.append(source)
        del self.menu_stack[:-8]

    def leave_screen(self):
        """Pop one screen off the way-back stack."""
        self.state = self.menu_stack.pop() if self.menu_stack else "title"
        return self.state

    def open_upgrades(self, source):
        self.push_screen(source)
        self.state = "upgrades"
        self.upgrade_index = 0

    def open_battlepass(self, source):
        self.push_screen(source)
        self.state = "battlepass"

    def open_drones(self, source):
        self.push_screen(source)
        self.state = "drones"
        self.drone_index = DRONE_ORDER.index(progress.drone(self.save))

    def open_paint(self, source):
        self.push_screen(source)
        self.state = "paint"
        self.hex_input = ""
        colour = hex_rgb(self.paint_hex)
        hue, sat, _ = colorsys.rgb_to_hsv(*[c / 255 for c in colour])
        self._wheel_angle = (hue, sat)
        self.ensure_wheel()

    def equip_drone(self, index):
        kind = DRONE_ORDER[index % len(DRONE_ORDER)]
        progress.set_drone(self.save, kind)
        self.drone_index = index % len(DRONE_ORDER)
        if hasattr(self, "player"):
            self.player.drone = kind
        self.audio.play("powerup")
        self.notice = WINGMEN[kind]["name"] + " EQUIPPED"
        self.notice_timer = 2.5

    def move_menu(self, step):
        """Left/right navigation in whichever menu is open."""
        if self.state == "title":
            self.menu_index = (self.menu_index + step) % len(self.title_options)
        elif self.state == "map":
            tried = self.map_index + step
            if tried < 1:
                tried = 1
            if tried > levels.MAX_LEVEL:
                tried = levels.MAX_LEVEL
            if progress.is_unlocked(self.save, tried, levels.MAX_LEVEL):
                self.map_index = tried
        elif self.state == "upgrades":
            keys = progress.UPGRADE_ORDER
            self.upgrade_index = (self.upgrade_index + step) % len(keys)
        return True

    def jump_map_row(self, step):
        """Up/down on the level map skips a whole row of four levels."""
        tried = self.map_index + step * 5
        tried = max(1, min(levels.MAX_LEVEL, tried))
        while tried > 1 and not progress.is_unlocked(
                self.save, tried, levels.MAX_LEVEL):
            tried -= 1
        self.map_index = tried
        return True

    def buy_selected_upgrade(self):
        key = progress.UPGRADE_ORDER[self.upgrade_index]
        if progress.buy(self.save, key):
            self.audio.play("powerup")
            self.notice = progress.UPGRADES[key]["name"] + " UPGRADED"
            self.player = Player(self)      # apply it right away
        else:
            self.audio.play("hit")
            self.notice = "NOT ENOUGH CREDITS"
        self.notice_timer = 3.0

    def next_level_or_map(self):
        if self.level_id < levels.MAX_LEVEL:
            self.start_level(self.level_id + 1)
        else:
            self.go_to_map()

    def handle_events(self):
        if self.request_quit:
            return False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.VIDEORESIZE and not self.fullscreen:
                self.window = pygame.display.set_mode(
                    (max(640, event.w), max(400, event.h)), pygame.RESIZABLE)
            if event.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
                self.gamepad.refresh()
                if event.type == pygame.JOYDEVICEADDED:
                    self.notice = "GAMEPAD CONNECTED"
                    self.notice_timer = 3.5
                    if self.state != "playing":
                        self.audio.play("powerup")
                else:
                    self.notice = "GAMEPAD DISCONNECTED"
                    self.notice_timer = 3.0
            if event.type == pygame.DROPFILE:
                if self.set_reward_photo(event.file):
                    self.notice = "REWARD PHOTO SET"
                else:
                    self.notice = "COULD NOT READ THAT IMAGE"
                self.notice_timer = 4.0
            if event.type == pygame.MOUSEMOTION:
                self.mouse = self.to_canvas(event.pos)
                self.last_mouse = self.mouse
                self.hover = self.hit_test(self.mouse)
                if self.painting == "wheel":
                    self.remember_wheel(self.mouse)
                    self.apply_paint(self.current_hsv_hex())
                elif self.painting == "value":
                    self.set_paint_value(self.mouse)
            if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                self.painting = None
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == "reward":
                    if self.reward_time > 0.5:
                        self.close_reward()
                    continue
                self.last_mouse = self.to_canvas(event.pos)
                spot = self.hit_test(self.last_mouse)
                if spot:
                    self.click(spot)

            if self.state == "reward":
                # any key or controller button closes the pop-up
                if (event.type in (pygame.KEYDOWN, pygame.JOYBUTTONDOWN)
                        and self.reward_time > 0.5):
                    self.close_reward()
                continue

            if event.type == pygame.KEYDOWN and self.state == "paint":
                # typing six hex digits sets the hull colour exactly
                if event.key == pygame.K_BACKSPACE:
                    self.hex_input = self.hex_input[:-1]
                    continue
                if event.key == pygame.K_DELETE:
                    self.hex_input = ""
                    continue
                char = getattr(event, "unicode", "").upper()
                if len(char) == 1 and char in "0123456789ABCDEF":
                    if len(self.hex_input) >= 6:
                        self.hex_input = ""
                    self.hex_input += char
                    if len(self.hex_input) == 6:
                        self.apply_paint("#" + self.hex_input)
                        self.audio.play("powerup")
                    continue

            action = None
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    action = "fullscreen"
                elif event.key == pygame.K_n:
                    action = "nextsong"
                elif event.key == pygame.K_LEFT:
                    action = "menu_left"
                elif event.key == pygame.K_RIGHT:
                    action = "menu_right"
                elif event.key == pygame.K_UP:
                    action = "menu_up"
                elif event.key == pygame.K_DOWN:
                    action = "menu_down"
                elif event.key == pygame.K_u:
                    action = "upgrades"
                elif event.key == pygame.K_b:
                    action = "battlepass"
                else:
                    action = KEY_ACTIONS.get(event.key)
            elif event.type == pygame.JOYBUTTONDOWN:
                if event.button in (4, 5):        # bumpers page the menus
                    action = "menu_left" if event.button == 4 else "menu_right"
                else:
                    action = BUTTON_ACTIONS.get(event.button)
            elif event.type == pygame.JOYHATMOTION:
                x, _ = event.value
                if x:
                    action = "menu_left" if x < 0 else "menu_right"
            if action and not self.handle_action(action):
                return False
        return True

    # -- mouse helpers -----------------------------------------------------

    def native_size(self):
        """The real resolution of the monitor, not a guess."""
        try:
            sizes = pygame.display.get_desktop_sizes()
        except (AttributeError, pygame.error):
            sizes = []
        if sizes:
            return sizes[0]
        info = pygame.display.Info()
        if info.current_w > 0 and info.current_h > 0:
            return (info.current_w, info.current_h)
        return (WIDTH, HEIGHT)

    def set_fullscreen(self, enabled):
        """True fullscreen at the monitor's own resolution.

        The 900x640 canvas is scaled up (never stretched) to fill as much of
        the screen as keeps the aspect ratio, with black bars if needed.
        """
        self.fullscreen = bool(enabled)
        try:
            if self.fullscreen:
                target = self.native_size()
                self.window = pygame.display.set_mode(target, pygame.FULLSCREEN)
                self._scaled = None
            else:
                self.window = pygame.display.set_mode((WIDTH, HEIGHT),
                                                      pygame.RESIZABLE)
        except pygame.error:
            # some drivers refuse the desktop size: fall back to SCALED
            try:
                if self.fullscreen:
                    self.window = pygame.display.set_mode(
                        self.native_size(), pygame.FULLSCREEN | pygame.SCALED)
                else:
                    self.window = pygame.display.set_mode(
                        (WIDTH, HEIGHT), pygame.RESIZABLE)
            except pygame.error:
                self.fullscreen = False
                self.window = pygame.display.set_mode((WIDTH, HEIGHT),
                                                      pygame.RESIZABLE)
        if self.fullscreen:
            self.notice = "FULLSCREEN {}x{}".format(*self.window.get_size())
            self.notice_timer = 2.5
        return self.fullscreen

    def viewport(self):
        """Where the 900x640 canvas sits inside the window (letterboxed)."""
        win_w, win_h = self.window.get_size()
        scale = min(win_w / WIDTH, win_h / HEIGHT)
        width, height = int(WIDTH * scale), int(HEIGHT * scale)
        return pygame.Rect((win_w - width) // 2, (win_h - height) // 2,
                           width, height)

    def to_canvas(self, pos):
        """Turn a window mouse position into a position on the canvas."""
        rect = self.viewport()
        if rect.width <= 0 or rect.height <= 0:
            return (0, 0)
        x = (pos[0] - rect.x) * WIDTH / rect.width
        y = (pos[1] - rect.y) * HEIGHT / rect.height
        return (int(x), int(y))

    def present(self):
        """Scale the canvas into the window each frame."""
        self.window.fill((0, 0, 0))
        rect = self.viewport()
        if rect.size == (WIDTH, HEIGHT):
            self.window.blit(self.canvas, rect.topleft)
        else:
            # keep one reusable surface so fullscreen stays smooth
            if getattr(self, "_scaled", None) is None or \
                    self._scaled.get_size() != rect.size:
                self._scaled = pygame.Surface(rect.size).convert()
            pygame.transform.smoothscale(self.canvas, rect.size, self._scaled)
            self.window.blit(self._scaled, rect.topleft)
        pygame.display.flip()

    # -- clickable areas ---------------------------------------------------

    def title_button_rect(self, index):
        """Two columns of three buttons under the logo."""
        column = index % 2
        row = index // 2
        width = 244
        gap = 16
        left = WIDTH // 2 - width - gap // 2
        return pygame.Rect(left + column * (width + gap), 268 + row * 42,
                           width, 36)

    def map_node_rect(self, level_id):
        """Where a level node sits on the map (shared by drawing and clicks)."""
        index = level_id - 1
        column = index % 5
        row = index // 5
        x = 172 + column * 136 + (18 if row % 2 else 0)
        y = 96 + row * 112
        return pygame.Rect(x, y, 84, 84)

    def hotspots(self):
        spots = {}
        if self.state == "title":
            for i, label in enumerate(self.title_options):
                spots["title:%d" % i] = self.title_button_rect(i)
        elif self.state == "map":
            for level_id in range(1, levels.MAX_LEVEL + 1):
                spots["level:%d" % level_id] = self.map_node_rect(level_id)
            spots["action:upgrades"] = pygame.Rect(32, 578, 200, 44)
            spots["action:battlepass"] = pygame.Rect(246, 578, 214, 44)
            spots["action:back"] = pygame.Rect(WIDTH - 136, 578, 110, 44)
        elif self.state == "drones":
            for index in range(len(DRONE_ORDER)):
                spots["drone:%d" % index] = pygame.Rect(
                    70 + index * 262, 110, 240, 372)
            spots["action:back"] = pygame.Rect(WIDTH // 2 - 90, 552, 180, 44)
        elif self.state == "paint":
            spots["action:wheel"] = pygame.Rect(
                self.wheel_centre()[0] - self.wheel_radius(),
                self.wheel_centre()[1] - self.wheel_radius(),
                self.wheel_radius() * 2, self.wheel_radius() * 2)
            spots["action:value"] = self.value_rect()
            for index in range(len(progress.PAINT_PRESETS)):
                spots["paint:%d" % index] = pygame.Rect(
                    452 + index * 64, 440, 56, 28)
            spots["action:back"] = pygame.Rect(WIDTH // 2 - 190, 540, 180, 44)
            spots["action:resetpaint"] = pygame.Rect(
                WIDTH // 2 + 10, 540, 180, 44)
        elif self.state == "upgrades":
            for i in range(len(progress.UPGRADE_ORDER)):
                spots["upgrade:%d" % i] = pygame.Rect(
                    96, 128 + i * 74, WIDTH - 192, 64)
            spots["action:drones"] = pygame.Rect(
                WIDTH // 2 - 290, 548, 180, 44)
            spots["action:paint"] = pygame.Rect(
                WIDTH // 2 - 96, 548, 180, 44)
            spots["action:back"] = pygame.Rect(
                WIDTH // 2 + 98, 548, 180, 44)
        elif self.state == "battlepass":
            spots["action:back"] = pygame.Rect(WIDTH // 2 - 90, 582, 180, 38)
        elif self.state == "levelcomplete":
            spots["action:next"] = pygame.Rect(WIDTH // 2 - 196, 470, 180, 46)
            spots["action:retry"] = pygame.Rect(WIDTH // 2 + 16, 470, 180, 46)
            spots["action:map"] = pygame.Rect(WIDTH // 2 - 90, 526, 180, 38)
        elif self.state == "gameover":
            spots["action:retry"] = pygame.Rect(WIDTH // 2 - 196, 456, 180, 46)
            spots["action:map"] = pygame.Rect(WIDTH // 2 + 16, 456, 180, 46)
        elif self.state == "paused":
            spots["action:resume"] = pygame.Rect(WIDTH // 2 - 130, 356, 260, 46)
            spots["action:map"] = pygame.Rect(WIDTH // 2 - 130, 412, 260, 46)
        return spots

    def hit_test(self, point):
        for name, rect in self.hotspots().items():
            if rect.collidepoint(point):
                return name
        return None

    def click(self, spot):
        """Mouse click on a menu hotspot."""
        if self.state == "reward":
            if self.reward_time > 0.5:
                self.close_reward()
            return
        if self.state == "paint":
            if spot == "action:wheel":
                self.painting = "wheel"
                self.remember_wheel(self.last_mouse)
                self.remember_wheel(self.last_mouse)
                self.apply_paint(self.current_hsv_hex())
                return
            if spot == "action:value":
                self.painting = "value"
                self.set_paint_value(self.last_mouse)
                return
        kind, _, value = spot.partition(":")
        self.audio.play("powerup")
        if kind == "title":
            self.menu_index = int(value)
            self.choose_title_option()
        elif kind == "level":
            level_id = int(value)
            if progress.is_unlocked(self.save, level_id, levels.MAX_LEVEL):
                self.map_index = level_id
                self.start_level(level_id)
            else:
                self.audio.play("hit")
                self.notice = "CLEAR LEVEL %02d FIRST" % (level_id - 1)
                self.notice_timer = 2.5
        elif kind == "upgrade":
            self.upgrade_index = int(value)
            self.buy_selected_upgrade()
        elif kind == "drone":
            self.equip_drone(int(value))
        elif kind == "paint":
            colour = progress.PAINT_PRESETS[int(value)][1]
            self.apply_paint(colour)
            self.hex_input = ""
            self.audio.play("powerup")
        elif kind == "action":
            if value == "upgrades":
                self.open_upgrades(self.state)
            elif value == "battlepass":
                self.open_battlepass(self.state)
            elif value == "drones":
                self.open_drones(self.state)
            elif value == "paint":
                self.open_paint(self.state)
            elif value == "back":
                if self.state in ("upgrades", "battlepass", "drones", "paint"):
                    leaving_paint = self.state == "paint"
                    self.leave_screen()
                    if leaving_paint:
                        self.hex_input = ""
                else:
                    self.state = "title"
            elif value == "next":
                self.next_level_or_map()
            elif value == "retry":
                self.retry_level()
            elif value == "resume":
                self.state = "playing"
            elif value == "resetpaint":
                self.apply_paint(progress.DEFAULT_PAINT)
                self.hex_input = ""
            elif value == "map":
                self.go_to_map()

    # -- spawning ----------------------------------------------------------

    def pick_enemy_kind(self):
        """Legacy helper kept for tests: a sensible random enemy for a wave."""
        choices = [("raider", 8)]
        if self.wave >= 2:
            choices.append(("interceptor", 3 + self.wave))
        if self.wave >= 3:
            choices.append(("juggernaut", 1 + self.wave // 2))
        kinds = [c[0] for c in choices]
        weights = [c[1] for c in choices]
        return random.choices(kinds, weights)[0]

    def spawn_enemy(self, kind=None):
        if kind is None:
            kind = (self.spawn_queue.pop() if self.spawn_queue
                    else self.pick_enemy_kind())
        x = random.uniform(100, WIDTH - 100)
        self.enemies.append(Enemy(self, kind, x, self.level_id))

    def enemy_shoot(self, enemy):
        if self.state != "playing":
            return
        speed = 240 + 22 * self.level_id
        dx = self.player.x - enemy.x
        dy = self.player.y - enemy.y
        dist = max(1, math.hypot(dx, dy))
        directions = [(dx / dist, dy / dist)]
        if enemy.kind == "juggernaut":
            directions = []
            for spread in (-0.28, 0, 0.28):
                a = math.atan2(dy, dx) + spread
                directions.append((math.cos(a), math.sin(a)))
        for vx, vy in directions:
            self.bullets.append(Bullet(
                enemy.x, enemy.y + enemy.radius * 0.6,
                vx * speed, max(140, vy * speed),
                self.images["enemy_bolt"], False))
        self.audio.play("enemy_laser")

    def boss_fire(self, boss, offset, speed=260):
        """A boss bolt aimed at the player, nudged by `offset` radians."""
        if boss.dead:
            return
        dx = self.player.x - boss.x
        dy = self.player.y - boss.y
        angle = math.atan2(dy, dx) + offset
        self.bullets.append(Bullet(
            boss.x, boss.y + 30,
            math.cos(angle) * speed, max(120, math.sin(angle) * speed),
            self.images["enemy_bolt"], False, damage=1))

    def kill_boss(self, boss):
        """The capital ship goes down: big payout, then the mission ends."""
        self.boss = None
        self.score += boss.info["score"] * self.multiplier()
        self.add_popup("+" + str(boss.info["score"] * self.multiplier()),
                       boss.x, boss.y, YELLOW, "big")
        for _ in range(6):
            self.spawn_explosion(
                boss.x + random.uniform(-90, 90),
                boss.y + random.uniform(-60, 60),
                random.choice((YELLOW, ORANGE, boss.colour)), 26)
        self.shake = 26
        self.audio.play("explosion")
        self.bullets = [b for b in self.bullets if b.friendly]
        self.available_prizes() and self.drop_prize()
        self.banner = "{} DESTROYED".format(boss.name)
        self.banner_timer = 3.0

    def available_prizes(self):
        """Only offer upgrades the player can actually use."""
        player = self.player
        kinds = []
        if player.shield_charges < MAX_SHIELDS:
            kinds.append("shield")
        if not player.triple:
            kinds.append("triple")
        if not player.rapid:
            kinds.append("rapid")
        if len(player.wingmen) < MAX_WINGMEN:
            kinds.append("wingman")
        if player.lives < 5:
            kinds.append("repair")
        return kinds

    def drop_prize(self):
        kinds = self.available_prizes() or ["repair"]
        kind = random.choice(kinds)
        self.prizes.append(Prize(self, kind, random.uniform(160, WIDTH - 160)))
        self.banner = "{} KILL STREAK - PRIZE INCOMING".format(self.streak)
        self.banner_timer = 2.6
        self.audio.play("streak")

    # -- effects -----------------------------------------------------------

    def spawn_explosion(self, x, y, colour, count=18):
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(40, 280)
            self.particles.append(Particle(
                x, y, math.cos(angle) * speed, math.sin(angle) * speed,
                colour, random.uniform(0.3, 0.8),
                random.randint(1, 3), 40))
        for _ in range(6):
            self.particles.append(Particle(
                x, y, random.uniform(-60, 60), random.uniform(-90, 60),
                (255, 255, 255), random.uniform(0.12, 0.3), 1, 0))

    def add_popup(self, text, x, y, colour, size="small"):
        self.popups.append(Popup(
            text, x, y, colour, self.fonts[size], 1.0))

    # -- combat ------------------------------------------------------------

    def multiplier(self):
        return 1 + self.streak // 10

    def kill_enemy(self, enemy, give_streak=True):
        if enemy in self.enemies:
            self.enemies.remove(enemy)
        self.spawn_explosion(enemy.x, enemy.y, enemy.info["colour"],
                             24 if enemy.kind == "juggernaut" else 14)
        if give_streak:
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            points = enemy.info["score"] * self.multiplier()
            self.score += points
            self.add_popup("+" + str(points), enemy.x, enemy.y - 20,
                           enemy.info["colour"])
            if self.streak >= self.next_prize:
                self.drop_prize()
                self.next_prize += 5
        self.shake = min(12, self.shake + (4 if enemy.kind == "juggernaut"
                                           else 1.5))
        self.audio.play("explosion")

    def player_hit(self):
        player = self.player
        if player.is_invulnerable() or self.state != "playing":
            return
        if player.shield_charges > 0:
            # the shield lasts until something breaks it
            player.shield_charges -= 1
            player.invuln_until = self.time + 1.1
            self.spawn_explosion(player.x, player.y, (90, 190, 255), 20)
            if player.shield_charges:
                self.add_popup("SHIELD HELD x{}".format(
                    player.shield_charges), player.x, player.y - 44, CYAN)
            else:
                self.add_popup("SHIELD BROKEN", player.x,
                               player.y - 44, CYAN)
            self.shake = 7
            self.audio.play("powerup")
        else:
            player.lives -= 1
            self.streak = 0
            self.next_prize = 5
            player.invuln_until = self.time + 2.2
            self.spawn_explosion(player.x, player.y, (120, 220, 255), 34)
            self.add_popup("HULL HIT!", player.x, player.y - 46, RED)
            lost = player.clear_bonus_weapons()
            if lost:
                self.add_popup("LOST " + " + ".join(lost),
                               player.x, player.y - 76, ORANGE, "tiny")
            self.shake = 16
            self.audio.play("hit")
            # clear nearby shots so we do not lose two lives at once
            self.bullets = [
                b for b in self.bullets
                if b.friendly or math.hypot(
                    b.x - player.x, b.y - player.y) > 150]
            if player.lives <= 0:
                self.end_game()
        self.shake = min(18, self.shake)

    def end_game(self, reason="HULL LOST"):
        self.state = "gameover"
        self.fail_reason = reason
        self.game_over_time = 0.0
        self.audio.play("gameover")
        self.spawn_explosion(self.player.x, self.player.y, (120, 230, 255), 40)
        self.shake = 22
        if self.score > self.best:
            self.best = self.score
            save_best(self.best)

    def update_bullets(self, dt):
        for bullet in self.bullets[:]:
            bullet.update(dt)
            if (bullet.y < -80 or bullet.y > HEIGHT + 80 or
                    bullet.x < -60 or bullet.x > WIDTH + 60):
                self.bullets.remove(bullet)

    def update_enemies(self, dt):
        for enemy in self.enemies[:]:
            enemy.update(dt)
            if enemy.y - enemy.radius > HEIGHT:
                self.enemies.remove(enemy)
                self.player_hit()
                if self.state != "playing":
                    return
                self.add_popup("BREACH!", enemy.x, HEIGHT - 80, RED)
            elif math.hypot(enemy.x - self.player.x,
                            enemy.y - self.player.y) < (
                                enemy.radius + self.player.radius - 8):
                enemy.hp -= 3
                self.player_hit()
                if enemy.hp <= 0:
                    self.kill_enemy(enemy)
                if self.state != "playing":
                    return

    def check_collisions(self):
        # player shots vs enemies
        for bullet in self.bullets[:]:
            if not bullet.friendly:
                continue
            for enemy in self.enemies[:]:
                if math.hypot(bullet.x - enemy.x,
                              bullet.y - enemy.y) < (
                                  bullet.radius + enemy.radius):
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    enemy.hp -= bullet.damage
                    enemy.flash = 0.09
                    for _ in range(3):
                        self.particles.append(Particle(
                            bullet.x, bullet.y,
                            random.uniform(-70, 70), random.uniform(-40, 80),
                            (200, 250, 255), 0.2, 1, 0))
                    if enemy.hp <= 0:
                        self.kill_enemy(enemy)
                    break
        # player shots vs the boss
        if self.boss is not None and not self.boss.dead:
            for bullet in self.bullets[:]:
                if not bullet.friendly or bullet not in self.bullets:
                    continue
                if math.hypot(bullet.x - self.boss.x,
                              bullet.y - self.boss.y) < (
                                  bullet.radius + self.boss.radius):
                    self.bullets.remove(bullet)
                    self.boss.hit(bullet.damage)
                    for _ in range(3):
                        self.particles.append(Particle(
                            bullet.x, bullet.y,
                            random.uniform(-70, 70), random.uniform(-40, 80),
                            (255, 240, 200), 0.2, 1, 0))
                    if self.boss is None or self.boss.dead:
                        break
        # enemy shots vs player
        for bullet in self.bullets[:]:
            # a shield hit may have cleared shots mid-loop
            if bullet.friendly or bullet not in self.bullets:
                continue
            if math.hypot(bullet.x - self.player.x,
                          bullet.y - self.player.y) < (
                              bullet.radius + self.player.radius):
                self.bullets.remove(bullet)
                self.player_hit()
                if self.state != "playing":
                    return

    def update_prizes(self, dt):
        for prize in self.prizes[:]:
            prize.update(dt)
            if prize.y > HEIGHT + 50:
                self.prizes.remove(prize)
            elif math.hypot(prize.x - self.player.x,
                            prize.y - self.player.y) < (
                                prize.radius + self.player.radius):
                self.prizes.remove(prize)
                self.collect_prize(prize.kind)

    def collect_prize(self, kind):
        player = self.player
        if kind == "shield":
            player.shield_charges = min(MAX_SHIELDS,
                                        player.shield_charges + 1)
            message = ("SHIELD ONLINE" if player.shield_charges == 1
                       else "SHIELDS x{}".format(player.shield_charges))
        elif kind == "triple":
            player.triple = True
            message = "TRIPLE SHOT"
        elif kind == "rapid":
            player.rapid = True
            message = "RAPID FIRE"
        elif kind == "wingman":
            player.add_wingman()
            message = "WINGMAN ONLINE x{}".format(len(player.wingmen))
        elif player.lives < 5:
            player.lives += 1
            message = "HULL REPAIRED"
        else:
            # everything is maxed out, so pay out instead
            self.score += 150
            message = "ALL MAXED +150"
        self.add_popup(message, player.x, player.y - 58,
                       PRIZES[kind]["colour"], "mid")
        self.spawn_explosion(player.x, player.y - 10,
                             PRIZES[kind]["colour"], 16)
        self.audio.play("powerup")

    # -- the end-of-run reward pop-up --------------------------------------

    def load_reward_photo(self, path=None):
        """Load the reward picture, falling back to the placeholder card."""
        path = path or find_reward_photo()
        self.reward_photo_path = path
        self.reward_photo = None
        if path:
            try:
                photo = pygame.image.load(path)
                if pygame.display.get_surface() is not None:
                    photo = photo.convert()
                self.reward_photo = fit_image(photo, REWARD_PHOTO_BOX)
            except (pygame.error, OSError):
                self.reward_photo = None
        self.reward_card = self.build_reward_card()
        return self.reward_photo is not None

    def set_reward_photo(self, path):
        """Use a picture the player dragged onto the window, and remember it."""
        if not path or not os.path.isfile(path):
            return False
        if not path.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".webp")):
            return False
        try:
            photo = pygame.image.load(path)
            if pygame.display.get_surface() is not None:
                photo = photo.convert()
        except (pygame.error, OSError):
            return False
        if photo.get_width() < 2 or photo.get_height() < 2:
            return False
        self.reward_photo_path = path
        self.reward_photo = fit_image(photo, REWARD_PHOTO_BOX)
        self.reward_card = self.build_reward_card()
        try:
            with open(REWARD_PHOTO_STORE, "w") as f:
                json.dump({"path": os.path.abspath(path)}, f)
        except OSError:
            pass
        self.audio.play("powerup")
        return True

    def build_reward_card(self):
        """Draw the static parts of the pop-up card once."""
        width, height = 780, 520
        card = pygame.Surface((width, height), pygame.SRCALPHA)
        card.fill((11, 15, 33, 246))
        pygame.draw.rect(card, (86, 210, 240, 200), card.get_rect(),
                         2, border_radius=16)
        pygame.draw.rect(card, (255, 112, 160, 235), (0, 0, width, 7),
                         border_radius=3)
        pygame.draw.line(card, (40, 60, 96), (366, 44), (366, 476), 1)

        # photo matte with a soft shadow
        matte = pygame.Rect(38, 40, 310, 438)
        shadow = pygame.Surface((matte.width + 14, matte.height + 14),
                                pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 110))
        card.blit(shadow, (matte.x - 7, matte.y - 4))
        pygame.draw.rect(card, (240, 244, 250), matte, border_radius=6)
        pygame.draw.rect(card, (188, 198, 214), matte, 1, border_radius=6)
        if self.reward_photo is not None:
            card.blit(self.reward_photo,
                      self.reward_photo.get_rect(center=matte.center))
        else:
            self.draw_text("NO PHOTO", self.fonts["small"], (90, 100, 120),
                           matte.center, "center", surface=card)

        self.draw_text("MISSION", self.fonts["big"], WHITE,
                       (392, 38), "topleft", surface=card)
        self.draw_text("FINAL SCORE", self.fonts["tiny"], CYAN,
                       (392, 156), "topleft", surface=card)
        pygame.draw.line(card, (52, 74, 112), (392, 372), (748, 372), 1)
        return card

    def enter_reward(self, return_state="levelcomplete"):
        self.state = "reward"
        self.reward_return = return_state
        self.reward_time = 0.0
        self.reward_shown = True
        self.reward_caption = random.choice(REWARD_CAPTIONS)
        colours = [(255, 150, 190), (120, 225, 255),
                   (255, 220, 130), (255, 255, 255)]
        self.sparkles = [{
            "x": random.uniform(40, WIDTH - 40),
            "y": random.uniform(60, HEIGHT - 60),
            "vy": random.uniform(-30, -12),
            "phase": random.uniform(0, math.tau),
            "size": random.randint(2, 5),
            "colour": random.choice(colours),
        } for _ in range(36)]
        self.audio.play("streak")

    def close_reward(self):
        self.state = getattr(self, "reward_return", "levelcomplete")
        if self.state == "gameover":
            self.game_over_time = 1.2

    def draw_reward(self):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((4, 5, 16, 205))
        self.screen.blit(shade, (0, 0))

        for sparkle in self.sparkles:
            twinkle = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(
                self.reward_time * 4 + sparkle["phase"]))
            colour = tuple(int(c * twinkle) for c in sparkle["colour"])
            x, y, size = int(sparkle["x"]), int(sparkle["y"]), sparkle["size"]
            pygame.draw.line(self.screen, colour,
                             (x - size * 2, y), (x + size * 2, y), 1)
            pygame.draw.line(self.screen, colour,
                             (x, y - size * 2), (x, y + size * 2), 1)

        ease = 1 - (1 - min(1.0, self.reward_time / 0.35)) ** 3
        alpha = int(255 * ease)
        offset = int((1 - ease) * 36)
        rect = self.reward_card.get_rect(
            center=(WIDTH // 2, HEIGHT // 2 + offset))
        self.reward_card.set_alpha(alpha)
        self.screen.blit(self.reward_card, rect)

        x = rect.x + 392
        complete = getattr(self, "reward_return", "levelcomplete") == "levelcomplete"
        self.draw_text("COMPLETE" if complete else "REPORT",
                       self.fonts["big"],
                       (255, 196, 120) if complete else (150, 208, 235),
                       (x, rect.y + 86), alpha=alpha)
        self.draw_text("{:06d}".format(self.score), self.fonts["big"], WHITE,
                       (x, rect.y + 176), alpha=alpha)
        if complete:
            detail = "LEVEL {:02d}    BEST STREAK {:02d}".format(
                self.level_id, self.best_streak)
        else:
            detail = "WAVE {:02d}    BEST STREAK {:02d}".format(
                max(1, self.wave), self.best_streak)
        self.draw_text(detail, self.fonts["tiny"], GRAY,
                       (x, rect.y + 234), alpha=alpha)
        for i, line in enumerate(wrap_text(self.reward_caption,
                                           self.fonts["small"], 344)):
            self.draw_text(line, self.fonts["small"], (226, 236, 250),
                           (x, rect.y + 270 + i * 23), alpha=alpha)

        if self.reward_time > 0.45:
            blink = 190 + int(65 * math.sin(self.reward_time * 6))
            self.draw_text("PRESS ANY KEY OR (A) TO CONTINUE",
                           self.fonts["small"], (255, 210, 230),
                           (x, rect.y + 420), alpha=min(alpha, blink))
        if self.reward_photo_path and os.path.basename(
                self.reward_photo_path) == "reward_placeholder.png":
            self.draw_text("Add yours: assets/reward_photo.jpg",
                           self.fonts["tiny"], (130, 148, 178),
                           (rect.x + 193, rect.y + 488), "center",
                           alpha=alpha)

    # -- loop --------------------------------------------------------------

    def update(self, dt):
        self.bg_offset = (self.bg_offset + 16 * dt) % HEIGHT
        self.stars.update(dt)
        self.shake = max(0.0, self.shake - 34 * dt)
        self.notice_timer = max(0.0, self.notice_timer - dt)

        if self.state == "title":
            self.title_time += dt
            return
        if self.state in ("map", "upgrades", "battlepass", "drones", "paint"):
            self.title_time += dt
            return
        if self.state == "paused":
            return
        if self.state == "levelcomplete":
            self.result_time += dt
            # the three stars pop in one after another
            target = self.result.get("stars", 0)
            if self.stars_shown < target and self.result_time > 0.45:
                self.stars_shown = min(
                    target, int((self.result_time - 0.45) / 0.28) + 1)
            for particle in self.particles[:]:
                particle.update(dt)
                if particle.life <= 0:
                    self.particles.remove(particle)
            for popup in self.popups[:]:
                popup.update(dt)
                if popup.life <= 0:
                    self.popups.remove(popup)
            if not self.reward_shown and self.result_time > 1.8:
                self.enter_reward("levelcomplete")
            return
        if self.state == "reward":
            self.reward_time += dt
            for sparkle in self.sparkles:
                sparkle["y"] += sparkle["vy"] * dt
                sparkle["x"] += math.sin(
                    self.reward_time * 1.5 + sparkle["phase"]) * 14 * dt
                if sparkle["y"] < 40:
                    sparkle["y"] = HEIGHT + 20
            return
        if self.state == "gameover":
            self.game_over_time += dt
            for particle in self.particles[:]:
                particle.update(dt)
                if particle.life <= 0:
                    self.particles.remove(particle)
            for popup in self.popups[:]:
                popup.update(dt)
                if popup.life <= 0:
                    self.popups.remove(popup)
            if not self.reward_shown and self.game_over_time > 0.9:
                self.enter_reward("gameover")
            return

        self.time += dt
        self.banner_timer = max(0.0, self.banner_timer - dt)

        dx, dy, firing = self.read_input()
        self.player.move(dx, dy, dt)
        self.player.try_shoot(firing, dt)
        for wingman in self.player.wingmen:
            wingman.update(dt)

        self.update_enemies(dt)
        if self.state != "playing":
            return
        self.update_bullets(dt)
        self.check_collisions()
        if self.state != "playing":
            return
        self.update_prizes(dt)

        for particle in self.particles[:]:
            particle.update(dt)
            if particle.life <= 0:
                self.particles.remove(particle)
        for popup in self.popups[:]:
            popup.update(dt)
            if popup.life <= 0:
                self.popups.remove(popup)

        # the mission clock: every level is a one minute sprint
        self.time_left = max(0.0, self.time_left - dt)
        if self.time_left <= 0:
            self.end_game("TIME UP")
            return

        if self.boss_pending:
            self.boss_timer -= dt
            if self.boss_timer <= 0:
                self.boss_pending = False
                self.boss = Boss(self, self.level["boss"], self.level_id,
                                 self.level["world_index"],
                                 self.upgrade_power)
                self.audio.play("gameover")
        elif self.boss is not None and not self.boss.dead:
            self.boss.update(dt)

        # spawning: one enemy at a time from the current wave's queue
        if self.spawn_left > 0:
            self.spawn_timer -= dt
            limit = levels.concurrency(self.level_id)
            if self.spawn_timer <= 0 and len(self.enemies) < limit:
                self.spawn_enemy()
                self.spawn_left -= 1
                gap = self.level["waves"][self.wave_index].get("gap", 0.9)
                self.spawn_timer = max(0.28, gap)
        elif not self.enemies and not self.boss_pending:
            boss_alive = self.boss is not None and not self.boss.dead
            if not boss_alive:
                self.wave_pause -= dt
                if self.wave_pause <= 0:
                    self.next_wave_or_finish()

    def complete_level(self):
        """All waves cleared: award stars, credits and battle pass XP."""
        earned = levels.stars_for(self.level, self.score)
        self.result = progress.finish_level(
            self.save, self.level_id, self.score, earned)
        self.result["level"] = self.level
        self.result_time = 0.0
        self.stars_shown = 0
        self.state = "levelcomplete"
        self.audio.play("streak")
        for _ in range(3):
            self.spawn_explosion(
                random.uniform(120, WIDTH - 120),
                random.uniform(120, HEIGHT - 200),
                random.choice([CYAN, ORANGE, GREEN]), 18)
        if self.score > self.best:
            self.best = self.score
            save_best(self.best)

    def retry_level(self):
        self.start_level(self.level_id)

    def go_to_map(self):
        self.state = "map"
        self.map_index = self.level_id
        self.menu_stack = []
        self.reset()

    def draw(self):
        if self.state == "title":
            self.draw_title()
            return
        if self.state == "map":
            self.draw_map()
            self.draw_notice()
            return
        if self.state == "upgrades":
            self.draw_upgrades()
            self.draw_notice()
            return
        if self.state == "battlepass":
            self.draw_battlepass()
            self.draw_notice()
            return
        if self.state == "drones":
            self.draw_drones()
            self.draw_notice()
            return
        if self.state == "paint":
            self.draw_paint()
            self.draw_notice()
            return

        # --- the playfield, drawn to its own surface so it can shake ---
        self.world.blit(self.bg, (0, self.bg_offset - HEIGHT))
        self.world.blit(self.bg, (0, self.bg_offset))
        self.world.blit(self.veil, (0, 0))
        self.stars.draw(self.world)
        for prize in self.prizes:
            prize.draw(self.world)
        if self.boss is not None and not self.boss.dead:
            self.boss.draw(self.world)
        for enemy in self.enemies:
            enemy.draw(self.world)
        for bullet in self.bullets:
            bullet.draw(self.world)
        if self.state not in ("gameover", "reward"):
            self.player.draw(self.world)
        for particle in self.particles:
            particle.draw(self.world)
        for popup in self.popups:
            popup.draw(self.world)

        shx = shy = 0
        if self.shake > 0.5:
            shx = random.uniform(-self.shake, self.shake)
            shy = random.uniform(-self.shake, self.shake)
        self.screen.fill(DARK)
        self.screen.blit(self.world, (shx, shy))

        if self.state == "reward":
            self.draw_reward()
            return
        if self.state == "levelcomplete":
            self.draw_levelcomplete()
            self.draw_notice()
            return

        self.draw_hud()
        if self.state == "paused":
            self.draw_pause()
        elif self.state == "gameover":
            self.draw_game_over()
        self.draw_notice()

    def draw_notice(self):
        if self.notice_timer > 0:
            alpha = min(255, int(self.notice_timer * 320))
            self.draw_text(self.notice, self.fonts["tiny"], GREEN,
                           (WIDTH // 2, HEIGHT - 12), "midbottom", alpha=alpha)

    def draw_text(self, text, font, colour, pos, anchor="topleft",
                  surface=None, alpha=255):
        image = font.render(text, True, colour)
        if alpha < 255:
            image.set_alpha(alpha)
        rect = image.get_rect(**{anchor: pos})
        (surface or self.screen).blit(image, rect)
        return rect

    # -- shared menu pieces ------------------------------------------------

    WORLD_COLOURS = {
        "OUTER RIM": CYAN,
        "DEBRIS FIELD": BLUE,
        "ION STORM": PURPLE,
        "VOID GATE": RED,
    }

    def draw_star(self, centre, radius, colour, filled=True, width=2,
                  surface=None):
        points = []
        for i in range(10):
            angle = -math.pi / 2 + i * math.pi / 5
            reach = radius if i % 2 == 0 else radius * 0.45
            points.append((centre[0] + math.cos(angle) * reach,
                           centre[1] + math.sin(angle) * reach))
        surface = surface or self.screen
        if filled:
            pygame.draw.polygon(surface, colour, points)
        else:
            pygame.draw.polygon(surface, colour, points, width)

    def draw_menu_background(self):
        offset = (self.bg_offset * 0.35) % HEIGHT
        self.screen.blit(self.bg, (0, offset - HEIGHT))
        self.screen.blit(self.bg, (0, offset))
        self.stars.draw(self.screen)
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((3, 6, 18, 150))
        self.screen.blit(shade, (0, 0))

    def draw_top_bar(self, title, subtitle=""):
        bar = pygame.Surface((WIDTH, 64), pygame.SRCALPHA)
        bar.fill((4, 8, 20, 205))
        pygame.draw.line(bar, (60, 190, 220, 90), (0, 63), (WIDTH, 63), 2)
        self.screen.blit(bar, (0, 0))
        self.draw_text(title, self.fonts["mid"], WHITE, (26, 12))
        if subtitle:
            self.draw_text(subtitle, self.fonts["tiny"], (120, 158, 188),
                           (26, 46))
        self.draw_text("CREDITS {:05d}".format(self.save["credits"]),
                       self.fonts["tiny"], YELLOW,
                       (WIDTH - 26, 14), "topright")
        self.draw_text(
            "STARS {}/{}    TIER {}/{}".format(
                progress.total_stars(self.save), levels.MAX_LEVEL * 3,
                progress.tier_for_xp(self.save["xp"]), progress.MAX_TIER),
            self.fonts["tiny"], GRAY, (WIDTH - 26, 38), "topright")

    def draw_button(self, rect, label, enabled=True, active=False,
                    colour=CYAN, size="small"):
        fill = (12, 24, 48, 235) if enabled else (10, 14, 24, 210)
        pygame.draw.rect(self.screen, fill, rect, border_radius=10)
        border = colour if active else (52, 92, 124)
        pygame.draw.rect(self.screen, border, rect, 2, border_radius=10)
        text_colour = WHITE if enabled else (100, 112, 132)
        if active and enabled:
            text_colour = colour
        self.draw_text(label, self.fonts[size], text_colour,
                       rect.center, "center")

    def hotspot_active(self, rect, key):
        return rect

    # -- campaign map ------------------------------------------------------

    def draw_map(self):
        self.draw_menu_background()
        self.draw_top_bar("CAMPAIGN", "FIVE MISSIONS PER WORLD  -  THE LAST ONE IS A BOSS")

        node_size = 84
        for row in range(4):
            world = levels.WORLDS[row]
            colour = self.WORLD_COLOURS.get(world["key"], CYAN)
            first = self.map_node_rect(row * 5 + 1)
            self.draw_text("WORLD {}".format(row + 1), self.fonts["tiny"],
                           GRAY, (30, first.centery - 18))
            self.draw_text(world["key"], self.fonts["tiny"], colour,
                           (30, first.centery + 2))
            self.draw_text("BOSS: " + world["boss"], self.fonts["tiny"],
                           (150, 120, 150), (30, first.centery + 20))
        for level_id in range(2, levels.MAX_LEVEL + 1):
            previous = self.map_node_rect(level_id - 1)
            node = self.map_node_rect(level_id)
            pygame.draw.line(self.screen, (40, 78, 108),
                             previous.center, node.center, 2)

        for level in levels.LEVELS:
            level_id = level["id"]
            node = self.map_node_rect(level_id)
            boss = bool(level["boss"])
            unlocked = progress.is_unlocked(
                self.save, level_id, levels.MAX_LEVEL)
            colour = self.WORLD_COLOURS.get(level["world"], CYAN)
            selected = level_id == self.map_index
            hovered = self.hover == "level:%d" % level_id
            radius = 38 if boss else 32

            pygame.draw.circle(self.screen, (2, 5, 12),
                               (node.centerx + 3, node.centery + 4), radius)
            if unlocked:
                body = tuple(min(255, c // 3 + 16) for c in colour)
                pygame.draw.circle(self.screen, body, node.center, radius)
                pygame.draw.circle(self.screen, colour, node.center, radius,
                                   3 if boss else 2)
            else:
                pygame.draw.circle(self.screen, (16, 22, 34), node.center,
                                   radius)
                pygame.draw.circle(self.screen, (58, 70, 92), node.center,
                                   radius, 2)

            if selected or hovered:
                pulse = 40 + int(22 * math.sin(self.title_time * 4))
                ring = pygame.Surface((radius * 2 + 12, radius * 2 + 12),
                                      pygame.SRCALPHA)
                pygame.draw.circle(ring, (*CYAN, pulse + 70),
                                   (radius + 6, radius + 6), radius + 5, 2)
                self.screen.blit(ring, ring.get_rect(center=node.center))

            if unlocked:
                if boss:
                    self.draw_text("BOSS", self.fonts["tiny"], (10, 14, 24),
                                   (node.centerx, node.centery - 6), "center")
                    self.draw_text(str(level_id), self.fonts["tiny"], WHITE,
                                   (node.centerx, node.centery + 10), "center")
                else:
                    self.draw_text(str(level_id), self.fonts["small"], WHITE,
                                   node.center, "center")
                earned = progress.stars(self.save, level_id)
                for slot in range(3):
                    centre = (node.centerx + (slot - 1) * 16,
                              node.centery + radius + 10)
                    if slot < earned:
                        self.draw_star(centre, 6, YELLOW)
                    else:
                        self.draw_star(centre, 6, (64, 78, 100), False, 1)
            else:
                body = pygame.Rect(0, 0, 16, 13)
                body.center = (node.centerx, node.centery + 3)
                pygame.draw.rect(self.screen, (96, 110, 132), body,
                                 border_radius=3)
                pygame.draw.arc(self.screen, (96, 110, 132),
                                pygame.Rect(node.centerx - 7,
                                            node.centery - 12, 14, 18),
                                math.pi, math.tau, 2)

        mission = levels.get(self.map_index)
        self.draw_text("MISSION {:02d}: {}   -   {}".format(
            mission["id"], mission["name"], mission["world"]),
            self.fonts["tiny"], WHITE, (WIDTH // 2, 536), "center")
        self.draw_text("TIME LIMIT 1:00    STARS {}/{}".format(
            progress.stars(self.save, mission["id"]),
            3), self.fonts["tiny"], (120, 160, 190),
            (WIDTH // 2, 554), "center")

        buttons = (
            ("HANGAR", "action:upgrades", (32, 578, 200, 44)),
            ("BATTLE PASS", "action:battlepass", (246, 578, 214, 44)),
            ("BACK", "action:back", (WIDTH - 136, 578, 110, 44)),
        )
        for label, key, bounds in buttons:
            rect = self.hotspot_active(pygame.Rect(*bounds), key)
            self.draw_button(rect, label, active=self.hover == key)

    # -- hangar ------------------------------------------------------------

    def draw_upgrades(self):
        self.draw_menu_background()
        self.draw_top_bar("HANGAR", "SPEND CREDITS ON PERMANENT UPGRADES")
        self.draw_text("SHIP UPGRADES", self.fonts["small"], CYAN,
                       (96, 96))
        self.draw_text("CREDITS {:05d}".format(self.save["credits"]),
                       self.fonts["small"], YELLOW,
                       (WIDTH - 96, 96), "topright")

        for index, key in enumerate(progress.UPGRADE_ORDER):
            info = progress.UPGRADES[key]
            level = progress.upgrade_level(self.save, key)
            cost = progress.upgrade_cost(self.save, key)
            rect = pygame.Rect(96, 128 + index * 74, WIDTH - 192, 64)
            chosen = index == self.upgrade_index
            hovered = self.hover == "upgrade:%d" % index
            pygame.draw.rect(self.screen, (8, 16, 34), rect,
                             border_radius=10)
            border = CYAN if chosen else (44, 74, 102)
            if hovered and not chosen:
                border = (90, 160, 190)
            pygame.draw.rect(self.screen, border, rect,
                             2 if chosen else 1, border_radius=10)

            self.draw_text(info["name"], self.fonts["small"], WHITE,
                           (rect.x + 20, rect.y + 12))
            self.draw_text(info["line"], self.fonts["tiny"], GRAY,
                           (rect.x + 20, rect.y + 38))
            for pip in range(info["max"]):
                centre = (rect.x + 380 + pip * 22, rect.centery)
                if pip < level:
                    pygame.draw.circle(self.screen, CYAN, centre, 7)
                else:
                    pygame.draw.circle(self.screen, (60, 78, 102),
                                       centre, 7, 1)
            self.draw_text("LV {} / {}".format(level, info["max"]),
                           self.fonts["tiny"], CYAN,
                           (rect.x + 480, rect.centery), "midleft")
            if cost is None:
                self.draw_text("MAXED", self.fonts["small"], GREEN,
                               (rect.right - 18, rect.centery), "midright")
            else:
                self.draw_text("{:d} CR".format(cost), self.fonts["small"],
                               YELLOW if progress.can_buy(self.save, key)
                               else (140, 118, 92),
                               (rect.right - 18, rect.centery - 10),
                               "midright")
                self.draw_text("CLICK / ENTER TO BUY", self.fonts["tiny"],
                               (90, 118, 146),
                               (rect.right - 18, rect.centery + 12),
                               "midright")

        remaining = len(progress.UPGRADE_ORDER) - self.upgrade_index - 1
        self.draw_text(
            "{} more upgrade{} below".format(remaining, "" if remaining == 1 else "s")
            if remaining > 0 else "That is everything in the hangar",
            self.fonts["tiny"], (100, 130, 160), (WIDTH // 2, 508), "center")
        self.draw_text("CLICK A ROW OR PRESS UP / DOWN TO PICK",
                       self.fonts["tiny"], (100, 130, 160),
                       (WIDTH // 2, 522), "center")
        drone = self.hotspot_active(
            pygame.Rect(WIDTH // 2 - 290, 548, 180, 44), "action:drones")
        paint = self.hotspot_active(
            pygame.Rect(WIDTH // 2 - 96, 548, 180, 44), "action:paint")
        back = self.hotspot_active(
            pygame.Rect(WIDTH // 2 + 98, 548, 180, 44), "action:back")
        self.draw_button(drone, "DRONES", active=self.hover == "action:drones")
        self.draw_button(paint, "PAINT", active=self.hover == "action:paint")
        self.draw_button(back, "BACK", active=self.hover == "action:back")

    # -- battle pass -------------------------------------------------------

    def draw_battlepass(self):
        self.draw_menu_background()
        self.draw_top_bar("BATTLE PASS", progress.SEASON)
        reached = progress.tier_for_xp(self.save["xp"])
        upcoming = progress.next_tier(self.save["xp"])
        earned, needed = progress.xp_into_tier(self.save)
        self.draw_text(
            "TIER {}  {}".format(reached, progress.BATTLE_PASS[reached - 1]["label"])
            if reached else "TIER 0  RECRUIT", self.fonts["small"], CYAN,
            (60, 92))
        label = ("MAX TIER" if upcoming is None else
                 "{} / {} XP TO TIER {}".format(
                     int(earned), int(needed), upcoming["tier"]))
        self.draw_text(label, self.fonts["tiny"], GRAY, (WIDTH - 60, 98),
                       "topright")
        bar = pygame.Rect(60, 118, WIDTH - 120, 12)
        pygame.draw.rect(self.screen, (12, 22, 40), bar, border_radius=6)
        ratio = 1.0 if upcoming is None else max(0.0, min(1.0, earned / needed))
        if ratio > 0:
            pygame.draw.rect(self.screen, CYAN,
                             (bar.x, bar.y, int(bar.width * ratio), bar.height),
                             border_radius=6)
        pygame.draw.rect(self.screen, (50, 84, 112), bar, 1, border_radius=6)

        for index, entry in enumerate(progress.BATTLE_PASS):
            column = index % 2
            row = index // 2
            card = pygame.Rect(56 + column * 400, 150 + row * 82, 388, 72)
            claimed = entry["tier"] in self.save["claimed"]
            current = entry["tier"] == reached
            future = entry["tier"] > reached
            fill = (10, 20, 38) if not future else (8, 13, 24)
            pygame.draw.rect(self.screen, fill, card, border_radius=8)
            if claimed:
                border, tint = (48, 118, 92), (150, 220, 178)
            elif current:
                border, tint = CYAN, WHITE
            elif future:
                border, tint = (38, 52, 72), (120, 136, 158)
            else:
                border, tint = (52, 84, 112), (180, 196, 214)
            pygame.draw.rect(self.screen, border, card,
                             2 if current else 1, border_radius=8)

            badge = pygame.Rect(card.x + 12, card.y + 16, 40, 40)
            pygame.draw.rect(self.screen, border, badge, 1, border_radius=8)
            self.draw_text(str(entry["tier"]), self.fonts["small"],
                           tint, badge.center, "center")
            self.draw_text(entry["label"], self.fonts["tiny"], tint,
                           (card.x + 64, card.y + 12))
            upgrade = entry.get("upgrade")
            reward = "{} CR".format(entry["credits"])
            if upgrade:
                reward += "  +  " + progress.UPGRADES[upgrade]["name"]
            self.draw_text(reward, self.fonts["tiny"],
                           YELLOW if not future else (110, 100, 84),
                           (card.x + 64, card.y + 34))
            state_label = ("CLAIMED" if claimed else
                           "NEXT" if current else
                           "{} XP".format(entry["xp"]))
            colour = (GREEN if claimed else CYAN if current else
                      (110, 126, 148))
            self.draw_text(state_label, self.fonts["tiny"], colour,
                           (card.right - 12, card.y + 34), "topright")

        self.draw_text("REWARDS ARE ADDED AUTOMATICALLY WHEN YOU REACH A TIER",
                       self.fonts["tiny"], (100, 130, 160),
                       (WIDTH // 2, 562), "center")
        back = self.hotspot_active(
            pygame.Rect(WIDTH // 2 - 90, 582, 180, 38), "action:back")
        self.draw_button(back, "BACK", active=self.hover == "action:back")

    # -- drone bay ---------------------------------------------------------

    def draw_drones(self):
        self.draw_menu_background()
        self.draw_top_bar("DRONE BAY", "PICK THE WINGMAN THAT LAUNCHES WITH YOU")
        chosen = progress.drone(self.save)
        for index, kind in enumerate(DRONE_ORDER):
            info = WINGMEN[kind]
            card = pygame.Rect(70 + index * 262, 110, 240, 372)
            active = kind == chosen
            hovered = self.hover == "drone:%d" % index
            pygame.draw.rect(self.screen, (8, 16, 34), card, border_radius=12)
            pygame.draw.rect(self.screen, info["colour"] if (active or hovered)
                             else (44, 74, 102), card,
                             3 if active else 1, border_radius=12)

            icon = self.wingman_images[kind]
            big = pygame.transform.smoothscale(icon, (86, 86))
            self.screen.blit(big, big.get_rect(
                center=(card.centerx, card.y + 78)))
            self.draw_text(info["name"], self.fonts["mid"], info["colour"],
                           (card.centerx, card.y + 128), "midtop")
            self.draw_text(info["line"], self.fonts["tiny"], (170, 190, 210),
                           (card.centerx, card.y + 162), "midtop")
            rows = (
                ("FIRE EVERY", "{:.2f}s".format(info["cool"])),
                ("DAMAGE", str(info["damage"])),
                ("SHOT SPEED", str(abs(info["speed"]))),
                ("ANTI-BOLT", "{}px".format(int(info["shield"]))
                 if info["shield"] else "no"),
            )
            for row, (label, value) in enumerate(rows):
                y = card.y + 198 + row * 26
                self.draw_text(label, self.fonts["tiny"], (110, 140, 168),
                               (card.x + 18, y))
                self.draw_text(value, self.fonts["tiny"], WHITE,
                               (card.right - 18, y), "topright")
            label = "SELECTED" if active else "CLICK TO EQUIP"
            self.draw_text(label, self.fonts["tiny"],
                           GREEN if active else (110, 140, 168),
                           (card.centerx, card.bottom - 30), "midtop")

        self.draw_text(
            "WINGMEN PRIZES AND HANGAR BAY UPGRADES USE THE DRONE YOU PICK HERE",
            self.fonts["tiny"], (110, 140, 168), (WIDTH // 2, 512), "center")
        back = self.hotspot_active(
            pygame.Rect(WIDTH // 2 - 90, 552, 180, 44), "action:back")
        self.draw_button(back, "BACK", active=self.hover == "action:back")

    # -- paint shop --------------------------------------------------------

    def wheel_centre(self):
        return (256, 320)

    def wheel_radius(self):
        return 118

    def value_rect(self):
        return pygame.Rect(430, 202, 26, 236)

    def ensure_wheel(self):
        if self.wheel is None:
            self.wheel = build_colour_wheel(self.wheel_radius())
        return self.wheel

    def pick_from_wheel(self, point):
        cx, cy = self.wheel_centre()
        radius = self.wheel_radius()
        dx = (point[0] - cx) / radius
        dy = (point[1] - cy) / radius
        dist = min(1.0, math.hypot(dx, dy))
        hue = (math.atan2(dy, dx) / math.tau) % 1.0
        r, g, b = colorsys.hsv_to_rgb(hue, dist, self.paint_value)
        return rgb_hex(r * 255, g * 255, b * 255)

    def set_paint_value(self, point):
        bar = self.value_rect()
        ratio = (bar.bottom - point[1]) / bar.height
        self.paint_value = max(0.35, min(1.0, ratio))
        self.apply_paint(self.current_hsv_hex())

    def current_hsv_hex(self):
        """Rebuild the hex from the wheel position, if one is picked."""
        if not hasattr(self, "_wheel_angle"):
            return self.paint_hex
        hue, sat = self._wheel_angle
        r, g, b = colorsys.hsv_to_rgb(hue, sat, self.paint_value)
        return rgb_hex(r * 255, g * 255, b * 255)

    def remember_wheel(self, point):
        cx, cy = self.wheel_centre()
        radius = self.wheel_radius()
        dx = (point[0] - cx) / radius
        dy = (point[1] - cy) / radius
        self._wheel_angle = ((math.atan2(dy, dx) / math.tau) % 1.0,
                             min(1.0, math.hypot(dx, dy)))

    def draw_paint(self):
        self.draw_menu_background()
        self.draw_top_bar("PAINT SHOP", "PICK A HUE, THEN TYPE AN EXACT HEX")
        wheel = self.ensure_wheel()
        cx, cy = self.wheel_centre()
        radius = self.wheel_radius()
        self.screen.blit(wheel, wheel.get_rect(center=(cx, cy)))

        # marker on the wheel
        hue, sat = getattr(self, "_wheel_angle", (0.58, 0.75))
        marker = (cx + math.cos(hue * math.tau) * sat * radius,
                  cy + math.sin(hue * math.tau) * sat * radius)
        pygame.draw.circle(self.screen, (0, 0, 0), marker, 9, 2)
        pygame.draw.circle(self.screen, WHITE, marker, 7, 2)

        bar = self.value_rect()
        for step in range(bar.height):
            shade = int(255 * (1 - step / bar.height) + 0.35 * 255
                        * (step / bar.height))
            pygame.draw.line(self.screen, (shade, shade, shade),
                             (bar.x, bar.y + step),
                             (bar.right, bar.y + step))
        pygame.draw.rect(self.screen, (60, 90, 118), bar, 2)
        knob = int(bar.bottom - self.paint_value * bar.height)
        pygame.draw.rect(self.screen, WHITE,
                         (bar.x - 4, knob - 4, bar.width + 8, 8),
                         border_radius=4)
        self.draw_text("BRIGHT", self.fonts["tiny"], GRAY,
                       (bar.centerx, bar.y - 18), "center")
        self.draw_text("DARK", self.fonts["tiny"], GRAY,
                       (bar.centerx, bar.bottom + 6), "center")

        # preview
        preview = pygame.transform.smoothscale(self.images["player"], (150, 150))
        self.screen.blit(preview, preview.get_rect(center=(640, 250)))
        self.draw_text("HULL COLOUR", self.fonts["tiny"], GRAY,
                       (640, 320), "center")
        self.draw_text(self.paint_hex, self.fonts["big"], WHITE,
                       (640, 334), "midtop")
        self.draw_text("TYPE 6 HEX DIGITS TO SET IT EXACTLY", self.fonts["tiny"],
                       (110, 140, 168), (640, 386), "center")

        buffer = self.hex_input or ""
        shown = "#" + (buffer + "-" * (6 - len(buffer)) if buffer else "______")
        self.draw_text(shown, self.fonts["small"],
                       CYAN if buffer else (90, 110, 132),
                       (640, 408), "center")

        for index, (label, colour) in enumerate(progress.PAINT_PRESETS):
            chip = pygame.Rect(452 + index * 64, 440, 56, 28)
            hovered = self.hover == "paint:%d" % index
            pygame.draw.rect(self.screen, hex_rgb(colour), chip,
                             border_radius=6)
            pygame.draw.rect(self.screen, WHITE if hovered else (80, 104, 130),
                             chip, 2, border_radius=6)
            self.draw_text(label, self.fonts["tiny"], (200, 214, 230),
                           (chip.centerx, chip.bottom + 4), "midtop")

        back = self.hotspot_active(
            pygame.Rect(WIDTH // 2 - 190, 540, 180, 44), "action:back")
        reset = self.hotspot_active(
            pygame.Rect(WIDTH // 2 + 10, 540, 180, 44), "action:resetpaint")
        self.draw_button(back, "DONE", active=self.hover == "action:back")
        self.draw_button(reset, "DEFAULT BLUE",
                         active=self.hover == "action:resetpaint")

    # -- level complete ----------------------------------------------------

    def draw_levelcomplete(self):
        # the frozen battlefield sits behind the report
        self.screen.blit(self.world, (0, 0))
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((3, 5, 16, 216))
        self.screen.blit(shade, (0, 0))

        panel = pygame.Surface((660, 500), pygame.SRCALPHA)
        panel.fill((9, 14, 32, 240))
        pygame.draw.rect(panel, (86, 210, 240, 180), panel.get_rect(),
                         2, border_radius=16)
        pygame.draw.rect(panel, (255, 196, 112, 230), (0, 0, 660, 6),
                         border_radius=3)
        self.screen.blit(panel, panel.get_rect(
            center=(WIDTH // 2, HEIGHT // 2)))

        top = 84
        self.draw_text("MISSION COMPLETE", self.fonts["big"], YELLOW,
                       (WIDTH // 2, top), "midtop")
        self.draw_text("LEVEL {:02d}  -  {}  -  {}".format(
            self.level_id, self.level["world"], self.level["name"]),
            self.fonts["tiny"], GRAY, (WIDTH // 2, top + 58), "midtop")

        for slot in range(3):
            centre = (WIDTH // 2 + (slot - 1) * 86, 208)
            earned = slot < self.stars_shown
            if earned:
                self.draw_star(centre, 34, YELLOW)
                self.draw_star(centre, 20, (255, 244, 190), True)
            else:
                self.draw_star(centre, 34, (66, 82, 108), False, 2)

        self.draw_text("SCORE", self.fonts["tiny"], CYAN,
                       (WIDTH // 2, 258), "midtop")
        self.draw_text("{:06d}".format(self.score), self.fonts["huge"],
                       WHITE, (WIDTH // 2, 272), "midtop")
        best = self.result.get("best", self.score)
        self.draw_text("BEST {:06d}".format(best), self.fonts["small"],
                       GRAY, (WIDTH // 2, 352), "midtop")

        next_mark = levels.next_star_threshold(self.level, self.score)
        if next_mark is None:
            mark_text = "ALL STARS EARNED"
        else:
            mark_text = "{} MORE POINTS FOR THE NEXT STAR".format(
                next_mark - self.score)
        self.draw_text(mark_text, self.fonts["tiny"], (140, 170, 198),
                       (WIDTH // 2, 378), "midtop")

        self.draw_text("+{:d} CREDITS".format(self.result.get("credits", 0)),
                       self.fonts["small"], YELLOW, (WIDTH // 2 - 140, 404),
                       "midtop")
        self.draw_text("+{:d} XP".format(self.result.get("xp", 0)),
                       self.fonts["small"], CYAN, (WIDTH // 2 + 140, 404),
                       "midtop")
        if self.result.get("awarded"):
            names = []
            for reward in self.result["awarded"]:
                text = "TIER {} {}".format(reward["tier"], reward["label"])
                if reward.get("upgrade"):
                    text += " (+{})".format(
                        progress.UPGRADES[reward["upgrade"]]["name"])
                names.append(text)
            self.draw_text("BATTLE PASS: " + "   ".join(names),
                           self.fonts["tiny"], GREEN,
                           (WIDTH // 2, 438), "midtop")
        elif self.result.get("first_clear"):
            self.draw_text("FIRST CLEAR BONUS +100 CREDITS",
                           self.fonts["tiny"], GREEN,
                           (WIDTH // 2, 438), "midtop")

        next_rect = self.hotspot_active(
            pygame.Rect(WIDTH // 2 - 196, 470, 180, 46), "action:next")
        retry_rect = self.hotspot_active(
            pygame.Rect(WIDTH // 2 + 16, 470, 180, 46), "action:retry")
        self.draw_button(next_rect, "NEXT MISSION",
                         active=self.hover == "action:next")
        self.draw_button(retry_rect, "REPLAY",
                         active=self.hover == "action:retry")
        map_rect = self.hotspot_active(
            pygame.Rect(WIDTH // 2 - 90, 526, 180, 38), "action:map")
        self.draw_button(map_rect, "LEVEL MAP",
                         active=self.hover == "action:map")

    def draw_hud(self):
        self.screen.blit(self.hud_bar, (0, 0))
        self.draw_text("SCORE", self.fonts["tiny"], CYAN, (24, 12))
        self.draw_text("{:06d}".format(self.score), self.fonts["mid"],
                       WHITE, (24, 26))
        self.draw_text("BEST {:06d}".format(max(self.best, self.score)),
                       self.fonts["tiny"], GRAY, (24, 54))

        self.draw_text("LEVEL {:02d}   WAVE {:02d}/{:02d}".format(
            self.level_id,
            min(self.wave_index + 1, len(self.level["waves"])),
            len(self.level["waves"])),
            self.fonts["tiny"], (150, 186, 214), (WIDTH // 2, 6), "midtop")
        seconds = int(math.ceil(self.time_left))
        clock = "0:{:02d}".format(seconds) if seconds < 60 else "1:00"
        clock_colour = WHITE
        if self.time_left <= 10.5:
            clock_colour = RED if int(self.time * 6) % 2 == 0 else ORANGE
        elif self.time_left <= 25:
            clock_colour = ORANGE
        self.draw_text(clock, self.fonts["mid"], clock_colour,
                       (WIDTH // 2, 20), "midtop")
        if self.streak:
            colour = ORANGE if self.streak >= 5 else GRAY
            self.draw_text(
                "STREAK {} x{}".format(self.streak, self.multiplier()),
                self.fonts["tiny"], colour, (140, 20))
        else:
            self.draw_text("STREAK 0", self.fonts["tiny"], GRAY, (140, 20))

        self.draw_text("LIVES", self.fonts["tiny"], CYAN,
                       (WIDTH - 24, 12), "topright")
        for i in range(self.player.lives):
            self.screen.blit(self.life_icon, (
                WIDTH - 24 - 28 - i * 30, 30))

        # permanent power-ups currently in hand (they have no countdown)
        active = []
        if self.player.shield_charges:
            active.append(("shield", "x{}".format(self.player.shield_charges)
                           if self.player.shield_charges > 1 else ""))
        if self.player.triple:
            active.append(("triple", ""))
        if self.player.rapid:
            active.append(("rapid", ""))
        if self.player.wingmen:
            active.append(("wingman", "x{}".format(len(self.player.wingmen))))
        if active:
            x = 22
            self.draw_text("POWER-UPS", self.fonts["tiny"], GRAY,
                           (x, HEIGHT - 62))
            for kind, extra in active:
                icon = self.hud_icons[kind]
                self.screen.blit(icon, (x, HEIGHT - 42))
                if extra:
                    self.draw_text(extra, self.fonts["tiny"],
                                   PRIZES[kind]["colour"],
                                   (x + 30, HEIGHT - 36))
                    x += 74
                else:
                    x += 46

        if self.boss is not None and not self.boss.dead:
            bar = pygame.Rect(WIDTH // 2 - 220, 72, 440, 12)
            pygame.draw.rect(self.screen, (10, 14, 26), bar, border_radius=6)
            ratio = max(0.0, self.boss.hp / max(1, self.boss.max_hp))
            if ratio > 0:
                pygame.draw.rect(
                    self.screen, self.boss.colour,
                    (bar.x, bar.y, int(bar.width * ratio), bar.height),
                    border_radius=6)
            pygame.draw.rect(self.screen, (70, 96, 120), bar, 1,
                             border_radius=6)
            self.draw_text(self.boss.name, self.fonts["tiny"], WHITE,
                           (WIDTH // 2, 58), "midtop")
            self.draw_text("BOSS  PHASE {}".format(self.boss.phase),
                           self.fonts["tiny"], self.boss.colour,
                           (bar.right + 10, 72), "midleft")

        if self.state == "playing" and self.wave == 1 and self.time < 10:
            hint = "WASD / STICK  MOVE     SPACE / A  FIRE     P / START  PAUSE"
            self.draw_text(hint, self.fonts["tiny"], (150, 176, 200),
                           (WIDTH // 2, HEIGHT - 18), "midbottom")

        if self.banner_timer > 0 and self.state == "playing":
            alpha = min(255, int(600 * self.banner_timer))
            self.draw_text(self.banner, self.fonts["mid"], CYAN,
                           (WIDTH // 2, 150), "center", alpha=alpha)

        if self.player.lives == 1 and self.state == "playing":
            pulse = int(70 + 40 * math.sin(self.time * 7))
            border = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(border, (255, 40, 60, pulse),
                             (0, 0, WIDTH, HEIGHT), 14)
            self.screen.blit(border, (0, 0))

    def draw_pause(self):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((3, 6, 16, 170))
        self.screen.blit(shade, (0, 0))
        self.draw_text("PAUSED", self.fonts["huge"], WHITE,
                       (WIDTH // 2, HEIGHT // 2 - 60), "center")
        self.draw_text("P / START / ESC to keep fighting",
                       self.fonts["small"], GRAY,
                       (WIDTH // 2, HEIGHT // 2 + 30), "center")

    def draw_game_over(self):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((4, 4, 14, 190))
        self.screen.blit(shade, (0, 0))

        panel = pygame.Surface((560, 400), pygame.SRCALPHA)
        panel.fill((9, 14, 32, 232))
        pygame.draw.rect(panel, (60, 170, 210, 120), panel.get_rect(), 2)
        for x, y, sx, sy in ((18, 18, 1, 1), (542, 18, -1, 1),
                             (18, 382, 1, -1), (542, 382, -1, -1)):
            pygame.draw.line(panel, (110, 232, 255, 200),
                             (x, y), (x + 22 * sx, y), 2)
            pygame.draw.line(panel, (110, 232, 255, 200),
                             (x, y), (x, y + 22 * sy), 2)
        self.screen.blit(panel, panel.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

        self.draw_text("MISSION REPORT", self.fonts["tiny"], (90, 140, 175),
                       (WIDTH // 2, 160), "center")
        self.draw_text("GAME OVER", self.fonts["big"], (90, 20, 34),
                       (WIDTH // 2 + 3, 255), "center")
        self.draw_text("GAME OVER", self.fonts["big"], RED,
                       (WIDTH // 2, 252), "center")
        self.draw_text(getattr(self, "fail_reason", "HULL LOST"),
                       self.fonts["tiny"], (198, 132, 150),
                       (WIDTH // 2, 288), "center")
        self.draw_text("FINAL SCORE", self.fonts["tiny"], CYAN,
                       (WIDTH // 2, 306), "center")
        self.draw_text("{:06d}".format(self.score), self.fonts["huge"],
                       WHITE, (WIDTH // 2, 350), "center")
        self.draw_text("BEST {:06d}     WAVE {:02d}     BEST STREAK {}".format(
            self.best, max(1, self.wave), self.best_streak),
            self.fonts["tiny"], GRAY, (WIDTH // 2, 408), "center")
        if self.game_over_time > 0.6:
            retry = pygame.Rect(WIDTH // 2 - 196, 456, 180, 46)
            back = pygame.Rect(WIDTH // 2 + 16, 456, 180, 46)
            self.draw_button(retry, "RETRY",
                             active=self.hover == "action:retry")
            self.draw_button(back, "LEVEL MAP",
                             active=self.hover == "action:map")

    def draw_title(self):
        offset = (self.bg_offset * 0.4) % HEIGHT
        self.screen.blit(self.bg, (0, offset - HEIGHT))
        self.screen.blit(self.bg, (0, offset))
        self.stars.draw(self.screen)

        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((4, 7, 20, 110))
        self.screen.blit(shade, (0, 0))

        bob = math.sin(self.title_time * 1.6) * 9
        self.screen.blit(self.title_player, (44, 300 + bob))
        raider = self.title_enemies["raider"]
        inter = self.title_enemies["interceptor"]
        tank = self.title_enemies["juggernaut"]
        self.screen.blit(raider, (WIDTH - 196 + math.sin(self.title_time) * 14,
                                  266 + math.cos(self.title_time * 1.3) * 12))
        self.screen.blit(inter, (WIDTH - 214 + math.cos(self.title_time) * 16,
                                 336 + math.sin(self.title_time * 1.2) * 14))
        self.screen.blit(tank, (WIDTH - 214 + math.sin(self.title_time) * 10,
                                404 + math.cos(self.title_time * 1.4) * 8))

        # title
        self.draw_text("SPACE", self.fonts["huge"], (32, 98, 138),
                       (WIDTH // 2 + 4, 40), "midtop")
        self.draw_text("SPACE", self.fonts["huge"], WHITE,
                       (WIDTH // 2, 36), "midtop")
        self.draw_text("DEFENDERS", self.fonts["huge"], (34, 112, 150),
                       (WIDTH // 2 + 4, 126), "midtop")
        self.draw_text("DEFENDERS", self.fonts["huge"], CYAN,
                       (WIDTH // 2, 122), "midtop")
        self.draw_text("H O L D   T H E   L I N E", self.fonts["tiny"],
                       (150, 190, 220), (WIDTH // 2, 214), "midtop")

        for i, label in enumerate(self.title_options):
            rect = self.title_button_rect(i)
            key = "title:%d" % i
            self.draw_button(rect, label,
                             active=(self.menu_index == i
                                     or self.hover == key),
                             colour=RED if label == "EXIT" else CYAN)
        self.draw_text("ENTER / (A)  SELECT      ARROWS / MOUSE  PICK",
                       self.fonts["tiny"], (120, 152, 180),
                       (WIDTH // 2, 398), "center")

        self.draw_text("STREAK PRIZES", self.fonts["tiny"], GRAY,
                       (WIDTH // 2, 414), "midtop")
        prize_kinds = list(PRIZES)
        spacing = 118
        start = WIDTH // 2 - spacing * (len(prize_kinds) - 1) // 2
        for i, kind in enumerate(prize_kinds):
            icon = self.title_prizes[kind]
            x = start + i * spacing
            self.screen.blit(icon, icon.get_rect(center=(x, 444)))
            self.draw_text(PRIZES[kind]["label"], self.fonts["tiny"],
                           PRIZES[kind]["colour"],
                           (x, 468), "midtop")

        self.draw_text(
            "WASD / STICK  MOVE    SPACE / A  FIRE    F11  FULLSCREEN    M  MUTE",
            self.fonts["tiny"], (140, 166, 190),
            (WIDTH // 2, 516), "center")
        self.draw_text("HULL " + self.paint_hex + "    DRONE " +
                       WINGMEN[progress.drone(self.save)]["name"],
                       self.fonts["tiny"], ORANGE,
                       (WIDTH // 2, 540), "center")
        if self.gamepad.connected:
            name = self.gamepad.name()
            if len(name) > 26:
                name = name[:24] + ".."
            self.draw_text("GAMEPAD CONNECTED: " + name, self.fonts["tiny"],
                           GREEN, (WIDTH // 2, 590), "center")
        self.draw_text("BEST {:06d}".format(self.best), self.fonts["tiny"],
                       ORANGE, (WIDTH - 24, 20), "topright")
        self.draw_text("MADE WITH PYTHON + PYGAME", self.fonts["tiny"],
                       (80, 96, 118), (24, 20))
        self.draw_notice()

    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000, 1 / 30)
            running = self.handle_events()
            self.update(dt)
            self.draw()
            self.present()
            self.audio.update()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
