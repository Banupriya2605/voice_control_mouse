import pytest
from command_parser import parse_command


def T(s):
    return parse_command(s)


def test_move_mouse_absolute():
    assert T("move mouse to 400 300") == {"intent": "move_mouse", "x": 400, "y": 300}


def test_move_mouse_relative():
    assert T("move mouse left by 100") == {"intent": "move_mouse_relative", "dx": -100, "dy": 0}
    assert T("move mouse down 50") == {"intent": "move_mouse_relative", "dx": 0, "dy": 50}


def test_clicks():
    assert T("double click") == {"intent": "double_click"}
    assert T("right click") == {"intent": "right_click"}
    assert T("click") == {"intent": "click"}


def test_scroll():
    assert T("scroll up 200") == {"intent": "scroll", "amount": 200}
    assert T("scroll down 100") == {"intent": "scroll", "amount": -100}


def test_press_keys():
    assert T("press ctrl c") == {"intent": "press_key", "keys": ["ctrl", "c"]}
    assert T("press alt f4") == {"intent": "press_key", "keys": ["alt", "f4"]}
    assert T("press escape") == {"intent": "press_key", "keys": ["esc"]}


def test_window_focus():
    assert T("switch to chrome") == {"intent": "focus_window_by_title", "title": "chrome"}
    assert T("focus window notepad") == {"intent": "focus_window_by_title", "title": "notepad"}


def test_window_state():
    assert T("minimize this window") == {"intent": "minimize_window"}
    assert T("maximize this window") == {"intent": "maximize_window"}
    assert T("close window") == {"intent": "close_window"}
    assert T("close firefox") == {"intent": "close_window", "title": "firefox"}


def test_move_resize_window():
    assert T("move this window left by 100") == {"intent": "move_window", "dx": -100, "dy": 0}
    assert T("resize window to 800 by 600") == {"intent": "resize_window", "width": 800, "height": 600}
