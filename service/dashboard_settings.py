"""Versioned, atomic household settings. Migration from the six original keys."""
import hashlib
import json
import os
import tempfile
from datetime import timedelta
from pathlib import Path
from threading import RLock

PATH = Path(os.environ.get("EINK_SETTINGS_PATH", "/data/dashboard-settings.json"))
LOCK = RLock()
CARDS = {
    "calendar": "showCalendar", "routine": "kidsRoutine", "game": "showGame",
    "learning": "showLearning", "weather": "showWeather", "tasks": "showTasks",
    "birthdays": "showBirthdays", "notes": "showNotes", "timetable": "showTimetable",
    "motif": "showDailyMotif", "photo": "showPhoto",
}
STEPS = ("wake", "brush", "eat", "bag", "school", "play", "apple", "home",
         "read", "wash", "sleep", "dress", "shoes", "drink")
OPTIONS = {
    "template": ("family", "minimal", "kids", "photo-focus"),
    "mode": ("dashboard", "photo", "alternate"),
    "theme": ("paper", "ocean", "forest", "sunny", "berry", "kids", "mono"),
    "orientation": ("landscape", "portrait"),
    "calendarFontScale": ("normal", "compact", "large"),
    "gameLevel": ("normal", "easy", "hard"),
    "motifCategory": ("mixed", "animals", "vehicles", "fantasy"),
    "learningTopic": ("mixed", "animals", "vehicles", "food", "colors", "nature",
                      "fantasy", "clothes", "home"),
    "learningLanguage": ("both", "english"),
    "learningInterval": ("daily", "weekly"),
    "learningSize": ("normal", "large"),
    "photoInterval": ("daily", "hourly", "every-pull"),
    "photoFit": ("cover", "contain"),
}
INTERVAL = max(5, min(1440, int(os.getenv("EINK_INTERVAL_MINUTES", "30"))))
START = int(os.getenv("EINK_NIGHT_START", "21"))
END = int(os.getenv("EINK_NIGHT_END", "6"))
RANGES = {"calendarLimit": (1, 5), "imageQuality": (50, 95), "intervalMinutes": (5, 1440),
          "nightStart": (0, 23), "nightEnd": (0, 23), "learningCount": (1, 3),
          "rotationMinutes": (5, 1440)}
DEFAULTS = {
    **{k: v[0] for k, v in OPTIONS.items()},
    **{k: False for k in CARDS.values()},
    "showCalendar": True, "showClock": True, "showAllDay": True, "showTomorrow": False,
    "smartCalendar": False, "whiteBackground": False,
    "gameAction": True, "gameYesterday": True, "gameOccasions": True,
    "calendarLimit": 5, "imageQuality": 90, "showBattery": True,
    "intervalMinutes": INTERVAL, "nightEnabled": START != END,
    "nightStart": START, "nightEnd": END,
    "widgetOrder": list(CARDS), "routine": ["brush", "eat", "dress", "bag", "shoes"],
    "kidsLabels": True, "note": "", "learningCount": 1,
    "photoGrayscale": False, "rotationMinutes": 60, "showClothing": False,
}


def layout(s, calendar_rows=None):
    """Minimum heights make a non-fitting design a visible validation error."""
    cards = [key for key in s["widgetOrder"] if s[CARDS[key]]]
    if not cards:
        raise ValueError("Bitte mindestens einen Inhalt einschalten.")
    if s["showNotes"] and not s["note"].strip():
        raise ValueError("Schreib eine Notiz oder schalte die Notiz aus.")
    landscape = s["orientation"] == "landscape"
    w, h = (1600, 1200) if landscape else (1200, 1600)
    pad, gap, top = 40, 24, 156
    room = h - pad - top
    minimum = dict(calendar=118 + 79*s["calendarLimit"], routine=183, game=418,
                   weather=182, tasks=224, birthdays=192, notes=208, timetable=224,
                   learning=194, motif=178, photo=276)
    weight = dict(calendar=4, game=6, photo=4, motif=2, learning=1.5)

    def cost(column):
        return sum(minimum[k] for k in column) + gap * (len(column) - 1)

    # Read each column from top to bottom. Keep portrait full width if possible.
    columns = [cards]
    if landscape and len(cards) > 1:
        choices = [(cards[:i], cards[i:]) for i in range(1, len(cards))]
        columns = min(choices, key=lambda pair: max(cost(c) for c in pair))
    if max(map(cost, columns)) > room:
        raise ValueError("Zu wenig Platz. Einen Inhalt ausschalten oder weniger Termine wählen.")
    # Validate the busiest day and keep the columns stable. Only redistribute
    # vertical space once we know what will actually be printed.
    if calendar_rows is not None and "calendar" in cards:
        rows = max(1, min(calendar_rows, s["calendarLimit"]))
        minimum["calendar"] = 118 + 79*rows
        weight["calendar"] = 1 + .6*rows
        if "routine" in cards and landscape:
            weight["routine"] = 1.5 if rows >= 3 else 3
    width = (w - 2*pad - (len(columns)-1)*gap) // len(columns)
    boxes = {}
    for i, column in enumerate(columns):
        space = room - cost(column)
        total = sum(weight.get(k, 1) for k in column)
        y = top
        for key in column:
            x = pad + i*(width+gap)
            height = minimum[key] + round(space * weight.get(key, 1) / total)
            if key == column[-1]:
                height = h - pad - y
            boxes[key] = (x, y, x + width, y + height)
            y += height + gap
    return (w, h), boxes


