# UR program probe (M1)

Written by `claude_test/probe_ur_program.py`.

```text
probe 2026-12-28T02:23:23.945+00:00  host 192.168.0.143  program /programs/InnoCORE/Test1.urp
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
  joints deg     : [ -88.010,  -73.585, -106.636,  -89.559,  +90.909,   +2.535]
  distance to Waypoint_1: 6.275 deg (max joint)

[B] load
  2026-12-28T02:23:24.081+00:00 load '/programs/InnoCORE/Test1.urp' -> 'Loading program: /programs/InnoCORE/Test1.urp, /programs/default.installation'
    loaded program: 'Loaded program: /programs/InnoCORE/Test1.urp'
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [ -88.012,  -73.586, -106.637,  -89.561,  +90.909,   +2.536]

[C] full run
  2026-12-28T02:23:24.087+00:00 play sent
  2026-12-28T02:23:24.162+00:00 play reply after 75 ms: 'Starting program'
  2026-12-28T02:23:24.164+00:00 t= 0.075s programState -> 'STOPPED Test1.urp'
  2026-12-28T02:23:24.209+00:00 t= 0.120s programState -> 'PLAYING Test1.urp'
  2026-12-28T02:23:24.231+00:00 t= 0.142s motion begins (0.011 rad/s)
  2026-12-28T02:23:25.908+00:00 t= 1.818s programState -> 'STOPPED Test1.urp'
  start joints : [ -88.012,  -73.586, -106.637,  -89.561,  +90.909,   +2.536]
  end joints   : [ -90.452,  -80.230, -119.779,  -69.815,  +90.902,   +0.111]
  moved (max joint) : 19.746 deg
  peak joint speed  : 0.698 rad/s
  events, s after play sent:
    reply            0.075
    playing          0.120
    running_true     0.120
    motion           0.142
    stop_sent      -
    state_stopped    1.818
    running_false    1.818
    rest             1.775
  end vs Waypoint_3: 0.003 deg (max joint)
  robotmode      : Robotmode: RUNNING
  safetystatus   : Safetystatus: NORMAL
  remote control : True
  loaded program : Loaded program: /programs/InnoCORE/Test1.urp
  programState   : STOPPED Test1.urp
  joints deg     : [ -90.452,  -80.229, -119.776,  -69.814,  +90.901,   +0.112]

probe finished 2026-12-28T02:23:27.172+00:00
```
