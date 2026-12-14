"""
Builds every picture and sound used by Space Defenders.

Run it with:  python make_assets.py
Everything is generated from scratch, so no downloads are needed.
Pillow is only required to rebuild the art, not to play the game.
"""

import math
import os
import random
import wave
from array import array

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets")
SS = 4                       # supersampling for smooth shapes
UNIT = 96                    # art is designed on a 96 x 96 grid
FINAL = 192                  # saved ship size in pixels
random.seed(7)


# ---------------------------------------------------------------------------
# small drawing helpers
# ---------------------------------------------------------------------------

def P(points):
    return [(round(x * SS), round(y * SS)) for x, y in points]


def poly(d, points, fill):
    d.polygon(P(points), fill=fill)


def ellipse(d, box, fill):
    d.ellipse([round(v * SS) for v in box], fill=fill)


def line(d, points, fill, width=2):
    d.line(P(points), fill=fill, width=max(1, round(width * SS)), joint="curve")


def mirror(points):
    """Mirror points across the vertical centre line of the 96-unit canvas."""
    return [(UNIT - x, y) for x, y in reversed(points)]


def blank(size=UNIT):
    return Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))


def shrink(img, size=FINAL):
    return img.resize((size, size), Image.LANCZOS)


def outlined(img, colour=(7, 11, 26), spread=5):
    """Put a soft, even dark outline around a sprite."""
    alpha = img.getchannel("A").filter(ImageFilter.MaxFilter(spread * 2 + 1))
    rim = Image.new("RGBA", img.size, colour)
    rim.putalpha(alpha)
    return Image.alpha_composite(rim, img)


def glow_layer(img, blur=10):
    return shrink(img).filter(ImageFilter.GaussianBlur(blur))


def save(img, name):
    img.save(os.path.join(OUT, name))


# ---------------------------------------------------------------------------
# player ship
# ---------------------------------------------------------------------------

def player_ship():
    art = blank()
    d = ImageDraw.Draw(art)
    glow = blank()
    gd = ImageDraw.Draw(glow)

    # engine light behind the hull
    ellipse(gd, (35, 80, 61, 109), (255, 150, 50, 190))
    ellipse(gd, (42, 86, 54, 112), (255, 230, 160, 220))

    hull_dark = (26, 62, 106)
    hull = (52, 141, 194)
    hull_light = (116, 219, 240)
    wing = (30, 74, 120)
    wing_light = (92, 196, 232)
    orange = (255, 155, 62)

    right_wing = [(48, 32), (56, 44), (88, 70), (84, 86), (60, 80), (56, 56)]
    poly(d, right_wing, wing)
    poly(d, mirror(right_wing), wing)
    line(d, [(56, 45), (86, 70)], wing_light, 2)
    line(d, [(57, 51), (83, 83)], wing_light, 1)
    line(d, [(60, 55), (84, 69)], (16, 34, 60), 1)

    # orange wing stripes
    line(d, [(68, 63), (77, 81)], orange, 3)
    line(d, [(24, 63), (15, 81)], orange, 3)

    body = [(48, 6), (52, 24), (55, 48), (59, 82), (54, 92),
            (42, 92), (37, 82), (41, 48), (44, 24)]
    poly(d, body, hull)
    poly(d, [(48, 10), (51, 30), (53, 74), (48, 88), (43, 74),
             (45, 30)], hull_light)
    poly(d, [(48, 34), (52, 50), (54, 80), (48, 88), (42, 80),
             (44, 50)], hull_dark)

    # canopy
    ellipse(d, (40, 24, 56, 46), (18, 46, 76))
    ellipse(d, (41, 26, 55, 45), (188, 247, 255))
    ellipse(d, (46, 28, 52, 38), (255, 255, 255))
    ellipse(d, (44, 30, 48, 40), (118, 226, 250))

    # engine nozzles
    for x0, x1 in ((36, 45), (51, 60)):
        poly(d, [(x0, 83), (x1, 83), (x1 - 1, 93), (x0 + 1, 93)],
             (52, 66, 86))
        poly(d, [(x0 + 2, 86), (x1 - 2, 86), (x1 - 3, 92), (x0 + 3, 92)],
             (255, 178, 66))
        poly(d, [(x0 + 3, 91), (x1 - 3, 91), (x1 - 5, 95), (x0 + 5, 95)],
             (255, 238, 190))

    # small hull lights
    ellipse(d, (46, 58, 50, 62), orange)
    ellipse(d, (44, 68, 47, 71), (255, 220, 120))

    art = shrink(art)
    art = Image.alpha_composite(glow_layer(glow, 12), art)
    save(outlined(art), "player_ship.png")


