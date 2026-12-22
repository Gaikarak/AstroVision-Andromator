"""Turn a natural-language step ("click search icon", "type hello", "press back") into a structured intent.

Steps are verb-first, so the verb decides what to do. The earlier substring checks misread steps that merely
contained a keyword: "click back arrow" was a Back key press, "click center button" was typed text, and
"click home tab" skipped locating the tab.
"""

import re
from dataclasses import dataclass
from typing import Optional

KEYS = ("back", "home", "enter")
_DIRECTIONS = ("up", "down", "left", "right")
_TRAILING_SUBMIT = re.compile(r"\s+and\s+(press\s+enter|send|submit)\s*$", re.I)


@dataclass(frozen=True)
class StepIntent:
    kind: str  # "click" | "type" | "scroll" | "key" | "wait"
    text: Optional[str] = None  # type: text to enter
    direction: Optional[str] = None  # scroll: up/down/left/right
    key: Optional[str] = None  # key: back/home/enter
    seconds: float = 2.0  # wait
    submit: bool = False  # type: press Enter afterwards

    @property
    def needs_location(self) -> bool:
        """Only a click has to be found on screen first."""
        return self.kind == "click"


def classify(step: str) -> StepIntent:
    words = step.strip().split()
    verb = words[0].lower().strip(":,.") if words else ""
    rest = " ".join(words[1:])
    low = step.lower()

    if verb == "wait":
        m = re.match(r"\s*(\d+(?:\.\d+)?)", rest)
        return StepIntent("wait", seconds=float(m.group(1)) if m else 2.0)
    if verb in ("scroll", "swipe"):
        direction = next((d for d in _DIRECTIONS if re.search(rf"\b{d}\b", low)), "down")
        return StepIntent("scroll", direction=direction)
    if verb in ("press", "hit", "go", "navigate") or low.strip() in KEYS:
        key = next((k for k in KEYS if re.search(rf"\b{k}\b", low)), None)
        if key:
            return StepIntent("key", key=key)
    if verb in ("type", "input", "enter"):
        submit = bool(_TRAILING_SUBMIT.search(rest))
        text = _TRAILING_SUBMIT.sub("", rest).strip()
        return StepIntent("type", text=text or None, submit=submit)
    return StepIntent("click")
