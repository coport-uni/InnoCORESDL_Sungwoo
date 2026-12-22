# UR cell HTTP bench, 12:56:45.063 UTC, http://127.0.0.1:17066/v1

- diagnose before: ready True, fault [0, 0], state `STOPPED Test1.urp`

## Run 1: `Test1.urp` to completion

- request sent 12:56:45.128 UTC
- HTTP 200 after 2.701 s at 12:56:47.830 UTC
- body `{"completed": true, "name": "Test1.urp", "elapsed_s": 2.636082740034908, "last_line": null, "joints_deg": [-93.3205367628914, -53.6663613444781, -122.40440751206714, -92.22919981439098, 89.3683671006029, -2.1733015344720283]}`
- at rest after return: True (drift 0.0073 deg)
- state `STOPPED Test1.urp`, safety `Safetystatus: NORMAL`
- end pose vs `Test1.urp` Waypoint_1 `[-93.326, -53.674, -122.403,
  -92.227, 89.368, -2.174]`: largest error 0.008 deg

## Run 2: `Test1.urp` with `/v1/stop` at 1.0 s

- program request sent 12:56:50.138 UTC
- stop sent 12:56:51.139 UTC, HTTP 200 after 0.004 s, body `{"stopped": true, "detail": {"dashboard": "Stopped", "program": "stopped"}}`
- program request: HTTP 409 after 1.188 s at 12:56:51.326 UTC
- body `{"error": "WrongStateError", "code": null, "command": "arm", "message": "program Test1.urp was stopped by /v1/stop"}`
- at rest after return: False (drift 0.0112 deg)
- joints [-105.58, -55.385, -110.098, -102.822, 89.371, -2.037]
- state `STOPPED Test1.urp`, safety `Safetystatus: NORMAL`

## Notes

Written for: whoever picks up the UR cell after M3 (#76).

- Setup: the FR5 cell7 server (pid 833704) was stopped with the
  operator's approval, with no orchestrator run active. The UR cell
  server (`server/nuc1/cell7_ur.toml`, port 17066) was started in its
  place. Before any motion, these HTTP checks all answered as expected:
  - `diagnose`: 200, ready, fault [0,0], remote control on.
  - `arm/enable`: 200, no-op on a healthy arm.
  - A `.lua` name, a path, and a name outside `allowed_programs`: 400.
  - `jog_joint`: 409.
  - Idle `/v1/stop`: 200 `idle`.
- **First run, 12:53 UTC, before the fix.** The completion run matched
  this one (200 after 2.510 s, ended on Waypoint_1). In the stop run,
  `/v1/stop` 1.0 s in made `/v1/arm/program` answer 409 **45 ms** later.
  The joints then moved another **1.8 deg** within 0.3 s. The stopped
  answer arrived while the arm was still decelerating (LearnedPatterns
  #59).
- **Fix.** `UrArmCell.await_program` now waits for the encoder to read
  at rest, for at most 2 s, before it answers stopped or timed out.
  After the fix the 409 came 187 ms after the stop (M1 measured 193 ms
  to rest). Drift in the next 0.3 s fell to 0.011 deg, which is just
  over this script's 0.01 deg mark. The script still prints `False`,
  and the result is reported as is. The remainder is the last settling
  creep below the cell's 0.01 rad/s "moving" threshold, not travel.
- After the fix, with the UR cell server stopped for the run (CLAUDE.md
  rule #2), the `UR_MOTION=1` pytest tier re-ran: **18/18 passed** in
  8.58 s. Its stop and timeout tests now check rest immediately instead
  of after `SETTLE_S`. cam2 video:
  `docs/media/m3_motion_tests_cell7_20261222.mp4` (0.41 MB).
- cam2 sub-stream video:
  `docs/media/m3_http_cell7_20261222.mp4` (this run, 0.40 MB). Changed
  area peaks at 11.7 %, median 0.0 %. First and last frames are
  the same (0.0 % changed): this run started at the previous run's stop
  pose and stopped within 0.07 deg of it.