# ---------------------------------------------------------------------------
# enemy ships (all face downwards)
# ---------------------------------------------------------------------------

def raider():
    """Small, fast crescent fighter - warm red."""
    art = blank()
    d = ImageDraw.Draw(art)
    glow = blank()
    gd = ImageDraw.Draw(glow)

    dark = (122, 24, 40)
    mid = (208, 48, 62)
    light = (255, 118, 112)
    pale = (255, 214, 190)

    body = [(48, 92), (58, 62), (88, 56), (82, 24), (60, 32),
            (54, 10), (48, 22), (42, 10), (36, 32), (14, 24),
            (8, 56), (38, 62)]
    poly(d, body, mid)
    poly(d, [(48, 92), (55, 64), (78, 58), (74, 34), (57, 40),
             (48, 30), (39, 40), (22, 34), (18, 58), (41, 64)], dark)
    poly(d, [(48, 84), (54, 62), (66, 56), (60, 42), (48, 52),
             (36, 42), (30, 56), (42, 62)], mid)
    line(d, [(82, 26), (62, 34), (56, 39)], light, 2)
    line(d, [(14, 26), (34, 34), (40, 39)], light, 2)
    line(d, [(48, 34), (48, 74)], (255, 130, 120), 2)

    # glowing eyes + engine
    for ex in (39, 57):
        ellipse(gd, (ex - 4, 46, ex + 4, 56), (255, 80, 70, 220))
        ellipse(d, (ex - 3, 47, ex + 3, 54), (255, 228, 170))
        ellipse(d, (ex - 1, 49, ex + 1, 52), (255, 90, 60))
    ellipse(gd, (43, 10, 53, 24), (255, 140, 60, 180))
    ellipse(d, (46, 14, 50, 22), (255, 190, 90))

    art = shrink(art)
    art = Image.alpha_composite(glow_layer(glow, 9), art)
    save(outlined(art, spread=4), "enemy_raider.png")


def interceptor():
    """Sleek, zig-zagging purple interceptor."""
    art = blank()
    d = ImageDraw.Draw(art)
    glow = blank()
    gd = ImageDraw.Draw(glow)

    dark = (64, 30, 102)
    mid = (128, 66, 180)
    light = (196, 120, 240)
    cyan = (110, 240, 255)

    body = [(48, 92), (58, 64), (88, 52), (76, 20), (54, 26),
            (48, 6), (42, 26), (20, 20), (8, 52), (38, 64)]
    poly(d, body, mid)
    poly(d, [(48, 92), (55, 64), (74, 52), (66, 30), (52, 36),
             (48, 24), (44, 36), (30, 30), (22, 52), (41, 64)], dark)
    poly(d, [(48, 84), (52, 58), (48, 44), (44, 58)], (74, 40, 112))
    line(d, [(78, 24), (62, 31), (56, 37)], light, 2)
    line(d, [(18, 24), (34, 31), (40, 37)], light, 2)
    line(d, [(48, 8), (48, 30)], light, 2)

    ellipse(gd, (41, 44, 55, 62), (90, 240, 255, 210))
    ellipse(d, (43, 46, 53, 60), (190, 255, 255))
    ellipse(d, (46, 48, 50, 56), (255, 255, 255))
    for ex in (31, 65):
        ellipse(gd, (ex - 4, 40, ex + 4, 50), (200, 110, 255, 220))
        ellipse(d, (ex - 2, 42, ex + 2, 48), (245, 220, 255))

    art = shrink(art)
    art = Image.alpha_composite(glow_layer(glow, 9), art)
    save(outlined(art, spread=4), "enemy_interceptor.png")


