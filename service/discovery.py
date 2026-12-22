"""A daily, reproducible counting game. Only the marked field contains pieces."""
from functools import lru_cache
import math
import random

from PIL import Image, ImageDraw

INK, CREAM = "#172F3A", "#FFFDF1"
RED, GOLD, TEAL, BLUE, PINK = "#E95439", "#FFCA32", "#11937B", "#3373C0", "#F589A9"
TARGETS = [
    ("star", "Stern", "star"), ("apple", "Apfel", "apple"),
    ("planet", "Planet", "planet"), ("fish", "Fisch", "fish"),
    ("heart", "Herz", "heart"), ("mushroom", "Pilz", "mushroom"),
    ("butterfly", "Schmetterling", "butterfly"), ("gem", "Diamant", "diamond"),
    ("rocket", "Rakete", "rocket"), ("flower", "Blume", "flower"),
    ("kite", "Drachen", "kite"), ("bee", "Biene", "bee"),
]
PLURAL = dict(zip((t[0] for t in TARGETS),
                  "Sterne Äpfel Planeten Fische Herzen Pilze Schmetterlinge Diamanten Raketen Blumen Drachen Bienen".split()))
SCENES = ("Am Bergsee", "Am Meer", "Im Zauberwald", "Im Hügelland")


def puzzle(day, level):
    """Keep the plan independent of orientation, font, system time and event order."""
    n = day.toordinal()
    rng = random.Random(f"b8-v1-{n}-{level}")
    cols, rows, pieces, minimum, maximum = {
        "easy": (5, 3, 7, 1, 3), "normal": (7, 4, 15, 2, 5), "hard": (9, 5, 30, 3, 8)
    }[level]
    # Coprime strides visit every motif, with a different sequence each cycle.
    target = TARGETS[(5*n + n//len(TARGETS)) % len(TARGETS)]
    count = rng.randint(minimum, maximum)
    others = [t[0] for t in TARGETS if t != target]
    kinds = [target[0]]*count + rng.choices(others, k=pieces-count)
    cells = rng.sample(range(rows*cols), pieces)
    positions = []
    for kind, cell in zip(kinds, cells):
        x = (cell % cols + rng.uniform(.425, .575))/cols
        y = (cell // cols + rng.uniform(.425, .575))/rows
        positions.append((kind, x, y))
    return dict(target=target, count=count, scene=(n + n//13) % 4, seed=n,
                positions=positions, cols=cols, rows=rows)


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
    else:
        raise ValueError(kind)
    return im


def scenery(plan, w, h):
    """Layered paper landscapes. No background element is a game piece."""
    scene = plan["scene"]
    night = scene == 2
    rng = random.Random(plan["seed"])
    bg = Image.new("RGB", (w, h), ["#CDEAF2", "#FFF0C9", "#6279AC", "#FCE2CC"][scene])
    d = ImageDraw.Draw(bg)
    sun = int(w * rng.uniform(.18, .83))
    y = int(h*.245)
    r = int(min(w*.079, h*.17))
    d.ellipse((sun-r, y-r, sun+r, y+r), CREAM if night else GOLD)
    if night:
        d.ellipse((sun-r//2, y-r-9, sun+r, y+r//3), "#6279AC")
    for x, yc in [(w*.07, h*.2), (w*.45, h*.12), (w*.77, h*.28)]:
        u = min(h/14, w/24)
        for k, s in [(0, .6), (1, 1), (2, .65)]:
            d.ellipse((x+(k-s)*u, yc-2*u*s, x+(k+s)*u, yc+u*.36), "#AFB9D7" if night else CREAM)
        d.rounded_rectangle((x-u*.7, yc, x+u*2.7, yc+u*.45), u*.22, "#AFB9D7" if night else CREAM)
    if scene in (0, 2):
        for x, y in [(.04, .31), (.26, .13), (.52, .33), (.78, .08), (.96, .24)]:
            x, y = int(w*x), int(h*y)
            d.polygon([(x-w*.36, h*.72), (x, y), (x+w*.36, h*.72)], "#8AABBF" if not night else "#434C77")
            d.polygon([(x, y), (x+w*.36, h*.72), (x+w*.09, h*.72)], "#67889F" if not night else "#303B5C")
            v = (h*.72-y)*.34
            d.polygon([(x, y), (x-w*.122, y+v), (x-w*.045, y+v*.78),
                       (x, y+v*.98), (x+w*.04, y+v*.62), (x+w*.122, y+v)], CREAM)
    for i, fill in enumerate(["#8FC1A1", "#529A85"] if not night else ["#367B7E", "#20566B"]):
        x = (i*.9 + .09)*w
        d.ellipse((x-w*.73, h*(.39+i*.06), x+w*.73, h*1.17), fill)
    if scene < 2:
        d.rectangle((0, h*.61, w, h), "#60ACCA")
        for _ in range(32):
            x, y = rng.randrange(w), rng.uniform(.63, .97)*h
            d.rounded_rectangle((x, y, x+rng.uniform(.018, .075)*w, y+max(2, h//110)), 4, "#B8E5E5")
    if scene in (0, 3):
        for a, b, fill in [(.76, .57, CREAM), (.86, .59, "#FFD591"), (.68, .59, "#FCAC7B")]:
            x, y, u = w*a, h*b, min(w*.04, h*.075)
            d.rectangle((x-u, y-u, x+u, y), fill)
            d.polygon([(x-u*1.28, y-u), (x, y-u*2.05), (x+u*1.28, y-u)], "#AD4235")
            d.rectangle((x-u*.23, y-u*.64, x+u*.23, y), "#364E60")
    if scene == 1:
        x, y, u = w*.22, h*.63, min(w*.053, h*.102)
        d.ellipse((x-u*2, y-u*.5, x+u*2, y+.21*u), "#617688")
        d.polygon([(x-u*.68, y), (x-u*.36, y-3.85*u), (x+u*.36, y-3.85*u), (x+u*.68, y)], CREAM)
        for dy in (1, 2.45):
            d.rectangle((x-u*.56, y-dy*u, x+u*.56, y-dy*u+u*.61), RED)
        d.rectangle((x-u*.48, y-u*4.28, x+u*.48, y-u*3.51), GOLD, INK, 4)
        d.polygon([(x, y-5*u), (x-u*.7, y-u*4.25), (x+u*.7, y-u*4.25)], RED)
        for x, y in [(w*.61, h*.71), (w*.83, h*.8)]:
            d.polygon([(x-u, y), (x+u, y), (x+u*.6, y+u*.4), (x-u*.6, y+u*.4)], "#8C4334")
            d.polygon([(x-u, y-u*.1), (x, y-u*1.78), (x, y-u*.1)], CREAM)
            d.polygon([(x+u*.09, y-u*.1), (x+u*.09, y-u*1.55), (x+u*.91, y-u*.1)], "#FF9F5D")
    for i in range(2):
        x = w*i
        d.ellipse((x-w*.62, h*(.72+.12*i), x+w*.62, h*1.54), ("#BED471", "#85B757")[i] if not night else ("#4B9687", "#30827E")[i])
    for a in [.035, .12, .195, .31, .75, .91, .977]:
        x, y = w*a, h*(.80 if a < .4 else .946)
        u = min(h, w*.8)*rng.uniform(.13, .32)
        d.rectangle((x-.033*u, y-u*.39, x+.033*u, y), "#634E3A")
        for i in range(3):
            r = (.3-i*.045)*u
            v = y-(.16+i*.23)*u
            d.polygon([(x-r, v), (x+r, v), (x, v-u*.49)], ["#125554", "#147166", "#24907C"][i])
    return bg


def field(plan, width, height):
    scale = 2 if width*height < 570000 else 1
    w, h = width*scale, height*scale
    img = scenery(plan, w, h)
    d = ImageDraw.Draw(img)
    size = int(min(w/plan["cols"], h/plan["rows"])*.8)
    for kind, fx, fy in plan["positions"]:
        x, y = int(w*fx)-size//2, int(h*fy)-size//2
        d.ellipse((x-1, y-1, x+size+1, y+size+1), CREAM, INK, max(2, size//42))
        sprite = piece(kind).resize((size, size), Image.Resampling.LANCZOS)
        img.paste(sprite, (x, y), sprite)
    return img.resize((width, height), Image.Resampling.LANCZOS)
