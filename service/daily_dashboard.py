"""The studio and the physical frame share this exact pixel layout."""
from datetime import datetime, date, timedelta
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

import dashboard_settings
import discovery
import pictograms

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
STEPS = dict(wake="Aufstehen", brush="Zähne", eat="Frühstück", bag="Packen", school="Schule",
             play="Spielen", apple="Pause", home="Zu Hause", read="Lesen", wash="Baden",
             sleep="Schlafen", dress="Anziehen", shoes="Schuhe", drink="Trinken")
WORD_PICTURES = {"👕": "dress", "👟": "shoes", "🪥": "brush", "🎒": "bag", "🏠": "home",
                 "🧸": "play", "🍎": "apple", "🛁": "wash", "🌙": "sleep"}
WORDS = json.loads(Path(__file__).with_name("words.json").read_text(encoding="utf-8"))
ALL_WORDS = sum(WORDS.values(), [])
MOTIFS = {k: WORDS[k] for k in ("animals", "vehicles", "fantasy")}
MOTIFS["mixed"] = sum(MOTIFS.values(), [])
ACTIONS = [
    ("👏", "Klatsche für jeden Fund."),
    ("👋", "Winke für jeden Fund."),
    ("🦶", "Stampfe für jeden Fund."),
    ("👐", "Zeig die Zahl mit den Fingern."),
    ("🐸", "Hüpfe für jeden Fund."),
    ("🐱", "Miaue für jeden Fund."),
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
    if key in WORD_PICTURES:
        return pictograms.sprite(WORD_PICTURES[key])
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
    cropped = im.crop(im.getbbox())
    if key in ("☁️", "⚪", "🥚", "🥛", "🍚", "❄️", "👻", "✈️", "🧦", "🐑"):
        cropped = ImageOps.expand(cropped, 3)
        edge = Image.new("RGBA", cropped.size, INK)
        edge.putalpha(cropped.getchannel("A").filter(ImageFilter.MaxFilter(7)))
        return Image.alpha_composite(edge, cropped)
    return cropped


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


def _local_time(raw, now):
    try:
        dt = datetime.fromisoformat(str(raw))
        return dt.astimezone(now.tzinfo) if dt.tzinfo else dt.replace(tzinfo=now.tzinfo)
    except (ValueError, OverflowError):
        return None


def event_time(event, now):
    if event.get("all_day"):
        return "Ganzt."
    start = _local_time(event.get("start_datetime"), now)
    return start.strftime("%H:%M") if start else "–"


def agenda(events, extra, now, s):
    """Select rows first, then group them for the display. Never infer a
    calendar day from UTC midnight for all-day events. Yuvomi supplies each day.
    """
    sources = [events]
    if s["smartCalendar"] or s["showTomorrow"]:
        sources.append(extra.get("tomorrow", []))
    if s["smartCalendar"]:
        sources.append(extra.get("dayAfter", []))

    days, seen = [], set()
    for items in sources:
        available = []
        for e in items:
            if e.get("all_day") and not s["showAllDay"]:
                continue
            # A multi-day occurrence is returned on several day queries.
            # Recurrences of the same series must remain distinct.
            if e.get("id") is not None:
                key = (str(e["id"]), str(e.get("recurrence_id") or e.get("start_datetime")))
                if key in seen:
                    continue
                seen.add(key)
            available.append(e)
        days.append(sorted(available, key=lambda e: (not e.get("all_day"), event_time(e, now))))

    evening = s["smartCalendar"] and now.hour >= 18
    order = [1, 0, 2] if evening else list(range(len(days)))
    priority = []
    for offset, entries in enumerate(days):
        for index, e in enumerate(entries):
            rank = offset
            if evening and offset == 0:
                end = _local_time(e.get("end_datetime") or e.get("start_datetime"), now)
                # Protect events still ahead, in progress or with unknown times.
                if e.get("all_day") or (end and end <= now):
                    rank = 2
            elif evening and offset == 2:
                rank = 3
            priority.append((rank, offset, index))
    selected = {(o, i) for _, o, i in sorted(priority)[:s["calendarLimit"]]}
    groups = []
    for offset in order:
        entries = [e for i, e in enumerate(days[offset]) if (offset, i) in selected]
        # A confirmed empty day is useful too. A missing or failed response
        # and a duplicate multi-day event must never be labelled "free".
        key = ("today", "tomorrow", "dayAfter")[offset]
        empty = (s["smartCalendar"] and key in extra and not extra[key]
                 and len(selected) < s["calendarLimit"])
        if entries or not offset or empty:
            groups.append((offset, entries, len(days[offset])-len(entries)))
    return groups


def event_title(draw, left, cy, width, row, size, title, who):
    """Use a second line for a long title when the row can accommodate it."""
    title = clean(title) or "Termin"
    name_size = min(25, int(row*.32)) if who else 0
    space = row - name_size
    cy -= name_size*.54
    size = min(size, int(space*.78))
    lines = [title]
    two = min(size, int((space-10)/2.25))
    if two >= 26 and font(max(size-5, 25)).getlength(title) > width:
        words = title.split()
        if len(words) > 1:
            splits = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
            lines = min(splits, key=lambda pair: max(font(two).getlength(v) for v in pair))
            size = two
    while size > 25 and any(font(size).getlength(v) > width for v in lines):
        size -= 1
    for index, value in enumerate(lines):
        text(draw, left, cy+(index-(len(lines)-1)/2)*size*1.12, value, size, width)
    if who:
        text(draw, left, cy+size*.56*len(lines)+name_size*.56, who, name_size, width, GRAY)


def calendar(d, box, groups, now, s, accent, error):
    x, y, right, bottom = box
    w = right-x
    count = sum(len(items) for _, items, _ in groups)
    if error or (not count and len(groups) <= 1):
        text(d, x+28, y+46, "Kalender" if error else "Heute", 39, w-56, accent)
        d.line((x+28, y+86, right-28, y+86), accent, 3)
        text(d, x+w/2, (y+bottom+76)/2, error or "Heute keine Termine", 43, w-68,
             GRAY, align="m", shrink=25)
        return
    available = bottom-y-20
    section = min(68, (available-60*count)//len(groups)) if count else available/len(groups)
    row = (available-section*len(groups))/max(count, 1)
    size = {"compact": 31, "normal": 37, "large": 44}[s["calendarFontScale"]]
    size += (5-count)*3 + (8 if w >= 1000 else 0)
    size = min(size, round(row*.57))
    top = y+10
    for offset, items, hidden in groups:
        focus = offset == 1 and s["smartCalendar"] and now.hour >= 18
        day = now.date()+timedelta(days=offset)
        name = ("Heute", "Morgen", "Übermorgen")[offset]
        detail = f"{WEEK[day.weekday()][:2]} · {day:%d.%m.}"
        if hidden:
            detail = f"+ {hidden} weitere" if items else f"{hidden} Termin" + ("e" if hidden != 1 else "")
        elif not items:
            detail = "Keine Termine"
        if focus:
            mid = top+section/2
            half = min(37, section/2-1)
            d.rounded_rectangle((x+12, mid-half, right-12, mid+half), 15, accent)
        else:
            d.line((x+26, top+section-2, right-26, top+section-2), accent, 3)
        text(d, x+29, top+section/2, name, min(39, round(section*.65)), w-314,
             WHITE if focus else accent)
        text(d, right-30, top+section/2, detail, min(27, round(section*.53)), 250,
             WHITE if focus else GRAY, align="r")
        top += section
        for index, event in enumerate(items):
            cy = top + row/2
            people = event.get("assigned_users")
            people = [u for u in people if isinstance(u, dict)] if isinstance(people, list) else []
            first = people[0] if people else {}
            color = (first.get("avatar_color") or event.get("assigned_color") or
                     event.get("cal_color") or event.get("local_calendar_color"))
            if not re.fullmatch(r"#[a-fA-F0-9]{6}", str(color)):
                color = accent
            who = " · ".join(filter(None, (clean(u.get("display_name") or u.get("name")) for u in people)))
            who = who or clean(event.get("assigned_name"))
            height = min(90, row-15)
            d.rounded_rectangle((x+26, cy-height/2, x+40, cy+height/2), 7, color, INK, 2)
            text(d, x+56, cy, event_time(event, now), min(37, size), 137, accent, shrink=25)
            event_title(d, x+204, cy, w-232, row, size, event.get("title"), who)
            top += row
            if index+1 < len(items):
                d.line((x+54, top, right-28, top), "#B1C6C9", 2)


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


def routine(img, d, box, s, accent):
    x, y, r, b = box
    steps = s["routine"]
    width = r-x
    text(d, x+27, y+34, "Mein Tag", 32, width-54, accent)
    d.line((x+213, y+35, r-29, y+35), accent, 3)
    # When a short calendar gives us more room, use two balanced rows.
    rows = 2 if len(steps) >= 4 and b-y >= 442 and width < 1000 else 1
    per_row = (len(steps)+rows-1)//rows
    u = (width-26)/per_row
    row_h = (b-y-60)/rows
    labels = 38 if s["kidsLabels"] else 0
    size = min(u*.9, row_h-labels-7, 250)
    for index, step in enumerate(steps):
        row, col = divmod(index, per_row)
        n = min(per_row, len(steps)-row*per_row)
        cx = (x+r)/2 + u*(col-(n-1)/2)
        top = y+55+row*row_h
        cy = top + (row_h-labels)/2
        paste(img, pictograms.sprite(step), cx, cy, size)
        if labels:
            text(d, cx, cy+size/2+21, STEPS[step], 28, u-7, align="m", shrink=17)


def game(img, d, box, day, s, accent, birthday, hints, previous_level):
    x, y, r, b = box
    width, height = r-x, b-y
    fx, fy, fw, fh = x+17, y+114, width-34, height-131
    if s["gameAction"] or s["gameYesterday"]:
        fh -= 60
    plan = discovery.puzzle(day, s["gameLevel"], wide=fw > fh*2.65)
    kind, de, en = plan["target"]
    surprise = discovery.occasion(day, birthday) if s["gameOccasions"] else None
    paste(img, discovery.piece(kind), x+64, y+57, 84)
    room = width-150
    if surprise:
        paste(img, pictograms.sprite(surprise[0]), r-61, y+56, 88)
        room -= 94
    subtitle = surprise[1] if surprise else discovery.SCENES[plan["scene"]]
    text(d, x+122, y+39, f"Wie viele {discovery.PLURAL[kind]}?", 38, room, accent, shrink=25)
    text(d, x+123, y+82, f"{de} · {en}   /   {subtitle}", 26, room, GRAY, False, shrink=18)
    if s["gameAction"]:
        pic, action = ACTIONS[day.toordinal() % len(ACTIONS)]
        paste(img, icon(pic), x+48, b-39, 48)
        text(d, x+84, b-38, action, 27, width-(353 if s["gameYesterday"] else 108),
             accent, shrink=20)
    if s["gameYesterday"]:
        last = discovery.puzzle(day-timedelta(days=1), previous_level or s["gameLevel"])
        left = r-241 if s["gameAction"] else x+26
        if s["gameAction"]:
            d.line((left-13, b-62, left-13, b-16), accent, 3)
        text(d, left, b-38, "Gestern", 24, 111, GRAY)
        paste(img, discovery.piece(last["target"][0]), left+132, b-39, 47)
        text(d, left+163, b-38, f"×{last['count']}", 30, 66, accent)
    img.paste(discovery.field(plan, fw, fh, winter=bool(surprise and surprise[0] == "christmas")), (fx, fy))
    if hints is not None:
        w, h = img.size
        hints["solution"] = [[round(100*(fx+ax*fw)/w, 2), round(100*(fy+ay*fh)/h, 2)]
                             for k, ax, ay in plan["positions"] if k == kind]


def render(now, events=None, error=None, settings=None, *, extras=None, errors=None,
           battery=None, preview=False, hints=None, previous_level=None):
    s = dashboard_settings.validate(settings or {})
    data, errors = extras or {}, errors or {}
    sources = {key: data[key] for key in ("tomorrow", "dayAfter") if key in data and key not in errors}
    days = agenda(events or [], sources, now, s) if s["showCalendar"] and not error else []
    (w, h), boxes = dashboard_settings.layout(s, sum(len(items) for _, items, _ in days))
    bg, accent, tint, secondary = THEMES[s["theme"]]
    if s["whiteBackground"]:
        bg = tint = WHITE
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
            calendar(d, box, days, now, s, accent, error)
        elif key == "game":
            birthday = ((s["showCalendar"] and s["showAllDay"] and
                         any(e.get("birthday_name") for e in events or []))
                        or (s["showBirthdays"] and
                            any(p.get("days_until") == 0 for p in data.get("birthdays", []))))
            game(img, d, box, day, s, accent, birthday, hints, previous_level)
        elif key == "routine":
            routine(img, d, box, s, accent)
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
                    text(d, left, cy+24, de if key == "motif" else en, 62 if large else 52,
                         r-left-25, accent, shrink=27)
                else:
                    both = s["learningLanguage"] == "both"
                    space = height-(97 if both else 60)
                    paste(img, icon(pic), xx, y+space/2+6, min(u*.83, 188, space-14))
                    if both:
                        text(d, xx, b-73, de, 28, u-13, secondary, align="m", shrink=19)
                    text(d, xx, b-32, en, 41 if large else 35, u-13, accent, align="m", shrink=20)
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
