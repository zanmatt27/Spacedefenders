"""
SPACE DEFENDERS
A small arcade shooter made with Python + Pygame.

Run it:
    python main.py

Controls:
    WASD / ARROW KEYS  move
    SPACE              fire
    P or ESC           pause
    R                  restart after game over
    M                  mute music
"""

import json
import math
import os
import random
import sys

import pygame

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE_DIR, "assets")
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

# Every enemy kind: picture, size, hit points, speed, points, hit radius and
# how it moves and shoots.
ENEMIES = {
    "raider": {
        "image": "enemy_raider", "size": 58, "hp": 1, "speed": 92,
        "score": 10, "radius": 23, "sway": 1.9, "amp": 26,
        "fire_min": 2.8, "fire_max": 4.6, "colour": (255, 96, 84),
    },
    "interceptor": {
        "image": "enemy_interceptor", "size": 60, "hp": 2, "speed": 128,
        "score": 25, "radius": 23, "sway": 3.1, "amp": 62,
        "fire_min": 2.2, "fire_max": 3.8, "colour": (206, 128, 255),
    },
    "juggernaut": {
        "image": "enemy_juggernaut", "size": 88, "hp": 7, "speed": 50,
        "score": 60, "radius": 36, "sway": 0.8, "amp": 14,
        "fire_min": 2.6, "fire_max": 4.0, "colour": (118, 232, 146),
    },
}

PRIZES = {
    "shield": {"label": "SHIELD", "colour": (90, 176, 255)},
    "triple": {"label": "TRIPLE SHOT", "colour": (255, 164, 78)},
    "rapid": {"label": "RAPID FIRE", "colour": (255, 216, 92)},
    "repair": {"label": "HULL +1", "colour": (120, 232, 152)},
}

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
    def __init__(self):
        self.ok = pygame.mixer.get_init() is not None
        self.sounds = {}
        self.muted = False
        if not self.ok:
            return
        for key, (filename, volume) in SOUND_FILES.items():
            try:
                sound = pygame.mixer.Sound(asset_path(filename))
                sound.set_volume(volume)
                self.sounds[key] = sound
            except pygame.error:
                pass
        try:
            pygame.mixer.music.load(asset_path("music.wav"))
            pygame.mixer.music.set_volume(0.30)
            pygame.mixer.music.play(-1)
        except pygame.error:
            pass

    def play(self, key):
        if self.ok and not self.muted and key in self.sounds:
            self.sounds[key].play()

    def toggle_mute(self):
        self.muted = not self.muted
        if self.ok:
            pygame.mixer.music.set_volume(0.0 if self.muted else 0.30)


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
    def __init__(self, x, y, vx, vy, base_image, friendly, damage=1):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.friendly = friendly
        self.damage = damage
        self.radius = 6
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


class Player:
    def __init__(self, game):
        self.game = game
        self.image = game.images["player"]
        self.x = WIDTH / 2
        self.y = HEIGHT - 110
        self.speed = 390
        self.radius = 19
        self.lives = 3
        self.cool = 0
        self.invuln_until = 0
        self.shield_until = 0
        self.triple_until = 0
        self.rapid_until = 0
        self.trail_timer = 0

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
        rapid = self.game.time < self.rapid_until
        triple = self.game.time < self.triple_until
        self.cool = 0.085 if rapid else 0.2
        offsets = (-17, 0, 17) if triple else (0,)
        for offset in offsets:
            self.game.bullets.append(Bullet(
                self.x + offset, self.y - 32, 0, -720,
                self.game.images["player_bolt"], True))
        self.game.audio.play("laser")
        for _ in range(3):
            self.game.particles.append(Particle(
                self.x + random.uniform(-18, 18), self.y - 30,
                random.uniform(-30, 30), random.uniform(-140, -60),
                (190, 250, 255), 0.16, 1, 0))

    def is_invulnerable(self):
        return self.game.time < self.invuln_until

    def draw(self, surface):
        if self.is_invulnerable() and int(self.game.time * 14) % 2 == 0:
            return
        if self.game.time < self.shield_until:
            pulse = 2 + math.sin(self.game.time * 8) * 2
            pygame.draw.circle(surface, (70, 180, 255),
                               (int(self.x), int(self.y)), int(38 + pulse), 3)
            pygame.draw.circle(surface, (180, 240, 255),
                               (int(self.x), int(self.y)), int(44 + pulse), 1)
        surface.blit(self.image, self.image.get_rect(
            center=(int(self.x), int(self.y))))


