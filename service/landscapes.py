"""Light-coloured paper landscapes for the E-Ink counting game."""
from functools import lru_cache
import random

from PIL import Image, ImageDraw, ImageOps

EDGE, WHITE, YELLOW = "#344D58", "#FFFDF1", "#FFCA32"
RED, BLUE, LEAF = "#E94A2E", "#427FB9", "#44B18B"


@lru_cache(maxsize=8)
def landmark(scene):
    """Fixed aspect ratio landmarks, including in very wide fields."""
    im = Image.new("RGBA", (400, 320))
    d = ImageDraw.Draw(im)

    def poly(points, fill, width=6):
        d.polygon(points, fill)
        d.line(points+[points[0]], EDGE, width, joint="curve")

    def box(points, fill, radius=4, width=6):
        d.rounded_rectangle(points, radius, fill, EDGE, width)

    def circle(x, y, r, fill, width=6):
        d.ellipse((x-r, y-r, x+r, y+r), fill, EDGE, width)

    def house(x, y, u, color):
        box((x-u, y-u, x+u, y), color)
        poly([(x-u*1.15, y-u), (x, y-2*u), (x+u*1.15, y-u)], RED)
        box((x-u*.22, y-u*.62, x+u*.22, y), EDGE)
        for dx in (-.6, .6):
            box((x+u*(dx-.17), y-u*.73, x+u*(dx+.17), y-u*.38), WHITE, 1, 4)

    if scene == 0:
        for x, y, u, color in [(200, 239, 88, WHITE), (82, 283, 66, YELLOW), (321, 284, 65, "#FFAE84")]:
            house(x, y, u, color)
    elif scene == 1:
        d.ellipse((30, 252, 370, 310), "#779F9A")
        poly([(122, 275), (158, 95), (242, 95), (278, 275)], WHITE)
        for y in (119, 190):
            r = 43+(y-95)*.2
            poly([(200-r, y), (200+r, y), (207+r, y+34), (193-r, y+34)], RED)
        box((150, 42, 250, 96), YELLOW)
        for x in [176, 224]:
            d.line((x, 43, x, 96), EDGE, 6)
        poly([(133, 43), (200, 6), (267, 43)], RED)
        box((179, 231, 221, 275), EDGE, 13)
        box((136, 88, 264, 104), BLUE)
    elif scene == 2:
        # The old enchanted forest now has a sunlit tree house.
        poly([(136, 303), (174, 241), (170, 95), (232, 95), (229, 244), (263, 303)], "#BB845B")
        for x, y, r in [(96, 142, 84), (303, 143, 88), (150, 88, 80), (240, 98, 92)]:
            circle(x, y, r, "#88C971")
        house(198, 210, 77, YELLOW)
        box((94, 204, 306, 224), "#AB754A")
        for x in (94, 142):
            d.line((x+22, 222, x, 308), EDGE, 8)
        for i in range(4):
            d.line((111-i*5, 238+i*19, 157-i*5, 238+i*19), EDGE, 6)
    elif scene == 3:
        poly([(105, 304), (151, 92), (249, 92), (295, 304)], WHITE)
        poly([(130, 102), (200, 29), (270, 102)], RED)
        box((181, 240, 219, 303), BLUE, 10)
        for dx, dy in [(1, 1), (-1, 1), (-1, -1), (1, -1)]:
            poly([(200, 132), (200+dx*96, 132+dy*96),
                  (200+dx*123, 132+dy*70), (200+dx*59, 132+dy*7)], YELLOW)
        circle(200, 132, 17, RED)
    elif scene == 4:
        # Silo and red timber barn.
        box((254, 77, 363, 292), "#C1E5EF")
        d.pieslice((254, 24, 363, 141), 180, 360, BLUE, EDGE, 7)
        for y in (116, 164, 212, 260):
            d.line((263, y, 357, y), BLUE, 6)
        poly([(40, 294), (40, 154), (74, 77), (161, 41), (250, 77),
              (286, 154), (286, 294)], RED)
        d.line([(24, 165), (64, 69), (161, 24), (259, 69), (302, 165)], EDGE, 21, joint="curve")
        box((131, 76, 195, 129), WHITE)
        box((143, 87, 183, 118), BLUE, 0, 3)
        box((84, 150, 242, 294), WHITE)
        for x in (99, 167):
            box((x, 165, x+61, 281), "#BF452C", 0, 3)
            for i in [0, 1]:
                d.line((x, 168+110*i, x+61, 278-110*i), WHITE, 9)
    elif scene == 5:
        # Tracked digger with an articulated arm.
        for color, width in [(EDGE, 43), (YELLOW, 29)]:
            d.line([(174, 193), (250, 38), (309, 64), (352, 185)], color, width, joint="curve")
        poly([(328, 158), (372, 179), (385, 233), (350, 260), (280, 245),
              (307, 218), (338, 213)], "#FF9A2B")
        circle(250, 38, 13, WHITE)
        box((15, 221, 241, 294), EDGE, 36)
        for x in (55, 102, 149, 196):
            circle(x, 257, 18, WHITE, 3)
        box((19, 151, 226, 225), YELLOW, 17)
        box((91, 61, 188, 175), "#FFA823", 11)
        box((107, 76, 172, 146), "#ABEDFA")
        d.line((121, 119, 151, 88), WHITE, 12)
        for y in (170, 186, 202):
            d.line((36, y, 71, y), EDGE, 6)
        circle(186, 193, 15, RED)
    elif scene == 6:
        # Treasure chest on the ocean floor.
        box((61, 58, 338, 179), "#CE8357", 44)
        box((61, 141, 338, 221), EDGE)
        for x, y in [(95, 173), (132, 140), (187, 162), (230, 129), (271, 160), (309, 181)]:
            circle(x, y, 28, YELLOW)
            d.arc((x-17, y-17, x+17, y+17), 180, 285, WHITE, 6)
        box((52, 181, 347, 295), "#CF8150")
        for x in (82, 280):
            box((x, 183, x+32, 294), YELLOW)
            box((x, 60, x+32, 111), YELLOW)
        box((160, 177, 240, 241), YELLOW, 13)
        circle(200, 201, 10, EDGE)
        d.line((200, 206, 200, 225), EDGE, 11)
    elif scene == 7:
        d.line((203, 5, 203, 92), EDGE, 8)
        poly([(204, 8), (284, 26), (204, 49)], RED)
        for x, y, color in [(199, 110, "#FFD8A4"), (95, 165, WHITE), (303, 165, WHITE)]:
            box((x-43, y, x+43, 293), color)
            poly([(x-61, y), (x, y-86), (x+61, y)], "#B8558D" if x != 199 else BLUE)
            box((x-12, y+14, x+12, y+57), BLUE, 8)
        box((122, 199, 278, 296), "#FFD8A4")
        for x in (127, 188, 248):
            box((x, 177, x+24, 207), "#FFD8A4", 2)
        box((169, 224, 231, 296), "#9D5A37", 24)
    return im.crop(im.getbbox())


