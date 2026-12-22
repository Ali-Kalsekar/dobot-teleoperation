"""Botswain's side of the bridge link (bridge.py): newline-delimited JSON over one TCP socket.

Requests carry an id and get one reply ({"type": "reply", "id", "ok", ...}); "velocity" is fire-and-forget (it goes
out every state packet). The bridge pushes {"type": "state", ...} on its own; on_state() runs on this link's reader
thread for every one.
"""

from __future__ import annotations

import itertools
import json
import logging
import socket
import threading
from collections.abc import Callable

from botswain.drivers.base import DriverError

log = logging.getLogger(__name__)

NO_LINK = -201
TIMEOUT = -202
REFUSED = -203
HINT = ("start the bridge in Addverb's ROS 2 container (python3 bridge.py, after cobot_control.launch.py) and check "
        "connection.ip / ports.bridge in the robot config")


class BridgeLink:
    def __init__(self, ip: str, port: int, on_state: Callable[[dict], None], timeout_s: float = 2.0) -> None:
        self.ip, self.port = ip, port
        self.on_state = on_state
        self.timeout_s = timeout_s
        self._sock: socket.socket | None = None
        self._ids = itertools.count(1)
        self._pending: dict[int, tuple[threading.Event, list]] = {}
        self._lock = threading.Lock()  # one writer at a time
        self._reader: threading.Thread | None = None
        self.errors: list[str] = []  # failures the bridge reported without being asked (a refused velocity)

    @property
    def connected(self) -> bool:
        return self._sock is not None

    def connect(self) -> None:
        try:
            sock = socket.create_connection((self.ip, self.port), timeout=self.timeout_s)
        except OSError as e:
            raise DriverError(NO_LINK, f"no bridge at {self.ip}:{self.port} ({e})", HINT) from e
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.settimeout(None)
        self._sock = sock
        self._reader = threading.Thread(target=self._read, args=(sock,), name="syncro-bridge", daemon=True)
        self._reader.start()

    def close(self) -> None:
        sock, self._sock = self._sock, None
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        for event, _ in list(self._pending.values()):
            event.set()  # callers waiting on a reply see "link lost" instead of waiting out the timeout

    def send(self, op: str, **args) -> None:
        """Fire and forget (velocity)."""
        self._write({"op": op, **args})

    def call(self, op: str, timeout_s: float | None = None, **args) -> dict:
        """Send a request and wait for its reply. Raises DriverError if the link fails or the bridge refuses."""
        rid = next(self._ids)
        event, box = threading.Event(), []
        self._pending[rid] = (event, box)
        try:
            self._write({"op": op, "id": rid, **args})
            if not event.wait(timeout_s or self.timeout_s):
                raise DriverError(TIMEOUT, f"bridge did not answer {op} within {timeout_s or self.timeout_s:g} s",
                                  "is ROS 2 still running in the container?")
        finally:
            self._pending.pop(rid, None)
        if not box:
            raise DriverError(NO_LINK, f"link to the bridge lost during {op}", HINT)
        reply = box[0]
        if not reply.get("ok"):
            raise DriverError(REFUSED, f"{op} refused: {reply.get('error', '?')}", "see the bridge's console")
        return reply

    def _write(self, msg: dict) -> None:
        sock = self._sock
        if sock is None:
            raise DriverError(NO_LINK, f"{msg['op']}: not connected to the bridge", "press Connect")
        try:
            with self._lock:
                sock.sendall((json.dumps(msg) + "\n").encode())
        except OSError as e:
            self.close()
            raise DriverError(NO_LINK, f"link to the bridge lost ({e})", HINT) from e

    def _read(self, sock: socket.socket) -> None:
        buf = b""
        try:
            while self._sock is sock:
                chunk = sock.recv(1 << 20)
                if not chunk:
                    break
                buf += chunk
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    if line.strip():
                        self._dispatch(json.loads(line))
        except (OSError, ValueError) as e:
            if self._sock is sock:
                log.warning("bridge link lost: %s", e)
        finally:
            if self._sock is sock:
                self.close()

    def _dispatch(self, msg: dict) -> None:
        kind = msg.get("type")
        if kind == "state":
            try:
                self.on_state(msg)
            except Exception:
                log.exception("state handler crashed")
        elif kind == "reply":
            waiting = self._pending.get(msg.get("id"))
            if waiting is not None:
                waiting[1].append(msg)
                waiting[0].set()
            elif not msg.get("ok"):
                self.errors.append(f"{msg.get('op')}: {msg.get('error')}")
                log.error("bridge: %s failed: %s", msg.get("op"), msg.get("error"))
