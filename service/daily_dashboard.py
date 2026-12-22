"""The studio and the physical frame share this exact pixel layout."""
from datetime import datetime, date
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps

import dashboard_settings
import discovery

INK, GRAY, WHITE = "#132E36", "#374E55", "#FFFFFF"
# page, accent, tint, secondary
THEMES = {
    "paper": ("#F2F1E9", "#234950", "#E0EEE7", "#AB412F"),
    "ocean": ("#E4F1F4", "#104D86", "#CDE9EF", "#AB3828"),
    "forest": ("#E7F0DA", "#145539", "#D7EAC0", "#984923"),
    "sunny": ("#FFF0C1", "#843813", "#FFDC67", "#194E65"),
    "berry": ("#F8E8EF", "#812851", "#F8CFDB", "#504778"),
    "kids": ("#FFF3D1", "#174C65", "#BCE8DD", "#A33528"),
    "mono": ("#FFFFFF", "#000000", "#EAEAEA", "#000000"),
}
WEEK = "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag".split()
MONTH = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()
STEPS = dict(wake=("🌅", "Aufstehen"), brush=("🪥", "Zähne"), eat=("🥣", "Frühstück"),
             bag=("🎒", "Packen"), school=("🏫", "Schule"), play=("🧸", "Spielen"),
             apple=("🍎", "Pause"), home=("🏠", "Zu Hause"), read=("📚", "Lesen"),
             wash=("🛁", "Baden"), sleep=("🌙", "Schlafen"), dress=("👕", "Anziehen"),
             shoes=("👟", "Schuhe"), drink=("🥛", "Trinken"))
WORDS = json.loads(Path(__file__).with_name("words.json").read_text(encoding="utf-8"))
ALL_WORDS = sum(WORDS.values(), [])
MOTIFS = {k: WORDS[k] for k in ("animals", "vehicles", "fantasy")}
MOTIFS["mixed"] = sum(MOTIFS.values(), [])
ACTIONS = [
    ("👏", "Klatsche für jeden Fund einmal."),
    ("👋", "Winke für jeden Fund einmal."),
    ("🦶", "Stampfe für jeden Fund einmal."),
    ("👐", "Zeig die Zahl mit deinen Fingern."),
    ("🐸", "Hüpfe für jeden Fund wie ein Frosch."),
    ("🐱", "Miaue für jeden Fund einmal."),
    ("🥁", "Klopfe die Zahl auf den Tisch."),
]
NAMES = dict(tasks="Aufgaben", birthdays="Geburtstage", timetable="Dienstplan",
             weather="Wetter", calendar="Kalender", photo="Familienfoto")


@lru_cache(maxsize=160)
def font(size, bold=True):
    suffix = "-Bold" if bold else ""
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{suffix}.ttf", size)


def clean(value):
    return " ".join(str(value or "").split())[:300]


def text(draw, x, y, value, size, width, color=INK, bold=True, align="l", shrink=0):
    """Fit the same typeface and weight that will be painted."""
    value = clean(value)
    while size > shrink > 0 and font(size, bold).getlength(value) > width:
        size -= 1
    face = font(size, bold)
    if face.getlength(value) > width:
        lo, hi = 0, len(value)
        while lo < hi:
            mid = (lo + hi + 1)//2
            if face.getlength(value[:mid]+"…") <= width:
                lo = mid
            else:
                hi = mid-1
        value = value[:lo].rstrip()+"…"
    draw.text((x, y), value, font=face, anchor=align+"m", fill=color)


@lru_cache(maxsize=100)
def icon(key):
    im = Image.new("RGBA", (144, 136))
    d = ImageDraw.Draw(im)
    if key == "excavator":
        d.rounded_rectangle((5, 96, 93, 123), 13, INK)
        for x in (20, 46, 74):
            d.ellipse((x-8, 102, x+8, 117), "#91A6AC")
        d.line([(74, 73), (104, 22), (129, 83)], "#F0A019", 15, joint="curve")
        d.rounded_rectangle((8, 67, 87, 97), 6, "#FFBE1A", INK, 4)
        d.rounded_rectangle((45, 28, 83, 73), 4, "#FFBF25", INK, 4)
        d.rectangle((53, 37, 75, 59), "#A4DEF5", INK, 3)
        d.polygon([(123, 71), (141, 81), (138, 106), (101, 106), (119, 92)], INK)
    else:
        try:
            face = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
            d.text((4, 4), key, font=face, embedded_color=True)
        except OSError:
            # Developer machines without Noto. The Docker build checks the font.
            d.ellipse((16, 10, 126, 120), "#FDD265", INK, 5)
    return im.crop(im.getbbox())


