"""Single-frame BLOOMIN8 schedule pull service and Yuvomi studio."""
from datetime import datetime, timedelta, timezone
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
import secrets
import threading
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

import dashboard_settings
import session_api
import yuvomi_client
from yuvomi_client import events_for_day
from daily_dashboard import full_photo, render as render_daily_dashboard

ADMIN_TOKEN = os.getenv("EINK_SETTINGS_TOKEN", "")
TOKEN = os.getenv("EINK_PULL_TOKEN", "")
DEVICE_ID = os.getenv("EINK_DEVICE_ID", "")
PUBLIC_URL = os.getenv("EINK_PUBLIC_URL", "").rstrip("/")
CLEAN_IMAGE_URL = os.getenv("EINK_CLEAN_IMAGE_URL", "false").lower() in ("1", "true", "yes")
TZ = ZoneInfo(os.getenv("TZ", "Europe/Berlin"))
_lock = threading.RLock()
_renders = threading.BoundedSemaphore(3)
_feedback = {}
_images = {}
_status = {"battery": None, "lastPull": None, "nextWake": None, "lastSignal": None,
           "success": None, "action": None, "warnings": []}


def iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def status():
    with _lock:
        return {**_status, "timezone": TZ.key}


def sleeping(dt, config=None):
    s = config or dashboard_settings.load()
    start, end = s["nightStart"], s["nightEnd"]
    if not s["nightEnabled"] or start == end:
        return False
    hour = dt.astimezone(TZ).hour
    return (hour >= start or hour < end) if start > end else start <= hour < end


def next_wake(now, config=None):
    s = config or dashboard_settings.load()
    # Absolute intervals survive both DST transitions. Test quiet hours in local time.
    candidate = now.astimezone(timezone.utc) + timedelta(minutes=s["intervalMinutes"])
    for _ in range(24 * 60 + 1):
        if not sleeping(candidate, s):
            return candidate
        candidate += timedelta(minutes=1)
    raise RuntimeError("No valid wake time found")


def render_image(now=None, config=None, preview=False, hints=None):
    if not _renders.acquire(timeout=2):
        raise session_api.Refusal(503, "Renderer ist beschäftigt. Bitte erneut versuchen.")
    try:
        local = (now or datetime.now(timezone.utc)).astimezone(TZ)
        s = config or dashboard_settings.load()
        jobs = yuvomi_client.extras(local, s)
        events, error = events_for_day(local) if s["showCalendar"] else ([], None)
        data, errors = yuvomi_client.results(jobs)
        warnings = list(errors)
        if error:
            warnings.append("calendar")
        if hints is not None:
            hints["warnings"] = warnings
        if not preview:
            with _lock:
                _status["warnings"] = warnings
        game_visible = s["showGame"] and not ("photo" in data and full_photo(local, s))
        previous = dashboard_settings.recent_game(local.date()) if game_visible and s["gameYesterday"] else None
        image = render_daily_dashboard(local, events, error, s, extras=data, errors=errors,
                                       battery=status()["battery"], preview=preview, hints=hints,
                                       previous_level=previous)
        if game_visible and not preview:
            dashboard_settings.recent_game(local.date(), s["gameLevel"])
        return image
    finally:
        _renders.release()


def signature(exp, path=""):
    return hmac.digest(TOKEN.encode(), f"{exp}:{path}".encode(), "sha256").hex()


def image_url(now, config=None):
    s = config or dashboard_settings.load()
    suffix = "L" if s["orientation"] == "landscape" else "P"
    # Firmware caches basenames. Also use a short-lived, unpredictable ticket in
    # query-free mode. Pin the settings until download so rotation matches the name.
    path = f"/images/dashboard_{now:%Y%m%d_%H%M%S}_{secrets.token_hex(10)}_{suffix}.jpg"
    exp = int(now.timestamp()) + 900
    with _lock:
        for name, (until, _) in list(_images.items()):
            if until < now.timestamp() or len(_images) >= 48:
                del _images[name]
        _images[path] = (exp, s)
    if CLEAN_IMAGE_URL:
        return PUBLIC_URL + path
    return f"{PUBLIC_URL}{path}?exp={exp}&sig={signature(exp, path)}"


def valid_image_link(params, now, path=None):
    try:
        exp = int(params.get("exp", [""])[0])
        sig = params.get("sig", [""])[0].encode()
        with _lock:
            matches = [path] if path else list(_images)
            return any(p in _images and _images[p][0] == exp and
                       int(now.timestamp()) <= exp <= int(now.timestamp())+900 and
                       hmac.compare_digest(sig, signature(exp, p).encode()) for p in matches)
    except (ValueError, TypeError, IndexError):
        return False


