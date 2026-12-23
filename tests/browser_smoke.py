"""Optional: run with Python Playwright and local Chromium. Never contacts a real household."""
from pathlib import Path
import os
import sys
import tempfile
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from test_release import System, ORIGIN, SESSION, PREFIX, cfg, server

MODULE = Path(__file__).resolve().parents[1]/"modules"/"yuvomi-bloomin8"


def run(t, browser, directory):
    page = browser.new_page(viewport={"width": 1312, "height": 990})
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.context.add_cookies([{"name": "yuvomi.sid", "value": SESSION.split("=")[1], "url": ORIGIN}])
    offline = False

    def serve(route):
        req = route.request
        path = urlsplit(req.url).path
        if path.startswith(PREFIX):
            if offline:
                return route.fulfill(status=404, body="Not Found")
            res = route.fetch(url=f"http://127.0.0.1:{t.relay.server_port}"+path,
                              headers=req.all_headers())
            return route.fulfill(response=res)
        if path == "/":
            return route.fulfill(content_type="text/html", body="""<!doctype html>
                <html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
                <link rel="stylesheet" href="/style.css">
                <style>body{font:16px Arial; background:#fafafa; padding:16px;color:#234}
                h1{font-size:20px;margin-top:0}body[data-theme=dark]{background:#161b1c;color:white}</style>
                <main></main><script type=module>
                import {render} from './index.js';
                const ct=new AbortController();
                window.leave=()=>ct.abort();
                render(document.querySelector('main'),{user:{id:123},signal:ct.signal});
                </script></html>""")
        if path == "/sheet":
            return route.fulfill(content_type="text/html", body="""<html><meta charset="utf-8"><main></main>
                <script type=module>
                import {render} from './settings.js';
                render(document.querySelector('main'),{section:'household',user:{id:123}});
                </script></html>""")
        file = MODULE/path.removeprefix("/")
        if file.parent == MODULE and file.is_file():
            return route.fulfill(path=file)
        return route.fulfill(status=404)

    page.route("**/*", serve)
    page.on("console", lambda m: print(m.text) if m.type == "error" else None)
    page.goto(ORIGIN)
    expect(page.locator(".b8-frame img")).to_be_visible()
    page.locator(".b8-preset").nth(1).click()
    page.locator("[name=whiteBackground]").check()
    expect(page.locator(".b8-primary")).to_be_enabled()
    page.screenshot(path=directory/"studio.jpg", quality=94)
    page.get_by_text("Lösung zeigen", exact=True).click()
    assert page.locator(".b8-frame .b8-marker").count() >= 1
    page.get_by_text("Für Rahmen speichern", exact=True).click()
    expect(page.locator(".b8-message")).to_contain_text("Gespeichert")
    assert cfg.load()["showGame"] and cfg.load()["whiteBackground"] and cfg.load()["smartCalendar"]
    page.reload()
    expect(page.locator(".b8-frame img")).to_be_visible()
    assert page.locator(".b8-preset").nth(1).get_attribute("aria-pressed") == "true"
    page.get_by_text("Inhalte", exact=True).click()
    expect(page.locator("[name=smartCalendar]")).to_be_checked()
    page.locator("[name=smartCalendar]").click()
    expect(page.locator("[name=showTomorrow]")).to_be_visible()
    page.locator("[name=smartCalendar]").click()
    expect(page.locator("[name=showTomorrow]")).not_to_be_attached()
    page.locator("[name=showNotes]").click()
    page.locator("[name=note]").fill("Bitte an den Turnbeutel denken")
    expect(page.locator(".b8-primary")).to_be_enabled()
    page.get_by_text("Änderungen verwerfen", exact=True).click()
    expect(page.locator("[name=showNotes]")).not_to_be_checked()
    page.get_by_text("Kinder", exact=True).click()
    page.locator("[name=gameOccasions]").uncheck()
    page.locator("[name=gameYesterday]").uncheck()
    page.locator("[name=gameLevel]").select_option("hard")
    expect(page.locator(".b8-primary")).to_be_enabled()
    page.get_by_text("Layout", exact=True).click()
    page.locator("[name=orientation]").select_option("portrait")
    expect(page.locator(".b8-primary")).to_be_enabled()
    assert page.locator(".b8-frame img").evaluate("img=>img.naturalWidth") == 1200
    page.get_by_text("Rahmen", exact=True).click()
    page.evaluate("document.body.dataset.theme='dark'")
    page.locator("[name=intervalMinutes]").fill("60")
    expect(page.locator(".b8-primary")).to_be_enabled()
    page.screenshot(path=directory/"dark.jpg", quality=90)
    for width in [820, 390, 345]:
        page.set_viewport_size({"width":width, "height":870})
        for tab in ["Layout", "Inhalte", "Kinder", "Rahmen"]:
            page.locator(".b8-tab", has_text=tab).click()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (tab, width)
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=directory/"mobile.jpg", full_page=True, quality=90)
    page.get_by_label("Große Vorschau").click()
    expect(page.locator(".b8-zoom")).to_be_visible()
    page.keyboard.press("Escape")
    page.evaluate("window.leave()")
    page.goto(ORIGIN+"/sheet")
    expect(page.locator(".b8-frame img")).to_be_visible()
    offline = True
    page.reload()
    expect(page.locator(".b8-sketch")).to_be_visible()
    expect(page.locator(".b8-primary")).to_be_disabled()
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        case = System()
        case.setUpClass()
        case.setUp()
        try:
            server._status.update(battery=89)
            browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
            run(case, browser, Path(sys.argv[1] if len(sys.argv)>1 else tmp))
            print("Studio smoke test passed")
        finally:
            case.doCleanups()
            case.tearDownClass()