def wingman_ship():
    """Small friendly drone that flies beside the player and fires too."""
    art = blank()
    d = ImageDraw.Draw(art)
    glow = blank()
    gd = ImageDraw.Draw(glow)

    dark = (16, 74, 96)
    mid = (62, 196, 216)
    light = (206, 252, 255)
    pale = (255, 255, 255)

    body = [(48, 6), (57, 34), (53, 80), (48, 92), (43, 80), (39, 34)]
    poly(d, body, mid)
    poly(d, [(48, 14), (54, 40), (51, 76), (48, 86), (45, 76),
             (42, 40)], dark)
    line(d, [(48, 16), (48, 82)], light, 2)

    # stubby wings
    poly(d, [(38, 40), (20, 58), (26, 72), (40, 66)], mid)
    poly(d, [(58, 40), (76, 58), (70, 72), (56, 66)], mid)
    line(d, [(20, 58), (26, 72)], light, 2)
    line(d, [(76, 58), (70, 72)], light, 2)
    poly(d, [(26, 72), (31, 74), (28, 82), (24, 78)], (34, 120, 140))
    poly(d, [(70, 72), (65, 74), (68, 82), (72, 78)], (34, 120, 140))

    # cockpit glow
    ellipse(gd, (39, 28, 57, 46), (120, 250, 255, 210))
    ellipse(d, (42, 31, 54, 43), (198, 255, 255))
    ellipse(d, (45, 34, 51, 40), pale)

    # engine
    ellipse(gd, (43, 80, 53, 96), (120, 245, 225, 190))
    ellipse(d, (45, 84, 51, 93), (196, 255, 244))

    art = shrink(art)
    art = Image.alpha_composite(glow_layer(glow, 9), art)
    save(outlined(art, spread=4), "wingman_ship.png")


def juggernaut():
    """Slow, armoured gunship - acid green."""
    art = blank()
    d = ImageDraw.Draw(art)
    glow = blank()
    gd = ImageDraw.Draw(glow)

    dark = (24, 70, 56)
    mid = (48, 132, 96)
    light = (126, 210, 140)
    steel = (88, 102, 100)
    hazard = (255, 196, 64)

    hull = [(48, 94), (72, 82), (90, 58), (86, 26), (64, 14),
            (32, 14), (10, 26), (6, 58), (24, 82)]
    poly(d, hull, mid)
    poly(d, [(26, 22), (70, 22), (80, 58), (48, 80), (16, 58)], dark)
    poly(d, [(36, 20), (60, 20), (66, 46), (48, 60), (30, 46)], (34, 96, 74))
    poly(d, [(48, 26), (58, 34), (54, 50), (48, 58), (42, 50),
             (38, 34)], mid)
    line(d, [(64, 16), (84, 28), (88, 56)], light, 2)
    line(d, [(32, 16), (12, 28), (8, 56)], light, 2)

    # armour plates
    line(d, [(22, 66), (36, 74)], light, 2)
    line(d, [(74, 66), (60, 74)], light, 2)
    for i in range(4):
        line(d, [(30 + i * 3, 78), (34 + i * 3, 86)], (18, 54, 44), 2)

    # twin cannons
    for x0 in (27, 59):
        poly(d, [(x0, 72), (x0 + 10, 72), (x0 + 9, 93), (x0 + 1, 93)], steel)
        poly(d, [(x0 + 3, 74), (x0 + 7, 74), (x0 + 7, 88), (x0 + 3, 88)],
             (40, 48, 52))
    # hazard stripes on the wings
    for x0 in (12, 74):
        poly(d, [(x0, 52), (x0 + 10, 44), (x0 + 12, 49), (x0 + 2, 57)], hazard)

    ellipse(gd, (39, 40, 57, 58), (255, 170, 60, 230))
    ellipse(d, (41, 42, 55, 56), (255, 196, 90))
    ellipse(d, (44, 45, 52, 53), (255, 248, 210))
    ellipse(d, (46, 47, 50, 51), (60, 30, 10))

    art = shrink(art)
    art = Image.alpha_composite(glow_layer(glow, 10), art)
    save(outlined(art, spread=5), "enemy_juggernaut.png")


