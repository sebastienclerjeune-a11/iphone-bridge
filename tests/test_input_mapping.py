from __future__ import annotations

import asyncio

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent

from pc.usb_hid import (
    MODIFIER_USAGES,
    SHIFT_USAGE,
    SPECIAL_KEYS,
    UsbHid,
    _CommandQueue,
    _plain,
    parse_combo,
    resolve_combo_usages,
    resolve_token_usages,
)
from pc.video_view import VideoView


# ---- pure mapping -------------------------------------------------------
def test_plain_transliterates_and_strips_accents():
    assert _plain("ñÑüÜ¿¡") == "nNuU?!"
    assert _plain("café") == "cafe"


def test_parse_combo_accepts_strings_lists_and_plus_key():
    assert parse_combo("CTRL+SHIFT+c") == ("CTRL", "SHIFT", "c")
    assert parse_combo(["CTRL", "C"]) == ("CTRL", "C")
    assert parse_combo("CTRL++") == ("CTRL", "+")
    assert parse_combo("") == ()


def test_modifier_usages_are_the_hid_ones():
    assert MODIFIER_USAGES["CTRL"] == 0xE0
    assert MODIFIER_USAGES["SHIFT"] == 0xE1
    assert MODIFIER_USAGES["ALT"] == 0xE2
    assert MODIFIER_USAGES["GUI"] == 0xE3
    assert SHIFT_USAGE == 0xE1


def test_resolve_ctrl_c_is_not_ctrl_shift_c():
    usages = resolve_combo_usages("CTRL+C")
    assert usages == [0xE0, 0x06]


def test_resolve_uppercase_letter_does_not_add_shift():
    assert resolve_combo_usages("CTRL+V") == [0xE0, 0x19]
    # Key tokens are layout-independent: V and v both address the same key.
    # Typing (not combos) relies on ASCII_TO_HID for the shifted character.
    assert resolve_token_usages("V") == [0x19]


def test_resolve_symbols_that_need_shift():
    usages = resolve_combo_usages("CTRL++")
    assert usages == [0xE0, SHIFT_USAGE, 0x2E]


def test_resolve_special_and_function_keys():
    assert resolve_token_usages("ENTER") == [SPECIAL_KEYS["ENTER"]]
    assert resolve_token_usages("F5") == [SPECIAL_KEYS["F5"]]
    assert resolve_combo_usages("SHIFT+TAB") == [SHIFT_USAGE, SPECIAL_KEYS["TAB"]]


def test_resolve_unknown_token_is_ignored():
    assert resolve_token_usages("NOPE") == []


# ---- command queue ------------------------------------------------------
def test_queue_merges_consecutive_mouse_moves():
    queue = _CommandQueue()
    queue.put("move", (0.1, 0.1), merge=True)
    queue.put("move", (0.2, 0.2), merge=True)
    queue.put("move", (0.3, 0.3), merge=True)
    assert len(queue._items) == 1
    assert queue._items[-1] == ("move", (0.3, 0.3))


def test_queue_does_not_merge_across_other_commands():
    queue = _CommandQueue()
    queue.put("move", (0.1, 0.1), merge=True)
    queue.put("down", (0.1, 0.1))
    queue.put("move", (0.2, 0.2), merge=True)
    assert [name for name, _ in queue._items] == ["move", "down", "move"]


# ---- keyboard reports ---------------------------------------------------
class FakeKeyboard:
    def __init__(self) -> None:
        self.reports: list[tuple[int, list[int]]] = []

    async def send_keyboard(self, service_id: int, codes) -> None:
        self.reports.append((service_id, list(codes)))


def _keyboard() -> tuple[UsbHid, FakeKeyboard]:
    hid = UsbHid()
    keyboard = FakeKeyboard()
    hid._kb = keyboard  # type: ignore[assignment]
    hid._kb_service_id = 7
    return hid, keyboard


def test_combo_presses_then_releases():
    hid, keyboard = _keyboard()
    asyncio.run(hid._combo(("CTRL", "C")))
    assert keyboard.reports[0] == (7, [0xE0, 0x06])
    assert keyboard.reports[-1] == (7, [])


