"""Smoke-test the built container in CI. Only talks to loopback with synthetic credentials."""
from io import BytesIO
import json
import time
from urllib.error import URLError, HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from http.client import HTTPException

from PIL import Image

BASE = "http://127.0.0.1:8088"


def get(path, auth=True):
    headers = {"X-Access-Token": "dummy-long-enough-for-this-test"} if auth else {}
    return urlopen(Request(BASE+path, headers=headers), timeout=3)


def check():
    for attempt in range(20):
        try:
            with get("/health", False) as response:
                assert json.load(response) == {"ok": True}
            break
        except (URLError, OSError, HTTPException):
            if attempt == 19:
                raise
            time.sleep(.5)
    for path in ["/api/extensions/yuvomi-bloomin8/settings", "/eink_pull"]:
        try:
            get(path, False)
        except HTTPError as exc:
            assert exc.code == 401, exc.code
            exc.close()
        else:
            raise AssertionError("Anonymous access to "+path)
    with get("/eink_pull?device_id=ci&pull_id=check&battery=99") as response:
        payload = json.load(response)
    assert payload["type"] == "SHOW"
    link = urlsplit(payload["data"]["image_url"])
    assert link.path.endswith("_L.jpg") and link.query == ""
    with get(link.path, False) as response:
        data = response.read()
        assert len(data) == int(response.headers["Content-Length"])
        assert "Transfer-Encoding" not in response.headers
    picture = Image.open(BytesIO(data))
    picture.load()
    assert picture.size == (1200, 1600) and picture.format == "JPEG"
    assert not picture.info.get("progressive")
    with get("/eink_signal?pull_id=check&success=1") as response:
        assert json.load(response)["status"] == 200
    print("Docker health, authentication, query-free frame pull, JPEG and feedback passed")


if __name__ == "__main__":
    check()