# ---------------------------------------------------------------------------
# projectiles
# ---------------------------------------------------------------------------

def player_bolt():
    w, h = 24, 44
    art = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    glow = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(art)
    gd = ImageDraw.Draw(glow)

    def E(img_draw, box, fill):
        img_draw.ellipse([round(v * SS) for v in box], fill=fill)

    E(gd, (5, 4, 19, 42), (60, 200, 255, 180))
    E(gd, (8, 10, 16, 36), (180, 255, 255, 220))
    E(d, (9, 6, 15, 34), (100, 232, 255))
    E(d, (10, 8, 14, 32), (240, 255, 255))
    E(d, (11, 9, 13, 24), (255, 255, 255))
    E(d, (10, 30, 14, 38), (80, 180, 255))
    img = art.filter(ImageFilter.GaussianBlur(0.5))
    img = Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(5)), img)
    img.resize((w * 6, h * 6), Image.LANCZOS).save(
        os.path.join(OUT, "player_bolt.png"))


def enemy_bolt():
    w, h = 22, 38
    art = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    glow = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(art)
    gd = ImageDraw.Draw(glow)

    def E(img_draw, box, fill):
        img_draw.ellipse([round(v * SS) for v in box], fill=fill)

    E(gd, (3, 3, 19, 30), (255, 60, 160, 190))
    E(gd, (7, 6, 15, 22), (255, 200, 245, 220))
    E(d, (6, 6, 16, 26), (240, 70, 160))
    E(d, (8, 8, 14, 22), (255, 205, 240))
    E(d, (10, 10, 12, 16), (255, 255, 255))
    # tapered tail
    d.polygon(P([(8, 24), (14, 24), (11, 36)]), fill=(255, 90, 170))
    img = art.filter(ImageFilter.GaussianBlur(0.5))
    img = Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(5)), img)
    img.resize((w * 6, h * 6), Image.LANCZOS).save(
        os.path.join(OUT, "enemy_bolt.png"))


# ---------------------------------------------------------------------------
# streak prize tokens
# ---------------------------------------------------------------------------

def token(colour, dark_colour, glyph):
    """Round-ish hexagon badge with a bright glyph drawn by `glyph`."""
    size = 72
    art = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(art)
    cx = cy = size / 2

    pts = []
    for i in range(6):
        a = math.radians(30 + i * 60)
        pts.append((cx + math.cos(a) * 27, cy + math.sin(a) * 27))
    poly(d, pts, dark_colour)
    inner = []
    for i in range(6):
        a = math.radians(30 + i * 60)
        inner.append((cx + math.cos(a) * 22, cy + math.sin(a) * 22))
    poly(d, inner, colour)

    # glassy highlight
    line(d, [(cx - 16, cy - 14), (cx - 4, cy - 21)], (255, 255, 255), 3)

    glyph(d, cx, cy)
    art = shrink(art, 144)
    # keep the outline tight around the badge
    alpha = art.getchannel("A").filter(ImageFilter.MaxFilter(7))
    rim = Image.new("RGBA", art.size, (7, 11, 26))
    rim.putalpha(alpha)
    art = Image.alpha_composite(rim, art)
    return art


def glyph_shield(d, cx, cy):
    pts = [(cx, cy - 15), (cx + 13, cy - 10), (cx + 11, cy + 4),
           (cx, cy + 16), (cx - 11, cy + 4), (cx - 13, cy - 10)]
    poly(d, pts, (238, 250, 255))
    poly(d, [(cx, cy - 10), (cx + 8, cy - 7), (cx + 6, cy + 3),
             (cx, cy + 10), (cx - 6, cy + 3), (cx - 8, cy - 7)],
         (70, 150, 255))
    line(d, [(cx, cy - 8), (cx, cy + 8)], (238, 250, 255), 2)


def glyph_triple(d, cx, cy):
    for dx in (-12, 0, 12):
        poly(d, [(cx + dx, cy - 14), (cx + dx + 6, cy + 1),
                 (cx + dx + 2, cy + 1), (cx + dx + 2, cy + 14),
                 (cx + dx - 2, cy + 14), (cx + dx - 2, cy + 1),
                 (cx + dx - 6, cy + 1)], (255, 252, 245))