def paste(img, sprite, x, y, size):
    scaled = ImageOps.contain(sprite, (int(size), int(size)), Image.Resampling.LANCZOS)
    img.paste(scaled, (int(x-scaled.width/2), int(y-scaled.height/2)), scaled)


def daily_words(s, day):
    n = (day - date(1970, 1, 1)).days
    if s["learningInterval"] == "weekly":
        n = (n+3)//7
    words = WORDS.get(s["learningTopic"], ALL_WORDS)
    count = s["learningCount"]
    return [words[(n*count+i) % len(words)] for i in range(count)]


def event_time(event, now):
    if event.get("all_day"):
        return "Ganzt."
    try:
        start = datetime.fromisoformat(str(event.get("start_datetime")))
        if start.tzinfo:
            start = start.astimezone(now.tzinfo)
        return start.strftime("%H:%M")
    except ValueError:
        return "–"


def agenda(events, tomorrow, now, s):
    def ordered(items):
        visible = [e for e in items if s["showAllDay"] or not e.get("all_day")]
        return sorted(visible, key=lambda e: (not bool(e.get("all_day")), event_time(e, now)))

    today = ordered(events)
    spare = max(0, s["calendarLimit"] - len(today))
    following = ordered(tomorrow)[:spare] if s["showTomorrow"] else []
    return today, following


def calendar(d, box, events, tomorrow, now, s, accent, error):
    x, y, right, bottom = box
    w = right-x
    today, following = agenda(events, tomorrow, now, s)
    ordered = today + following
    limit = s["calendarLimit"]
    header = "Heute" if not error else "Kalender"
    if following:
        header = "Heute und morgen" if today else "Morgen"
        if not today:
            text(d, right-30, y+49, "Heute frei", 25, 245, GRAY, align="r")
    text(d, x+30, y+49, header, 41, w-280, accent)
    if len(ordered) > limit:
        text(d, right-30, y+49, f"+ {len(ordered)-limit} weitere", 25, 245, GRAY, align="r")
    d.line((x+30, y+90, right-30, y+90), accent, 3)
    if error or not ordered:
        text(d, x+w/2, (y+bottom+80)/2, error or "Heute keine Termine", 43, w-68,
             GRAY, align="m", shrink=25)
        return
    row = min((bottom-y-112)/min(limit, len(ordered)), 150)
    size = {"compact": 31, "normal": 37, "large": 43}[s["calendarFontScale"]]
    if w >= 1000:
        size += 7
    size = min(size, round(row*.52))
    for i, event in enumerate(ordered[:limit]):
        cy = y+101+(i+.5)*row
        people = event.get("assigned_users")
        people = [u for u in people if isinstance(u, dict)] if isinstance(people, list) else []
        first = people[0] if people else {}
        color = first.get("avatar_color") or event.get("assigned_color") or event.get("cal_color") or event.get("local_calendar_color")
        if not re.fullmatch(r"#[a-fA-F0-9]{6}", str(color)):
            color = accent
        who = " · ".join(filter(None, (clean(u.get("display_name") or u.get("name")) for u in people)))
        who = who or clean(event.get("assigned_name"))
        height = min(82, row-14)
        d.rounded_rectangle((x+29, cy-height/2, x+43, cy+height/2), 6, color, INK, 1)
        next_day = bool(today) and i >= len(today)
        if next_day:
            text(d, x+59, cy-21, "Morgen", 21, 138, GRAY)
        text(d, x+59, cy+(12 if next_day else 0), event_time(event, now), min(33 if next_day else 36, size),
             138, accent, shrink=25)
        text(d, x+213, cy-(14 if who else 0), event.get("title") or "Termin",
             size, w-240, shrink=max(25, size-9))
        if who:
            text(d, x+213, cy+size/2+3, who, 23, w-245, GRAY, False)
        if i+1 < min(limit, len(ordered)):
            d.line((x+55, cy+row/2, right-28, cy+row/2), "#BDCACA", 2)


