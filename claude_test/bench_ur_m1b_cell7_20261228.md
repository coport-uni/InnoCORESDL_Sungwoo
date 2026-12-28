# M1b on cell7: an edited copy of Test1 is accepted (2026-12-28)

Written for: whoever ports the shortcut_analysis motions to the UR (#76).

**What was tested.** `Test1_slow.urp` is `Test1.urp` with exactly two
changes: the program name, and the MoveL speed lowered from 0.25 to
0.125 m/s. Acceleration (1.2 m/s²), waypoints and installation are
unchanged, and the file's `crcValue` was left as it was. It was built
from the repo backup, uploaded to `/programs/InnoCORE/` over SSH (no
overwrite; SHA-256 `d797c337…` on both ends), added to
`server/nuc1/cell7_ur.toml`'s `allowed_programs`, and run through the
L1 HTTP path with `claude_test/bench_ur_http.py --no-stop-run`. The
operator was present and the pendant was in Remote.

## Results

| Run (UTC) | Program | Start pose | HTTP | `elapsed_s` | End vs Waypoint_1 |
|---|---|---|---|---|---|
| 01:34:07 | `Test1_slow.urp` | — | **500**, refused (see below) | — | no motion |
| 01:35:11 | `Test1_slow.urp` | off-path (last M3 timeout stop) | 200 | 3.159 | < 0.01 deg |
| 01:35:33 | `Test1.urp` | Waypoint_1 | 200 | **1.911** | < 0.01 deg |
| 01:35:37 | `Test1_slow.urp` | Waypoint_1 | 200 | **2.624** | < 0.01 deg |

- **The controller accepted the edited file.** `load` succeeded, so the
  stale `crcValue` is not checked. A program can therefore be prepared
  off the robot and uploaded.
- **Half the speed did not double the time.** From the same start, the
  run took +0.71 s (+37 %), not 2x. The segments are short, so part of
  each one is spent accelerating and decelerating (1.2 m/s²), and that
  part does not scale with speed. A scenario timeout must be re-measured
  after a speed edit, not scaled.
- In every run the arm was at rest when the answer came back (drift
  < 0.01 deg over 0.3 s). Every run ended STOPPED/NORMAL with no fault.
- cam2 agrees: changed area 0 % at rest and up to 11.9 % while moving.
  The paired video is `docs/media/m1b_pair_cell7_20261228.mp4`
  (0.42 MB).

## The refused first attempt (LearnedPatterns #60)

The cell server had been started while the pendant was in **Local**.
After the operator switched to Remote, that server's Dashboard socket
still answered `load` with *"Command is not allowed due to safety
reasons, please switch robot to Remote Control mode and reconnect to
port 29999"*, even though `is in remote control` on the same socket
read `true`. The cell turned the refusal into a 500 before any motion.
Restarting the server, which opens a new socket, fixed it. The cell does
not reconnect by itself yet; the driver has no public reconnect method.

## Raw bench output

### UR cell HTTP bench, 01:35:11.134 UTC, http://127.0.0.1:17066/v1

- diagnose before: ready True, fault [0, 0], state `STOPPED Test1.urp`

#### Run 1: `Test1_slow.urp` to completion

- request sent 01:35:11.193 UTC
- HTTP 200 after 3.242 s at 01:35:14.435 UTC
- body `{"completed": true, "name": "Test1_slow.urp", "elapsed_s": 3.159354651812464, "last_line": null, "joints_deg": [-93.31966249867763, -53.665470004791416, -122.40324637990823, -92.23105762584522, 89.3683671006029, -2.173110289175268]}`
- at rest after return: True (drift 0.0089 deg)
- state `STOPPED Test1_slow.urp`, safety `Safetystatus: NORMAL`

### UR cell HTTP bench, 01:35:33.212 UTC, http://127.0.0.1:17066/v1

- diagnose before: ready True, fault [0, 0], state `STOPPED Test1_slow.urp`

#### Run 1: `Test1.urp` to completion

- request sent 01:35:33.271 UTC
- HTTP 200 after 2.018 s at 01:35:35.289 UTC
- body `{"completed": true, "name": "Test1.urp", "elapsed_s": 1.9110285523347557, "last_line": null, "joints_deg": [-93.3188701967339, -53.666351099194344, -122.4073991349236, -92.22810698412377, 89.36856517608882, -2.1744216854959104]}`
- at rest after return: True (drift 0.0073 deg)
- state `STOPPED Test1.urp`, safety `Safetystatus: NORMAL`

### UR cell HTTP bench, 01:35:37.711 UTC, http://127.0.0.1:17066/v1

- diagnose before: ready True, fault [0, 0], state `STOPPED Test1.urp`

#### Run 1: `Test1_slow.urp` to completion

- request sent 01:35:37.768 UTC
- HTTP 200 after 2.686 s at 01:35:40.454 UTC
- body `{"completed": true, "name": "Test1_slow.urp", "elapsed_s": 2.623603304848075, "last_line": null, "joints_deg": [-93.32004498927114, -53.66615302370841, -122.40480366303899, -92.23215045611242, 89.3683671006029, -2.17420311944247]}`
- at rest after return: True (drift 0.0091 deg)
- state `STOPPED Test1_slow.urp`, safety `Safetystatus: NORMAL`