def validate(data):
    if not isinstance(data, dict) or set(data) - set(DEFAULTS):
        raise ValueError("Unbekannte Einstellung.")
    result = {**DEFAULTS, **data}
    if "smartCalendar" not in data and result["template"] == "kids":
        result["smartCalendar"] = True
    for key, value in result.items():
        if type(value) is not type(DEFAULTS[key]):
            raise ValueError(key)
        if key in OPTIONS and value not in OPTIONS[key]:
            raise ValueError(key)
        if key in RANGES and not RANGES[key][0] <= value <= RANGES[key][1]:
            raise ValueError(key)
    for key, choices, lo, hi in (("widgetOrder", CARDS, len(CARDS), len(CARDS)),
                                  ("routine", STEPS, 1, 6)):
        items = result[key]
        if (not lo <= len(items) <= hi or any(not isinstance(item, str) or item not in choices
                                              for item in items) or len(set(items)) != len(items)):
            raise ValueError(key)
    if len(result["note"]) > 120 or any(ord(c) < 32 or 0xd800 <= ord(c) <= 0xdfff for c in result["note"]):
        raise ValueError("Notiz zu lang oder ungültig.")
    if result["nightEnabled"] and result["nightStart"] == result["nightEnd"]:
        raise ValueError("Anfang und Ende der Nachtpause müssen verschieden sein.")
    if result["mode"] == "alternate" and result["rotationMinutes"] < result["intervalMinutes"]:
        raise ValueError("Der Fotowechsel muss mindestens ein Abrufintervall dauern.")
    layout(result)
    return result


def load():
    with LOCK:
        try:
            data = json.loads(PATH.read_text(encoding="utf-8"))
            # A legacy configuration with the calendar off had no other widget.
            if isinstance(data, dict) and data.get("showCalendar") is False and "widgetOrder" not in data:
                data.setdefault("showDailyMotif", True)
            return validate(data)
        except FileNotFoundError:
            return validate({})
        except (ValueError, RecursionError) as exc:
            raise OSError("Invalid dashboard settings") from exc


def revision(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def write_private(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write(value)
            out.flush()
            os.fsync(out.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


class Conflict(Exception):
    pass


def recent_game(day, level=None):
    """Keep only the last two local dates and their difficulty levels.

    Preview requests are read-only. An unavailable history must never prevent
    the frame from receiving an image.
    """
    path = PATH.with_name("game-days.json")
    yesterday = (day-timedelta(days=1)).isoformat()
    with LOCK:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            data = {}
        previous = data.get(yesterday) if isinstance(data, dict) else None
        if previous not in OPTIONS["gameLevel"]:
            previous = None
        if level is not None:
            current = {day.isoformat(): level}
            if previous:
                current[yesterday] = previous
            if data != current:
                try:
                    write_private(path, json.dumps(current))
                except OSError:
                    pass
        return previous


def save(data, expected=None):
    with LOCK:
        current = load()
        if expected is not None and revision(current) != expected:
            raise Conflict()
        if not isinstance(data, dict):
            raise ValueError("Einstellungen fehlen.")
        # Older LAN clients may still send only the original six fields.
        result = validate({**current, **data})
        write_private(PATH, json.dumps(result, sort_keys=True))
        return result
