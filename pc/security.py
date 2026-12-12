"""Authenticated, encrypted transport for the Wi-Fi video stream.

The iPhone and the PC share a pairing code (shown by the iPhone app). From it
both sides derive a master key, run a mutual challenge/response handshake and
then exchange AES-GCM frames.

Design notes
------------
* The pairing code carries the entropy (the iPhone generates 16 random bytes
  and renders 26 base32 characters). The PC never invents a short PIN.
* The handshake is mutual: the PC proves it knows the code and the iPhone
  proves it too, so a rogue host cannot impersonate the phone.
* Every frame is encrypted with AES-256-GCM and a monotonic 96-bit nonce.
  Truncated, reordered or tampered frames are rejected, never rendered.
* Nothing is exposed to the public Internet by default: the phone only
  accepts a paired client, and the PC only starts a secure session when the
  user enters the code.

This module is transport-only. It is unit tested against a mock server; the
Swift counterpart in ios/BroadcastExtension/Security.swift implements the
same handshake.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import socket
import struct
from dataclasses import dataclass
from typing import Any

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

MAGIC = "ISB1"
PROTOCOL = 1
MAX_HANDSHAKE = 8192
MAX_SECURE_FRAME = 16 * 1024 * 1024
PAIRING_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"


class SecurityError(RuntimeError):
    """Handshake failure, wrong pairing code or tampered frame."""


# ---- pairing code -------------------------------------------------------
def normalize_pairing_code(code: str) -> str:
    """Uppercase, strip separators and the IB prefix.

    Swift's ``PairingCode.normalize`` does the same, so both sides derive the
    same key from a code the user reads/copies in any formatting.
    """
    cleaned = "".join(ch for ch in code.upper() if ch.isalnum())
    if cleaned.startswith("IB") and len(cleaned) > 2:
        cleaned = cleaned[2:]
    return cleaned


def pairing_key(code: str) -> bytes:
    normalized = normalize_pairing_code(code)
    if len(normalized) < 16:
        raise SecurityError(
            "El código de emparejamiento es demasiado corto "
            "(usa el código que muestra el iPhone)."
        )
    return hashlib.sha256(normalized.encode("ascii")).digest()


def format_pairing_code(raw: bytes) -> str:
    """Turns 16 random bytes into the user-facing IB-XXXX-… code."""
    text = base64.b32encode(raw).decode("ascii").rstrip("=")
    groups = [text[i : i + 4] for i in range(0, len(text), 4)]
    return "IB-" + "-".join(groups)


def validate_pairing_code(code: str) -> bool:
    normalized = normalize_pairing_code(code)
    return len(normalized) >= 16 and all(ch in PAIRING_ALPHABET for ch in normalized)


# ---- key schedule -------------------------------------------------------
def _master_key(code: str, salt: bytes) -> bytes:
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        info=b"iPhoneBridge v1 pairing",
    ).derive(pairing_key(code))


def _session_keys(code: str, salt: bytes, transcript: bytes) -> tuple[bytes, bytes]:
    master = _master_key(code, salt)
    to_phone = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=transcript,
        info=b"iPhoneBridge v1 client->phone",
    ).derive(master)
    to_pc = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=transcript,
        info=b"iPhoneBridge v1 phone->client",
    ).derive(master)
    return to_phone, to_pc


def _nonce(sequence: int) -> bytes:
    return b"\x00\x00\x00\x00" + sequence.to_bytes(8, "big")


# ---- socket helpers -----------------------------------------------------
def _recv_exact(sock: socket.socket, count: int) -> bytes:
    data = bytearray()
    while len(data) < count:
        chunk = sock.recv(count - len(data))
        if not chunk:
            raise ConnectionError("la conexión se cerró durante el protocolo")
        data.extend(chunk)
    return bytes(data)


def _send_json(sock: socket.socket, payload: dict[str, Any]) -> None:
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    sock.sendall(struct.pack(">I", len(body)) + body)


def _recv_json(sock: socket.socket) -> dict[str, Any]:
    (length,) = struct.unpack(">I", _recv_exact(sock, 4))
    if length > MAX_HANDSHAKE:
        raise SecurityError("mensaje de emparejamiento demasiado grande")
    body = _recv_exact(sock, length)
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SecurityError("respuesta de emparejamiento inválida") from exc
    if not isinstance(payload, dict):
        raise SecurityError("respuesta de emparejamiento inválida")
    return payload


# ---- server side (used by tests and as protocol documentation) ----------
@dataclass
class ServerSession:
    """Server half of the handshake. The iOS Swift code mirrors this."""

    code: str
    send_key: bytes
    recv_key: bytes
    send_seq: int = 0
    recv_seq: int = 0

    @classmethod
    def accept(cls, sock: socket.socket, code: str) -> "ServerSession":
        hello = _recv_json(sock)
        if hello.get("magic") != MAGIC or hello.get("type") != "hello":
            raise SecurityError("saludo inválido")
        client_nonce = bytes.fromhex(str(hello.get("nonce", "")))
        if len(client_nonce) < 16:
            raise SecurityError("nonce del cliente inválido")

        import os

        server_nonce = os.urandom(16)
        salt = os.urandom(16)
        _send_json(
            sock,
            {
                "magic": MAGIC,
                "type": "challenge",
                "v": PROTOCOL,
                "nonce": server_nonce.hex(),
                "salt": salt.hex(),
            },
        )

        auth = _recv_json(sock)
        if auth.get("type") != "auth":
            raise SecurityError("se esperaba la prueba del cliente")
        master = _master_key(code, salt)
        transcript = client_nonce + server_nonce
        expected = hmac.new(
            master, b"client" + transcript, hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected, str(auth.get("proof", ""))):
            _send_json(sock, {"magic": MAGIC, "type": "error", "reason": "bad_token"})
            raise SecurityError("código de emparejamiento incorrecto")

        server_proof = hmac.new(
            master, b"server" + transcript, hashlib.sha256
        ).hexdigest()
        _send_json(
            sock, {"magic": MAGIC, "type": "auth_ok", "proof": server_proof}
        )
        # _session_keys returns (client->phone, phone->client).
        recv_key, send_key = _session_keys(code, salt, transcript)
        return cls(code=code, send_key=send_key, recv_key=recv_key)

    def encrypt(self, plaintext: bytes) -> bytes:
        ciphertext = AESGCM(self.send_key).encrypt(
            _nonce(self.send_seq), plaintext, _nonce(self.send_seq)
        )
        self.send_seq += 1
        return struct.pack(">I", len(ciphertext)) + ciphertext

    def decrypt_frame(self, frame: bytes) -> bytes:
        sequence = self.recv_seq
        self.recv_seq += 1
        return AESGCM(self.recv_key).decrypt(
            _nonce(sequence), frame, _nonce(sequence)
        )


class SecureSocket:
    """Socket-like wrapper that decrypts incoming AES-GCM frames.

    ``VideoReceiver`` only needs ``recv``/``settimeout``/``close``, so the
    existing streaming code is reused unchanged.
    """

    def __init__(
        self,
        sock: socket.socket,
        recv_key: bytes,
        send_key: bytes,
        send_seq: int = 0,
        recv_seq: int = 0,
    ) -> None:
        self._sock = sock
        self._aes_recv = AESGCM(recv_key)
        self._aes_send = AESGCM(send_key)
        self._send_seq = send_seq
        self._recv_seq = recv_seq
        self._plain = bytearray()
        # Bytes read from the socket but not yet a complete encrypted frame.
        # Keeping them here is essential: a Wi-Fi hiccup or a timeout must not
        # throw away half a header/ciphertext and desynchronise the stream.
        self._wire = bytearray()

    def settimeout(self, value: float | None) -> None:
        self._sock.settimeout(value)

    def gettimeout(self) -> float | None:
        return self._sock.gettimeout()

    def _fill(self) -> bool:
        chunk = self._sock.recv(65536)
        if not chunk:
            return False
        self._wire.extend(chunk)
        return True

    def _decode_one(self) -> bool:
        if len(self._wire) < 4:
            return False
        (length,) = struct.unpack(">I", self._wire[:4])
        if length < 16 or length > MAX_SECURE_FRAME:
            raise SecurityError("trama cifrada de tamaño inválido")
        total = 4 + length
        if len(self._wire) < total:
            return False
        ciphertext = bytes(self._wire[4:total])
        del self._wire[:total]
        sequence = self._recv_seq
        self._recv_seq += 1
        try:
            self._plain.extend(
                self._aes_recv.decrypt(
                    _nonce(sequence), ciphertext, _nonce(sequence)
                )
            )
        except Exception as exc:  # InvalidTag and friends
            raise SecurityError("trama alterada o reenviada") from exc
        return True

    def recv(self, count: int) -> bytes:
        while not self._plain:
            if not self._decode_one():
                if not self._fill():
                    return b""
        data = bytes(self._plain[:count])
        del self._plain[:count]
        return data

    def sendall(self, data: bytes) -> None:
        nonce = _nonce(self._send_seq)
        ciphertext = self._aes_send.encrypt(nonce, data, nonce)
        self._send_seq += 1
        self._sock.sendall(struct.pack(">I", len(ciphertext)) + ciphertext)

    def close(self) -> None:
        try:
            self._sock.close()
        except OSError:
            pass


def connect_secure(
    host: str,
    port: int,
    code: str,
    timeout: float = 5.0,
) -> SecureSocket:
    """Connects, authenticates both directions and returns the secure stream."""
    if not validate_pairing_code(code):
        raise SecurityError(
            "El código debe tener al menos 16 caracteres del código del iPhone."
        )
    import os

    sock = socket.create_connection((host, port), timeout=timeout)
    try:
        client_nonce = os.urandom(16)
        _send_json(
            sock,
            {
                "magic": MAGIC,
                "type": "hello",
                "v": PROTOCOL,
                "nonce": client_nonce.hex(),
            },
        )
        challenge = _recv_json(sock)
        if challenge.get("magic") != MAGIC or challenge.get("type") != "challenge":
            raise SecurityError("el iPhone rechazó el saludo")
        server_nonce = bytes.fromhex(str(challenge.get("nonce", "")))
        salt = bytes.fromhex(str(challenge.get("salt", "")))
        if len(server_nonce) < 16 or len(salt) < 16:
            raise SecurityError("desafío del iPhone inválido")

        transcript = client_nonce + server_nonce
        master = _master_key(code, salt)
        proof = hmac.new(master, b"client" + transcript, hashlib.sha256).hexdigest()
        _send_json(sock, {"magic": MAGIC, "type": "auth", "proof": proof})

        result = _recv_json(sock)
        if result.get("type") != "auth_ok":
            reason = result.get("reason", "auth_failed")
            if reason == "bad_token":
                raise SecurityError("código de emparejamiento incorrecto")
            raise SecurityError(f"el iPhone rechazó la conexión ({reason})")
        expected = hmac.new(
            master, b"server" + transcript, hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected, str(result.get("proof", ""))):
            raise SecurityError("el iPhone no pudo demostrar el código")

        send_key, recv_key = _session_keys(code, salt, transcript)
        sock.settimeout(timeout)
        return SecureSocket(sock, recv_key=recv_key, send_key=send_key)
    except BaseException:
        try:
            sock.close()
        except OSError:
            pass
        raise
