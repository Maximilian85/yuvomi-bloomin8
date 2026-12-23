"""Regression cases for actual household layouts with synthetic calendar data."""
from datetime import date, datetime, timedelta
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from PIL import Image, ImageStat

from test_release import KIDS, EVENTS, board, cfg, discovery, server, yu
import pictograms


class Calendar(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 22, 17, 59, tzinfo=server.TZ)
        self.s = cfg.validate(KIDS)

    def test_existing_kids_upgrade_and_opt_out(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cfg, "PATH", Path(tmp)/"s.json"):
            cfg.PATH.write_text(json.dumps({**KIDS, "showTomorrow": False, "calendarLimit": 4}))
            self.assertTrue(cfg.load()["smartCalendar"])
            cfg.save({"smartCalendar": False})
            self.assertFalse(cfg.load()["smartCalendar"])
            self.assertEqual(cfg.load()["calendarLimit"], 4)
            self.assertEqual(yu.extras(self.now, cfg.load()), {})
            self.assertFalse(cfg.validate({"template": "minimal"})["smartCalendar"])
            for key in ["smartCalendar", "whiteBackground", "gameYesterday", "gameOccasions"]:
                with self.assertRaises(ValueError):
                    cfg.validate({key: 1})

    def test_future_days_year_boundary_privacy_and_cache(self):
        now = datetime(2026, 12, 31, 23, 59, tzinfo=server.TZ)
        calls = []

        def response(path, headers):
            calls.append(path)
            return {"data": [{"title": "Gemeinsam"}, {"title": "Privat", "visibility": "private"}]}, {}

        with patch.object(yu, "API_TOKEN", "test"), patch.object(yu, "_CACHE", {}), patch.object(yu, "request", response):
            for _ in range(2):
                data, errors = yu.results(yu.extras(now, self.s))
                self.assertEqual(data, {k: [{"title": "Gemeinsam"}] for k in ("tomorrow", "dayAfter")})
                self.assertFalse(errors)
            self.assertEqual(len(calls), 2)
            for path, dt in zip(sorted(calls), ("2027-01-01", "2027-01-02")):
                self.assertEqual(urlsplit(path).path, "/calendar")
                self.assertEqual(parse_qs(urlsplit(path).query), {"from": [dt], "to": [dt]})
            self.assertEqual(yu.extras(now, {**self.s, "showCalendar": False}), {})

    def test_three_dates_no_duplicate_but_recurrence_visible(self):
        span = {"id": 17, "all_day": True, "start_datetime": "2026-12-22", "title": "Ferien"}
        weekly = {"id": 7, "recurrence_id": "2026-12-22", "title": "Probe"}
        repeat = {**weekly, "recurrence_id": "2026-12-23"}
        extra = {"tomorrow": [span, repeat], "dayAfter": [span, EVENTS[0]]}
        self.assertEqual(board.agenda([span, weekly], extra, self.now, self.s),
                         [(0, [span, weekly], 0), (1, [repeat], 0), (2, [EVENTS[0]], 0)])
        self.assertEqual(board.agenda([], {"tomorrow": [], "dayAfter": []}, self.now, self.s),
                         [(0, [], 0), (1, [], 0), (2, [], 0)])
        # A failed request must not be interpreted as a free day.
        failed = board.render(self.now, [], settings=self.s, extras={"tomorrow": []},
                              errors={"tomorrow": "Zugang fehlt"}, preview=True)
        self.assertEqual(failed, board.render(self.now, [], settings=self.s, preview=True))
        self.assertNotEqual(failed, board.render(self.now, [], settings=self.s, extras={"tomorrow": []}, preview=True))

    def test_evening_promotes_tomorrow_but_keeps_live_and_upcoming_events(self):
        active = {**EVENTS[3], "end_datetime": "2026-12-22T18:45:00+01:00"}
        today = [EVENTS[0], active, EVENTS[4]]
        tomorrow = {"tomorrow": [{"title": "Morgen früh"}], "dayAfter": [{"title": "Übermorgen"}]}
        s = {**self.s, "calendarLimit": 3}
        self.assertEqual(board.agenda(today, tomorrow, self.now, s), [(0, today, 0)])
        evening = self.now.replace(hour=18, minute=0)
        self.assertEqual(board.agenda(today, tomorrow, evening, s),
                         [(1, tomorrow["tomorrow"], 0), (0, today[1:], 1)])
        self.assertEqual(board.agenda(today, tomorrow, evening, {**s, "calendarLimit": 1}),
                         [(0, [active], 2)])

    def test_dynamic_heights_respect_the_original_order(self):
        for orientation in cfg.OPTIONS["orientation"]:
            s = cfg.validate({**KIDS, "orientation": orientation})
            (w, h), full = cfg.layout(s, 5)
            _, sparse = cfg.layout(s, 2)
            self.assertLess(sparse["calendar"][3], full["calendar"][3])
            for count in range(6):
                _, boxes = cfg.layout(s, count)
                self.assertEqual(list(full), list(boxes))
                for key, (x, y, r, b) in boxes.items():
                    self.assertEqual(full[key][0], x)
                    self.assertTrue(0 < x < r < w and 0 < y < b < h)
                    for other, (l, t, right, bottom) in boxes.items():
                        if other != key:
                            self.assertTrue(r <= l or right <= x or b <= t or bottom <= y)

    def test_white_page_and_routine(self):
        for white in (True, False):
            s = {**self.s, "whiteBackground": white}
            _, boxes = cfg.layout(s, 5)
            x, y, r, b = boxes["routine"]
            img = Image.open(BytesIO(board.render(self.now, EVENTS, settings=s, preview=True)))
            for xy in ((5, 5), (x+20, y+65)):
                self.assertEqual(min(img.getpixel(xy)) > 250, white)


