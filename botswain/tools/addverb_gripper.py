"""Addverb's own gripper on the Syncro, through Addverb's gripper_controller (ROS 2 service, via the bridge).

Addverb's documented interface (user manual 14.6.12): position 0 = close, 1 = open (only 0 and 1 work today) and
a grasp force for closing (their examples use 100.0). Careful: Addverb's own keyboard teleop example sends the
opposite (0.0 for open), so open_position / close_position are tool-config params: check it once in the lab.
The service can take seconds, so commands go out on this tool's own thread: the worker never waits for them.
"""

from __future__ import annotations

import logging
import threading

from botswain.drivers.base import Check, DriverError
from botswain.tools.base import Tool, ToolCaps, ToolStatus

log = logging.getLogger(__name__)


class BridgeGripperPort:
    """The Syncro's tool port: Addverb's gripper service, reached through the bridge link."""

    kind = "addverb"

    def __init__(self, link) -> None:
        self._link = link

    def gripper(self, position: float, force: float) -> str:
        return str(self._link.call("gripper", timeout_s=10.0, position=position, force=force).get("message", ""))


class AddverbGripper(Tool):
    caps = ToolCaps(open_close=True)
    port_kind = "addverb"

    def __init__(self, slave: int = 1, open_position: float = 1.0, close_position: float = 0.0,
                 grasp_force: float = 100.0) -> None:
        self.open_position, self.close_position, self.grasp_force = open_position, close_position, grasp_force
        self._port: BridgeGripperPort | None = None
        self._commanded: float | None = None
        self._text = ""
        self._want: bool | None = None  # newest request; older ones that never went out are dropped
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def connect(self, port) -> None:
        self._port = port
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="addverb-gripper", daemon=True)
        self._thread.start()

    def disconnect(self) -> None:
        self._stop.set()
        self._wake.set()
        self._port = None

    def set_open(self, open: bool) -> None:
        if self._port is None:
            raise DriverError(-1, "gripper not connected", "press Connect")
        self._want = open
        self._commanded = 1.0 if open else 0.0
        self._text = "opening" if open else "closing"
        self._wake.set()

    def status(self) -> ToolStatus:
        return ToolStatus(commanded=self._commanded, text=self._text)  # Addverb's service reports no opening

    def diagnose(self) -> list[Check]:
        return [Check("Gripper", "ok" if self._port else "warn",
                      f"Addverb gripper service, open = {self.open_position:g}, close = {self.close_position:g}, "
                      f"force {self.grasp_force:g}", "" if self._port else "connect first")]

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._wake.wait()
            self._wake.clear()
            want, self._want = self._want, None
            port = self._port
            if want is None or port is None:
                continue
            position = self.open_position if want else self.close_position
            try:
                port.gripper(position, 0.0 if want else self.grasp_force)
                self._text = "open" if want else "closed"
            except DriverError as e:
                self._text = f"failed: {e.message}"
                log.error("gripper %s failed: %s", "open" if want else "close", e)
