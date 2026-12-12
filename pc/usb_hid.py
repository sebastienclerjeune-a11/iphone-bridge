from __future__ import annotations

import asyncio
import contextlib
import threading
import unicodedata
from collections import deque
from typing import Callable

from pymobiledevice3.remote.core_device.hid_service import (
    ASCII_TO_HID,
    DIGITIZER_EVENT_END,
    DIGITIZER_EVENT_POSITION,
    DIGITIZER_EVENT_START,
    IndigoHIDService,
    touch_session,
)

# HID Keyboard usages for the keys Qt reports with a name.
SPECIAL_KEYS: dict[str, int] = {
    "ENTER": 0x28,
    "BACKSPACE": 0x2A,
    "TAB": 0x2B,
    "ESC": 0x29,
    "ESCAPE": 0x29,
    "UP": 0x52,
    "DOWN": 0x51,
    "LEFT": 0x50,
    "RIGHT": 0x4F,
    "DELETE": 0x4C,
    "SPACE": 0x2C,
}

SHIFT_USAGE = 0xE1

# The device's US keyboard layout has no ñ/¿/¡, so approximate them.
_LETTER_FALLBACK = {
    "ñ": "n",
    "Ñ": "N",
    "ü": "u",
    "Ü": "U",
    "¿": "?",
    "¡": "!",
    "º": "o",
    "ª": "a",
    "€": "EUR",
}


def _plain(text: str) -> str:
    """Best-effort ASCII for characters the HID layout cannot type."""
    out: list[str] = []
    for char in text:
        if char in _LETTER_FALLBACK:
            out.append(_LETTER_FALLBACK[char])
            continue
        decomposed = unicodedata.normalize("NFKD", char)
        base = "".join(c for c in decomposed if not unicodedata.combining(c))
        out.append(base or char)
    return "".join(out)


def _clamp(value: float) -> float:
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return float(value)