def glyph_rapid(d, cx, cy):
    pts = [(cx + 4, cy - 16), (cx - 9, cy + 2), (cx - 1, cy + 2),
           (cx - 5, cy + 16), (cx + 10, cy - 4), (cx + 2, cy - 4)]
    poly(d, pts, (255, 255, 245))


def glyph_repair(d, cx, cy):
    poly(d, [(cx - 5, cy - 15), (cx + 5, cy - 15), (cx + 5, cy - 5),
             (cx + 15, cy - 5), (cx + 15, cy + 5), (cx + 5, cy + 5),
             (cx + 5, cy + 15), (cx - 5, cy + 15), (cx - 5, cy + 5),
             (cx - 15, cy + 5), (cx - 15, cy - 5), (cx - 5, cy - 5)],
         (245, 255, 250))


def glyph_wingman(d, cx, cy):
    for side in (-1, 1):
        x = cx + side * 12
        poly(d, [(x, cy - 16), (x + 8, cy + 6), (x + 3, cy + 4),
                 (x, cy + 14), (x - 3, cy + 4), (x - 8, cy + 6)],
             (240, 255, 255))


def prizes():
    specs = [
        ("prize_shield.png", (64, 150, 255), (24, 66, 150), glyph_shield),
        ("prize_triple.png", (255, 146, 52), (146, 62, 20), glyph_triple),
        ("prize_rapid.png", (255, 206, 66), (146, 98, 16), glyph_rapid),
        ("prize_wingman.png", (96, 236, 214), (18, 104, 96), glyph_wingman),
        ("prize_repair.png", (78, 214, 128), (24, 102, 60), glyph_repair),
    ]
    for name, colour, dark, glyph in specs:
        save(token(colour, dark, glyph), name)


# ---------------------------------------------------------------------------
# nebula backdrop
# ---------------------------------------------------------------------------

def background():
    W, H = 900, 640
    base = (6, 9, 24)
    img = Image.new("RGB", (W, H), base)

    clouds = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(clouds)
    palette = [
        (54, 34, 120, 120), (22, 74, 126, 110), (96, 32, 96, 95),
        (18, 110, 110, 70), (72, 46, 140, 90),
    ]
    for _ in range(26):
        col = random.choice(palette)
        w = random.randint(140, 420)
        h = random.randint(90, 260)
        x = random.randint(-80, W - 40)
        y = random.randint(-60, H - 40)
        cd.ellipse([x, y, x + w, y + h], fill=col)
    clouds = clouds.filter(ImageFilter.GaussianBlur(48))

    # fade the clouds to nothing at the top and bottom edges so the image
    # can scroll forever without a visible seam
    fade = Image.new("L", (W, H), 0)
    fp = fade.load()
    for y in range(H):
        edge = min(y, H - 1 - y) / 110
        value = int(255 * min(1.0, edge) ** 0.8)
        for x in range(W):
            fp[x, y] = value
    clouds.putalpha(ImageChops.multiply(clouds.getchannel("A"), fade))
    img = Image.alpha_composite(img.convert("RGBA"), clouds)

    img.convert("RGB").save(os.path.join(OUT, "nebula.png"), optimize=True)


# ---------------------------------------------------------------------------
# reward photo placeholder
# ---------------------------------------------------------------------------