def weather(img, d, box, data, s, accent):
    x, y, r, b = box
    current = data["current"]
    temp = current.get("temp")
    if type(temp) not in (int, float) or not -160 <= temp <= 200:
        text(d, x+28, y+64, "Keine Wetterdaten", 33, r-x-56)
        return
    fahrenheit = data.get("units") == "imperial"
    code = str(current.get("icon") or "")
    wet = "rain" in code or "drizzle" in code or code[:2] in ("09", "10", "11")
    snow = "snow" in code or code.startswith("13")
    picture = "🌧️" if wet else "❄️" if snow else "☀️" if code in ("sun", "01d") else "☁️"
    paste(img, icon(picture), x+85, (y+b)/2, 114)
    text(d, x+168, (y+b)/2-22, f"{round(temp)} °{'F' if fahrenheit else 'C'}", 49, 245, accent)
    today = data.get("today")
    if isinstance(today, dict) and all(type(today.get(k)) in (int, float) for k in ("temp_min", "temp_max")):
        text(d, r-27, (y+b)/2-22, f"{round(today['temp_min'])}° bis {round(today['temp_max'])}°",
             32, r-x-450, align="r", shrink=24)
    label = clean(data.get("city")) or "Wetter heute"
    if s["showClothing"]:
        c = (temp-32)/1.8 if fahrenheit else temp
        label = ("Regenjacke einpacken" if wet else "Mütze und warme Jacke" if c < 6
                 else "Jacke mitnehmen" if c < 17 else "Leichte Kleidung")
    text(d, x+169, (y+b)/2+35, label, 30, r-x-202)


def lines_for(key, items, now):
    if key == "tasks":
        tasks = [t for t in items if t.get("status") in ("open", "in_progress")
                 and (not t.get("due_date") or str(t["due_date"]) <= now.date().isoformat())]
        return [t.get("title") for t in sorted(tasks, key=lambda t: str(t.get("due_date") or "z"))]
    if key == "birthdays":
        def time_hint(n):
            return "heute" if n == 0 else "morgen" if n == 1 else f"in {n} Tagen"
        return [f"{p.get('name')}  ·  {time_hint(p['days_until'])}" for p in items
                if type(p.get("days_until")) is int and p.get("name")]
    shifts = [e["shift_type"] for e in items if not e.get("is_free") and isinstance(e.get("shift_type"), dict)]
    return [f"{clean(t.get('start_time'))[:5]}   {clean(t.get('name'))}" for t in shifts]


def note_lines(note, width):
    for size in range(37, 21, -1):
        lines = []
        line = ""
        for word in clean(note).split():
            if font(size).getlength((line+" "+word).strip()) > width and line:
                lines.append(line)
                line = ""
            line = (line+" "+word).strip()
        lines.append(line)
        if len(lines) <= 3 and size*len(lines) <= 108:
            break
    if len(lines) > 3:
        lines[2] += "…"
    return size, lines[:3]


def paint_photo(img, photo, box, s):
    x, y, r, b = box
    if s["photoGrayscale"]:
        photo = ImageOps.grayscale(photo).convert("RGB")
    if s["photoFit"] == "cover":
        scaled = ImageOps.fit(photo, (r-x, b-y), Image.Resampling.LANCZOS)
    else:
        scaled = ImageOps.pad(photo, (r-x, b-y), Image.Resampling.LANCZOS, color=WHITE)
    img.paste(scaled, (x, y))


