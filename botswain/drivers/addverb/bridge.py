"""Botswain bridge for the Addverb Syncro: runs INSIDE Addverb's ROS 2 Humble Docker, not in Botswain.

Botswain runs on Windows without ROS; the Syncro is driven through Addverb's ROS 2 controllers. This node is the
whole translation, and nothing more: one TCP client (Botswain), newline-delimited JSON, Addverb's documented
topics and services only (Syncro_5 repo, cobot_ros2/control.md and the Syncro 5 user manual, chapter 14):

  /joint_states                              sensor_msgs/JointState            -> pushed to Botswain as "state"
  /dynamic_joint_states                      control_msgs/DynamicJointState    robot_state/state (0 none, 1 base,
                                                                                2 motion, 3 error) -> "state"
  /velocity_controller/commands              std_msgs/Float64MultiArray        <- "velocity" (rad/s, 6 joints)
  /controller_manager/switch_controller      controller_manager_msgs/SwitchController  <- enable / disable / drag
  /controller_manager/list_controllers       controller_manager_msgs/ListControllers   -> "state".controllers
  /gripper_controller/command                addverb_cobot_msgs/srv/Gripper    <- "gripper"
  /cobot_services/error_recovery_srv         std_srvs/Trigger                  <- "recover"
  /robot_description (latched)               std_msgs/String                   -> "model" (URDF + meshes)

Safety in the bridge itself: the velocity controller keeps the last velocity until told otherwise, so a velocity
older than WATCHDOG_S is replaced by zeros, and a lost or replaced client gets zeros at once.

Run (in Addverb's ROS 2 container, after `ros2 launch addverb_cobot_control cobot_control.launch.py`):
    source install/setup.bash
    python3 bridge.py --port 47000
Python 3.10 (Humble): no syntax newer than that here.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import socket
import threading
import time

import rclpy
from controller_manager_msgs.srv import ListControllers, SwitchController
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64MultiArray, String
from std_srvs.srv import Trigger

VERSION = 1
WATCHDOG_S = 0.15  # a velocity this old is replaced by zeros (Botswain sends one every state packet, ~10 ms)
SERVICE_TIMEOUT_S = 5.0
STATE_PERIOD_S = 0.008  # at most 125 state messages a second to Botswain
VELOCITY = "velocity_controller"
DRAG = "free_drive_controller"
GRIPPER = "gripper_controller"
# Every controller that commands the joints (Addverb's homing.py list): only one of them may be active.
MOTION_CONTROLLERS = ["velocity_controller", "effort_controller", "gravity_comp_effort_controller",
                      "free_drive_controller", "recorder_controller", "ptp_joint_controller", "ptp_tcp_controller",
                      "joint_jogging_controller", "cartesian_jogging_controller", "joint_impedance_controller",
                      "cartesian_impedance_controller"]


def joint_order(names: list[str]) -> list[int] | None:
    """Indexes of joint 1..6 in a JointState, whatever the spelling (Joint_1, joint1)."""
    key = {n.lower().replace("_", ""): i for i, n in enumerate(names)}
    idx = [key.get(f"joint{j}") for j in range(1, 7)]
    return None if None in idx else idx


class Bridge(Node):
    def __init__(self) -> None:
        super().__init__("botswain_bridge")
        group = ReentrantCallbackGroup()
        self._vel_pub = self.create_publisher(Float64MultiArray, "/velocity_controller/commands", 10)
        self._switch = self.create_client(SwitchController, "/controller_manager/switch_controller",
                                          callback_group=group)
        self._list = self.create_client(ListControllers, "/controller_manager/list_controllers", callback_group=group)
        self._recover = self.create_client(Trigger, "/cobot_services/error_recovery_srv", callback_group=group)
        self._gripper = None  # addverb_cobot_msgs is imported only when used: the bridge runs without the gripper
        self.create_subscription(JointState, "/joint_states", self._on_joints, 10, callback_group=group)
        try:
            from control_msgs.msg import DynamicJointState

            self.create_subscription(DynamicJointState, "/dynamic_joint_states", self._on_dynamic, 10,
                                     callback_group=group)
        except ImportError:
            self.get_logger().warn("control_msgs missing: robot_state (error flag) will not be reported")
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(String, "/robot_description", self._on_description, latched, callback_group=group)
        self.create_timer(0.02, self._watchdog, callback_group=group)
        self.create_timer(1.0, self._poll_controllers, callback_group=group)

        self.description = ""
        self.robot_state: int | None = None
        self.controllers: list[str] = []  # active ones
        self._order: list[int] | None = None
        self._client: socket.socket | None = None
        self._send_lock = threading.Lock()
        self._last_vel_t = 0.0
        self._moving = False  # the last velocity sent was not all zeros
        self._last_state_t = 0.0

    # ---- ROS side ----

    def _on_joints(self, msg: JointState) -> None:
        if self._order is None:
            self._order = joint_order(list(msg.name))
            if self._order is None:
                self.get_logger().error(f"no joint1..joint6 in /joint_states: {list(msg.name)}")
                return
        now = time.monotonic()
        if now - self._last_state_t < STATE_PERIOD_S:
            return
        self._last_state_t = now
        q = [msg.position[i] for i in self._order]
        qd = [msg.velocity[i] for i in self._order] if len(msg.velocity) == len(msg.name) else []
        self.send({"type": "state", "q": q, "qd": qd, "robot_state": self.robot_state,
                   "controllers": self.controllers, "stamp": msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9})

    def _on_dynamic(self, msg) -> None:
        for name, values in zip(msg.joint_names, msg.interface_values):
            if name == "robot_state" and "state" in values.interface_names:
                self.robot_state = int(values.values[values.interface_names.index("state")])

    def _on_description(self, msg: String) -> None:
        self.description = msg.data

    def _watchdog(self) -> None:
        if self._moving and time.monotonic() - self._last_vel_t > WATCHDOG_S:
            self.velocity([0.0] * 6)
            self.get_logger().warn("no velocity from Botswain for 150 ms: zeros sent")

    def _poll_controllers(self) -> None:
        if not self._list.service_is_ready():
            return
        future = self._list.call_async(ListControllers.Request())
        future.add_done_callback(lambda f: self._set_controllers(f.result()))

    def _set_controllers(self, result) -> None:
        if result is not None:
            self.controllers = [c.name for c in result.controller if c.state == "active"]

    def velocity(self, qd: list[float]) -> None:
        if len(qd) != 6 or not all(abs(v) < 10.0 for v in qd):  # also refuses NaN
            raise ValueError(f"velocity must be 6 finite values in rad/s, got {qd!r}")
        self._vel_pub.publish(Float64MultiArray(data=[float(v) for v in qd]))
        self._last_vel_t = time.monotonic()
        self._moving = any(v != 0.0 for v in qd)

    def _call(self, client, request):
        if not client.wait_for_service(timeout_sec=SERVICE_TIMEOUT_S):
            raise RuntimeError(f"service {client.srv_name} not available (is cobot_control.launch.py running?)")
        done = threading.Event()
        future = client.call_async(request)
        future.add_done_callback(lambda _: done.set())
        if not done.wait(SERVICE_TIMEOUT_S):
            raise RuntimeError(f"no answer from {client.srv_name} within {SERVICE_TIMEOUT_S:g} s")
        return future.result()

    def switch(self, activate: list[str]) -> None:
        """Make `activate` the only active motion controller(s); the gripper controller is left as it is."""
        req = SwitchController.Request()
        req.activate_controllers = [c for c in activate if c not in self.controllers]
        req.deactivate_controllers = [c for c in self.controllers if c in MOTION_CONTROLLERS and c not in activate]
        if not req.activate_controllers and not req.deactivate_controllers:
            return
        req.strictness = SwitchController.Request.BEST_EFFORT
        if not self._call(self._switch, req).ok:
            raise RuntimeError(f"controller switch refused (activate {req.activate_controllers}, "
                               f"deactivate {req.deactivate_controllers})")
        self._set_controllers(self._call(self._list, ListControllers.Request()))

    def gripper(self, position: float, force: float) -> str:
        from addverb_cobot_msgs.srv import Gripper

        if self._gripper is None:
            self._gripper = self.create_client(Gripper, "/gripper_controller/command",
                                               callback_group=ReentrantCallbackGroup())
        if GRIPPER not in self.controllers:
            self.switch_extra(GRIPPER)
        req = Gripper.Request()
        req.position, req.grasp_force = float(position), float(force)
        res = self._call(self._gripper, req)
        if not res.success:
            raise RuntimeError(f"gripper refused: {res.message}")
        return res.message

    def switch_extra(self, name: str) -> None:
        req = SwitchController.Request()
        req.activate_controllers = [name]
        req.strictness = SwitchController.Request.BEST_EFFORT
        if not self._call(self._switch, req).ok:
            raise RuntimeError(f"could not activate {name}")
        self._set_controllers(self._call(self._list, ListControllers.Request()))

    def recover(self) -> str:
        res = self._call(self._recover, Trigger.Request())
        if not res.success:
            raise RuntimeError(f"error recovery failed: {res.message}")
        return res.message

    def model(self) -> dict:
        """The URDF the controllers run with and every mesh it names (package:// resolved here, where ROS is)."""
        from ament_index_python.packages import get_package_share_directory

        if not self.description:
            raise RuntimeError("no /robot_description yet (is cobot_control.launch.py running?)")
        meshes = {}
        for uri in sorted(set(_package_uris(self.description))):
            pkg, rel = uri[len("package://"):].split("/", 1)
            with open(os.path.join(get_package_share_directory(pkg), rel), "rb") as f:
                meshes[uri] = base64.b64encode(f.read()).decode("ascii")
        return {"urdf": self.description, "meshes": meshes}

    # ---- Botswain side ----

    def send(self, msg: dict) -> None:
        client = self._client
        if client is None:
            return
        try:
            with self._send_lock:
                client.sendall((json.dumps(msg) + "\n").encode())
        except OSError:
            self.drop(client)

    def drop(self, client: socket.socket) -> None:
        if self._client is client:
            self._client = None
            self.velocity([0.0] * 6)
            self.get_logger().info("Botswain disconnected: zeros sent")
        try:
            client.close()
        except OSError:
            pass

    def serve(self, port: int) -> None:
        server = socket.create_server(("0.0.0.0", port))
        self.get_logger().info(f"Botswain bridge v{VERSION} on port {port}")
        while rclpy.ok():
            client, addr = server.accept()
            client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            old, self._client = self._client, client
            if old is not None:
                self.drop(old)  # one Botswain at a time: the newest wins, the old one's motion stops
            self.velocity([0.0] * 6)
            self.get_logger().info(f"Botswain connected from {addr[0]}")
            threading.Thread(target=self._read, args=(client,), daemon=True).start()

    def _read(self, client: socket.socket) -> None:
        buf = b""
        try:
            while self._client is client:
                chunk = client.recv(65536)
                if not chunk:
                    break
                buf += chunk
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    if line.strip():
                        self._handle(json.loads(line))
        except (OSError, ValueError) as e:
            self.get_logger().warn(f"link to Botswain lost: {e}")
        finally:
            self.drop(client)

    def _handle(self, msg: dict) -> None:
        """velocity and stop run here, at once. Everything else can wait seconds on a ROS service, so it runs on its
        own thread: a STOP must never queue behind a gripper or a controller switch."""
        op = msg.get("op")
        if op == "velocity":  # the hot path: no reply unless it fails
            try:
                self.velocity(msg["qd"])
            except (ValueError, KeyError, TypeError) as e:
                self.velocity([0.0] * 6)
                self.send({"type": "reply", "id": msg.get("id"), "ok": False, "op": op, "error": str(e)})
            return
        if op == "stop":
            self._do(msg)
            return
        threading.Thread(target=self._do, args=(msg,), daemon=True).start()

    def _do(self, msg: dict) -> None:
        op, rid = msg.get("op"), msg.get("id")
        try:
            if op == "hello":
                result = {"version": VERSION, "controllers": self.controllers}
            elif op == "stop":
                self.velocity([0.0] * 6)
                result = {}
            elif op == "enable":
                self.velocity([0.0] * 6)
                self.switch([VELOCITY])
                result = {"controllers": self.controllers}
            elif op == "disable":
                self.velocity([0.0] * 6)
                self.switch([])
                result = {"controllers": self.controllers}
            elif op == "drag":
                self.velocity([0.0] * 6)
                self.switch([DRAG] if msg.get("on") else [VELOCITY])
                result = {"controllers": self.controllers}
            elif op == "gripper":
                result = {"message": self.gripper(msg["position"], msg.get("force", 100.0))}
            elif op == "recover":
                self.velocity([0.0] * 6)
                result = {"message": self.recover()}
            elif op == "model":
                result = self.model()
            else:
                raise ValueError(f"unknown op {op!r}")
            self.send({"type": "reply", "id": rid, "ok": True, **result})
        except Exception as e:  # noqa: BLE001 -- every failure goes back to Botswain as text
            self.get_logger().error(f"{op}: {e}")
            self.send({"type": "reply", "id": rid, "ok": False, "op": op, "error": str(e)})


def _package_uris(urdf: str) -> list[str]:
    out, start = [], 0
    while (i := urdf.find("package://", start)) != -1:
        end = urdf.find('"', i)
        out.append(urdf[i:end])
        start = end
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Botswain bridge for the Addverb Syncro (ROS 2 Humble)")
    parser.add_argument("--port", type=int, default=47000)
    args = parser.parse_args()
    rclpy.init()
    node = Bridge()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    threading.Thread(target=executor.spin, daemon=True).start()
    try:
        node.serve(args.port)
    except KeyboardInterrupt:
        pass
    finally:
        node.velocity([0.0] * 6)
        time.sleep(0.05)
        rclpy.shutdown()


if __name__ == "__main__":
    main()
