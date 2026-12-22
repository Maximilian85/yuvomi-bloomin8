"""Household extension. Only these three paths belong in the public Caddy site."""
import hmac
import json
import os
import re
import secrets
from urllib.parse import urlsplit

import dashboard_settings as settings
import yuvomi_client as yu

PREFIX = "/api/extensions/yuvomi-bloomin8"
ORIGIN = os.getenv("EINK_UI_ORIGIN", "").rstrip("/")
KEY = secrets.token_bytes(32)
COOKIE = "__Secure-b8_csrf"


class Refusal(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


def valid_origin(origin):
    try:
        p = urlsplit(origin)
        return bool(p.scheme == "https" and p.hostname and not p.username and not p.password
                    and (p.port is None or p.port > 0) and origin == "https://" + p.netloc
                    and not re.search(r"[\s\\@]", p.netloc))
    except ValueError:
        return False


def cookie(headers, key):
    values = []
    for line in headers.get_all("Cookie", []):
        for part in line.split(";"):
            name, _, value = part.strip().partition("=")
            if name == key:
                values.append(value)
    if len(values) == 1 and re.fullmatch(r"[a-zA-Z0-9._~%+/=:-]{1,2048}", values[0]):
        return values[0]
    return None


def authorize(handler):
    if not valid_origin(ORIGIN):
        raise Refusal(503, "EINK_UI_ORIGIN als HTTPS-Adresse im Relay setzen.")
    origins = handler.headers.get_all("Origin", [])
    if (origins or handler.command != "GET") and origins != [ORIGIN]:
        raise Refusal(403, "Herkunft nicht erlaubt.")
    name = "yuvomi.sid"
    value = cookie(handler.headers, name)
    if not value:
        name = "oikos.sid"
        value = cookie(handler.headers, name)
    if not value or cookie(handler.headers, "yuvomi.display"):
        raise Refusal(401, "Bitte als Administrator in Yuvomi anmelden.")
    session = name+"="+value
    try:
        identity = yu.identity(session)
    except yu.Unavailable as exc:
        if exc.status in (401, 403):
            raise Refusal(401, "Bitte erneut in Yuvomi anmelden.") from None
        raise Refusal(503, "Yuvomi-Sitzung konnte nicht geprüft werden.") from None
    user = identity.get("user")
    rights = identity.get("permissions")
    modules = rights.get("modules") if isinstance(rights, dict) else None
    access = modules.get("ext:yuvomi-bloomin8") if isinstance(modules, dict) else None
    if (not isinstance(user, dict) or user.get("role") != "admin" or not user.get("id")
            or access not in ("read", "write") or rights.get("admin") is not True):
        raise Refusal(403, "Adminrechte und ein aktives BLOOMIN8-Modul sind erforderlich.")
    # Session-bound double submit. Independent tabs share the same token until restart.
    token = hmac.digest(KEY, session.encode(), "sha256").hex()
    if handler.command != "GET":
        header = handler.headers.get_all("X-B8-CSRF", [])
        if (len(header) != 1 or not hmac.compare_digest(token.encode(), header[0].encode())
                or not hmac.compare_digest(token, cookie(handler.headers, COOKIE) or "")):
            raise Refusal(403, "Sitzung hat sich geändert. Bitte neu laden.")
    return access == "write", token


def body(handler, strict=True):
    if strict and handler.headers.get_content_type() != "application/json":
        raise Refusal(415, "JSON erwartet.")
    lengths = handler.headers.get_all("Content-Length", [])
    if (handler.headers.get("Transfer-Encoding") is not None or len(lengths) != 1
            or not re.fullmatch(r"[0-9]{1,6}", lengths[0])):
        raise Refusal(400, "Ungültige Länge.")
    size = int(lengths[0])
    if not 0 < size <= 8192:
        raise Refusal(413, "Eingabe zu lang.")
    try:
        data = json.loads(handler.rfile.read(size).decode("utf-8"))
    except (ValueError, RecursionError):
        raise Refusal(400, "Ungültiges JSON.") from None
    if not isinstance(data, dict):
        raise Refusal(400, "JSON-Objekt erwartet.")
    return data


def handle(handler, path, status, render):
    route = path[len(PREFIX):]
    if (handler.command, route) not in {
        ("GET", "/settings"), ("PUT", "/settings"), ("GET", "/preview"),
        ("POST", "/preview"), ("POST", "/display"), ("DELETE", "/display")
    }:
        raise Refusal(404, "Unbekannte Route.")
    writable, csrf = authorize(handler)
    if route == "/preview":
        config = settings.load() if handler.command == "GET" else settings.validate(body(handler))
        hints = {}
        image = render(config=config, preview=True, hints=hints)
        return handler.send_bytes(200, image, "image/jpeg", {"X-B8-Preview": json.dumps(hints)})
    if handler.command == "GET":
        current = settings.load()
        return handler.json(200, {"settings": current, "revision": settings.revision(current),
                                "writable": writable, "csrf": csrf, "device": status(),
                                "paired": yu.paired()},
                            {"Set-Cookie": f"{COOKIE}={csrf}; Path={PREFIX}/; Secure; HttpOnly; SameSite=Strict"})
    if not writable:
        raise Refusal(403, "Nur Leserechte.")
    if route == "/display":
        if handler.command == "DELETE":
            yu.forget()
        else:
            data = body(handler)
            if set(data) != {"code"}:
                raise Refusal(400, "Kopplungscode fehlt.")
            try:
                yu.pair(data["code"])
            except yu.Unavailable as exc:
                if exc.status == 400:
                    raise Refusal(400, "Code abgelaufen oder ungültig.") from None
                raise Refusal(502, "Display-Kopplung in Yuvomi prüfen.") from None
        return handler.json(200, {"paired": yu.paired()})
    current = settings.validate(body(handler))
    if (current["showPhoto"] or current["mode"] != "dashboard") and not yu.paired():
        raise Refusal(422, "Zuerst ein Yuvomi-Display für Fotos koppeln.")
    expected = handler.headers.get("If-Match", "")
    if not re.fullmatch(r'"[0-9a-f]{64}"', expected):
        raise Refusal(428, "Bitte zuerst die aktuelle Konfiguration laden.")
    saved = settings.save(current, expected[1:-1])
    return handler.json(200, {"settings": saved, "revision": settings.revision(saved)})
