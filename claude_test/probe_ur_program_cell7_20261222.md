# UR program probe (M1)

Written by `claude_test/probe_ur_program.py`.

```text
probe 2026-12-22T09:43:43.923+00:00  host 192.168.0.144  program /programs/InnoCORE/Test1.urp
backup scenarios/URRobot/Cell7_144/InnoCORE/Test1.urp: 4 waypoints
  Waypoint_1  [ -93.327,  -53.674, -122.403,  -92.227,  +89.368,   -2.174]
  Waypoint_2  [ -93.318,  -55.551, -110.038, -102.716,  +89.373,   -2.146]
  Waypoint_3  [-107.699,  -55.551, -110.038, -102.716,  +89.373,   -2.146]
  Waypoint_1  [ -93.327,  -53.674, -122.403,  -92.227,  +89.368,   -2.174]

[A] read-only state
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [ -98.608,  -54.908, -109.989, -102.919,  +89.369,   -1.784]
  distance to Waypoint_1: 12.414 deg (max joint)

[B] load
  2026-12-22T09:43:44.015+00:00 load '/programs/InnoCORE/Test1.urp' -> 'Loading program: /programs/InnoCORE/Test1.urp, /programs/default_1.installation'
    loaded program: 'Loaded program: /programs/InnoCORE/Test1.urp'
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [ -98.608,  -54.908, -109.990, -102.920,  +89.368,   -1.784]

[C] full run
  2026-12-22T09:43:44.020+00:00 play sent
  2026-12-22T09:43:44.061+00:00 play reply after 41 ms: 'Starting program'
  2026-12-22T09:43:44.068+00:00 t= 0.041s programState -> 'STOPPED Test1.urp'
  2026-12-22T09:43:44.133+00:00 t= 0.112s motion begins (0.019 rad/s)
  2026-12-22T09:43:44.155+00:00 t= 0.133s programState -> 'PLAYING Test1.urp'
  2026-12-22T09:43:46.555+00:00 t= 2.533s programState -> 'STOPPED Test1.urp'
  start joints : [ -98.608,  -54.908, -109.990, -102.920,  +89.368,   -1.784]
  end joints   : [ -93.325,  -53.674, -122.403,  -92.227,  +89.369,   -2.174]
  moved (max joint) : 12.413 deg
  events, s after play sent:
    reply            0.041
    playing          0.133
    running_true     0.133
    motion           0.112
    stop_sent      -
    state_stopped    2.533
    running_false    2.533
    rest             2.446
  end vs Waypoint_1: 0.002 deg (max joint)
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [ -93.326,  -53.674, -122.403,  -92.226,  +89.366,   -2.175]

[D] stop test
  2026-12-22T09:43:46.773+00:00 play sent
  2026-12-22T09:43:46.803+00:00 play reply after 29 ms: 'Starting program'
  2026-12-22T09:43:46.804+00:00 t= 0.030s programState -> 'STOPPED Test1.urp'
  2026-12-22T09:43:46.848+00:00 t= 0.073s programState -> 'PLAYING Test1.urp'
  2026-12-22T09:43:46.869+00:00 t= 0.094s motion begins (0.023 rad/s)
  2026-12-22T09:43:47.884+00:00 t= 1.109s stop sent
    reply: 'Stopped'
  2026-12-22T09:43:48.143+00:00 t= 1.368s programState -> 'STOPPED Test1.urp'
  start joints : [ -93.326,  -53.674, -122.403,  -92.226,  +89.366,   -2.175]
  end joints   : [-107.686,  -55.546, -110.051, -102.707,  +89.372,   -2.144]
  moved (max joint) : 14.360 deg
  events, s after play sent:
    reply            0.029
    playing          0.073
    running_true     0.073
    motion           0.094
    stop_sent        1.109
    state_stopped    1.368
    running_false    1.368
    rest             1.174
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [-107.685,  -55.546, -110.053, -102.708,  +89.372,   -2.145]

probe finished 2026-12-22T09:43:49.255+00:00
```

## Run context

- 2026-12-22, cell7 UR at `192.168.0.144`, PolyScope 5.26.3. Operator at
  the bench with the e-stop, reach confirmed clear, before `--yes`.
- Wrapped in `claude_test/record_cam.py --stream sub --roi 0.38,0.0,0.34,1.0`
  (cam2, robot region). Video: `docs/media/m1_test1_cell7_20261222.mp4`
  (0.364 MB, 12.5 s, sha256 `f93994fc...`); full copy `runs/video/m1_test1_20261222.mp4`.
- No protective stop, no fault; robot mode RUNNING and safety NORMAL
  before and after both runs. The arm was left at Waypoint_3.

## What was measured

| # | Question (plan §7) | Answer |
|---|---|---|
| 1 | `load` path form | The absolute path `/programs/InnoCORE/Test1.urp` was accepted first time. The relative form was not needed, so not tried. |
| 2 | `play` accepted → PLAYING | `play` answers `Starting program` in 29–41 ms, but `programState` still reads `STOPPED` then; `PLAYING` appears at 73–133 ms. **The encoder moved before `PLAYING` was reported** in run 1 (motion 112 ms, PLAYING 133 ms). A poll for "finished" right after `play` reads the old STOPPED: the FR5 trap (LearnedPatterns #46) exists here too. |
| 3 | End signal | `programState` → STOPPED and `running` → false flipped on the same poll, 87 ms after the encoder came to rest (2.446 s rest, 2.533 s STOPPED). Neither reported the end early. |
| 4 | Arm not at the first waypoint | The arm started 12.4° from Waypoint_1. No dialog: the first MoveL went straight there. End of run 1 matched Waypoint_1 within 0.002°. |
| 5 | Installation | The `load` reply names it: `Loading program: /programs/InnoCORE/Test1.urp, /programs/default_1.installation`. |
| 6 | `stop` | `stop` answered `Stopped`; STOPPED was reported 259 ms later; the arm read at rest 65 ms after the send. **But** the arm ended at Waypoint_3 (within 0.013°), so the stop most likely landed while it was settling at that waypoint (the Move node has no blends). It proves `stop` ends the program (the last segment back to Waypoint_1 never ran); it does **not** measure deceleration from full speed. |
| 7 | Protective stop | Not exercised. |

Whole Test1 (current pose → WP1 → WP2 → WP3 → WP1) took 2.33 s of motion.

## Camera (cam2) against the encoder

| Event | UTC | Video time |
|---|---|---|
| run 1 motion begins | 09:43:44.132 | 3.39 s |
| run 1 at rest | 09:43:46.466 | 5.73 s |
| run 2 motion begins | 09:43:46.867 | 6.13 s |
| run 2 stop sent | 09:43:47.882 | 7.14 s |
| run 2 at rest | 09:43:47.947 | 7.21 s |

Robot-region changed area (0.5 s samples): 0.00–0.01 % from 0.5 to 4.5 s,
14.8–33.6 % from 5.0 to 8.5 s, 0.00–0.01 % from 9.0 to 12.5 s.

- C1 (moved): yes, 15–34 % against a still floor of 0.01 %.
- C3 (covers the run): yes, still before and after.
- C4 (agrees with the encoder): yes. The video's moving span (4.0 s at
  0.5 s sampling) matches the encoder's 3.82 s, but it sits **about 1.2 s
  later**: `started_utc` is when ffmpeg wrote its first bytes, and the
  RTSP stream arrives roughly 1.2 s behind real time. The 0.4 s rest
  between the two runs is below the sampling resolution.
- C2 (returned): not applicable; the arm does not end where it began.
