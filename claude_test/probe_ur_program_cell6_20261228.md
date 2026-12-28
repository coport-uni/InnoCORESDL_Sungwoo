# M1 probe on cell6 (UR, 192.168.0.143), 2026-12-28

Written for: whoever continues the cell6 UR bring-up (#76).

**Setup.** `Test1.urp` was taught on cell6 itself: serial 20265701900,
PolyScope 5.25.2, installation `default`, one MoveL (0.25 m/s,
1.2 m/s²) through Waypoint_1 -> 2 -> 3. It does not return to
Waypoint_1. The backup is `scenarios/URRobot/Cell6_143/`. The operator
had the pendant in Remote/AUTOMATIC. The run was recorded on cam1
(`192.168.0.24`, sub stream; its on-screen label reads "Camera2").

## What happened

- **The program loops.** Its `MainProgram` has `runOnlyOnce="false"`
  ("Loop forever" on the pendant); cell7's has `true`. The "full run"
  therefore never ended by itself. The arm cycled for about 52 s until this
  session sent a Dashboard `stop` by hand, after the operator pointed
  out the loop. The send time of that stop was not logged. The probe
  saw the arm at rest at 02:20:40.92 UTC and STOPPED at 02:20:40.99.
  The end-vs-Waypoint_3 figure (19.37 deg)
  below is meaningless for that reason.
- **Start timing** matched cell7: `play` answered in 84-129 ms, PLAYING
  after 128-173 ms, and the encoder moved 44 ms after PLAYING. Here
  PLAYING came before motion in both runs.
- **Stop at speed (part D) is valid**, because it stopped before the
  first loop ended. `stop` was sent at 0.577 rad/s (80 % of the peak).
  The arm was at rest **195 ms** later, after 3.18 deg more travel, and
  STOPPED followed at 258 ms. cell7 measured 193 ms / 4.55 deg.
- The probe was then cancelled while writing its own markdown log, so
  this record is its console output. No fault in any run;
  RUNNING/NORMAL throughout.
- cam1: 59 s video, changed area 2.0 % median and 3.2 % max while the
  arm cycled. Compared with cam2 on cell7 (11-12 %), cell6 is smaller
  in cam1's frame. `runs/video/m1_test1_cell6_20261228_run2.mp4`
  (2.0 MB, not copied to docs/media).

**To do before M2:** set Test1 to run once (pendant: uncheck "Loop
forever"), back it up again, and repeat the full run so the completion
timing and end pose can be measured.

## Console output

```text
probe 2026-12-28T02:19:48.461+00:00  host 192.168.0.143  program /programs/InnoCORE/Test1.urp
backup scenarios/URRobot/Cell6_143/InnoCORE/Test1.urp: 3 waypoints
  Waypoint_1  [ -88.008,  -73.866, -100.361,  -95.555,  +90.916,   +2.530]
  Waypoint_2  [ -88.019,  -76.618, -122.561,  -70.603,  +90.889,   +2.547]
  Waypoint_3  [ -90.452,  -80.228, -119.776,  -69.814,  +90.902,   +0.111]

[A] read-only state
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [ -90.451,  -80.227, -119.776,  -69.814,  +90.903,   +0.112]
  distance to Waypoint_1: 25.740 deg (max joint)

[B] load
  2026-12-28T02:19:48.624+00:00 load '/programs/InnoCORE/Test1.urp' -> 'Loading program: /programs/InnoCORE/Test1.urp, /programs/default.installation'
    loaded program: 'Loaded program: /programs/InnoCORE/Test1.urp'
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [ -90.450,  -80.227, -119.776,  -69.814,  +90.902,   +0.112]

[C] full run
  2026-12-28T02:19:48.631+00:00 play sent
  2026-12-28T02:19:48.760+00:00 play reply after 129 ms: 'Starting program'
  2026-12-28T02:19:48.762+00:00 t= 0.130s programState -> 'STOPPED Test1.urp'
  2026-12-28T02:19:48.807+00:00 t= 0.173s programState -> 'PLAYING Test1.urp'
  2026-12-28T02:19:48.850+00:00 t= 0.218s motion begins (0.050 rad/s)
  2026-12-28T02:20:40.986+00:00 t=52.353s programState -> 'STOPPED Test1.urp'
  start joints : [ -90.450,  -80.227, -119.776,  -69.814,  +90.902,   +0.112]
  end joints   : [ -88.673,  -74.475, -106.135,  -89.184,  +90.914,   +1.874]
  moved (max joint) : 19.370 deg
  peak joint speed  : 0.714 rad/s
  events, s after play sent:
    reply            0.129
    playing          0.173
    running_true     0.173
    motion           0.218
    stop_sent      -
    state_stopped   52.353
    running_false   52.353
    rest            52.289
  end vs Waypoint_3: 19.370 deg (max joint)
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [ -88.673,  -74.473, -106.134,  -89.184,  +90.912,   +1.877]

[D] stop test
  stop when a joint reaches 0.571 rad/s (80% of the full run's peak)
  2026-12-28T02:20:41.248+00:00 play sent
  2026-12-28T02:20:41.333+00:00 play reply after 84 ms: 'Starting program'
  2026-12-28T02:20:41.334+00:00 t= 0.085s programState -> 'STOPPED Test1.urp'
  2026-12-28T02:20:41.378+00:00 t= 0.128s programState -> 'PLAYING Test1.urp'
  2026-12-28T02:20:41.422+00:00 t= 0.172s motion begins (0.026 rad/s)
  2026-12-28T02:20:42.021+00:00 t= 0.772s stop sent at 0.577 rad/s
    reply: 'Stopped'
  2026-12-28T02:20:42.279+00:00 t= 1.030s programState -> 'STOPPED Test1.urp'
  start joints : [ -88.673,  -74.473, -106.134,  -89.184,  +90.912,   +1.877]
  end joints   : [ -88.011,  -73.583, -106.638,  -89.560,  +90.910,   +2.537]
  moved (max joint) : 0.890 deg
  peak joint speed  : 0.577 rad/s
  joints at stop    : [ -88.007,  -73.655, -103.455,  -92.659,  +90.915,   +2.533]
  travel after stop : 3.183 deg (max joint)
  stop -> at rest   : 195 ms
  events, s after play sent:
    reply            0.084
    playing          0.128
    running_true     0.128
    motion           0.172
    stop_sent        0.772
    state_stopped    1.030
    running_false    1.030
    rest             0.966
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [ -88.011,  -73.584, -106.639,  -89.560,  +90.909,   +2.535]
```
