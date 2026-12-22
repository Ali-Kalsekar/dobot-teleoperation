# Dobot CR API cross-check

Sources
- Dobot CR TCP/IP protocol (command list, ports 29999 / 30003, firmware 3.5.x): <https://docs.trossenrobotics.com/dobot_cr_cobots_docs/tcpip_protocol/functions.html>
- Dobot's own guide for the newer V4 controller: <https://a.storyblok.com/f/298593/x/ce7fbaa06a/dobot-tcp_ip-remote-control-interface-guide-v4-6-6_20260527_en.pdf>
- The original Phone2Act repo, `src/phone2act_dobot/dobot_hardware_bridge` (the bridge node, read from GitHub).

## What the original Phone2Act bridge actually uses

| What | How | Where |
|---|---|---|
| Move | `ServoP(x,y,z,rx,ry,rz)` + `\r\n`, one per tick | TCP 30003 |
| Clear error | ROS service `ClearError`, retried every 1 s until it returns 0 | `cr_robot_ros2` driver (= `ClearError()` on 29999) |
| Enable | ROS service `EnableRobot`, only **after** ClearError succeeded, retried until 0 | driver (= `EnableRobot()` on 29999) |
| Gripper | **HTTP POST** `http://<controller>:22000/interface/toolDataExchange`, body `{"value":[1,6,1,3,0,0,120,54]}` (close) / `[1,6,1,3,3,232,120,136]` (open) | not a Dobot dashboard command |
| Home | **nothing** - the original has no home and no drag | - |

The gripper bytes are a Modbus-RTU frame: slave 1, function 6 (write register), register `0x0103`, value 0 or 1000, then the CRC16.
`dobot_teleop/gripper.py` builds the same frame (a test checks the bytes are identical). This is almost certainly why DO 1 "switched
but nothing moved" on your robot: the gripper is an RS485 gripper on the tool port, not a digital output.

## Cross-check: what this project sent vs what the controller documents

| Command | In the manufacturer's CR protocol? | Before | Now |
|---|---|---|---|
| `ClearError()` `EnableRobot()` `DisableRobot()` `SpeedFactor(r)` `GetErrorID()` | yes (29999) | used | used. Clear error = GetErrorID, ClearError, then EnableRobot if the arm is no longer enabled (Phone2Act's order) |
| `ServoP(x,y,z,rx,ry,rz)` | yes (30003, send >= 30 ms apart) | used | used at 30 Hz |
| `JointMovJ(j1..j6[,SpeedJ,AccJ])` | yes, but on the **motion port 30003** | sent on 29999 (wrong port) | sent on 30003; its reply is matched by name so a late ServoP reply is never mistaken for it |
| `StartDrag()` `StopDrag()` | yes (29999) | used | used (Hand drag button) |
| `DOInstant` `ToolDOInstant` | **no** - the immediate versions are `DOExecute` / `ToolDOExecute` | used (answered -10000, that is why the log showed it) | `DOExecute` / `ToolDOExecute`, falling back to the queued `DO` / `ToolDO` |
| `SetToolPower` | **no** | used | removed |
| `Pause()` `Continue()` | **no** (only script Pause/Continue) | tried once | removed |
| `RobotMode()` | yes | used | replaced by the mode in the 30004 feedback packet (faster, no round trip) |
| `GetPose()` | yes (`GetPose([user,tool])`), answered -1 on your controller | pose from feedback | pose from feedback |
| `EmergencyStop()` | yes - a real controller E-stop state | not used | **not used on purpose**: the app latches its own stop and sends `DisableRobot()`; `EmergencyStop()` may need a physical reset |

## Functions in the manufacturer's protocol that you can and should consider using

Recommended (cheap, directly useful):
1. **`DOExecute` / `ToolDOExecute`** - already switched to; the correct "immediate output" commands.
2. **`SetCollisionLevel(0-5)` and `PayLoad(weight, inertia)`** - set the payload of the gripper so the controller's collision detection does not raise false alarms during teleop.
3. **`SpeedJ(r)` / `AccJ(r)`** (or the `SpeedJ=`/`AccJ=` options of `JointMovJ`) - to make Home slower or faster independently of `SpeedFactor`.
4. **`GetAngle()`** - a second source of joint angles if the feedback stream is ever unavailable.
5. **`SetCollideDrag(1)`** - lets Hand drag start even when the arm is in an error state.
6. **`DI` / `ToolDI` / `DIGroup`** - read gripper sensors or a physical deadman switch.
7. **`ServoJ(j1..j6)`** - the joint-space twin of `ServoP`. If singularities keep triggering alarms, streaming joints (computed with IK) avoids the controller's own Cartesian solver.

Good to know, optional:
- `PositiveSolution` / `InverseSolution` - the controller's own forward/inverse kinematics (could replace a URDF model entirely).
- `MoveJog(axis)` / `MoveJog()` - jog an axis and stop it.
- `Sync()` - wait until queued commands finished (useful for scripted sequences, not for streaming).
- `RelMovLTool`, `RelMovJTool`, `RelJointMovJ` - relative moves in tool frame / joint space.
- `User(i)` / `Tool(i)` - select a user / tool coordinate system (the proper way to apply a tool length instead of a number in a config file).
- `SetSafeSkin`, `PowerOn`, `ResetRobot` (stops the current execution).
- `ModbusCreate` + `SetHoldRegs` and `SetTerminal485` - controlling the RS485 gripper through the dashboard instead of the HTTP interface (an alternative to the Phone2Act HTTP call).

Not found in the CR document (do not rely on them): `DOInstant`, `ToolDOInstant`, `SetToolPower`, `Pause`, `Continue`, `DragSensivity`, `RelMovL`, any "go home" command (Home is simply `JointMovJ` to the home joints).

Caveat: the Trossen page documents controller firmware 3.5.x. Your controller answered `-10000` to the commands that are missing from that list, which fits that protocol version. If it is newer (V4), `DOInstant` etc. exist and `DOExecute` is not needed; the code falls back automatically either way.
