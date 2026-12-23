"""Exercise the real relay against a minimal, local Yuvomi HTTP fixture."""
from datetime import datetime, date, timedelta, timezone
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "service"))
import daily_dashboard as board
import dashboard_settings as cfg
import discovery
import server
import session_api
import yuvomi_client as yu

ORIGIN = "https://studio.example"
PREFIX = session_api.PREFIX
DISPLAY = "yuvomi_display_"+"d"*43
SESSION = "yuvomi.sid=s%3Afixture.simulated"
EVENTS = [
    {"title": title, "start_datetime": f"2026-12-22T{hour}:30:00",
     "assigned_name": who, "assigned_color": color}
    for title, hour, who, color in [
        ("Schlittschuhlaufen", "09", "Mia & Emil", "#19899C"),
        ("Oma abholen", "12", "Papa", "#EE6926"),
        ("Plätzchen backen", "14", "Alle", "#C73760"),
        ("Fußballtraining", "16", "Emil", "#77AB3C"),
        ("Vorlesezeit", "19", "Mama", "#8879BA"),
    ]
]
KIDS = dict(template="kids", theme="kids", showGame=True, kidsRoutine=True,
            showLearning=True, learningCount=3, learningTopic="animals")


class Upstream(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path.removeprefix("/api/v1")
        self.server.calls.append((path, self.headers))
        data = {}
        status = 200
        cookie = None
        if path == "/auth/me":
            data = self.server.identity
            status = self.server.auth_status
        elif path == "/calendar":
            data = {"data": EVENTS + [{"title": "Privat", "visibility": "private"}]}
        elif path == "/tasks":
            data = {"data": [{"status": "open", "title": "Tisch decken"}]}
        elif path == "/birthdays/upcoming":
            data = {"data": [{"name": "Lea", "days_until": 3}]}
        elif path == "/schedule/entries":
            data = {"data": {"entries": [{"shift_type": {"name": "Dienst", "start_time": "08:00"}}]}}
        elif path == "/weather":
            data = {"data": {"current": {"temp": 12, "icon": "cloud-rain"}, "units": "metric"}}
        elif path == "/displays/pair" and self.command == "POST":
            code = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["code"]
            if code != "ACDEFGHJKM":
                status = 400
            else:
                status = 201
                data = {"data": {"paired": True}}
                cookie = "yuvomi.display="+DISPLAY+"; HttpOnly; Path=/"
        elif path == "/screensaver/photos":
            data = {"data": {"enabled": True, "photos": [{"id": "01234567-89ab-4def-abcd-0123456789ab"}]}}
        elif path.startswith("/screensaver/photos/"):
            out = BytesIO()
            Image.new("RGB", (192, 108), "orange").save(out, "JPEG")
            data = out.getvalue()
        else:
            status = 404
        self.send_response(status)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        if status == 302:
            self.send_header("Location", "/api/v1/other")
        if isinstance(data, bytes):
            self.send_header("Content-Type", "image/jpeg")
        else:
            self.send_header("Content-Type", "application/json")
            data = json.dumps(data).encode()
        self.end_headers()
        self.wfile.write(data)

    do_POST = do_GET


def start(handler):
    app = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    Thread(target=app.serve_forever, daemon=True).start()
    return app


class System(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.yuvomi = start(Upstream)
        cls.relay = start(server.Handler)

    @classmethod
    def tearDownClass(cls):
        for app in [cls.yuvomi, cls.relay]:
            app.shutdown()
            app.server_close()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for obj, key, value in [
            (cfg, "PATH", Path(tmp.name)/"settings.json"), (yu, "DISPLAY", Path(tmp.name)/"display"),
            (session_api, "ORIGIN", ORIGIN), (server, "TOKEN", "dummy-very-long-device-token"),
            (yu, "API_TOKEN", "test-token"), (yu, "_CACHE", {}),
            (yu, "URL", "http://127.0.0.1:"+str(self.yuvomi.server_port)),
            (server, "PUBLIC_URL", "http://frame.local"), (server, "CLEAN_IMAGE_URL", False),
            (server, "DEVICE_ID", ""), (server, "_images", {}),
        ]:
            patcher = patch.object(obj, key, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.yuvomi.identity = {
            "user": {"id": 1, "role": "admin"},
            "permissions": {"admin": True, "modules": {"ext:yuvomi-bloomin8": "write"}}
        }
        self.yuvomi.calls = []
        self.yuvomi.auth_status = 200
        self.headers = {"Cookie": SESSION+"; other=private"}

    def fetch(self, path, method="GET", body=None, headers=None, status=200):
        c = HTTPConnection("127.0.0.1", self.relay.server_port, timeout=5)
        try:
            c.request(method, path, json.dumps(body) if body is not None else None,
                      headers if headers is not None else self.headers)
            r = c.getresponse()
            raw = r.read()
            self.assertEqual(status, r.status, raw[:200])
            self.assertIn("no-store", r.headers.get("Cache-Control", ""))
            return (json.loads(raw) if r.headers.get_content_type() == "application/json" else raw), r.headers
        finally:
            c.close()

    def login(self):
        settings, h = self.fetch(PREFIX+"/settings")
        self.headers.update({"Cookie": SESSION+"; "+h["Set-Cookie"].split(";")[0],
                             "X-B8-CSRF": settings["csrf"], "Origin": ORIGIN,
                             "If-Match": '"'+settings["revision"]+'"', "Content-Type": "application/json"})
        return settings

    def test_auth_and_no_redirects(self):
        route = PREFIX+"/settings"
        self.fetch(route, headers={"X-Access-Token": server.TOKEN}, status=401)
        self.fetch(route, headers={"Cookie": SESSION+"; yuvomi.display=abc"}, status=401)
        with patch.object(session_api, "ORIGIN", ""):
            self.fetch(route, status=503)
        self.yuvomi.auth_status = 302
        self.fetch(route, status=503)
        self.assertEqual([p for p, _ in self.yuvomi.calls], ["/auth/me"])
        self.yuvomi.auth_status = 401
        self.fetch(route, status=401)
        self.yuvomi.auth_status = 200
        self.yuvomi.identity["user"]["role"] = "member"
        self.fetch(route, status=403)
        self.yuvomi.identity["user"]["role"] = "admin"
        modules = self.yuvomi.identity["permissions"]["modules"]
        for level in ["none", "full", "unknown", None]:
            modules["ext:yuvomi-bloomin8"] = level
            self.fetch(route, status=403)
        modules.clear()
        self.fetch(route, status=403)
        modules["ext:yuvomi-bloomin8"] = "read"
        self.assertFalse(self.login()["writable"])
        self.fetch(route, "PUT", KIDS, status=403)
        self.fetch(PREFIX+"/display", "POST", {"code": "ACDEFGHJKM"}, status=403)

    def test_write_csrf_and_revision(self):
        route = PREFIX+"/settings"
        self.login()
        self.assertEqual(self.yuvomi.calls[-1][1]["Cookie"], SESSION)
        for key, value, code in [
            ("Cookie", SESSION, 403), ("X-B8-CSRF", "old", 403),
            ("Cookie", self.headers["Cookie"].replace("fixture", "another"), 403),
            ("Origin", "https://foreign.example", 403), ("Content-Type", "text/plain", 415),
            ("If-Match", "", 428)
        ]:
            self.fetch(route, "PUT", KIDS, {**self.headers, key: value}, code)
        self.fetch(route, "PUT", {"theme": "x"*9000}, status=413)
        self.assertFalse(cfg.PATH.exists())
        saved, _ = self.fetch(route, "PUT", KIDS)
        self.assertTrue(saved["settings"]["showGame"])
        self.fetch(route, "PUT", {}, status=409)
        self.assertEqual(cfg.load(), saved["settings"])
        self.assertEqual(cfg.PATH.stat().st_mode & 0o777, 0o600)

    def test_preview_not_published(self):
        self.login()
        image, h = self.fetch(PREFIX+"/preview", "POST", KIDS)
        self.assertFalse(cfg.PATH.exists())
        self.assertEqual(Image.open(BytesIO(image)).size, (1600, 1200))
        self.assertTrue(json.loads(h["X-B8-Preview"])["solution"])
        self.assertEqual(yu.events_for_day(datetime.now())[0], EVENTS)
        calendar = next(h for p, h in self.yuvomi.calls if p == "/calendar")
        self.assertNotIn("Cookie", calendar)
        self.assertEqual(calendar["Authorization"], "Bearer test-token")
        self.assertFalse(any("screen" in path for path, _ in self.yuvomi.calls))
        self.fetch(PREFIX+"/preview", "POST", {**KIDS, "showTasks": True, "showPhoto": True}, status=422)

    def test_display_credentials_separate(self):
        self.login()
        route = PREFIX+"/display"
        self.fetch(PREFIX+"/settings", "PUT", {"mode": "photo"}, status=422)
        self.fetch(route, "POST", {"code": "abcdefghjk"}, status=400)
        reply, _ = self.fetch(route, "POST", {"code": "ACDEF-GHJKM"})
        self.assertEqual(reply, {"paired": True})
        self.assertEqual(yu.DISPLAY.stat().st_mode & 0o777, 0o600)
        img, _ = self.fetch(PREFIX+"/preview", "POST", {"mode": "photo"})
        self.assertGreater(Image.open(BytesIO(img)).getpixel((1, 1))[0], 240)
        for path, hdr in self.yuvomi.calls:
            if "screensaver" in path or "pair" in path:
                self.assertNotIn("Authorization", hdr)
                self.assertEqual(hdr.get("Cookie"), None if "pair" in path else "yuvomi.display="+DISPLAY)
        self.fetch(route, "DELETE")
        self.assertFalse(yu.paired())

    def test_yuvomi_sources(self):
        self.login()
        for key in ["showWeather", "showTasks", "showBirthdays", "showTimetable"]:
            _, h = self.fetch(PREFIX+"/preview", "POST", {key: True, "showClothing": True})
            self.assertEqual(json.loads(h["X-B8-Preview"])["warnings"], [])

    def test_queryless_image_ticket_and_status(self):
        cfg.save({"orientation": "portrait", "nightEnabled": False})
        with patch.object(server, "CLEAN_IMAGE_URL", True):
            pull, _ = self.fetch("/eink_pull?device_id=abc&pull_id=test&battery=84",
                                 headers={"X-Access-Token": server.TOKEN})
            url = urlsplit(pull["data"]["image_url"])
            self.assertTrue(url.path.endswith("_P.jpg"))
            self.assertFalse(url.query)
            cfg.save({"orientation": "landscape"})
            self.fetch("/images/dashboard_L.jpg", status=403)
            jpeg, _ = self.fetch(url.path)
            self.assertEqual(Image.open(BytesIO(jpeg)).size, (1200, 1600))
            server._images[url.path] = (0, cfg.load())
            self.fetch(url.path, status=403)
            self.assertEqual(self.login()["device"]["battery"], 84)


class Layout(unittest.TestCase):
    def test_game_is_solvable_daily(self):
        seen = set()
        for i in range(366):
            day = date(2026, 1, 1)+timedelta(days=i)
            for level in cfg.OPTIONS["gameLevel"]:
                plan = discovery.puzzle(day, level)
                self.assertEqual(plan, discovery.puzzle(day, level))
                kind = plan["target"][0]
                seen.add(kind)
                self.assertNotEqual(kind, discovery.puzzle(day+timedelta(days=1), level)["target"][0])
                self.assertEqual(plan["count"], sum(k == kind for k, _, _ in plan["positions"]))
                self.assertGreater(plan["count"], 0)
                cells = {(int(x*plan["cols"]), int(y*plan["rows"])) for _, x, y in plan["positions"]}
                self.assertEqual(len(cells), len(plan["positions"]))
        self.assertEqual(seen, set(discovery.PLURAL))
        self.assertEqual(len(seen), 16)

    def test_tomorrow_uses_only_spare_rows(self):
        now = datetime.now(server.TZ)
        s = cfg.validate({"showTomorrow": True, "calendarLimit": 3, "showAllDay": False})
        extra = {"tomorrow": [{"title": "All day", "all_day": True}]+EVENTS}
        self.assertEqual(board.agenda(EVENTS[:2], extra, now, s),
                         [(0, EVENTS[:2], 0), (1, EVENTS[:1], 4)])
        self.assertEqual(board.agenda(EVENTS, extra, now, s), [(0, EVENTS[:3], 2)])
        self.assertEqual(board.agenda([], extra, now, cfg.DEFAULTS), [(0, [], 0)])
        self.assertEqual(board.agenda([], extra, now, s)[1], (1, EVENTS[:3], 2))

    def test_solution_stays_local_to_preview(self):
        now = datetime(2026, 12, 22, 7, 45, tzinfo=server.TZ)
        expected = discovery.puzzle(now.date(), "normal")["count"]
        for orientation in cfg.OPTIONS["orientation"]:
            settings = {**KIDS, "orientation": orientation}
            hints = {}
            with_hints = board.render(now, EVENTS, settings=settings, preview=True, hints=hints)
            self.assertEqual(with_hints, board.render(now, EVENTS, settings=settings, preview=True))
            self.assertEqual(len(hints["solution"]), expected)
            self.assertTrue(all(0 < x < 100 and 0 < y < 100 for x, y in hints["solution"]))
            self.assertNotEqual(with_hints, board.render(now, EVENTS, preview=True,
                                                        settings={**settings, "gameAction": False}))

    def test_presets_and_orientation(self):
        now = datetime(2026, 12, 22, 8, 30, tzinfo=server.TZ)
        self.assertEqual(len(board.ALL_WORDS), 120)
        for orientation in cfg.OPTIONS["orientation"]:
            for opts in [KIDS, {"showLearning": True, "showBirthdays": True},
                         {"showPhoto": True}, {"calendarFontScale": "large"}]:
                s = cfg.validate({**opts, "orientation": orientation})
                (w, h), boxes = cfg.layout(s)
                for x, y, right, bottom in boxes.values():
                    self.assertTrue(0 < x < right < w and 0 < y < bottom < h)
                for preview in (True, False):
                    image = Image.open(BytesIO(board.render(now, EVENTS, settings=s, preview=preview)))
                    self.assertEqual(image.size, (w, h) if preview else (1200, 1600))
                    self.assertFalse(image.info.get("progressive"))
        monday = date(2026, 12, 21)
        weekly = cfg.validate({**KIDS, "learningInterval": "weekly"})
        self.assertEqual(board.daily_words(weekly, monday), board.daily_words(weekly, monday+timedelta(days=6)))

    def test_settings_limits(self):
        for data in [{"showGame": 1}, {"calendarLimit": True}, {"imageQuality": 96},
                     {"theme": "fake"}, {"unknown": 2}, {"routine": ["eat", "eat"]},
                     {"widgetOrder": ["calendar"]}, {"intervalMinutes": 0}, {"showCalendar": False},
                     {"note": "\ud800"}, {"nightStart": 6}, {"nightEnd": 25}, {"showNotes": True}]:
            with self.assertRaises(ValueError):
                cfg.validate(data)

    def test_legacy_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cfg, "PATH", Path(tmp)/"s.json"):
            cfg.PATH.write_text('{"showCalendar":true,"calendarLimit":3,"imageQuality":85}')
            self.assertEqual(cfg.load()["orientation"], "landscape")
            cfg.save(KIDS)
            cfg.save({"calendarFontScale": "large"})
            self.assertTrue(cfg.load()["showGame"])
            self.assertEqual(cfg.load()["calendarLimit"], 3)
            cfg.PATH.write_text("invalid")
            with self.assertRaises(OSError):
                cfg.save(KIDS)
            self.assertEqual(cfg.PATH.read_text(), "invalid")

    def test_timezone_and_dst(self):
        tz = ZoneInfo("Europe/Berlin")
        for day in [(3, 29), (10, 25)]:
            now = datetime(2026, *day, 0, 45, tzinfo=timezone.utc)
            target = server.next_wake(now, cfg.validate({"nightEnabled": False}))
            self.assertEqual(target-now, timedelta(minutes=30))
            self.assertEqual(server.next_wake(now).astimezone(tz).hour, 6)
        self.assertEqual(board.event_time({"start_datetime": "2026-12-22T07:15:00Z"},
                                          datetime.now(tz)), "08:15")
