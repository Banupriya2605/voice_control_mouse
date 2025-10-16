from __future__ import annotations
import re
from typing import Dict, Optional, Tuple

# Simple number words mapping for small numbers
NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
}

MODIFIERS = {"up": 1, "down": -1, "left": -1, "right": 1}

KEY_ALIAS = {
    "control": "ctrl", "ctrl": "ctrl", "command": "win", "windows": "win", "win": "win",
    "alternate": "alt", "option": "alt", "escape": "esc", "delete": "del",
    "page up": "pageup", "page down": "pagedown",
}

COMPOUND_KEYS = {
    "alt f4": ["alt", "f4"],
}


def _word_to_number(token: str) -> Optional[int]:
    token = token.lower()
    if token.isdigit():
        return int(token)
    return NUMBER_WORDS.get(token)


def _parse_two_numbers(text: str) -> Optional[Tuple[int, int]]:
    nums = re.findall(r"-?\d+", text)
    if len(nums) >= 2:
        return int(nums[0]), int(nums[1])
    # try words
    tokens = text.lower().split()
    values = []
    for t in tokens:
        v = _word_to_number(t)
        if v is not None:
            values.append(v)
    if len(values) >= 2:
        return values[0], values[1]
    return None


def _parse_single_number(text: str) -> Optional[int]:
    m = re.search(r"-?\d+", text)
    if m:
        return int(m.group(0))
    for t in text.lower().split():
        v = _word_to_number(t)
        if v is not None:
            return v
    return None


def parse_command(text: str) -> Optional[Dict]:
    """Parse a spoken command into a structured dict.

    Returns None if no intent recognized.
    """
    if not text:
        return None
    s = text.strip().lower()

    # Common normalizations
    s = s.replace("double click", "double_click")
    s = s.replace("right click", "right_click")
    s = re.sub(r"\bpage\s+up\b", "page up", s)
    s = re.sub(r"\bpage\s+down\b", "page down", s)

    # Move mouse absolute
    m = re.search(r"\bmove\s+(?:the\s+)?mouse\s+(?:to|two)\s+(-?\d+)\s+(-?\d+)", s)
    if m:
        x, y = int(m.group(1)), int(m.group(2))
        return {"intent": "move_mouse", "x": x, "y": y}

    # Move mouse relative
    m = re.search(r"\bmove\s+(?:the\s+)?mouse\s+(left|right|up|down)\s*(?:by\s*)?(-?\d+)?", s)
    if m:
        dir_word = m.group(1)
        amount = int(m.group(2)) if m.group(2) else 50
        dx, dy = 0, 0
        if dir_word in ("left", "right"):
            dx = amount * (1 if dir_word == "right" else -1)
        else:
            dy = amount * (1 if dir_word == "down" else -1)
        return {"intent": "move_mouse_relative", "dx": dx, "dy": dy}

    # Clicks
    if re.search(r"\b(double_click|double\s+click)\b", s):
        return {"intent": "double_click"}
    if re.search(r"\bright_click\b", s):
        return {"intent": "right_click"}
    if re.search(r"\bclick\b", s):
        return {"intent": "click"}

    # Scroll
    m = re.search(r"\bscroll\s+(up|down)\s*(-?\d+)?", s)
    if m:
        direction = m.group(1)
        amount = int(m.group(2)) if m.group(2) else 100
        return {"intent": "scroll", "amount": amount if direction == "up" else -amount}

    # Press key combinations
    # Handle patterns like "press ctrl c" or "press alt f4"
    m = re.search(r"\bpress\s+([a-z0-9]+)(?:\s+and)?\s+([a-z0-9]+)\b", s)
    if m:
        k1, k2 = m.group(1), m.group(2)
        combo = f"{k1} {k2}"
        if combo in COMPOUND_KEYS:
            keys = COMPOUND_KEYS[combo]
        else:
            keys = [KEY_ALIAS.get(k1, k1), KEY_ALIAS.get(k2, k2)]
        return {"intent": "press_key", "keys": keys}

    m = re.search(r"\bpress\s+([a-z0-9]+)\b", s)
    if m:
        key = KEY_ALIAS.get(m.group(1), m.group(1))
        return {"intent": "press_key", "keys": [key]}

    # Window focus by title
    m = re.search(r"\b(?:switch\s+to|focus\s+(?:the\s+)?window)\s+(.+)$", s)
    if m:
        title = m.group(1).strip()
        return {"intent": "focus_window_by_title", "title": title}

    # Minimize/Maximize/Close window (current or by title)
    if re.search(r"\bminimi[sz]e\s+(this\s+)?window\b", s):
        return {"intent": "minimize_window"}
    if re.search(r"\bmaximi[sz]e\s+(this\s+)?window\b", s):
        return {"intent": "maximize_window"}
    m = re.search(r"\bclose\s+(.+)$", s)
    if m:
        title = m.group(1).strip()
        if title in {"window", "this window"}:
            return {"intent": "close_window"}
        return {"intent": "close_window", "title": title}

    # Move/Resize window
    m = re.search(r"\bmove\s+(?:this\s+)?window\s+(left|right|up|down)\s*(?:by\s*)?(-?\d+)?", s)
    if m:
        direction = m.group(1)
        amount = int(m.group(2)) if m.group(2) else 100
        dx, dy = 0, 0
        if direction in ("left", "right"):
            dx = amount * (1 if direction == "right" else -1)
        else:
            dy = amount * (1 if direction == "down" else -1)
        return {"intent": "move_window", "dx": dx, "dy": dy}

    m = re.search(r"\bresize\s+(?:this\s+)?window\s+to\s+(-?\d+)\s*(?:x|by|\s)\s*(-?\d+)\b", s)
    if m:
        width, height = int(m.group(1)), int(m.group(2))
        return {"intent": "resize_window", "width": width, "height": height}

    return None
