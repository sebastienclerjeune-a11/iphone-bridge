from __future__ import annotations

import asyncio
import socket
import subprocess
import threading
import time

from .config import Config


class UsbTunnel:
    """Opens a local PC port forwarded to a port on the iPhone over USB.

    Primary path: run pymobiledevice3's usbmux TCP forwarder *inside* this
    process (works when frozen into a single .exe, no external CLI needed).
    Fallback: launch the command in ``config.tunnel_command`` if the library
    is unavailable.
    """

    def __init__(self, config: Config):
        self.config = config
        self._thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._forwarder = None
        self._ready = threading.Event()
        self._error: str | None = None
        self._proc: subprocess.Popen | None = None

    # ---- public API -----------------------------------------------------
    @property
    def running(self) -> bool:
        return bool(
            (self._thread is not None and self._thread.is_alive())
            or (self._proc is not None and self._proc.poll() is None)
        )

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        if self._proc is not None and self._proc.poll() is None:
            return

        self._ready.clear()
        self._error = None
        self._thread = threading.Thread(
            target=self._run_inprocess, name="usb-tunnel", daemon=True
        )
        self._thread.start()

        # Give the listener a moment to come up (or fail with a reason).
        if not self._ready.wait(8.0):
            detail = self._error or "el túnel no respondió a tiempo"
            raise RuntimeError(detail)

        if self._error:
            raise RuntimeError(self._error)

    def stop(self) -> None:
        if self._forwarder is not None and self._loop is not None:
            try:
                self._loop.call_soon_threadsafe(self._forwarder.stop)
            except RuntimeError:
                pass  # loop already closed
        if self._thread is not None:
            self._thread.join(timeout=4)
            self._thread = None
        self._forwarder = None
        self._loop = None

        if self._proc is not None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self._proc.kill()
            self._proc = None

    # ---- in-process forwarder ------------------------------------------
    def _run_inprocess(self) -> None:
        try:
            from pymobiledevice3 import usbmux
            from pymobiledevice3.tcp_forwarder import UsbmuxTcpForwarder
        except Exception as exc:  # library missing -> try the CLI fallback
            self._error = None
            self._ready.set()
            self._start_cli_fallback(reason=str(exc))
            return

        loop = asyncio.new_event_loop()
        self._loop = loop
        asyncio.set_event_loop(loop)

        async def serve() -> None:
            devices = await usbmux.list_devices()
            if not devices:
                raise RuntimeError(
                    "No se detecta ningún iPhone. Conéctalo por USB, desbloquéalo "
                    "y acepta «Confiar en este equipo»."
                )

            listening = asyncio.Event()
            forwarder = UsbmuxTcpForwarder(
                self.config.device_serial,
                self.config.device_video_port,
                self.config.local_video_port,
                listening_event=listening,
                usbmux_connection_type="USB" if self.config.require_usb else None,
            )
            self._forwarder = forwarder
            task = asyncio.ensure_future(forwarder.start(self.config.host))
            try:
                await asyncio.wait_for(listening.wait(), timeout=6)
            except asyncio.TimeoutError:
                task.cancel()
                raise RuntimeError(
                    f"No se pudo abrir el puerto local {self.config.local_video_port} "
                    "(¿está ocupado por otro programa?)"
                )
            await task

        try:
            loop.run_until_complete(serve())
        except Exception as exc:
            self._error = _friendly(exc)
            self._ready.set()
        finally:
            try:
                loop.run_until_complete(loop.shutdown_asyncgens())
            except Exception:
                pass
            loop.close()

    # ---- CLI fallback ---------------------------------------------------
    def _start_cli_fallback(self, reason: str = "") -> None:
        cmd = [
            part.format(
                local=self.config.local_video_port,
                device=self.config.device_video_port,
            )
            for part in self.config.tunnel_command
        ]
        import shutil

        if shutil.which(cmd[0]) is None:
            self._error = (
                "No encuentro pymobiledevice3 y el túnel USB no está disponible. "
                "Reinstala la aplicación."
            )
            return

        try:
            self._proc = subprocess.Popen(
                cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        except Exception as exc:
            self._error = f"No se pudo abrir el túnel USB: {exc}"
            return

        self._wait_for_port()

        if self._proc.poll() is not None:
            self._proc = None
            self._error = (
                "El túnel USB se cerró al arrancar. Comprueba que el iPhone "
                "está conectado, desbloqueado y con «Confiar en este equipo»."
            )

    def _wait_for_port(self, timeout: float = 6.0) -> None:
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                with socket.create_connection(
                    (self.config.host, self.config.local_video_port), timeout=0.4
                ):
                    return
            except OSError:
                if self._proc is not None and self._proc.poll() is not None:
                    return
                time.sleep(0.2)


def _friendly(exc: Exception) -> str:
    text = str(exc) or exc.__class__.__name__
    low = text.lower()
    if "refused" in low or "connect" in low and "27015" in low:
        return (
            "No puedo hablar con el servicio USB de Apple. Instala «Apple Devices» "
            "o iTunes y comprueba que el iPhone está conectado."
        )
    return text