def matches(a, b):
    return bool(b) and hmac.compare_digest(a.encode(), b.encode())


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 12

    def log_request(self, *args, **kwargs):
        # The default request line contains device IDs, image tickets and signatures.
        pass

    def send_bytes(self, status_code, data, content_type, headers=None):
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def json(self, code, obj, headers=None):
        self.send_bytes(code, json.dumps(obj).encode(), "application/json", headers)

    def dispatch(self):
        self.close_connection = True
        try:
            self.route()
        except session_api.Refusal as exc:
            self.json(exc.status, {"error": exc.message})
        except dashboard_settings.Conflict:
            self.json(409, {"error": "Inzwischen geändert. Entwurf sichern und neu laden."})
        except ValueError as exc:
            # Only validation messages are exposed to the authenticated editor.
            msg = str(exc) if self.path.startswith(session_api.PREFIX+"/") else "Invalid request"
            self.json(422, {"error": msg})
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            return
        except OSError:
            self.json(503, {"error": "Speicher und Einstellungen im Datenvolume prüfen."})

    def route(self):
        parsed = urlsplit(self.path)
        path = parsed.path
        if path.startswith(session_api.PREFIX+"/"):
            return session_api.handle(self, path, status, render_image)
        if path == "/dashboard-settings" and self.command in ("GET", "PUT"):
            if len(ADMIN_TOKEN) < 24 or not matches(self.headers.get("X-Settings-Token", ""), ADMIN_TOKEN):
                return self.json(401, {"error": "Unauthorized"})
            if self.command == "PUT":
                return self.json(200, dashboard_settings.save(session_api.body(self, strict=False)))
            return self.json(200, dashboard_settings.load())
        if self.command not in ("GET", "HEAD"):
            return self.json(404, {"error": "Not found"})
        if path == "/health":
            dashboard_settings.load()
            return self.json(200, {"ok": True})

        params = parse_qs(parsed.query, max_num_fields=40)
        now = datetime.now(timezone.utc)
        if path.startswith("/images/"):
            with _lock:
                until, snapshot = _images.get(path, (0, None))
            if until < now.timestamp() or (not CLEAN_IMAGE_URL and not valid_image_link(params, now, path)):
                return self.json(403, {"error": "Invalid or expired image link"})
            jpeg = render_image(now, snapshot)
            self.log_message("image delivered bytes=%d", len(jpeg))
            return self.send_bytes(200, jpeg, "image/jpeg")
        if not matches(self.headers.get("X-Access-Token", ""), TOKEN):
            return self.json(401, {"error": "Unauthorized"})
        if path == "/diagnostics":
            return self.json(200, {"ready": True, **status(),
                                  "yuvomi_configured": bool(yuvomi_client.URL and yuvomi_client.API_TOKEN),
                                  "public_url_configured": bool(PUBLIC_URL), "night_pause": sleeping(now),
                                  "next_wake": iso(next_wake(now))})
        if self.command != "GET":
            return self.json(405, {"error": "GET required"})
        pull = params.get("pull_id", [""])[0]
        device = params.get("device_id", [""])[0]
        if path == "/eink_signal":
            if DEVICE_ID and device and not matches(device, DEVICE_ID):
                return self.json(403, {"error": "Unknown device"})
            success = params.get("success", [""])[0] == "1"
            with _lock:
                known = _feedback.pop(pull, None) is not None
                if known:
                    _status.update(lastSignal=iso(now), success=success)
            self.log_message("signal success=%d known=%s", success, known)
            return self.json(200, {"status": 200, "message": "Feedback recorded"})
        if path != "/eink_pull":
            return self.json(404, {"error": "Not found"})
        s = dashboard_settings.load()
        wake = iso(next_wake(now, s))
        data = {"next_cron_time": wake}
        if not device or not pull or max(len(pull), len(device)) > 160:
            return self.json(200, {"status": 400, "message": "Missing device_id or pull_id", "data": data})
        if DEVICE_ID and not matches(device, DEVICE_ID):
            return self.json(200, {"status": 403, "message": "Unknown device", "data": data})
        battery = params.get("battery", [""])[0]
        pause = sleeping(now, s)
        with _lock:
            for key, timestamp in list(_feedback.items()):
                if now-timestamp > timedelta(hours=2) or len(_feedback) >= 100:
                    del _feedback[key]
            if not pause:
                _feedback[pull] = now
            if re.fullmatch(r"[0-9]{1,3}", battery) and int(battery) <= 100:
                _status["battery"] = int(battery)
            _status.update(lastPull=iso(now), nextWake=wake, action="PAUSE" if pause else "SHOW")
        self.log_message("pull action=%s next=%s", "PAUSE" if pause else "SHOW", wake)
        if pause:
            return self.json(200, {"status": 204, "message": "Night pause", "data": data})
        data["image_url"] = image_url(now, s)
        return self.json(200, {"status": 200, "type": "SHOW",
                               "message": "Image retrieved successfully", "data": data})

    do_GET = do_HEAD = do_PUT = do_POST = do_DELETE = dispatch


if __name__ == "__main__":
    if len(TOKEN) < 24 or not PUBLIC_URL.startswith(("http://", "https://")):
        raise SystemExit("Set EINK_PULL_TOKEN (>=24 chars) and EINK_PUBLIC_URL")
    ThreadingHTTPServer(("0.0.0.0", 8088), Handler).serve_forever()
