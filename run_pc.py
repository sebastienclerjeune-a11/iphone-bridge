import os
import sys

# Hidden self-test used by the packaging step: verifies that the heavy,
# dynamically-imported parts work *inside* the frozen .exe.
if "--selftest" in sys.argv:
    failures = 0

    def check(label, fn):
        global failures
        try:
            fn()
        except Exception as exc:  # pragma: no cover - diagnostic path
            failures += 1
            lines.append(f"{label}: ERROR {exc!r}")
        else:
            lines.append(f"{label}: ok")

    lines = []
    check("pymobiledevice3", lambda: __import__("pymobiledevice3.usbmux"))
    check(
        "tcp_forwarder",
        lambda: __import__("pymobiledevice3.tcp_forwarder", fromlist=["x"]),
    )
    check("pyimg4_metadata", lambda: __import__("importlib.metadata", fromlist=["x"]).version("pyimg4"))
    check("decoder", lambda: __import__("pc.decoder", fromlist=["x"]).H264Decoder(160).decode(b""))
    check("usb_tunnel", lambda: __import__("pc.usb_tunnel", fromlist=["x"]))
    # This is the import chain that used to crash the frozen .exe with
    # "No package metadata was found for pyimg4".
    check("usb_hid", lambda: __import__("pc.usb_hid", fromlist=["x"]))
    check(
        "crypto",
        lambda: __import__("cryptography.hazmat.primitives.ciphers.aead", fromlist=["x"]),
    )
    check("security", lambda: __import__("pc.security", fromlist=["x"]))
    check("app_module", lambda: __import__("pc.app", fromlist=["x"]))

    def check_assets():
        from pc.resources import asset_path

        if not asset_path("iPhoneBridge.png").exists():
            raise RuntimeError("icon asset missing")

    check("assets", check_assets)
    if failures:
        lines.append(f"RESULT: FAIL ({failures})")
    else:
        lines.append("RESULT: PASS")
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
