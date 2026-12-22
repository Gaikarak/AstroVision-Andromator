import json

import pytest
import screen_parser as sp
from PIL import Image
from stats_tracker import StatsTracker


class FakeResponse:
    def __init__(self, payload):
        self._b = json.dumps(payload).encode()

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def screenshot(tmp_path):
    p = tmp_path / "s.png"
    Image.new("RGBA", (2160, 3000), "white").save(p)
    return str(p)


@pytest.fixture
def parser(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    return sp.ScreenParser("key", StatsTracker())


def serve(monkeypatch, *responses):
    """Make urlopen return the given payloads (or raise the given exceptions) in order; record the requests."""
    seen, queue = [], list(responses)

    def fake_urlopen(req, timeout=None):
        seen.append(req)
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return FakeResponse(item)

    monkeypatch.setattr(sp.urllib.request, "urlopen", fake_urlopen)
    return seen


def test_image_is_resized_to_1080_wide_jpeg(parser, screenshot):
    import base64
    import io

    img = Image.open(io.BytesIO(base64.b64decode(parser._optimize_image(screenshot))))
    assert img.format == "JPEG" and img.mode == "RGB" and img.width == 1080 and img.height == 1500


def test_locate_returns_normalised_point_and_sends_auth(parser, screenshot, monkeypatch):
    seen = serve(monkeypatch, {"point": [0.25, 0.5]})
    assert parser.locate(screenshot, "search icon") == {"x": 0.25, "y": 0.5}
    assert seen[0].full_url.endswith("/v1/point") and seen[0].get_header("Authorization") == "Bearer key"
    assert json.loads(seen[0].data)["object"] == "search icon"
    assert parser.stats.moondream_point_calls == 1 and parser.stats.moondream_detections == 1


def test_locate_retries_then_succeeds_and_gives_up_after_three(parser, screenshot, monkeypatch):
    serve(monkeypatch, OSError("boom"), {"point": [0.1, 0.2]})
    assert parser.locate(screenshot, "x") == {"x": 0.1, "y": 0.2}
    seen = serve(monkeypatch, OSError("a"), OSError("b"), OSError("c"))
    assert parser.locate(screenshot, "x") is None and len(seen) == 3


def test_locate_returns_none_for_missing_or_malformed_point(parser, screenshot, monkeypatch):
    serve(monkeypatch, {"point": None})
    assert parser.locate(screenshot, "x") is None
    serve(monkeypatch, {"point": [0.1]})
    assert parser.locate(screenshot, "x") is None


def test_navigation_suggestion_accepts_only_known_actions(parser, screenshot, monkeypatch):
    serve(monkeypatch, {"answer": " Scroll Down "})
    assert parser.get_navigation_suggestion(screenshot, "settings") == "scroll down"
    serve(monkeypatch, {"answer": "I think you should dance"})
    assert parser.get_navigation_suggestion(screenshot, "settings") is None
    assert parser.stats.moondream_reasoning_calls == 2


def test_validate_action_reads_yes_no(parser, screenshot, monkeypatch):
    serve(monkeypatch, {"answer": "Yes"})
    assert parser.validate_action(screenshot, "the menu is open") is True
    serve(monkeypatch, {"answer": "no"})
    assert parser.validate_action(screenshot, "the menu is open") is False