def test_key_down_and_up_track_held_modifiers():
    hid, keyboard = _keyboard()
    asyncio.run(hid._key_down("CTRL"))
    asyncio.run(hid._key_down("SHIFT"))
    asyncio.run(hid._key_up("CTRL"))
    assert keyboard.reports == [
        (7, [0xE0]),
        (7, [0xE0, 0xE1]),
        (7, [0xE1]),
    ]
    assert hid._held == {SHIFT_USAGE}


def test_release_all_clears_stuck_keys():
    hid, keyboard = _keyboard()
    asyncio.run(hid._key_down("GUI"))
    asyncio.run(hid._key_down("ALT"))
    asyncio.run(hid._release_all())
    assert keyboard.reports[-1] == (7, [])
    assert hid._held == set()


def test_teardown_releases_keys_before_closing():
    hid, keyboard = _keyboard()
    asyncio.run(hid._key_down("CTRL"))
    asyncio.run(hid._teardown())
    assert keyboard.reports[-1] == (7, [])
    assert hid._held == set()
    assert hid._kb is None


def test_typing_restores_held_modifiers():
    hid, keyboard = _keyboard()
    asyncio.run(hid._key_down("CTRL"))
    asyncio.run(hid._type("a"))
    # Type, release, then restore Ctrl instead of dropping it.
    assert keyboard.reports[-1] == (7, [0xE0])


# ---- view key handling --------------------------------------------------
class FakeInput:
    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.released = 0

    def combos(self):
        return [call for call in self.calls if call[0] == "combo"]

    def combo(self, keys):
        self.calls.append(("combo", list(keys)))

    def special_key(self, name):
        self.calls.append(("key", name))

    def type_text(self, text):
        self.calls.append(("type", text))

    def touch_up(self, x, y):
        self.calls.append(("up", x, y))

    def buttons(self, mask):
        self.calls.append(("buttons", mask))

    def release_all(self):
        self.released += 1


def _press(view: VideoView, key, modifiers=Qt.NoModifier, text=""):
    event = QKeyEvent(QEvent.KeyPress, key, modifiers, text)
    view.keyPressEvent(event)
    return event


def test_ctrl_shortcut_becomes_a_real_combo(qapp):
    view = VideoView()
    fake = FakeInput()
    view.set_absolute(True)
    view.set_input(fake)
    _press(view, Qt.Key_C, Qt.ControlModifier, "\x03")
    assert fake.combos() == [("combo", ["CTRL", "C"])]


def test_shift_shortcut_is_sent_as_combo(qapp):
    view = VideoView()
    fake = FakeInput()
    view.set_absolute(True)
    view.set_input(fake)
    _press(view, Qt.Key_Tab, Qt.ShiftModifier, "")
    assert fake.combos() == [("combo", ["SHIFT", "TAB"])]


def test_function_key_and_plain_typing(qapp):
    view = VideoView()
    fake = FakeInput()
    view.set_absolute(True)
    view.set_input(fake)
    _press(view, Qt.Key_F5, Qt.NoModifier, "")
    _press(view, Qt.Key_A, Qt.NoModifier, "a")
    assert fake.calls == [("key", "F5"), ("type", "a")]


def test_held_backspace_repeats_but_held_shortcut_does_not(qapp):
    view = VideoView()
    fake = FakeInput()
    view.set_absolute(True)
    view.set_input(fake)

    repeat = QKeyEvent(QEvent.KeyPress, Qt.Key_Backspace, Qt.NoModifier, "", True)
    view.keyPressEvent(repeat)
    assert ("key", "BACKSPACE") in fake.calls

    fake.calls.clear()
    repeat_combo = QKeyEvent(QEvent.KeyPress, Qt.Key_C, Qt.ControlModifier, "\x03", True)
    view.keyPressEvent(repeat_combo)
    assert fake.calls == []


def test_focus_loss_releases_drag_and_held_keys(qapp):
    view = VideoView()
    fake = FakeInput()
    view.set_absolute(True)
    view.set_input(fake)
    view._dragging = True
    view._pointer = (0.4, 0.6)
    view._mask = 1
    view.release_inputs()
    assert ("up", 0.4, 0.6) in fake.calls
    assert ("buttons", 0) in fake.calls
    assert fake.released == 1
    assert view._dragging is False