def reward_placeholder():
    """A 3:4 card shown in the end-of-run pop-up until you add your own photo."""
    W, H = 600, 800
    img = Image.new("RGB", (W, H))
    px = img.load()
    top = (226, 36, 92)
    bottom = (74, 10, 32)
    for y in range(H):
        t = y / (H - 1)
        colour = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(W):
            px[x, y] = colour

    # soft glow behind the icon
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([90, 120, 510, 540], fill=(255, 255, 255, 26))
    img = Image.alpha_composite(img.convert("RGBA"),
                                glow.filter(ImageFilter.GaussianBlur(60)))

    d = ImageDraw.Draw(img)

    # dashed frame
    inset = 34
    for x in range(inset, W - inset, 26):
        d.line([(x, inset), (x + 13, inset)], fill=(255, 255, 255, 90), width=3)
        d.line([(x, H - inset), (x + 13, H - inset)], fill=(255, 255, 255, 90), width=3)
    for y in range(inset, H - inset, 26):
        d.line([(inset, y), (inset, y + 13)], fill=(255, 255, 255, 90), width=3)
        d.line([(W - inset, y), (W - inset, y + 13)], fill=(255, 255, 255, 90), width=3)

    # bunny ears icon
    ears = (255, 255, 255, 235)
    inner = (226, 36, 92, 255)
    d.polygon([(258, 300), (214, 150), (188, 168), (214, 318)], fill=ears)
    d.polygon([(342, 300), (386, 150), (412, 168), (386, 318)], fill=ears)
    d.polygon([(250, 282), (222, 184), (208, 196), (228, 296)], fill=inner)
    d.polygon([(350, 282), (378, 184), (392, 196), (372, 296)], fill=inner)

    try:
        title_font = ImageFont.truetype(
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 46)
        body_font = ImageFont.truetype(
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 24)
        small_font = ImageFont.truetype(
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 20)
    except OSError:
        title_font = body_font = small_font = ImageFont.load_default()
        title_font = ImageFont.load_default()

    def centred(text, font, y, fill):
        width = d.textlength(text, font=font)
        d.text(((W - width) / 2, y), text, font=font, fill=fill)

    centred("REWARD PHOTO", title_font, 620, (255, 255, 255))
    centred("Drop your picture in as", body_font, 690, (255, 226, 236))
    centred("assets/reward_photo.jpg", body_font, 722, (255, 255, 255))
    centred("or drag it onto the game window", small_font, 760, (255, 200, 216))

    img.convert("RGB").save(os.path.join(OUT, "reward_placeholder.png"),
                            optimize=True)


# ---------------------------------------------------------------------------
# sounds
# ---------------------------------------------------------------------------

SR = 22050


def save_wav(name, samples):
    data = array("h", (max(-32767, min(32767, round(s * 32767))) for s in samples))
    path = os.path.join(OUT, name)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data.tobytes())


def tone(freq, t, wave_type="sine"):
    phase = 2 * math.pi * freq * t
    if wave_type == "sine":
        return math.sin(phase)
    if wave_type == "triangle":
        return 2 / math.pi * math.asin(math.sin(phase))
    if wave_type == "square":
        return 1 if math.sin(phase) >= 0 else -1
    return math.sin(phase) * 0.7 + math.sin(phase * 2) * 0.3


def sweep(start, end, dur, volume=0.5, wave_type="sine", decay=4.0, vibrato=0.0):
    out = []
    n = int(SR * dur)
    phase = 0.0
    for i in range(n):
        t = i / SR
        k = i / n
        f = start + (end - start) * k
        if vibrato:
            f *= 1 + vibrato * math.sin(2 * math.pi * 18 * t)
        phase += 2 * math.pi * f / SR
        env = math.exp(-decay * k) * min(1.0, i / (SR * 0.004) + 0.001)
        if wave_type == "square":
            v = 1 if math.sin(phase) >= 0 else -1
        elif wave_type == "saw":
            v = 2 * ((phase / (2 * math.pi)) % 1) - 1
        else:
            v = math.sin(phase)
        out.append(v * env * volume)
    return out


def mix(*tracks):
    length = max(len(t) for t in tracks)
    out = [0.0] * length
    for tr in tracks:
        for i, v in enumerate(tr):
            out[i] += v
    return [max(-1, min(1, v)) for v in out]


def noise(dur, volume=0.5, smooth=8):
    n = int(SR * dur)
    raw = [random.uniform(-1, 1) for _ in range(n)]
    out = []
    for i in range(n):
        lo = max(0, i - smooth)
        avg = sum(raw[lo:i + 1]) / (i - lo + 1)
        env = math.exp(-4.5 * i / n)
        out.append(avg * env * volume)
    return out


