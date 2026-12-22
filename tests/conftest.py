"""Run the agent's logic without a phone, an API key or network access."""

import sys
import types
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class FakeDevice:
    """Stands in for a uiautomator2 device and records every call made to it."""

    info = {"productName": "fake-phone"}

    def __init__(self):
        self.calls = []

    def window_size(self):
        return (1000, 2000)

    def screenshot(self):
        return Image.new("RGB", (1200, 2400), "white")

    def dump_hierarchy(self):
        return "<hierarchy/>"

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: self.calls.append((name, a, k))


# Installed at import time so `import uiautomator2` works on machines that do not have it.
_u2 = types.ModuleType("uiautomator2")
_u2.connect = lambda *a, **k: FakeDevice()
sys.modules["uiautomator2"] = _u2


@pytest.fixture
def device_calls():
    """A DeviceController wired to a FakeDevice; returns (controller, fake_device)."""
    from device_controller import DeviceController

    ctl = DeviceController()
    return ctl, ctl.device


@pytest.fixture(autouse=True)
def _isolated_cwd(tmp_path, monkeypatch):
    """The agent writes current_screen.png and current_hierarchy.xml to the working directory."""
    monkeypatch.chdir(tmp_path)
