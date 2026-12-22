# UR program probe (M1)

Written by `claude_test/probe_ur_program.py`.

```text
probe 2026-12-22T11:09:31.990+00:00  host 192.168.0.144  program /programs/InnoCORE/Test1.urp
backup scenarios/URRobot/Cell7_144/InnoCORE/Test1.urp: 4 waypoints
  Waypoint_1  [ -93.327,  -53.674, -122.403,  -92.227,  +89.368,   -2.174]
  Waypoint_2  [ -93.318,  -55.551, -110.038, -102.716,  +89.373,   -2.146]
  Waypoint_3  [-107.699,  -55.551, -110.038, -102.716,  +89.373,   -2.146]
  Waypoint_1  [ -93.327,  -53.674, -122.403,  -92.227,  +89.368,   -2.174]

[A] read-only state
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [-107.685,  -55.546, -110.052, -102.707,  +89.373,   -2.147]
  distance to Waypoint_1: 14.358 deg (max joint)

[B] load
  2026-12-22T11:09:32.086+00:00 load '/programs/InnoCORE/Test1.urp' -> 'Loading program: /programs/InnoCORE/Test1.urp, /programs/default_1.installation'
    loaded program: 'Loaded program: /programs/InnoCORE/Test1.urp'
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [-107.684,  -55.547, -110.051, -102.708,  +89.374,   -2.145]

[C] full run
  2026-12-22T11:09:32.090+00:00 play sent
  2026-12-22T11:09:32.126+00:00 play reply after 36 ms: 'Starting program'
  2026-12-22T11:09:32.128+00:00 t= 0.036s programState -> 'STOPPED Test1.urp'
  2026-12-22T11:09:32.171+00:00 t= 0.079s programState -> 'PLAYING Test1.urp'
  2026-12-22T11:09:32.192+00:00 t= 0.100s motion begins (0.016 rad/s)
  2026-12-22T11:09:34.679+00:00 t= 2.587s programState -> 'STOPPED Test1.urp'
  start joints : [-107.684,  -55.547, -110.051, -102.708,  +89.374,   -2.145]
  end joints   : [ -93.324,  -53.675, -122.403,  -92.228,  +89.369,   -2.173]
  moved (max joint) : 14.360 deg
  peak joint speed  : 0.919 rad/s
  events, s after play sent:
    reply            0.036
    playing          0.079
    running_true     0.079
    motion           0.100
    stop_sent      -
    state_stopped    2.587
    running_false    2.587
    rest             2.502
  end vs Waypoint_1: 0.003 deg (max joint)
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [ -93.324,  -53.675, -122.405,  -92.227,  +89.369,   -2.175]

[D] stop test
  stop when a joint reaches 0.735 rad/s (80% of the full run's peak)
  2026-12-22T11:09:34.897+00:00 play sent
  2026-12-22T11:09:34.932+00:00 play reply after 34 ms: 'Starting program'
  2026-12-22T11:09:34.933+00:00 t= 0.034s programState -> 'STOPPED Test1.urp'
  2026-12-22T11:09:34.977+00:00 t= 0.078s programState -> 'PLAYING Test1.urp'
  2026-12-22T11:09:34.998+00:00 t= 0.099s motion begins (0.015 rad/s)
  2026-12-22T11:09:35.749+00:00 t= 0.850s stop sent at 0.770 rad/s
    reply: 'Stopped'
  2026-12-22T11:09:35.964+00:00 t= 1.065s programState -> 'STOPPED Test1.urp'
  start joints : [ -93.324,  -53.675, -122.405,  -92.227,  +89.369,   -2.175]
  end joints   : [-101.841,  -55.224, -110.158, -102.928,  +89.367,   -1.912]
  moved (max joint) : 12.247 deg
  peak joint speed  : 0.776 rad/s
  joints at stop    : [ -97.290,  -55.268, -110.140, -102.899,  +89.370,   -1.926]
  travel after stop : 4.551 deg (max joint)
  stop -> at rest   : 193 ms
  events, s after play sent:
    reply            0.034
    playing          0.078
    running_true     0.078
    motion           0.099
    stop_sent        0.850
    state_stopped    1.065
    running_false    1.065
    rest             1.044
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [-101.842,  -55.223, -110.159, -102.930,  +89.368,   -1.913]

probe finished 2026-12-22T11:09:37.267+00:00
```

## Run context

- 2026-12-22, cell7 UR at `192.168.0.144`. Operator at the bench (same
  session as the first M1 run), approved this repeat.
- Purpose: the first stop test landed while the arm was settling at
  Waypoint_3 and measured no deceleration
  (`claude_test/probe_ur_program_cell7_20261222.md`). This one sends
  `stop` when the fastest joint first reaches 80 % of the full run's peak.
- Video: `docs/media/m1_stop_at_speed_cell7_20261222.mp4` (0.373 MB,
  12.5 s, sha256 `71dcd486...`), cam2 sub stream, robot region.
- No protective stop, no fault. The arm was left between Waypoint_2 and
  Waypoint_3 (base -101.8 deg).

## Result

| Measure | Value |
|---|---|
| Full-run peak joint speed | 0.919 rad/s |
| `stop` sent at | 0.770 rad/s, 0.75 s into the motion, base at -97.3 deg (mid WP2 -> WP3) |
| `stop` reply | `Stopped` |
| `stop` -> arm at rest | **193 ms** |
| Travel after `stop` | **4.55 deg** on the fastest joint (base) |
| `stop` -> `programState` STOPPED | 215 ms (21 ms after rest) |
| Where it stopped | base -101.8 deg: not a waypoint, so this is a real stop at speed |

Start timing repeated the first M1 run: `play` reply 34-36 ms, PLAYING
78-79 ms, motion 99-100 ms. This time PLAYING came before motion.

Camera: robot region 0.0 % until 4.5 s, 9-36 % from 5.0 to 8.5 s, 0.0 %
from 9.0 s. The encoder's motion (3.38-7.13 s on the recorder clock) plus
the ~1.2 s stream latency is 4.58-8.33 s: they agree.

For the cell: a Dashboard `stop` brings this arm to rest in about 0.2 s
from 0.77 rad/s, with about 4.6 deg of coast on the base. That is the
software stop. The e-stop on the pendant is still the safety stop.
