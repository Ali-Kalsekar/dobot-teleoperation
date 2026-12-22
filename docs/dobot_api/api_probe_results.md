# Dobot API probe - 192.168.5.1  (2026-10-22 15:59:12)

No motion command was sent. Tier 1 = read-only, tier 2 = state-changing (no motion), tier 3 = digital outputs.

| Tier | Port | Command | Purpose | Result | Returned | Reply time | Note |
|---|---|---|---|---|---|---|---|
| 1 | 29999 | `RobotMode()` | current robot mode (4 disabled, 5 enabled, 7 running, 9 error) | WORKS | 4 | 1.1 ms |  |
| 1 | 29999 | `GetErrorID()` | active alarm ids per joint/controller | WORKS | [ [], [], [], [], [], [], [] ]  | 2.1 ms |  |
| 1 | 29999 | `GetAngle()` | current joint angles (deg) | WORKS | -0.262944,0.379640,90.254684,0.535672,-90.001328,0.001373 | 2.1 ms |  |
| 1 | 29999 | `GetPose()` | current tool pose (mm, deg) | WORKS | -473.583740,-138.137909,463.222107,178.905228,0.010716,89.667458 | 4.2 ms |  |
| 1 | 29999 | `PositiveSolution(-0.263,0.380,90.255,0.536,-90.001,0.001,0,0)` | forward kinematics of the present joints (pure computation) | WORKS | -473.584669,-138.138115,463.215888,178.904221,0.011055,89.667774 | 240.1 ms |  |
| 1 | 29999 | `InverseSolution(-473.584,-138.138,463.222,178.905,0.011,89.667,0,0)` | inverse kinematics of the present pose (pure computation) | WORKS | -0.263007,0.379688,90.254625,0.535914,-90.001005,0.001760 | 240.2 ms |  |
| 1 | 29999 | `DI(1)` | controller digital input 1 | WORKS | 0 | 7.3 ms |  |
| 1 | 29999 | `DIGroup(1,2,3,4)` | digital inputs 1-4 | WORKS | 0,0,0,0 | 3.9 ms |  |
| 1 | 29999 | `ToolDI(1)` | tool digital input 1 | WORKS | 0 | 3.9 ms |  |
| 1 | 29999 | `ToolDI(2)` | tool digital input 2 | WORKS | 0 | 4.0 ms |  |
| 1 | 29999 | `AI(1)` | controller analog input 1 | WORKS | 0.000000 | 3.9 ms |  |
| 1 | 29999 | `ToolAI(1)` | tool analog input 1 | WORKS | 0.000000 | 3.9 ms |  |
| 1 | 29999 | `GetTerminal485()` | tool RS485 settings (baud, data bits, parity, stop) | WORKS | 0.000000,N,1 | 2.0 ms |  |
| 1 | 29999 | `GetSixForceData()` | six-axis force sensor (needs a sensor) | WORKS | 0.000000,0.000000,0.000000,0.000000,0.000000,0.000000,0,0,0 | 2.1 ms |  |
| 1 | 29999 | `GetInRegs(0,0,1,U16)` | Modbus input register (needs a Modbus master - expected to fail) | ERROR -1: command failed to execute | -1,{},GetInRegs(0,0,1,U16); | 3.1 ms |  |
| 1 | 30003 | `Sync()` | wait until queued motion is finished (nothing queued) | WORKS | 0,{},Sync(); | 15.7 ms |  |
| 1 | 30004 | `(read stream 30004)` | real-time feedback (8 ms) | WORKS | packet size 1440 bytes, magic ok, ~774 packets/s | 0 ms |  |
| 1 | 30005 | `(read stream 30005)` | feedback (200 ms) | WORKS | packet size 1440 bytes, magic ok, ~6 packets/s | 0 ms |  |
| 1 | 30006 | `(read stream 30006)` | feedback (configurable) | WORKS | packet size 12 bytes, magic n/a, ~1 packets/s | 0 ms |  |
| 1 | 22000 | `(tcp connect 22000)` | HTTP tool interface used by Phone2Act for the RS485 gripper | WORKS | - | 0 ms |  |
| 1 | 502 | `(tcp connect 502)` | Modbus TCP | WORKS | - | 0 ms |  |
| 2 | 29999 | `ClearError()` | clear alarms (does not enable) | WORKS | 0,{},ClearError(); | 5.6 ms |  |
| 2 | 29999 | `Pause()` | pause - not in the CR list | ERROR -10000: command does not exist on this firmware | -10000,{},Pause(); | 1.1 ms |  |
| 2 | 29999 | `Continue()` | continue - not in the CR list | ERROR -10000: command does not exist on this firmware | -10000,{},Continue(); | 1.0 ms |  |
| 2 | 29999 | `User(0)` | select user frame 0 | WORKS | 0,{},User(0); | 213.3 ms |  |
| 2 | 29999 | `Tool(0)` | select tool frame 0 | WORKS | 0,{},Tool(0); | 215.6 ms |  |
| 2 | 29999 | `SpeedFactor(20)` | global speed 20 % (your configured value) | WORKS | 0,{},SpeedFactor(20); | 8.3 ms |  |
| 2 | 29999 | `SetToolPower(1)` | tool power - not in the CR list | ERROR -10000: command does not exist on this firmware | -10000,{},SetToolPower(1); | 1.1 ms |  |
| 2 | 29999 | `DragSensivity(1,50)` | drag sensitivity - not in the CR list | ERROR -10000: command does not exist on this firmware | -10000,{},DragSensivity(1,50); | 1.0 ms |  |
| 2 | 29999 | `DOInstant(16,0)` | instant DO - not in the CR list (sets DO16 to 0) | ERROR -10000: command does not exist on this firmware | -10000,{},DOInstant(16,0); | 0.8 ms |  |
| 2 | 29999 | `ToolDOInstant(2,0)` | instant tool DO - not in the CR list | ERROR -10000: command does not exist on this firmware | -10000,{},ToolDOInstant(2,0); | 0.9 ms |  |