class _CommandQueue:
    """Thread-safe queue that can merge repeated pointer moves.

    The GUI thread appends commands; the asyncio worker awaits them without
    owning a second executor thread.
    """

    def __init__(self) -> None:
        self._items: deque[tuple[str | None, tuple]] = deque()
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._wake: asyncio.Event | None = None

    def bind(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop
        self._wake = asyncio.Event()

    def put(self, name: str, args: tuple, merge: bool = False) -> None:
        with self._lock:
            if merge and self._items and self._items[-1][0] == name:
                self._items[-1] = (name, args)
            else:
                self._items.append((name, args))
            loop, wake = self._loop, self._wake
        if loop is not None and wake is not None:
            # Called from the GUI thread; the loop lives in the worker thread.
            with contextlib.suppress(RuntimeError):
                loop.call_soon_threadsafe(wake.set)

    def drain(self) -> None:
        with self._lock:
            self._items.clear()

    async def get(self) -> tuple[str, tuple]:
        assert self._wake is not None
        while True:
            self._wake.clear()
            with self._lock:
                if self._items:
                    name, args = self._items.popleft()
                    assert name is not None
                    return name, args
            await self._wake.wait()


class UsbHid:
    """Turns PC mouse/keyboard into iPhone touch/keyboard events over USB.

    Runs its own thread with its own asyncio loop, so the Qt UI never blocks.
    Touch uses the Indigo digitizer service (no media stream). The keyboard
    needs the device's virtual-HID auth gate, which is opened lazily on the
    first key press: that also starts a small device media stream, so it is
    kept out of the way unless the user actually types.

    The API mirrors the ESP32 bridge: ``absolute`` is True, so callers pass
    normalized (0..1) screen coordinates instead of relative movement.
    """

    absolute = True

    def __init__(
        self,
        serial: str | None = None,
        display_id: int = 1,
        on_status: Callable[[str], None] | None = None,
        on_ready: Callable[[bool], None] | None = None,
    ) -> None:
        self.serial = serial
        self.display_id = display_id
        self._on_status = on_status or (lambda _msg: None)
        self._on_ready = on_ready or (lambda _ok: None)

        self._thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._queue = _CommandQueue()
        self._ready = threading.Event()
        self._closing = False

        self._tunnel = None
        self._rsd = None
        self._indigo: IndigoHIDService | None = None
        self._kb = None
        self._kb_stack: contextlib.AsyncExitStack | None = None
        self._kb_service_id: int | None = None
        self._kb_failed = False

        # Last pointer position (device coordinates) for gesture helpers.
        self._px = 0.5
        self._py = 0.5
        self._down = False

    # ---- lifecycle ------------------------------------------------------
    @property
    def connected(self) -> bool:
        return self._ready.is_set()

    def _mark_ready(self, ready: bool) -> None:
        if ready == self._ready.is_set():
            return
        if ready:
            self._ready.set()
        else:
            self._ready.clear()
        with contextlib.suppress(Exception):
            self._on_ready(ready)

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._closing = False
        self._thread = threading.Thread(
            target=self._thread_main, name="usb-hid", daemon=True
        )
        self._thread.start()

    def close(self) -> None:
        self._closing = True
        self._queue.put("__close__", ())
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None

    def _thread_main(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        self._queue.bind(loop)
        try:
            loop.run_until_complete(self._run())
        except Exception as exc:  # noqa: BLE001 - surfaced in the UI
            self._status(f"Control USB: {exc}")
        finally:
            self._mark_ready(False)
            with contextlib.suppress(Exception):
                loop.run_until_complete(self._teardown())
            with contextlib.suppress(Exception):
                loop.close()

    # ---- worker ---------------------------------------------------------
    async def _run(self) -> None:
        await self._connect_forever()
        if self._closing or self._indigo is None:
            return
        self._status("Control USB conectado: ratón y teclado listos.")
        while not self._closing:
            name, args = await self._queue.get()
            if name == "__close__":
                break
            try:
                await self._dispatch(name, args)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001
                if name in ("type", "key", "type_batch"):
                    # A broken keyboard session must not kill mouse control.
                    self._kb_failed = True
                    self._status(f"Teclado USB no disponible: {exc}")
                    await self._close_keyboard()
                else:
                    self._status(f"USB interrumpido: {exc}")
                    await self._reconnect()

    async def _dispatch(self, name: str, args: tuple) -> None:
        if name == "down":
            await self._touch_down(*args)
        elif name == "move":
            await self._touch_move(*args)
        elif name == "up":
            await self._touch_up(*args)
        elif name == "press":
            await self._press(*args)
        elif name == "swipe":
            await self._swipe(*args)
        elif name == "type":
            await self._type(*args)
        elif name == "key":
            await self._special_key(*args)
        elif name == "tap":
            await self._press(args[0], args[1], 0.05)

    async def _connect_forever(self) -> None:
        delay = 0.5
        while not self._closing and self._indigo is None:
            try:
                await self._connect()
                return
            except Exception as exc:  # noqa: BLE001
                self._mark_ready(False)
                self._status(f"Control USB: {exc} (reintentando…)")
                await asyncio.sleep(delay)
                delay = min(delay * 1.6, 5.0)

    async def _connect(self) -> None:
        from pymobiledevice3.exceptions import AlreadyMountedError
        from pymobiledevice3.remote.userspace_tunnel import UserspaceRsdTunnel
        from pymobiledevice3.services.mobile_image_mounter import auto_mount
        from pymobiledevice3.usbmux import list_devices

        devices = await list_devices()
        if not devices:
            raise RuntimeError("el iPhone no está conectado por USB")
        serial = self.serial or devices[0].serial

        self._status("Abriendo el canal de desarrollo del iPhone…")
        tunnel = UserspaceRsdTunnel(serial=serial)
        try:
            rsd = await tunnel.aopen()
            try:
                await self._open_indigo(rsd)
            except Exception:  # noqa: BLE001 - most likely the DDI is not mounted
                self._status("Preparando la imagen de desarrollador (solo la 1ª vez)…")
                try:
                    await auto_mount(rsd)
                except AlreadyMountedError:
                    pass
                await self._open_indigo(rsd)
        except BaseException:
            with contextlib.suppress(Exception):
                await tunnel.aclose()
            raise

        self._tunnel = tunnel
        self._rsd = rsd
        self.serial = serial
        self._kb_failed = False
        self._mark_ready(True)

    async def _open_indigo(self, rsd) -> None:
        service = IndigoHIDService(rsd)
        await service.__aenter__()
        self._indigo = service

    async def _reconnect(self) -> None:
        self._mark_ready(False)
        await self._teardown()
        if not self._closing:
            await self._connect_forever()

    async def _teardown(self) -> None:
        await self._close_keyboard()
        service, self._indigo = self._indigo, None
        if service is not None:
            with contextlib.suppress(Exception):
                await service.__aexit__(None, None, None)
        tunnel, self._tunnel = self._tunnel, None
        self._rsd = None
        if tunnel is not None:
            with contextlib.suppress(Exception):
                await tunnel.aclose()
        self._down = False

    async def _close_keyboard(self) -> None:
        stack, self._kb_stack = self._kb_stack, None
        self._kb = None
        self._kb_service_id = None
        if stack is not None:
            with contextlib.suppress(Exception):
                await stack.aclose()

    # ---- touch ----------------------------------------------------------
    def touch_down(self, x: float, y: float) -> None:
        self._queue.put("down", (_clamp(x), _clamp(y)))

    def touch_move(self, x: float, y: float) -> None:
        self._queue.put("move", (_clamp(x), _clamp(y)), merge=True)

    def touch_up(self, x: float, y: float) -> None:
        self._queue.put("up", (_clamp(x), _clamp(y)))

    def press(self, x: float, y: float, hold: float = 0.7) -> None:
        self._queue.put("press", (_clamp(x), _clamp(y), float(hold)))

    def tap(self, x: float, y: float) -> None:
        self._queue.put("tap", (_clamp(x), _clamp(y)))

    def scroll(self, x: float, y: float, direction: int) -> None:
        """Wheel gesture: +1 scrolls up (contents follow a finger dragged down)."""
        start = _clamp(y - 0.32 * (1 if direction > 0 else -1))
        self._queue.put("swipe", (_clamp(x), start, _clamp(x), _clamp(y), 0.16))

    async def _touch_down(self, x: float, y: float) -> None:
        assert self._indigo is not None
        self._px, self._py, self._down = x, y, True
        await self._indigo.send_digitizer(x, y, DIGITIZER_EVENT_START)

    async def _touch_move(self, x: float, y: float) -> None:
        assert self._indigo is not None
        if not self._down:
            return
        self._px, self._py = x, y
        await self._indigo.send_digitizer(x, y, DIGITIZER_EVENT_POSITION)

    async def _touch_up(self, x: float, y: float) -> None:
        assert self._indigo is not None
        if not self._down:
            return
        self._down = False
        self._px, self._py = x, y
        await self._indigo.send_digitizer(x, y, DIGITIZER_EVENT_END)

    async def _press(self, x: float, y: float, hold: float) -> None:
        assert self._indigo is not None
        await self._indigo.tap(x, y, hold=hold)

    async def _swipe(
        self, x1: float, y1: float, x2: float, y2: float, duration: float
    ) -> None:
        assert self._indigo is not None
        await self._indigo.drag(
            x1, y1, x2, y2, steps=10, duration=max(0.05, float(duration))
        )

    # ---- keyboard -------------------------------------------------------
    def type_text(self, text: str) -> None:
        if text:
            self._queue.put("type", (text,))

    def special_key(self, name: str) -> None:
        self._queue.put("key", (name.upper(),))

    async def _ensure_keyboard(self) -> None:
        if self._kb_service_id is not None:
            return
        if self._kb_failed:
            raise RuntimeError("sesión de teclado desactivada tras un error")
        if self._rsd is None:
            raise RuntimeError("sin conexión con el iPhone")
        stack = contextlib.AsyncExitStack()
        try:
            service = await stack.enter_async_context(
                touch_session(self._rsd, display_id=self.display_id)
            )
            service_id = await service.create_keyboard_service()
        except BaseException:
            with contextlib.suppress(Exception):
                await stack.aclose()
            raise
        self._kb = service
        self._kb_stack = stack
        self._kb_service_id = service_id

    async def _send_usage(self, usage: int, shift: bool = False) -> None:
        await self._ensure_keyboard()
        assert self._kb is not None and self._kb_service_id is not None
        codes = [usage] + ([SHIFT_USAGE] if shift else [])
        await self._kb.send_keyboard(self._kb_service_id, codes)
        await asyncio.sleep(0.012)
        await self._kb.send_keyboard(self._kb_service_id, ())
        await asyncio.sleep(0.012)

    async def _type(self, text: str) -> None:
        for char in _plain(text):
            mapping = ASCII_TO_HID.get(char)
            if mapping is None:
                continue
            usage, shift = mapping
            await self._send_usage(usage, shift)

    async def _special_key(self, name: str) -> None:
        usage = SPECIAL_KEYS.get(name)
        if usage is None:
            return
        await self._send_usage(usage)

    # ---- helpers --------------------------------------------------------
    def _status(self, message: str) -> None:
        with contextlib.suppress(Exception):
            self._on_status(message)
