"""A daily, reproducible counting game. Only the marked field contains pieces."""
from datetime import date
from functools import lru_cache
import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageOps

import landscapes

INK, CREAM = "#172F3A", "#FFFDF1"
RED, GOLD, TEAL, BLUE, PINK = "#E95439", "#FFCA32", "#11937B", "#3373C0", "#F589A9"
TARGETS = [
    ("star", "Stern", "star"), ("apple", "Apfel", "apple"),
    ("planet", "Planet", "planet"), ("fish", "Fisch", "fish"),
    ("heart", "Herz", "heart"), ("mushroom", "Pilz", "mushroom"),
    ("butterfly", "Schmetterling", "butterfly"), ("gem", "Diamant", "diamond"),
    ("rocket", "Rakete", "rocket"), ("flower", "Blume", "flower"),
    ("kite", "Drachen", "kite"), ("bee", "Biene", "bee"),
    ("fox", "Fuchs", "fox"), ("rabbit", "Hase", "rabbit"),
    ("owl", "Eule", "owl"), ("duck", "Ente", "duck"),
]
PLURAL = dict(zip((t[0] for t in TARGETS),
                  "Sterne Äpfel Planeten Fische Herzen Pilze Schmetterlinge Diamanten Raketen Blumen Drachen Bienen Füchse Hasen Eulen Enten".split()))
SCENES = ("Am Bergsee", "Am Meer", "Im Zauberwald", "Im Hügelland",
          "Auf dem Bauernhof", "Auf der Baustelle", "Unter Wasser", "Im Märchenwald")


# Avoid covering the main landmark, even in a short portrait widget.
# Coordinates are relative to the field, just like the studio solution.
LANDMARKS = ((.75, .48), (.22, .39), (.54, .38), (.73, .49),
             (.36, .44), (.60, .46), (.42, .62), (.59, .39))