## Feedback packet (port 30004) - mode 4 (disabled), DI 0xfffd223c00000000, DO 0x0

| Vector | Offset | Values | Meaning |
|---|---|---|---|
| q_target | 192 | -0.263, 0.380, 90.255, 0.536, -90.001, 0.001 | joint angles the controller is commanding (deg) |
| qd_target | 240 | 0.000, 0.000, 0.000, 0.000, 0.000, 0.000 | joint speeds commanded (deg/s) |
| q_actual | 432 | -0.263, 0.380, 90.255, 0.536, -90.001, 0.001 | joint angles measured, J1..J6 (deg) |
| qd_actual | 480 | -0.009, 0.004, 0.008, 0.003, 0.006, 0.014 | joint speeds measured (deg/s) |
| i_actual | 528 | -0.000, -0.000, 0.000, -0.000, -0.000, -0.000 | joint motor currents (A) |
| tool_actual | 624 | -473.584, -138.138, 463.222, 178.905, 0.011, 89.667 | tool pose measured: x y z (mm) rx ry rz (deg) |
| tcp_speed_actual | 672 | -0.000, 0.000, -0.000, -0.000, -0.000, -0.000 | tool speed measured (mm/s, deg/s) |
| tool_target | 768 | -473.584, -138.138, 463.222, 178.905, 0.011, 89.667 | tool pose being commanded: x y z rx ry rz |
| tcp_speed_target | 816 | 0.000, 0.000, 0.000, 0.000, 0.000, 0.000 | tool speed commanded |
| motor_temp | 864 | 62.000, 60.000, 58.000, 60.000, 61.000, 65.000 | joint motor temperatures (C) |

## Consistency checks

| Check | Result |
|---|---|
| GetAngle() vs feedback q_actual | PASS |
| GetPose() vs feedback tool_actual (x,y,z) | PASS |
| q_target ~ q_actual at rest | PASS |
| tool_target ~ tool_actual at rest (x,y,z) | PASS |
| motor_temp looks like temperatures (0..120 C) | PASS |
| qd_actual ~ 0 at rest | PASS |
| RobotMode() 4 equals feedback mode 4 | PASS |
