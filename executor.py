from __future__ import annotations
import os
from typing import Dict, Optional, Tuple, Any

import pyautogui
pyautogui.FAILSAFE = True

# Try pygetwindow first; fallback to pywinauto
try:
    import pygetwindow as gw  # type: ignore
except Exception:  # pragma: no cover - environment dependent
    gw = None  # type: ignore

try:
    from pywinauto import application  # type: ignore
except Exception:  # pragma: no cover - environment dependent
    application = None  # type: ignore


def _clamp_point(x: int, y: int) -> Tuple[int, int]:
    screen_w, screen_h = pyautogui.size()
    return max(0, min(x, screen_w - 1)), max(0, min(y, screen_h - 1))


def _log_safe(command: Dict[str, Any]) -> str:
    return str(command)


def execute_command(command: Dict[str, Any]) -> str:
    """Execute a structured command dict.

    Returns a human-readable result string for logging.
    """
    intent = command.get("intent")
    if intent == "move_mouse":
        x, y = _clamp_point(int(command["x"]), int(command["y"]))
        pyautogui.moveTo(x, y, duration=0.0)
        return f"Moved mouse to ({x}, {y})"

    if intent == "move_mouse_relative":
        dx, dy = int(command.get("dx", 0)), int(command.get("dy", 0))
        pyautogui.moveRel(dx, dy, duration=0.0)
        return f"Moved mouse by ({dx}, {dy})"

    if intent == "click":
        pyautogui.click()
        return "Clicked"

    if intent == "double_click":
        pyautogui.doubleClick()
        return "Double clicked"

    if intent == "right_click":
        pyautogui.rightClick()
        return "Right clicked"

    if intent == "scroll":
        amount = int(command.get("amount", 0))
        # pyautogui.scroll is lines; positive up, negative down
        pyautogui.scroll(amount)
        return f"Scrolled {amount}"

    if intent == "press_key":
        keys = command.get("keys", [])
        if not keys:
            return "No keys provided"
        if len(keys) == 1:
            pyautogui.press(keys[0])
            return f"Pressed {keys[0]}"
        else:
            pyautogui.hotkey(*keys)
            return f"Pressed {'+'.join(keys)}"

    # Window functions
    if intent in {"focus_window_by_title", "minimize_window", "maximize_window", "close_window", "move_window", "resize_window"}:
        return _execute_window_command(command)

    return f"Unknown intent: {intent}"


def _find_window_by_title(title: str):
    if gw is not None:
        try:
            windows = gw.getWindowsWithTitle(title)
            if windows:
                return windows[0]
        except Exception:
            pass
    if application is not None:
        try:
            app = application.Application(backend="uia").connect(title_re=title, timeout=1)
            # Return the first top window
            for w in app.windows():
                return w
        except Exception:
            pass
    return None


def _active_window():
    if gw is not None:
        try:
            return gw.getActiveWindow()
        except Exception:
            return None
    return None


def _execute_window_command(command: Dict[str, Any]) -> str:
    intent = command["intent"]
    title = command.get("title")
    w = None
    if title:
        w = _find_window_by_title(title)
    if w is None:
        w = _active_window()
    if w is None:
        return "No window found"

    try:
        if intent == "focus_window_by_title":
            w.activate()
            return f"Focused window: {getattr(w, 'title', '')}"
        if intent == "minimize_window":
            w.minimize()
            return "Minimized window"
        if intent == "maximize_window":
            w.maximize()
            return "Maximized window"
        if intent == "close_window":
            w.close()
            return "Closed window"
        if intent == "move_window":
            dx, dy = int(command.get("dx", 0)), int(command.get("dy", 0))
            # Move relative from current position
            try:
                left, top = int(w.left), int(w.top)
                width, height = int(w.width), int(w.height)
            except Exception:
                # pywinauto WindowSpecification fallback
                rect = w.rectangle()
                left, top, width, height = rect.left, rect.top, rect.width(), rect.height()
            new_left, new_top = left + dx, top + dy
            w.moveTo(new_left, new_top)
            return f"Moved window by ({dx}, {dy})"
        if intent == "resize_window":
            width, height = int(command.get("width", 0)), int(command.get("height", 0))
            w.resizeTo(width, height)
            return f"Resized window to ({width}, {height})"
    except Exception as e:
        return f"Window operation failed: {e}"

    return "Unhandled window intent"
