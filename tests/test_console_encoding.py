"""Console output must survive a Windows cp1252 console: an emoji in a print() raises UnicodeEncodeError there,
and several prints sit inside try blocks that turn any exception into a failed step."""

import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES = sorted(p for p in ROOT.glob("*.py"))


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: p.name)
def test_source_is_ascii(path):
    bad = sorted({c for c in path.read_text(encoding="utf-8") if ord(c) > 127})
    assert not bad, f"{path.name} has non-ASCII characters {[hex(ord(c)) for c in bad]}"


def test_a_full_run_prints_cleanly_to_a_cp1252_stream(monkeypatch, device_calls):
    import io
    import sys

    from stats_tracker import StatsTracker

    class Strict(io.TextIOWrapper):
        pass

    buf = Strict(io.BytesIO(), encoding="cp1252", errors="strict", write_through=True)
    monkeypatch.setattr(sys, "stdout", buf)
    ctl, _ = device_calls
    assert ctl.capture_screen("x.png") and ctl.perform_action("type hi") and ctl.perform_action("scroll down")
    s = StatsTracker()
    s.record_action(True)
    s.record_detection("moondream")
    s.record_reasoning_call()
    s.start_time, s.end_time = 1.0, 3.0
    s.print_summary("app")  # would raise UnicodeEncodeError with emoji
