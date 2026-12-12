"""LAN discovery for iPhoneBridge Wi-Fi mode.

The PC broadcasts a small UDP probe; the iPhone app answers with its name and
streaming port. This avoids hard-coded IPs and never sends the pairing code
over the network. Discovery carries no secrets and the phone only answers
while the user has enabled Wi-Fi streaming.

Probe (port 5001):
    {"magic": "ISB1", "type": "discover", "v": 1}

Reply (unicast back to the PC):
    {"magic": "ISB1", "type": "announce", "v": 1,
     "name": "iPhone de Ana", "port": 5000}
"""

from __future__ import annotations

import json
import socket
import time
from dataclasses import dataclass

DISCOVERY_PORT = 5001
MAGIC = "ISB1"
MAX_REPLY = 2048


@dataclass(frozen=True)
class DiscoveredDevice:
    name: str
    host: str
    port: int
    version: int = 1

    def label(self) -> str:
        return f"{self.name} — {self.host}:{self.port}"


def _probe() -> bytes:
    return json.dumps(
        {"magic": MAGIC, "type": "discover", "v": 1}, separators=(",", ":")
    ).encode("utf-8")


def discover(
    timeout: float = 2.0,
    port: int = DISCOVERY_PORT,
    broadcast: str = "255.255.255.255",
) -> list[DiscoveredDevice]:
    """Returns the phones that answered within ``timeout`` seconds.

    ``broadcast`` can point at 127.0.0.1 in tests; production uses the
    subnet broadcast address.
    """
    found: dict[tuple[str, int], DiscoveredDevice] = {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("", 0))
        sock.sendto(_probe(), (broadcast, port))
        deadline = time.monotonic() + max(0.1, timeout)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            sock.settimeout(remaining)
            try:
                data, address = sock.recvfrom(MAX_REPLY)
            except socket.timeout:
                break
            except OSError:
                break
            try:
                reply = json.loads(data.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
            if not isinstance(reply, dict):
                continue
            if reply.get("magic") != MAGIC or reply.get("type") != "announce":
                continue
            try:
                stream_port = int(reply.get("port", 5000))
                version = int(reply.get("v", 1))
            except (TypeError, ValueError):
                continue
            if not (0 < stream_port < 65536):
                continue
            name = str(reply.get("name") or "iPhone")
            device = DiscoveredDevice(
                name=name[:64],
                host=address[0],
                port=stream_port,
                version=version,
            )
            found[(device.host, device.port)] = device
    finally:
        sock.close()
    return list(found.values())