def puzzle(day, level, *, wide=False):
    """Reflow a shallow field without changing the day's answer."""
    n = day.toordinal()
    rng = random.Random(f"b8-v1-{n}-{level}")
    cols, rows, pieces, minimum, maximum = {
        "easy": (5, 3, 7, 1, 3), "normal": (7, 4, 15, 2, 5), "hard": (9, 5, 30, 3, 8)
    }[level]
    if wide:
        cols, rows = {"easy": (7, 2), "normal": (10, 3), "hard": (15, 3)}[level]
    # Keep the original counting sequence. Every fourth day brings an animal.
    target = TARGETS[12 + n//4 % 4] if n % 4 == 3 else TARGETS[(5*n + n//12) % 12]
    count = rng.randint(minimum, maximum)
    scene = (n + n//13) % len(SCENES)
    others = [t[0] for t in TARGETS if t != target and (t[0] != "fish" or scene in (0, 1, 6))]
    kinds = [target[0]]*count + rng.choices(others, k=pieces-count)
    rng.shuffle(kinds)
    cx, cy = LANDMARKS[scene]
    cells = []
    for i in range(cols*rows):
        x = (i % cols + rng.uniform(.42, .58))/cols
        y = (i // cols + rng.uniform(.42, .58))/rows
        if abs(cx-x) > .18 or abs(cy-y) > .24:
            cells.append((x, y))
    positions = []
    for kind in kinds:
        # Prefer the sky for flying figures and the ground for small animals.
        preferred = (.22 if kind in ("planet", "star", "kite", "rocket", "bee", "butterfly")
                     else .79 if kind in ("flower", "mushroom", "fox", "rabbit", "duck", "fish")
                     else .5)
        def score(p):
            nearby = sum(1 for k, x, y in positions if k == kind
                         and abs(x-p[0]) < .29 and abs(y-p[1]) < .32)
            return rng.random() + abs(p[1]-preferred)*.68 + nearby

        pos = min(cells, key=score)
        cells.remove(pos)
        positions.append((kind, *pos))
    # Break up straight lines where there is room. Check the original and
    # moved neighbours, including corners, before accepting each move.
    for i, (kind, x, y) in enumerate(positions):
        for _ in range(8):
            ax, ay = x+rng.uniform(-.31, .31)/cols, y+rng.uniform(-.31, .31)/rows
            if min(ax*cols, (1-ax)*cols, ay*rows, (1-ay)*rows) < .42:
                continue
            if abs(cx-ax) <= .18 and abs(cy-ay) <= .24:
                continue
            if all(j == i or max(abs(ax-bx)*cols, abs(ay-by)*rows) >= .86
                   for j, (_, bx, by) in enumerate(positions)):
                positions[i] = kind, ax, ay
                break
    return dict(target=target, count=count, scene=scene, seed=n,
                positions=positions, cols=cols, rows=rows)


def easter_sunday(year):
    """Gregorian Easter, Meeus/Jones/Butcher algorithm."""
    a, (b, c) = year % 19, divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b+8)//25
    g = (b-f+1)//3
    h = (19*a+b-d-g+15) % 30
    i, k = divmod(c, 4)
    leap = (32+2*e+2*i-h-k) % 7
    m = (a+11*h+22*leap)//451
    month, day = divmod(h+leap-7*m+114, 31)
    return date(year, month, day+1)


def occasion(day, birthday):
    if birthday:
        return "birthday", "Alles Gute zum Geburtstag!"
    if day.month == 12 and 24 <= day.day <= 26:
        return "christmas", "Frohe Weihnachten!"
    if (day - easter_sunday(day.year)).days in (0, 1):
        return "easter", "Frohe Ostern!"
    return None


@lru_cache(maxsize=32)
def piece(kind):
    """Original, high-contrast shapes recognizable without colour or text."""
    im = Image.new("RGBA", (112, 112))
    d = ImageDraw.Draw(im)

    def oval(box, fill, width=5):
        d.ellipse(box, fill, INK, width)

    def poly(points, fill):
        d.polygon(points, fill)
        d.line(points+[points[0]], INK, 5, joint="curve")

    def line(points):
        d.line(points, INK, 5, joint="curve")

    if kind == "star":
        poly([(56, 7), (71, 39), (105, 43), (80, 68), (86, 103),
              (56, 86), (25, 103), (32, 68), (7, 43), (41, 39)], GOLD)
    elif kind == "apple":
        oval((54, 6, 90, 29), TEAL)
        line([(44, 9), (57, 41)])
        poly([(55, 37), (35, 29), (20, 33), (11, 48), (13, 69), (25, 93),
              (40, 102), (55, 97), (73, 101), (90, 87), (101, 57), (96, 38), (80, 29)], RED)
        d.arc((25, 42, 49, 74), 156, 262, CREAM, 7)
    elif kind == "planet":
        oval((18, 15, 96, 95), PINK)
        d.arc((27, 21, 88, 85), 205, 273, CREAM, 6)
        line([(21, 48), (6, 72), (8, 82), (22, 85), (60, 72), (89, 55),
              (106, 35), (105, 26), (85, 24)])
        d.line([(9, 74), (13, 79), (37, 74), (79, 53), (100, 34)], GOLD, 7)
    elif kind == "fish":
        poly([(66, 54), (101, 26), (96, 57), (102, 86)], GOLD)
        oval((6, 24, 83, 90), BLUE)
        oval((16, 39, 39, 62), CREAM, 4)
        oval((24, 46, 33, 55), INK)
        d.arc((26, 30, 53, 81), 280, 80, CREAM, 5)
    elif kind == "heart":
        poly([(56, 101), (11, 55), (7, 36), (14, 20), (31, 13), (45, 17), (56, 30),
              (67, 17), (81, 13), (98, 20), (105, 36), (101, 55)], RED)
        d.arc((19, 26, 43, 53), 170, 265, CREAM, 6)
    elif kind == "mushroom":
        d.rounded_rectangle((34, 43, 78, 103), 18, CREAM, INK, 5)
        d.chord((7, 10, 106, 110), 180, 360, RED, INK, 5)
        for x, y in [(33, 41), (57, 26), (79, 43)]:
            d.ellipse((x-7, y-7, x+7, y+7), CREAM)
    elif kind == "butterfly":
        for x in (11, 57):
            oval((x+4, 50, x+40, 98), GOLD)
            oval((x-5, 12, x+48, 64), PINK)
        line([(43, 8), (56, 34), (69, 8)])
        oval((47, 29, 65, 92), INK)
    elif kind == "gem":
        poly([(6, 44), (25, 17), (87, 17), (106, 44), (56, 101)], "#69D6DF")
        line([(7, 44), (103, 44)])
        line([(26, 17), (35, 44), (56, 97), (77, 44), (86, 17)])
        poly([(35, 44), (56, 17), (77, 44)], CREAM)
    elif kind == "rocket":
        poly([(34, 84), (10, 95), (15, 65), (35, 51), (78, 51), (97, 65), (102, 95), (78, 84)], RED)
        poly([(40, 78), (56, 107), (72, 78)], GOLD)
        poly([(31, 79), (32, 35), (43, 17), (56, 6), (69, 17), (80, 35), (81, 79)], CREAM)
        oval((42, 31, 70, 59), BLUE)
    elif kind == "flower":
        for j in range(6):
            a = j*math.pi/3
            x, y = 56+30*math.cos(a), 56+30*math.sin(a)
            oval((x-20, y-20, x+20, y+20), PINK, 4)
        oval((34, 34, 78, 78), GOLD)
    elif kind == "kite":
        line([(56, 76), (67, 90), (50, 103), (37, 100)])
        poly([(56, 6), (99, 34), (56, 86), (13, 34)], BLUE)
        poly([(56, 6), (56, 34), (13, 34)], GOLD)
        poly([(56, 34), (99, 34), (56, 86)], GOLD)
    elif kind == "bee":
        oval((19, 9, 55, 55), CREAM)
        oval((45, 9, 81, 55), CREAM)
        oval((8, 37, 102, 98), GOLD)
        for x in (34, 54):
            d.line((x, 43, x, 91), INK, 10)
        oval((72, 54, 83, 65), INK)
    elif kind in ("fox", "rabbit", "owl"):
        if kind == "rabbit":
            for x in (34, 78):
                oval((x-14, 4, x+14, 67), CREAM)
                d.ellipse((x-5, 15, x+5, 54), PINK)
            oval((12, 39, 100, 105), CREAM)
        elif kind == "fox":
            poly([(12, 9), (42, 30), (69, 30), (100, 9), (96, 46),
                  (106, 71), (56, 103), (6, 71), (16, 46)], "#FF7920")
            poly([(9, 68), (30, 72), (56, 85), (82, 72), (103, 68), (56, 103)], CREAM)
        else:
            poly([(12, 12), (43, 24), (69, 24), (100, 12), (98, 70), (87, 94),
                  (56, 105), (25, 94), (14, 70)], "#B47548")
            for x in (36, 76):
                oval((x-22, 32, x+22, 78), CREAM, 4)
            poly([(47, 74), (56, 87), (65, 74)], GOLD)
        for x in (36, 76):
            y = 55 if kind == "owl" else 61
            oval((x-7, y-7, x+7, y+7), INK)
        if kind != "owl":
            oval((48, 73, 64, 86), INK)
    elif kind == "duck":
        poly([(36, 42), (5, 45), (24, 58), (40, 55)], "#FF7820")
        oval((19, 9, 74, 65), GOLD)
        oval((31, 26, 42, 37), INK)
        poly([(30, 54), (61, 52), (80, 60), (104, 49), (97, 82), (79, 98),
              (40, 100), (19, 87), (15, 68)], GOLD)
        d.arc((41, 58, 84, 83), 0, 180, INK, 5)
    else:
        raise ValueError(kind)
    return im


@lru_cache(maxsize=32)
def outlined(kind):
    """Only halo the silhouette, leaving the landscape visible between shapes."""
    sprite = ImageOps.expand(piece(kind), 4)
    border = Image.new("RGBA", sprite.size, CREAM)
    border.putalpha(sprite.getchannel("A").filter(ImageFilter.MaxFilter(9)))
    return Image.alpha_composite(border, sprite)


def field(plan, width, height, winter=False):
    scale = 2 if width*height < 570000 else 1
    w, h = width*scale, height*scale
    img = landscapes.scenery(plan, w, h, LANDMARKS[plan["scene"]], winter)
    # Jittered cell centres are at least 0.84 cells apart.
    size = int(min(w/plan["cols"], h/plan["rows"])*.84)
    for kind, fx, fy in plan["positions"]:
        x, y = round(w*fx)-size//2, round(h*fy)-size//2
        sprite = outlined(kind).resize((size, size), Image.Resampling.LANCZOS)
        img.paste(sprite, (x, y), sprite)
    return img.resize((width, height), Image.Resampling.LANCZOS)