def scenery(plan, w, h, center, winter=False):
    scene = plan["scene"]
    water = scene == 6
    rng = random.Random(plan["seed"])
    sky = ("#C9EEF8", "#FFEBC4", "#FAE3B6", "#FFEDD4", "#CDEDFB", "#D1F2F9", "#9FE0F0", "#F5E3FA")
    bg = Image.new("RGB", (w, h), "#DBEFFA" if winter and not water else sky[scene])
    d = ImageDraw.Draw(bg)
    unit = min(h, w*.8)

    if water:
        for i in range(6):
            x = w*(i-.15)/5
            d.polygon([(x, 0), (x+.11*w, 0), (x-.04*w, h), (x-.25*w, h)], "#BEF1EB")
        for _ in range(24):
            x, y, r = rng.randrange(w), rng.uniform(.03, .69)*h, unit*rng.uniform(.009, .032)
            d.ellipse((x-r, y-r, x+r, y+r), outline=WHITE, width=max(2, int(unit*.005)))
    else:
        x, y, r = w*(.8 if center[0] < .6 else .19), h*.2, unit*.12
        d.ellipse((x-r, y-r, x+r, y+r), YELLOW)
        for f, g in [(.04, .20), (.29, .13), (.72, .24), (.94, .36)]:
            x, y, u = w*f, h*g, min(h/18, w/24)
            for k, size in [(0, .6), (1, 1), (2, .65)]:
                d.ellipse((x+(k-size)*u, y-u*size, x+(k+size)*u, y+u*.4), WHITE)
            d.rounded_rectangle((x-u*.7, y, x+u*2.7, y+u*.54), u*.22, WHITE)
        if scene in (0, 2, 7):
            for f, g in [(.04, .32), (.26, .10), (.54, .23), (.78, .09), (.99, .28)]:
                x, y = w*f, h*g
                d.polygon([(x-w*.31, h*.7), (x, y), (x+w*.31, h*.7)], "#BCD7E5")
                d.polygon([(x, y), (x+w*.31, h*.7), (x+w*.08, h*.7)], "#97BBDB")
                v = (h*.7-y)*.34
                d.polygon([(x, y), (x-w*.105, y+v), (x-w*.04, y+v*.78),
                           (x, y+v*.98), (x+w*.04, y+v*.62), (x+w*.105, y+v)], WHITE)
        for i, fill in enumerate(["#B1DEAC", "#91CAAA"] if not winter else ["#BDDCDD", "#A2CBCD"]):
            x = (i*.9 + .09)*w
            d.ellipse((x-w*.81, h*(.39+i*.06), x+w*.81, h*1.28), fill)
    if scene in (0, 1):
        d.rectangle((0, h*.60, w, h), "#8DCFE1")
        for _ in range(30):
            x, y = rng.randrange(w), rng.uniform(.63, .97)*h
            d.rounded_rectangle((x, y, x+rng.uniform(.018, .075)*w, y+max(2, h//110)), 4, "#D1F4F4")
    sand = scene in (5, 6)
    front = ("#FFE8AE", "#FCD38E") if sand else ("#DAEB95", "#B6D978")
    if winter and not water:
        front = ("#E4F6FC", WHITE)
        for _ in range(72):
            x, y = rng.randrange(w), rng.randrange(h)
            r = rng.uniform(.003, .009)*unit
            d.ellipse((x-r, y-r, x+r, y+r), WHITE)
    for i, fill in enumerate(front):
        x = w*i
        d.ellipse((x-w*.82, h*(.65+.08*i), x+w*.82, h*1.53), fill)
    if scene in (2, 3, 4, 7):
        x, y = center
        d.polygon([(x*w, y*h), ((x-.06)*w, h*.78), ((x-.24)*w, h),
                   ((x+.09)*w, h), ((x+.02)*w, h*.78)], "#FFE9AE")
    if scene == 4:
        for offset in (.63, .7):
            d.line((w*.55, h*offset, w, h*offset), WHITE, max(3, int(unit*.032)))
        for i in range(7):
            x = w*(.56+.07*i)
            d.line((x, h*.56, x, h*.78), WHITE, max(4, int(unit*.036)))
    if scene == 5:
        for f in (.1, .27, .88):
            x, y, u = w*f, h*.79, unit*.1
            d.polygon([(x-u*.6, y), (x, y-u*1.65), (x+u*.6, y)], "#FF722D")
            d.line((x-u*.28, y-u*.66, x+u*.28, y-u*.66), WHITE, max(3, int(u*.32)))
            d.line((x-u*.68, y, x+u*.68, y), EDGE, max(3, int(u*.16)))
    else:
        for a in [.035, .12, .195, .31, .75, .91, .977]:
            x, y = w*a, h*(.81 if a < .4 else .946)
            u = unit*rng.uniform(.16, .37)
            if water:
                for i in (-1, 0, 1):
                    d.line([(x, y), (x+i*.20*u, y-.5*u), (x+i*.08*u, y-.75*u),
                            (x+i*.29*u, y-u*(1-abs(i)*.15))], LEAF, int(u*.11), joint="curve")
            else:
                d.rectangle((x-.033*u, y-u*.39, x+.033*u, y), "#8A6950")
                for i in range(3):
                    r = (.3-i*.045)*u
                    v = y-(.16+i*.23)*u
                    fill = WHITE if winter and i == 2 else ["#3E9382", "#5CB482", "#78C988"][i]
                    d.polygon([(x-r, v), (x+r, v), (x, v-u*.49)], fill)

    item = ImageOps.contain(landmark(scene), (int(w*.30), int(h*.46)), Image.Resampling.LANCZOS)
    x, y = int(w*center[0])-item.width//2, int(h*center[1])-item.height//2
    bg.paste(item, (x, y), item)
    return bg
