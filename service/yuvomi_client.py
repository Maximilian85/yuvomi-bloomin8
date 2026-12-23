"""Small, fixed-path Yuvomi client. Session, calendar and display never share credentials."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from http.client import HTTPException
from http.cookies import SimpleCookie, CookieError
from io import BytesIO
import json
import os
import re
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

from PIL import Image, ImageOps

import dashboard_settings as settings

URL = os.getenv("YUVOMI_URL", "").rstrip("/").removesuffix("/api/v1")
API_TOKEN = os.getenv("YUVOMI_API_TOKEN", "")
POOL = ThreadPoolExecutor(max_workers=6)
_LOCK = threading.RLock()
_CACHE = {}
DISPLAY = settings.PATH.with_name("yuvomi-display")
PHOTO_ID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
CREDENTIAL = re.compile(r"yuvomi_display_[A-Za-z0-9_-]{32,100}")


class Unavailable(Exception):
    def __init__(self, status=502):
        self.status = status


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(path, headers, body=None, photo=False, timeout=4):
    if not URL:
        raise Unavailable(503)
    try:
        accept = "image/*" if photo else "application/json"
        data = json.dumps(body).encode() if body is not None else None
        req = Request(URL + "/api/v1" + path, data=data,
                      headers={"Accept": accept, "Content-Type": "application/json", **headers})
        with build_opener(ProxyHandler({}), NoRedirect()).open(req, timeout=timeout) as response:
            limit = (8 if photo else 4) * 1024 * 1024
            raw = response.read(limit+1)
            if len(raw) > limit:
                raise Unavailable()
            if photo:
                if response.headers.get_content_maintype() != "image":
                    raise Unavailable()
                return raw, response.headers
            content = json.loads(raw)
            if not isinstance(content, dict):
                raise Unavailable()
            return content, response.headers
    except HTTPError as exc:
        exc.close()
        raise Unavailable(exc.code) from None
    except (ValueError, RecursionError, HTTPException, OSError, URLError) as exc:
        raise Unavailable() from exc


def identity(session):
    reply, _ = request("/auth/me", {"Cookie": session})
    return reply


def paired():
    return DISPLAY.is_file()


def pair(code):
    """Use a dedicated display account. Never send the admin cookie on this call."""
    if not isinstance(code, str) or not re.fullmatch(r"[a-zA-Z0-9 -]{10,24}", code):
        raise ValueError("Kopplungscode prüfen.")
    code = code.replace(" ", "").replace("-", "").upper()
    if len(code) != 10:
        raise ValueError("Kopplungscode prüfen.")
    with _LOCK:
        result, headers = request("/displays/pair", {}, {"code": code, "label": "BLOOMIN8"})
        if result.get("data") != {"paired": True}:
            raise Unavailable()
        for header in headers.get_all("Set-Cookie", []):
            cookies = SimpleCookie()
            try:
                cookies.load(header)
            except CookieError:
                continue
            if "yuvomi.display" in cookies:
                token = cookies["yuvomi.display"].value
                if CREDENTIAL.fullmatch(token):
                    settings.write_private(DISPLAY, token)
                    _CACHE.pop("photo", None)
                    return
    raise Unavailable()


def forget():
    with _LOCK:
        DISPLAY.unlink(missing_ok=True)
        _CACHE.pop("photo", None)


def _photo(local, s):
    try:
        token = DISPLAY.read_text()
    except OSError as exc:
        raise Unavailable(401) from exc
    if not CREDENTIAL.fullmatch(token):
        raise Unavailable(401)
    headers = {"Cookie": "yuvomi.display=" + token}
    # Re-check Yuvomi's current display permission even when reusing an asset ID.
    day = local.date().isoformat()
    key = {"daily": day, "hourly": (day, local.hour),
           "every-pull": int(local.timestamp())//s["intervalMinutes"]//60}[s["photoInterval"]]
    with _LOCK:
        old_key, asset = _CACHE.get("photo", (None, None))
    if old_key != key:
        result, _ = request("/screensaver/photos", headers, timeout=3)
        data = result.get("data")
        if not isinstance(data, dict) or data.get("enabled") is not True:
            raise Unavailable(404)
        photos = data.get("photos")
        if not isinstance(photos, list):
            raise Unavailable()
        # The screensaver already randomizes this list and applies the configured album.
        asset = next((p["id"] for p in photos if isinstance(p, dict) and
                      PHOTO_ID.fullmatch(str(p.get("id")))), None)
        if not asset:
            raise Unavailable(404)
    try:
        raw, _ = request("/screensaver/photos/"+asset, headers, photo=True)
        with Image.open(BytesIO(raw), formats=("JPEG", "PNG", "WEBP")) as img:
            if img.width*img.height > 12000000:
                raise Unavailable()
            img.thumbnail((1800, 1800))
            image = ImageOps.exif_transpose(img).convert("RGB")
    except (OSError, ValueError, Image.DecompressionBombError, Unavailable) as exc:
        with _LOCK:
            _CACHE.pop("photo", None)
        if isinstance(exc, Unavailable):
            raise
        raise Unavailable() from exc
    with _LOCK:
        if not paired() or DISPLAY.read_text() != token:
            raise Unavailable(401)
        _CACHE["photo"] = (key, asset)
    return image


def _read(name, path, local):
    day = local.date().isoformat()
    with _LOCK:
        cached = _CACHE.get(name)
        if cached and cached[0] == day and cached[1] > time.monotonic():
            return cached[2:]
    try:
        if not API_TOKEN:
            raise Unavailable(503)
        result, _ = request(path, {"Authorization": "Bearer " + API_TOKEN})
        data = result.get("data")
        if name == "timetable" and isinstance(data, dict):
            data = data.get("entries")
        if name == "weather":
            if not isinstance(data, dict) or not isinstance(data.get("current"), dict):
                raise Unavailable(404)
        else:
            if not isinstance(data, list):
                raise Unavailable()
            data = [item for item in data if isinstance(item, dict)
                    and item.get("visibility", "all") == "all"]
        error = None
    except Unavailable as exc:
        data, error = [], message(exc.status)
    with _LOCK:
        _CACHE[name] = (day, time.monotonic() + (12 if error else 60), data, error)
    return data, error


def message(status):
    return {401: "Anmeldung prüfen", 403: "Leserecht fehlt", 404: "Keine Daten verfügbar",
            429: "Später erneut versuchen", 503: "Zugang fehlt"}.get(status, "Zurzeit nicht erreichbar")


def day_query(local):
    return "?" + urlencode({"from": local.date(), "to": local.date()})


def events_for_day(local):
    return _read("calendar", "/calendar"+day_query(local), local)


def extras(local, s):
    routes = {
        "weather": "/weather?lang=de", "birthdays": "/birthdays/upcoming?limit=3",
        "tasks": "/tasks?status=open&status=in_progress",
        "timetable": "/schedule/entries"+day_query(local),
    }
    jobs = {key: POOL.submit(_read, key, path, local)
            for key, path in routes.items() if s[settings.CARDS[key]]}
    if s["showCalendar"]:
        days = 2 if s["smartCalendar"] else int(s["showTomorrow"])
        for offset, key in enumerate(("tomorrow", "dayAfter")[:days], start=1):
            target = local + timedelta(days=offset)
            jobs[key] = POOL.submit(_read, key, "/calendar"+day_query(target), target)
    if s["showPhoto"] or s["mode"] != "dashboard":
        jobs["photo"] = POOL.submit(_photo, local, s)
    return jobs


def results(jobs):
    data, errors = {}, {}
    for key, future in jobs.items():
        try:
            result = future.result()
            if key == "photo":
                data[key] = result
            else:
                data[key], error = result
                if error:
                    errors[key] = error
        except Unavailable as exc:
            errors[key] = message(exc.status)
        except (OSError, TypeError, ValueError, SyntaxError):
            errors[key] = "Quelle prüfen"
    return data, errors
