"""A pretend Syncro bridge: the same TCP JSON protocol as bridge.py, with joints that integrate the commanded
velocity at 100 Hz. Tests and home development only; it knows nothing about the real Syncro's dynamics.

    .venv\\Scripts\\python -m botswain.drivers.addverb.fake_bridge     (then pick "Addverb Syncro 5 (fake bridge)")
"""

from __future__ import annotations

import base64
import json
import socket
import threading
import time
from pathlib import Path

import numpy as np

ASSETS = Path(__file__).resolve().parents[3] / "assets"
HOME_RAD = np.radians([0.0, 0.0, 90.0, 0.0, -90.0, 0.0])
WATCHDOG_S = 0.15


class FakeBridge:
    def __init__(self, port: int = 0, urdf: Path = ASSETS / "dobot_cr5" / "cr5_robot.urdf") -> None:
        self.q = HOME_RAD.copy()
        self.qd = np.zeros(6)
        self.controllers: list[str] = ["joint_state_broadcaster"]
        self.robot_state = 1
        self.gripper_calls: list[tuple[float, float]] = []
        self.velocity_count = 0
        self.urdf = urdf
        self._vel_t = 0.0
        self._lock = threading.Lock()
        self._server = socket.create_server(("127.0.0.1", port))
        self.port = self._server.getsockname()[1]
        self._client: socket.socket | None = None
        self._quit = threading.Event()
        for target in (self._accept, self._simulate):
            threading.Thread(target=target, daemon=True).start()

    def close(self) -> None:
        self._quit.set()
        self._server.close()
        if self._client is not None:
            self._client.close()

    def _simulate(self) -> None:
        while not self._quit.is_set():
            time.sleep(0.01)
            with self._lock:
                if time.monotonic() - self._vel_t > WATCHDOG_S:
                    self.qd[:] = 0.0
                if "velocity_controller" in self.controllers and self.robot_state != 3:
                    self.q += self.qd * 0.01
                q, rs, ctrl = self.q.tolist(), self.robot_state, list(self.controllers)
            self._send({"type": "state", "q": q, "qd": [], "robot_state": rs, "controllers": ctrl})

    def _accept(self) -> None:
        while not self._quit.is_set():
            try:
                client, _ = self._server.accept()
            except OSError:
                return
            self._client = client
            threading.Thread(target=self._read, args=(client,), daemon=True).start()

    def _send(self, msg: dict) -> None:
        client = self._client
        if client is not None:
            try:
                client.sendall((json.dumps(msg) + "\n").encode())
            except OSError:
                self._client = None

    def _read(self, client: socket.socket) -> None:
        buf = b""
        try:
            while not self._quit.is_set():
                chunk = client.recv(65536)
                if not chunk:
                    break
                buf += chunk
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    self._handle(json.loads(line))
        except OSError:
            pass
        with self._lock:
            self.qd[:] = 0.0

    def _handle(self, msg: dict) -> None:
        op, rid = msg["op"], msg.get("id")
        with self._lock:
            if op == "velocity":
                self.qd = np.asarray(msg["qd"], dtype=float)
                self._vel_t = time.monotonic()
                self.velocity_count += 1
                return
            result: dict = {}
            ok, error = True, ""
            if op in ("stop", "disable", "drag", "enable", "recover"):
                self.qd[:] = 0.0
            if op == "enable":
                self.controllers = ["joint_state_broadcaster", "velocity_controller"]
            elif op == "disable":
                self.controllers = ["joint_state_broadcaster"]
            elif op == "drag":
                self.controllers = ["joint_state_broadcaster",
                                    "free_drive_controller" if msg.get("on") else "velocity_controller"]
            elif op == "recover":
                self.robot_state = 1
            elif op == "gripper":
                self.gripper_calls.append((msg["position"], msg["force"]))
                result = {"message": "success"}
            elif op == "model":
                urdf = self.urdf.read_text(encoding="utf-8")
                meshes = {}
                for name in sorted(set(_mesh_refs(urdf))):
                    meshes[name] = base64.b64encode((self.urdf.parent / name).read_bytes()).decode()
                result = {"urdf": urdf, "meshes": meshes}
            elif op == "hello":
                result = {"version": 1}
            elif op != "stop":
                ok, error = False, f"unknown op {op!r}"
        self._send({"type": "reply", "id": rid, "ok": ok, "op": op, **result, **({"error": error} if error else {})})


def _mesh_refs(urdf: str) -> list[str]:
    import re

    return re.findall(r'filename="([^"]+)"', urdf)


if __name__ == "__main__":
    bridge = FakeBridge(port=47000)
    print(f"fake Syncro bridge on 127.0.0.1:{bridge.port} (Ctrl+C to stop)")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        bridge.close()