class Game(unittest.TestCase):
    def test_wide_field_nonoverlap_and_stable_counts(self):
        scenes = set()
        for i in range(366):
            day = date(2026, 1, 1)+timedelta(days=i)
            for level in cfg.OPTIONS["gameLevel"]:
                reference = discovery.puzzle(day, level)
                for plan in [reference, discovery.puzzle(day, level, wide=True)]:
                    scenes.add(plan["scene"])
                    for key in ("target", "count", "scene"):
                        self.assertEqual(reference[key], plan[key])
                    cols, rows = plan["cols"], plan["rows"]
                    for j, (_, x, y) in enumerate(plan["positions"]):
                        self.assertGreaterEqual(min(x*cols, (1-x)*cols, y*rows, (1-y)*rows), .42)
                        for _, a, b in plan["positions"][j+1:]:
                            self.assertGreaterEqual(max(abs(x-a)*cols, abs(y-b)*rows), .84)
        self.assertEqual(scenes, set(range(8)))

    def test_every_scene_renders_bright_in_grayscale(self):
        plan = discovery.puzzle(date(2026, 12, 23), "normal")
        for index in range(len(discovery.SCENES)):
            img = discovery.field({**plan, "scene": index}, 714, 515)
            self.assertGreater(ImageStat.Stat(img.convert("L")).mean[0], 165)

    def test_all_routine_pictures_have_dark_edges(self):
        self.assertEqual(set(cfg.STEPS), set(board.STEPS))
        for step in (*cfg.STEPS, "christmas", "birthday", "easter"):
            sprite = pictograms.sprite(step)
            self.assertGreater(min(sprite.size), 70)
            grey = sprite.convert("L")
            hist = grey.histogram(sprite.getchannel("A"))
            self.assertGreater(sum(hist[:66]), sum(hist)*.12, step)
            self.assertGreater(sum(hist[110:]), sum(hist)*.12, step)

    def test_seasonal_and_birthday(self):
        for day in (date(2026, 4, 5), date(2027, 3, 29), date(2028, 4, 16)):
            self.assertEqual(discovery.occasion(day, False)[0], "easter")
        self.assertIsNone(discovery.occasion(date(2026, 4, 7), False))
        self.assertEqual(discovery.occasion(date(2026, 12, 24), False)[0], "christmas")
        self.assertEqual(discovery.occasion(date(2026, 12, 25), True)[0], "birthday")
        now = datetime(2026, 5, 30, 7, 30, tzinfo=server.TZ)
        event = {"title": "Fest", "all_day": True}
        def render(data, **options):
            return board.render(now, [data], settings={**KIDS, **options}, preview=True)
        birthday = {**event, "birthday_name": "Test"}
        self.assertNotEqual(render(event), render(birthday))
        self.assertEqual(render(event), render(birthday, gameOccasions=False))
        self.assertEqual(render(event, showAllDay=False), render(birthday, showAllDay=False))

    def test_yesterday_follows_device_not_studio_and_rolls_over(self):
        now = datetime(2026, 12, 23, 12, tzinfo=server.TZ)
        with tempfile.TemporaryDirectory() as tmp, patch.object(cfg, "PATH", Path(tmp)/"s.json"):
            s = cfg.validate({**KIDS, "gameLevel": "easy", "showCalendar": False})
            server.render_image(now, s, preview=True)
            self.assertFalse(list(Path(tmp).iterdir()))
            server.render_image(now, s)
            next_day = now+timedelta(days=1)
            hard = {**s, "gameLevel": "hard"}
            preview = server.render_image(next_day, hard, preview=True)
            self.assertEqual(cfg.recent_game(next_day.date()), "easy")
            self.assertEqual(preview, board.render(next_day, settings=hard, preview=True,
                                                    battery=server.status()["battery"], previous_level="easy"))
            self.assertNotEqual(preview, server.render_image(next_day, {**hard, "gameYesterday": False}, preview=True))
            server.render_image(next_day, hard)
            server.render_image(now+timedelta(days=2), hard)
            saved = json.loads((Path(tmp)/"game-days.json").read_text())
            self.assertEqual(saved, {"2026-12-24": "hard", "2026-12-25": "hard"})
            previous = discovery.puzzle(now.date(), "normal")
            self.assertEqual((previous["target"][0], previous["count"]), ("flower", 3))