def sfx():
    save_wav("laser.wav", sweep(1250, 420, 0.11, 0.32, "square", 6))
    save_wav("enemy_laser.wav", sweep(420, 150, 0.16, 0.22, "saw", 5))
    save_wav("explosion.wav", mix(
        noise(0.45, 0.55, 6),
        sweep(140, 40, 0.4, 0.25, "sine", 4),
    ))
    save_wav("hit.wav", mix(
        noise(0.25, 0.4, 4),
        sweep(300, 90, 0.25, 0.25, "square", 5),
    ))
    save_wav("powerup.wav", mix(
        sweep(520, 1040, 0.32, 0.22, "triangle", 2.2),
        sweep(780, 1560, 0.3, 0.12, "sine", 2.5),
    ))
    save_wav("streak.wav", mix(
        sweep(440, 880, 0.4, 0.18, "triangle", 1.5),
        [s * 0.8 for s in sweep(660, 1320, 0.48, 0.12, "sine", 1.8)],
    ))
    save_wav("gameover.wav", mix(
        sweep(440, 110, 1.1, 0.28, "triangle", 1.0),
        sweep(330, 82, 1.2, 0.18, "sine", 1.0),
    ))
    save_wav("wave.wav", mix(
        sweep(620, 620, 0.1, 0.14, "triangle", 2),
        [0] + sweep(930, 930, 0.16, 0.12, "triangle", 2),
    ))


def music():
    """A calm 4-bar synth loop (Am - F - C - G)."""
    bpm = 100
    beat = 60 / bpm
    bar = beat * 4
    total = bar * 4
    n = int(SR * total)
    buf = [0.0] * n
    chords = [
        [110.00, 261.63, 329.63],   # A minor
        [87.31, 220.00, 349.23],    # F major
        [130.81, 261.63, 392.00],   # C major
        [98.00, 246.94, 293.66],    # G major
    ]
    arps = [
        [440.00, 523.25, 659.25, 523.25, 440.00, 659.25, 523.25, 440.00],
        [349.23, 440.00, 523.25, 440.00, 349.23, 523.25, 440.00, 349.23],
        [392.00, 523.25, 659.25, 523.25, 392.00, 659.25, 523.25, 392.00],
        [392.00, 493.88, 587.33, 493.88, 392.00, 587.33, 493.88, 392.00],
    ]
    for b, chord in enumerate(chords):
        start = b * bar
        # soft pad
        for freq in chord:
            for i in range(int(bar * SR)):
                t = i / SR
                env = min(1.0, t / 0.35) * min(1.0, (bar - t) / 0.4)
                idx = int(start * SR) + i
                buf[idx] += math.sin(2 * math.pi * freq * t) * 0.035 * max(0, env)
        # bass pulse on each beat
        for k in range(4):
            s = start + k * beat
            for i in range(int(beat * 0.85 * SR)):
                t = i / SR
                env = math.exp(-3.2 * t / beat)
                idx = int(s * SR) + i
                if idx < n:
                    buf[idx] += math.sin(2 * math.pi * chord[0] / 2 * t) * 0.10 * env
        # arpeggio, eighth notes with a little echo
        for k, freq in enumerate(arps[b]):
            s = start + k * beat / 2
            for i in range(int(beat * 0.9 * SR)):
                t = i / SR
                env = math.exp(-5.5 * t / beat)
                idx = int(s * SR) + i
                if idx < n:
                    v = math.sin(2 * math.pi * freq * t) * 0.045 * env
                    buf[idx] += v
                    echo = idx + int(SR * 0.19)
                    if echo < n:
                        buf[echo] += v * 0.35
    # gentle fade at the loop seam
    fade = int(SR * 0.04)
    for i in range(fade):
        buf[i] *= i / fade
        buf[-1 - i] *= i / fade
    save_wav("music.wav", buf)


# ---------------------------------------------------------------------------

def main():
    os.makedirs(OUT, exist_ok=True)
    player_ship()
    raider()
    interceptor()
    juggernaut()
    wingman_ship()
    player_bolt()
    enemy_bolt()
    prizes()
    background()
    reward_placeholder()
    sfx()
    music()
    print("Assets written to", OUT)
    for name in sorted(os.listdir(OUT)):
        size = os.path.getsize(os.path.join(OUT, name)) // 1024
        print(f"  {name:<24} {size:>4} KB")


if __name__ == "__main__":
    main()
