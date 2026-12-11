from __future__ import annotations

import shutil
import socket
import subprocess
import time

from .config import Config


class UsbTunnel:
    """Opens a PC port that usbmuxd forwards to a port on the iPhone over USB.

    Requires either ``pymobiledevice3`` or ``go-ios`` on PATH (see README).
    """

    def __init__(self, config: Config):
        self.config = config
        self._proc: subprocess.Popen | None = None

    def start(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            return

        cmd = [
            part.format(
                local=self.config.local_video_port,
                device=self.config.device_video_port,
            )
            for part in self.config.tunnel_command
        ]

        if shutil.which(cmd[0]) is None:
            raise RuntimeError(
                f"No encuentro '{cmd[0]}'. Instala pymobiledevice3 "
                "(`pip install pymobiledevice3`) o ajusta `tunnel_command` "
                "en config.json para usar go-ios."
            )

        self._proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self._wait_for_port()

        if self._proc.poll() is not None:
            self._proc = None
            raise RuntimeError(
                "El túnel USB se cerró al arrancar. Comprueba que el iPhone "
                "está conectado, desbloqueado y con «Confiar en este equipo»; "
                "e instala los drivers de Apple (iTunes / Apple Devices)."
            )

    def _wait_for_port(self, timeout: float = 6.0) -> None:
        """Best-effort wait. The iPhone may not be broadcasting yet, so a
        timeout is not fatal: the receiver keeps retrying."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                with socket.create_connection(
                    (self.config.host, self.config.local_video_port), timeout=0.4
                ):
                    return
            except OSError:
                if self._proc is not None and self._proc.poll() is not None:
                    return  # tunnel exited (usually: no device connected)
                time.sleep(0.2)

    def stop(self) -> None:
        if self._proc is None:
            return
        self._proc.terminate()
        try:
            self._proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self._proc.kill()
        self._proc = None
