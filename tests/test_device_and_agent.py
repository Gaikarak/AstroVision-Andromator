import pytest
import vision_agent as va


class ScriptedVision:
    """Stands in for ScreenParser: answers locate() from a dict, records what it was asked."""

    def __init__(self, points=None, suggestion=None):
        self.points, self.suggestion, self.located, self.stats = points or {}, suggestion, [], None

    def locate(self, path, description):
        self.located.append(description)
        return self.points.get(description)

    def get_navigation_suggestion(self, path, goal):
        return self.suggestion


@pytest.fixture
def agent(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    monkeypatch.setattr(va, "ScreenParser", lambda key, stats: ScriptedVision())
    a = va.VisionAgent("key")
    a.screenshot_path = "current_screen.png"
    return a


def names(device):
    return [c[0] for c in device.calls]


# ---------------------------------------------------------------- DeviceController


def test_perform_action_maps_each_step_kind_to_a_device_call(device_calls):
    ctl, dev = device_calls
    assert ctl.perform_action("type hello world") and ("send_keys", ("hello world",), {}) in dev.calls
    assert ctl.perform_action("scroll up") and any(c[0] == "swipe" for c in dev.calls)
    assert ctl.perform_action("press back") and ("press", ("back",), {}) in dev.calls
    assert ctl.perform_action("click ok", (10, 20)) and ("click", (10, 20), {}) in dev.calls
    assert ctl.perform_action("click ok") is False  # nothing to tap


def test_type_and_press_enter_submits(device_calls):
    ctl, dev = device_calls
    assert ctl.perform_action("type nature photography and press enter")
    assert names(dev)[-2:] == ["send_keys", "press"] and dev.calls[-2][1] == ("nature photography",)


def test_click_on_a_target_named_back_or_center_is_a_click_not_a_key_or_typing(device_calls):
    ctl, dev = device_calls
    assert ctl.perform_action("click back arrow", (5, 5))
    assert ctl.perform_action("click center button", (6, 6))
    assert names(dev) == ["click", "click"]


def test_normalised_coordinates_scale_to_the_screen(device_calls):
    ctl, _ = device_calls
    assert ctl.convert_normalized_to_pixels(0.5, 0.25) == (500, 500)  # fake phone is 1000x2000


# ---------------------------------------------------------------- VisionAgent


def test_type_step_does_not_spend_a_locate_call(agent):
    result = agent.run_test_case({"app_name": "t", "steps": ["type hello"]})
    assert result["status"] == "success" and agent.vision.located == []
    assert result["statistics"]["actions"]["total"] == 1


def test_click_step_locates_then_taps(agent):
    agent.vision.points["click search icon"] = {"x": 0.1, "y": 0.5}
    result = agent.run_test_case({"app_name": "t", "steps": ["click search icon", "press back"]})
    assert result["status"] == "success" and result["completed_steps"] == 2
    assert ("click", (100, 1000), {}) in agent.device.device.calls
    assert agent.vision.located == ["click search icon"]


def test_run_stops_at_first_failed_step_and_reports_it(agent):
    result = agent.run_test_case({"app_name": "t", "steps": ["scroll down", "click ghost", "type never reached"]})
    assert result["status"] == "failed" and result["completed_steps"] == 1
    assert result["failed_step"] == "click ghost" and result["total_steps"] == 3
    assert result["statistics"]["actions"]["failed"] == 1


def test_missing_element_triggers_navigation_then_finds_it(agent):
    seq = iter([None, {"x": 0.5, "y": 0.5}])  # not visible, then visible after scrolling
    agent.vision.locate = lambda path, d: next(seq)
    agent.vision.get_navigation_suggestion = lambda path, goal: "scroll down"
    result = agent.run_test_case({"app_name": "t", "steps": ["click settings"]})
    assert result["status"] == "success" and result["statistics"]["navigation"]["auto_navigations"] == 1


def test_suggested_click_navigation_is_located_before_tapping(agent):
    asked = []

    def locate(path, description):
        asked.append(description)
        return {"x": 0.2, "y": 0.2} if description == "click menu" else None

    agent.vision.locate = locate
    agent.vision.get_navigation_suggestion = lambda path, goal: "click menu"
    assert agent._intelligent_locate("click hidden item", max_retries=2) is None
    assert "click menu" in asked and ("click", (200, 400), {}) in agent.device.device.calls


def test_navigation_not_possible_stops_retrying(agent):
    agent.vision.locate = lambda path, d: None
    agent.vision.get_navigation_suggestion = lambda path, goal: "not possible"
    assert agent._intelligent_locate("click x", max_retries=3) is None
    assert agent.stats.auto_navigations == 0  # nothing was attempted
