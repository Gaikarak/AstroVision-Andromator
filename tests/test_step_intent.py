import pytest
from step_intent import classify


@pytest.mark.parametrize(
    "step,kind",
    [
        ("click search icon", "click"),
        ("type Hello World", "type"),
        ("scroll down", "scroll"),
        ("press back", "key"),
        ("wait 3", "wait"),
        ("go back", "key"),
        ("home", "key"),
    ],
)
def test_documented_steps_keep_their_meaning(step, kind):
    assert classify(step).kind == kind


@pytest.mark.parametrize(
    "step",
    [
        "click back arrow",  # contains "back"
        "click the center button",  # contains "enter"
        "click home tab",  # contains "home"
        "click feedback form",  # contains "back"
        "tap the waiting room",  # contains "wait"
        "click the typewriter icon",  # contains "type"
        "click scrollbar thumb",  # contains "scroll"
    ],
)
def test_keywords_inside_a_click_target_do_not_change_the_action(step):
    intent = classify(step)
    assert intent.kind == "click" and intent.needs_location


def test_type_extracts_text_and_submit():
    i = classify("type nature photography and press enter")
    assert (i.kind, i.text, i.submit) == ("type", "nature photography", True)
    i = classify("type Meeting notes for today")
    assert (i.text, i.submit) == ("Meeting notes for today", False)
    assert classify("type").text is None
    assert not classify("type hello").needs_location


def test_scroll_direction_and_wait_seconds():
    assert classify("scroll up").direction == "up"
    assert classify("swipe left a bit").direction == "left"
    assert classify("scroll").direction == "down"
    assert classify("wait 5 seconds").seconds == 5.0 and classify("wait").seconds == 2.0


def test_key_presses():
    assert classify("press enter").key == "enter"
    assert classify("navigate home").key == "home"
    assert classify("press the back button").key == "back"
