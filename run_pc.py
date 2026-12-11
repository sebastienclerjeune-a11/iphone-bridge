import os
import sys

# Hidden self-test used by the packaging step: verifies that the heavy,
# dynamically-imported parts work *inside* the frozen .exe.
if "--selftest" in sys.argv:
    lines = []
    try:
        from pymobiledevice3 import usbmux  # noqa: F401
        lines.append("pymobiledevice3: ok")
        from pymobiledevice3.tcp_forwarder import UsbmuxTcpForwarder  # noqa: F401
        lines.append("tcp_forwarder: ok")
        from pc.decoder import H264Decoder
        H264Decoder(160).decode(b"")
        lines.append("decoder: ok")
        from pc.usb_tunnel import UsbTunnel  # noqa: F401
        lines.append("usb_tunnel: ok")
    except Exception as exc:  # pragma: no cover - diagnostic path
        lines.append(f"ERROR: {exc!r}")
    target = os.path.join(os.path.dirname(sys.executable), "selftest.txt")
    try:
        with open(target, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
    except OSError:
        pass
    sys.exit(0)

from pc.app import run  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(run())