def full_photo(now, s):
    return s["mode"] == "photo" or (s["mode"] == "alternate"
        and (now.hour*60 + now.minute)//s["rotationMinutes"] % 2 == 1)


def render(now, events=None, error=None, settings=None, *, extras=None, errors=None,
           battery=None, preview=False, hints=None):
    s = dashboard_settings.validate(settings or {})
    data, errors = extras or {}, errors or {}
    (w, h), boxes = dashboard_settings.layout(s)
    bg, accent, tint, secondary = THEMES[s["theme"]]
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    day = now.date()
    label = f"{WEEK[now.weekday()]}, {now.day}. {MONTH[now.month-1]}"
    text(d, 46, 81, label, 65, w-443, accent, shrink=39)
    if s["showClock"]:
        text(d, w-46, 65, "Stand "+now.strftime("%H:%M"), 34, 340, accent, align="r")
    if s["showBattery"] and battery is not None:
        text(d, w-46, 107 if s["showClock"] else 80, f"Akku  {battery} %", 25, 340, GRAY, align="r")
    if full_photo(now, s) and "photo" in data:
        paint_photo(img, data["photo"], (0, 0, w, h), s)
        boxes = {}

    for key, box in boxes.items():
        x, y, r, b = box
        width, height = r-x, b-y
        cx, cy = (x+r)/2, (y+b)/2
        fill = tint if key in ("routine", "notes", "motif") else WHITE
        d.rounded_rectangle(box, 28, fill, accent, 3)
        if key == "calendar":
            calendar(d, box, events or [], data.get("tomorrow", []), now, s, accent, error)
        elif key == "game":
            plan = discovery.puzzle(day, s["gameLevel"])
            kind, de, en = plan["target"]
            paste(img, discovery.piece(kind), x+62, y+57, 78)
            text(d, x+119, y+40, f"Wie viele {discovery.PLURAL[kind]}?", 36, width-148, accent, shrink=25)
            text(d, x+120, y+81, f"{de}  ·  {en}    /    {discovery.SCENES[plan['scene']]}",
                 26, width-148, GRAY, False)
            fx, fy, fw, fh = x+17, y+115, width-34, height-132
            if s["gameAction"]:
                pic, action = ACTIONS[day.toordinal() % len(ACTIONS)]
                fh -= 57
                paste(img, icon(pic), x+51, b-37, 46)
                text(d, x+93, b-36, action, 27, width-124, accent, shrink=21)
            img.paste(discovery.field(plan, fw, fh), (fx, fy))
            if hints is not None:
                hints["solution"] = [[round(100*(fx+ax*fw)/w, 2), round(100*(fy+ay*fh)/h, 2)]
                                     for k, ax, ay in plan["positions"] if k == kind]
        elif key == "routine":
            steps = s["routine"]
            text(d, x+28, y+38, "Mein Tag", 31, width-56, accent)
            for i, step in enumerate(steps):
                u = (width-32)/len(steps)
                xx = x+16+u*(i+.5)
                pic, name = STEPS[step]
                paste(img, icon(pic), xx, cy+16, min(155, u*.73, height-111))
                if s["kidsLabels"]:
                    text(d, xx, b-28, name, 23, u-8, align="m", shrink=17)
        elif key in ("learning", "motif"):
            if key == "learning":
                words = daily_words(s, day)
            else:
                group = MOTIFS[s["motifCategory"]]
                words = [group[(day.toordinal()*7) % len(group)]]
            for i, (pic, de, en) in enumerate(words):
                u = (width-30)/len(words)
                xx = x+15+u*(i+.5)
                large = s["learningSize"] == "large"
                if len(words) == 1:
                    side = min(260 if not large else 300, height-36, width//3)
                    paste(img, icon(pic), x+42+side/2, cy, side)
                    left = x+side+82
                    text(d, left, cy-33, "Heute zu Gast" if key == "motif" else
                         de if s["learningLanguage"] == "both" else "Englisch", 29, r-left-25, secondary)
                    text(d, left, cy+24, de if key == "motif" else en, 56 if large else 47,
                         r-left-25, accent, shrink=27)
                else:
                    paste(img, icon(pic), xx, cy-34, min(150, height-112))
                    if s["learningLanguage"] == "both":
                        text(d, xx, b-66, de, 24, u-13, secondary, align="m", shrink=18)
                    text(d, xx, b-31, en, 35 if large else 29, u-13, accent, align="m", shrink=20)
        elif key == "notes":
            text(d, x+30, y+42, "Für uns", 32, width-60, accent)
            size, lines = note_lines(s["note"], width-60)
            for i, val in enumerate(lines):
                text(d, x+30, cy+29+(i-(len(lines)-1)/2)*(size+8), val, size, width-60)
        elif key in errors:
            text(d, x+30, cy-28, NAMES[key], 32, width-60, accent)
            text(d, x+30, cy+28, errors[key], 31, width-60, GRAY)
        elif key == "photo" and key in data:
            paint_photo(img, data[key], (x+16, y+16, r-16, b-16), s)
        elif key == "weather" and data.get(key):
            weather(img, d, box, data[key], s, accent)
        elif key in ("tasks", "timetable", "birthdays"):
            text(d, x+30, y+42, NAMES[key], 32, width-60, accent)
            lines = lines_for(key, data.get(key, []), now)
            if not lines:
                lines = [{"birthdays": "Keine Geburtstage eingetragen", "tasks": "Heute nichts offen",
                          "timetable": "Heute kein Dienst"}[key]]
            count = min(4, (height-74)//39)
            step = min(76, (height-79)//min(count, len(lines)))
            for i, line in enumerate(lines[:count]):
                text(d, x+30, y+74+(i+.5)*step, line, min(39, step-8), width-60, shrink=23)
    if s["theme"] == "mono":
        img = ImageOps.grayscale(img).convert("RGB")
    if not preview and s["orientation"] == "landscape":
        img = img.transpose(Image.Transpose.ROTATE_270)
    output = BytesIO()
    img.save(output, "JPEG", quality=s["imageQuality"], progressive=False, subsampling=0)
    return output.getvalue()
