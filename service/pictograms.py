"""Original daily routine and holiday illustrations, drawn on a 160-unit grid."""
from functools import lru_cache

from PIL import Image, ImageDraw, ImageOps

INK, WHITE, GOLD = "#112C39", "#FFFEF5", "#FFCE21"
BLUE, SKY, GREEN = "#196AC5", "#9CE2F4", "#15A17B"
RED, ORANGE, PINK = "#E7372A", "#FF8424", "#FF8DAD"


@lru_cache(maxsize=24)
def sprite(name):
    im = Image.new("RGBA", (160, 160))
    d = ImageDraw.Draw(im)

    def shape(points, fill, width=7):
        d.polygon(points, fill)
        d.line(points+[points[0]], INK, width, joint="curve")

    def box(coords, fill, radius=8, width=7):
        d.rounded_rectangle(coords, radius, fill, INK, width)

    def oval(coords, fill, width=6):
        d.ellipse(coords, fill, INK, width)

    def line(points, fill=INK, width=7):
        d.line(points, fill, width, joint="curve")

    def smile(x, y):
        for i in [-13, 13]:
            d.ellipse((x+i-4, y-5, x+i+4, y+5), INK)
        d.arc((x-10, y+1, x+10, y+16), 0, 180, INK, 4)

    if name == "dress":
        shape([(51, 15), (109, 15), (130, 23), (153, 55), (124, 77), (114, 66),
               (114, 144), (46, 144), (46, 66), (36, 77), (7, 55), (30, 23)], BLUE)
        d.chord((51, -14, 109, 44), 0, 180, WHITE, INK, 6)
        for points in [[(16, 45), (43, 65)], [(117, 65), (144, 45)], [(49, 129), (111, 129)]]:
            line(points, GOLD, 8)
        shape([(80, 52), (87, 67), (104, 69), (92, 82), (95, 98),
               (80, 90), (65, 98), (68, 82), (56, 69), (73, 67)], GOLD, 4)
    elif name == "brush":
        box((19, 53, 134, 83), SKY, 13)
        box((12, 49, 84, 87), RED, 17)
        for x in (94, 109, 124):
            box((x, 26, x+16, 62), WHITE, 4, 5)
        box((85, 53, 149, 73), BLUE)
        d.ellipse((26, 61, 40, 75), WHITE)
        for x, y, r in [(52, 33, 12), (31, 14, 9), (70, 9, 7)]:
            oval((x-r, y-r, x+r, y+r), SKY, 4)
        im = im.crop(im.getbbox()).rotate(42, expand=True, resample=Image.Resampling.BICUBIC)
    elif name == "eat":
        line([(87, 79), (136, 19)], INK, 23)
        line([(87, 79), (136, 19)], SKY, 11)
        box((45, 122, 114, 143), BLUE)
        oval((7, 46, 152, 95), WHITE)
        for x, y, color in [(35, 57, GOLD), (62, 54, RED), (84, 59, GOLD), (109, 52, BLUE), (49, 69, ORANGE)]:
            oval((x-11, y-11, x+11, y+11), color, 4)
        d.chord((8, 2, 152, 138), 0, 180, BLUE, INK, 7)
        line([(21, 88), (139, 88)], WHITE, 8)
        line([(28, 102), (132, 102)], GOLD, 7)
    elif name == "bag":
        box((51, 4, 109, 59), GOLD, 19)
        box((6, 79, 154, 142), BLUE, 14)
        box((21, 23, 139, 154), RED, 36)
        line([(32, 63), (128, 63)])
        box((104, 60, 117, 82), GOLD, 4, 4)
        box((40, 87, 120, 139), ORANGE, 13)
        line([(44, 104), (116, 104)], width=5)
        box((63, 37, 97, 52), WHITE, 3, 4)
    elif name in ("school", "home"):
        school = name == "school"
        if school:
            line([(80, 7), (80, 65)])
            shape([(81, 8), (124, 8), (115, 21), (124, 33), (81, 33)], RED, 5)
        else:
            box((105, 22, 130, 80), BLUE, 3)
        peak = 39 if school else 12
        box((19, 71, 141, 147), GOLD, 4)
        shape([(6, 78), (80, peak), (154, 78), (146, 87), (80, peak+16), (14, 87)], RED)
        box((64, 101, 96, 147), BLUE, 3, 5)
        for x in [30, 105]:
            box((x, 96, x+25, 122), WHITE, 2, 5)
        if school:
            oval((60, 54, 100, 94), WHITE, 5)
            line([(80, 60), (80, 75), (90, 80)], width=4)
        else:
            shape([(80, 83), (62, 66), (64, 55), (73, 52), (80, 58),
                   (87, 52), (96, 55), (98, 66)], RED, 4)
    elif name == "play":
        for x in (39, 121):
            oval((x-24, 6, x+24, 54), ORANGE)
            oval((x-27, 74, x+27, 115), ORANGE)
        oval((34, 69, 126, 147), ORANGE)
        oval((56, 90, 104, 138), WHITE, 4)
        for x in (35, 125):
            oval((x-21, 106, x+21, 152), GOLD)
        oval((25, 13, 135, 101), ORANGE)
        oval((53, 50, 107, 89), WHITE, 4)
        smile(80, 59)
    elif name == "apple":
        oval((74, 5, 135, 38), GREEN)
        line([(56, 9), (79, 47), (91, 28)])
        shape([(80, 47), (53, 37), (31, 41), (16, 60), (13, 83), (22, 116),
               (40, 142), (59, 149), (80, 143), (100, 149), (124, 137), (144, 96),
               (145, 66), (130, 44), (111, 37)], "#FA452D")
        d.arc((31, 54, 79, 110), 160, 264, WHITE, 12)
    elif name == "read":
        shape([(8, 34), (80, 45), (152, 34), (152, 141), (80, 147), (8, 141)], RED)
        for side in (-1, 1):
            shape([(80, 35), (80+side*24, 19), (80+side*60, 15),
                   (80+side*60, 122), (80+side*27, 124), (80, 139)], WHITE)
            for y in (57, 78, 99):
                line([(80+side*12, y), (80+side*48, y-8)], BLUE, 6)
        shape([(99, 22), (118, 18), (118, 69), (108, 61), (99, 71)], GOLD, 4)
    elif name == "wash":
        for x in (42, 118):
            line([(x, 116), (x, 149)], width=10)
        line([(23, 93), (23, 40), (29, 30), (41, 30), (49, 44)], width=10)
        for x, y, r in [(61, 65, 21), (90, 58, 24), (121, 67, 18), (132, 28, 11), (68, 16, 10)]:
            oval((x-r, y-r, x+r, y+r), SKY, 5)
        box((16, 70, 144, 138), BLUE, 33)
        box((6, 68, 154, 93), WHITE, 11)
        line([(33, 104), (47, 119), (74, 119)], SKY)
    elif name == "shoes":
        shape([(13, 57), (30, 50), (41, 63), (60, 60), (74, 36), (92, 41),
               (100, 64), (125, 81), (145, 86), (152, 106), (148, 122),
               (11, 122), (9, 86)], BLUE)
        shape([(10, 100), (149, 100), (152, 114), (146, 127), (12, 127)], WHITE, 6)
        for x in (78, 93, 108):
            line([(x-7, 77+(x-78)*.42), (x+6, 57+(x-78)*.62)], GOLD, 8)
        line([(24, 74), (31, 87), (53, 87)], WHITE, 7)
    elif name == "drink":
        line([(70, 87), (99, 20), (141, 8)], INK, 19)
        line([(70, 87), (99, 20), (141, 8)], RED, 9)
        shape([(23, 39), (135, 39), (119, 149), (40, 149)], SKY)
        shape([(32, 69), (79, 76), (126, 67), (116, 143), (43, 143)], BLUE, 4)
        line([(48, 84), (54, 126)], WHITE, 8)
        oval((87, 87, 108, 108), SKY, 4)
    elif name == "sleep":
        oval((9, 8, 148, 148), GOLD)
        mask = Image.new("L", im.size)
        ImageDraw.Draw(mask).ellipse((59, -35, 191, 101), 255)
        im.paste((0, 0, 0, 0), mask=mask)
        d.arc((52, -42, 198, 108), 72, 199, INK, 8)
        d.arc((30, 69, 61, 90), 0, 180, INK, 5)
        shape([(116, 9), (125, 31), (149, 34), (131, 51), (136, 76),
               (116, 64), (94, 76), (100, 51), (81, 34), (106, 31)], BLUE, 5)
    elif name == "wake":
        for p, q in [((80, 9), (80, 29)), ((27, 29), (43, 44)), ((6, 75), (27, 78)),
                     ((132, 29), (117, 44)), ((154, 75), (133, 78))]:
            line([p, q], INK, 10)
        oval((31, 36, 129, 133), GOLD)
        smile(80, 74)
        shape([(9, 99), (151, 99), (134, 140), (25, 140)], SKY)
        line([(42, 115), (118, 115)], BLUE, 7)
        line([(59, 128), (101, 128)], BLUE, 6)
    elif name == "birthday":
        for x in (43, 80, 117):
            box((x-8, 38, x+8, 86), BLUE, 4, 4)
            oval((x-10, 9, x+10, 36), GOLD, 4)
        box((16, 72, 144, 142), PINK, 12)
        box((16, 69, 144, 99), WHITE, 12)
        line([(22, 119), (138, 119)], RED, 8)
        line([(5, 143), (155, 143)], width=10)
    elif name == "christmas":
        box((60, 104, 100, 154), ORANGE)
        for i in range(3):
            y, r = 129-i*36, 68-i*14
            shape([(80-r, y), (80, y-72), (80+r, y)], GREEN, 6)
        for x, y in [(81, 55), (100, 81), (63, 95), (114, 114), (44, 117)]:
            oval((x-10, y-10, x+10, y+10), GOLD if x % 2 else RED, 4)
        oval((65, 2, 95, 32), GOLD, 5)
    elif name == "easter":
        shape([(80, 7), (98, 13), (119, 37), (134, 73), (137, 107), (127, 131),
               (108, 147), (80, 153), (52, 147), (33, 131), (23, 107),
               (26, 73), (41, 37), (62, 13)], GOLD)
        for y, color in [(71, RED), (102, BLUE)]:
            line([(30, y), (55, y+15), (80, y-6), (105, y+15), (130, y)], color, 14)
        for x in (61, 99):
            oval((x-10, 31, x+10, 51), WHITE, 4)
    else:
        raise ValueError(name)
    return ImageOps.expand(im.crop(im.getbbox()), 2)