class Enemy:
    def __init__(self, game, kind, x, wave):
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
        self.speed = info["speed"] + wave * 3.5
        self.hp = info["hp"] + (wave // 4 if kind == "juggernaut" else 0)
        self.max_hp = self.hp
        self.radius = info["radius"]
        self.flash = 0
        self.fire_cool = random.uniform(1.2, info["fire_max"])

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
# the game
# ---------------------------------------------------------------------------

class Game:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Space Defenders")
        self.clock = pygame.time.Clock()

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

        self.images = {
            "player": scaled(pygame.image.load(
                asset_path("player_ship.png")).convert_alpha(), 64),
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
        pygame.display.set_icon(self.images["player"])

        self.stars = Starfield()
        self.best = load_best()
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
        self.state = "title"
        self.reset()

    # -- setup -------------------------------------------------------------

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
        self.spawn_left = 0
        self.spawn_timer = 0
        self.wave_pause = 1.5
        self.time = 0.0
        self.shake = 0.0
        self.banner = ""
        self.banner_timer = 0.0
        self.game_over_time = 0.0
        self.reward_shown = False
        self.reward_time = 0.0
        self.sparkles = []

    def start_game(self):
        self.reset()
        self.state = "playing"
        self.wave = 1
        self.begin_wave()

    def begin_wave(self):
        self.spawn_left = 4 + self.wave * 2
        self.spawn_timer = 0.8
        self.wave_pause = 2.0
        self.banner = "WAVE {:02d}".format(self.wave)
        self.banner_timer = 2.4
        self.audio.play("wave")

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
        """Simple bot used for testing and screenshots."""
        player = self.player
        dx = 0.0
        target = None
        for enemy in self.enemies:
            if target is None or enemy.y > target.y:
                target = enemy
        if target is not None:
            if abs(target.x - player.x) > 12:
                dx = 1 if target.x > player.x else -1
        if self.prizes:
            nearest = min(self.prizes, key=lambda p: abs(p.x - player.x))
            if abs(nearest.x - player.x) > 10:
                dx = 1 if nearest.x > player.x else -1
        # dodge anything coming straight at us
        for bullet in self.bullets:
            if not bullet.friendly and 0 < player.y - bullet.y < 170:
                if abs(bullet.x - player.x) < 42:
                    dx = -1 if bullet.x > player.x else 1
                    break
        return dx, 0, True

    def handle_action(self, action):
        """Run one menu action from a key or a controller button.

        Returns False when the player asked to quit the game.
        """
        if action == "mute":
            self.audio.toggle_mute()
            return True
        if self.state == "title":
            if action in ("confirm", "pause"):
                self.start_game()
            elif action == "back":
                return False
        elif self.state == "playing":
            if action in ("pause", "back"):
                self.state = "paused"
        elif self.state == "paused":
            if action in ("pause", "confirm", "back"):
                self.state = "playing"
        elif self.state == "gameover":
            if action in ("confirm", "pause", "restart"):
                self.start_game()
            elif action == "back":
                self.state = "title"
                self.reset()
        return True

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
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

            if self.state == "reward":
                # any key or controller button closes the pop-up
                if (event.type in (pygame.KEYDOWN, pygame.JOYBUTTONDOWN)
                        and self.reward_time > 0.5):
                    self.close_reward()
                continue

            action = None
            if event.type == pygame.KEYDOWN:
                action = KEY_ACTIONS.get(event.key)
            elif event.type == pygame.JOYBUTTONDOWN:
                action = BUTTON_ACTIONS.get(event.button)
            if action and not self.handle_action(action):
                return False
        return True

    # -- spawning ----------------------------------------------------------

    def pick_enemy_kind(self):
        choices = [("raider", 8)]
        if self.wave >= 2:
            choices.append(("interceptor", 3 + self.wave))
        if self.wave >= 3:
            choices.append(("juggernaut", 1 + self.wave // 2))
        kinds = [c[0] for c in choices]
        weights = [c[1] for c in choices]
        return random.choices(kinds, weights)[0]

    def spawn_enemy(self):
        kind = self.pick_enemy_kind()
        x = random.uniform(100, WIDTH - 100)
        self.enemies.append(Enemy(self, kind, x, self.wave))

    def enemy_shoot(self, enemy):
        if self.state != "playing":
            return
        speed = 240 + self.wave * 6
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

    def drop_prize(self):
        kind = random.choice(list(PRIZES))
        if self.player.lives >= 5 and kind == "repair":
            kind = random.choice(["shield", "triple", "rapid"])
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
        if self.time < player.shield_until:
            player.shield_until = 0
            player.invuln_until = self.time + 1.1
            self.spawn_explosion(player.x, player.y, (90, 190, 255), 20)
            self.add_popup("SHIELD DOWN", player.x, player.y - 44, CYAN)
            self.shake = 7
            self.audio.play("powerup")
        else:
            player.lives -= 1
            self.streak = 0
            self.next_prize = 5
            player.invuln_until = self.time + 2.2
            self.spawn_explosion(player.x, player.y, (120, 220, 255), 34)
            self.add_popup("HULL HIT!", player.x, player.y - 46, RED)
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

    def end_game(self):
        self.state = "gameover"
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
        # enemy shots vs player
        for bullet in self.bullets[:]:
            if bullet.friendly:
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
            player.shield_until = self.time + 9
            message = "SHIELD ONLINE"
        elif kind == "triple":
            player.triple_until = self.time + 12
            message = "TRIPLE SHOT"
        elif kind == "rapid":
            player.rapid_until = self.time + 10
            message = "RAPID FIRE"
        else:
            player.lives = min(5, player.lives + 1)
            message = "HULL REPAIRED"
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
        self.draw_text("COMPLETE", self.fonts["big"], (255, 196, 120),
                       (392, 86), "topleft", surface=card)
        self.draw_text("FINAL SCORE", self.fonts["tiny"], CYAN,
                       (392, 156), "topleft", surface=card)
        pygame.draw.line(card, (52, 74, 112), (392, 372), (748, 372), 1)
        return card

    def enter_reward(self):
        self.state = "reward"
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
        self.state = "gameover"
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
        self.draw_text("{:06d}".format(self.score), self.fonts["big"], WHITE,
                       (x, rect.y + 176), alpha=alpha)
        self.draw_text(
            "WAVE {:02d}    BEST STREAK {:02d}".format(
                max(1, self.wave), self.best_streak),
            self.fonts["tiny"], GRAY, (x, rect.y + 234), alpha=alpha)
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
        if self.state == "paused":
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
                self.enter_reward()
            return

        self.time += dt
        self.banner_timer = max(0.0, self.banner_timer - dt)

        dx, dy, firing = self.read_input()
        self.player.move(dx, dy, dt)
        self.player.try_shoot(firing, dt)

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

        # waves
        if self.spawn_left > 0:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0 and len(self.enemies) < 9:
                self.spawn_enemy()
                self.spawn_left -= 1
                self.spawn_timer = max(0.38, 1.15 - self.wave * 0.05)
        elif not self.enemies:
            self.wave_pause -= dt
            if self.wave_pause <= 0:
                self.wave += 1
                self.begin_wave()

    def draw(self):
        if self.state == "title":
            self.draw_title()
            return

        # --- the playfield, drawn to its own surface so it can shake ---
        self.world.blit(self.bg, (0, self.bg_offset - HEIGHT))
        self.world.blit(self.bg, (0, self.bg_offset))
        self.world.blit(self.veil, (0, 0))
        self.stars.draw(self.world)
        for prize in self.prizes:
            prize.draw(self.world)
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

    def draw_hud(self):
        self.screen.blit(self.hud_bar, (0, 0))
        self.draw_text("SCORE", self.fonts["tiny"], CYAN, (24, 12))
        self.draw_text("{:06d}".format(self.score), self.fonts["mid"],
                       WHITE, (24, 26))
        self.draw_text("BEST {:06d}".format(max(self.best, self.score)),
                       self.fonts["tiny"], GRAY, (24, 54))

        self.draw_text("WAVE {:02d}".format(max(1, self.wave)),
                       self.fonts["mid"], WHITE, (WIDTH // 2, 14), "midtop")
        if self.streak:
            colour = ORANGE if self.streak >= 5 else GRAY
            self.draw_text(
                "STREAK {}   x{}".format(self.streak, self.multiplier()),
                self.fonts["tiny"], colour, (WIDTH // 2, 48), "midtop")
        else:
            self.draw_text("STREAK 0", self.fonts["tiny"], GRAY,
                           (WIDTH // 2, 48), "midtop")

        self.draw_text("LIVES", self.fonts["tiny"], CYAN,
                       (WIDTH - 24, 12), "topright")
        for i in range(self.player.lives):
            self.screen.blit(self.life_icon, (
                WIDTH - 24 - 28 - i * 30, 30))

        # active streak prizes
        active = [
            ("shield", self.player.shield_until - self.time),
            ("triple", self.player.triple_until - self.time),
            ("rapid", self.player.rapid_until - self.time),
        ]
        active = [(k, t) for k, t in active if t > 0]
        if active:
            x = 22
            self.draw_text("PRIZES", self.fonts["tiny"], GRAY,
                           (x, HEIGHT - 62))
            for kind, remaining in active:
                icon = self.hud_icons[kind]
                self.screen.blit(icon, (x, HEIGHT - 42))
                self.draw_text("{:.0f}s".format(math.ceil(remaining)),
                               self.fonts["tiny"],
                               PRIZES[kind]["colour"], (x + 32, HEIGHT - 36))
                x += 78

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
        self.draw_text("FINAL SCORE", self.fonts["tiny"], CYAN,
                       (WIDTH // 2, 300), "center")
        self.draw_text("{:06d}".format(self.score), self.fonts["huge"],
                       WHITE, (WIDTH // 2, 350), "center")
        self.draw_text("BEST {:06d}     WAVE {:02d}     BEST STREAK {}".format(
            self.best, max(1, self.wave), self.best_streak),
            self.fonts["tiny"], GRAY, (WIDTH // 2, 408), "center")
        if self.game_over_time > 0.6:
            blink = 200 + int(55 * math.sin(self.game_over_time * 5))
            self.draw_text("R / (A) RETRY      ESC / (B) TITLE",
                           self.fonts["small"], WHITE,
                           (WIDTH // 2, 462), "center", alpha=blink)

    def draw_title(self):
        offset = (self.bg_offset * 0.4) % HEIGHT
        self.screen.blit(self.bg, (0, offset - HEIGHT))
        self.screen.blit(self.bg, (0, offset))
        self.stars.draw(self.screen)

        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((4, 7, 20, 110))
        self.screen.blit(shade, (0, 0))

        bob = math.sin(self.title_time * 1.6) * 9
        self.screen.blit(self.title_player,
                         (WIDTH // 2 - 54, 276 + bob))
        raider = self.title_enemies["raider"]
        inter = self.title_enemies["interceptor"]
        tank = self.title_enemies["juggernaut"]
        self.screen.blit(raider, (120 + math.sin(self.title_time) * 14,
                                  300 + math.cos(self.title_time * 1.3) * 12))
        self.screen.blit(inter, (WIDTH - 190 + math.cos(self.title_time) * 16,
                                 250 + math.sin(self.title_time * 1.2) * 14))
        self.screen.blit(tank, (WIDTH - 180 + math.sin(self.title_time) * 10,
                                388 + math.cos(self.title_time * 1.4) * 8))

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
        self.draw_text("FINISH A RUN TO UNLOCK A REWARD", self.fonts["tiny"],
                       (214, 130, 168), (WIDTH // 2, 236), "midtop")

        self.draw_text("STREAK PRIZES", self.fonts["tiny"], GRAY,
                       (WIDTH // 2, 398), "midtop")
        prize_kinds = list(PRIZES)
        spacing = 132
        start = WIDTH // 2 - spacing * (len(prize_kinds) - 1) // 2
        for i, kind in enumerate(prize_kinds):
            icon = self.title_prizes[kind]
            x = start + i * spacing
            self.screen.blit(icon, icon.get_rect(center=(x, 440)))
            self.draw_text(PRIZES[kind]["label"], self.fonts["tiny"],
                           PRIZES[kind]["colour"],
                           (x, 470), "midtop")

        if int(self.title_time * 2) % 2 == 0:
            self.draw_text("PRESS ENTER OR (A) TO LAUNCH", self.fonts["mid"],
                           WHITE, (WIDTH // 2, 522), "center")
        self.draw_text(
            "WASD / STICK  MOVE     SPACE / A  FIRE     P / START  PAUSE     M  MUTE",
            self.fonts["tiny"], (140, 166, 190),
            (WIDTH // 2, 576), "center")
        if self.gamepad.connected:
            name = self.gamepad.name()
            if len(name) > 26:
                name = name[:24] + ".."
            self.draw_text("GAMEPAD CONNECTED: " + name, self.fonts["tiny"],
                           GREEN, (WIDTH // 2, 596), "center")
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
            pygame.display.flip()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
