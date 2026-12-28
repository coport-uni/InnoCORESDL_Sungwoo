# UR cell HTTP bench, 03:23:26.070 UTC, http://127.0.0.1:17064/v1

- diagnose before: ready True, fault [0, 0], state `STOPPED <unnamed>`

## Run 1: `Test1.urp` to completion

- request sent 03:23:26.130 UTC
- HTTP 200 after 4.002 s at 03:23:30.132 UTC
- body `{"completed": true, "name": "Test1.urp", "elapsed_s": 3.516960442997515, "last_line": null, "joints_deg": [-90.45726682130868, -80.23271680051202, -119.77639660625634, -69.81825267484626, 90.90168309756822, 0.1162662681565206]}`
- at rest after return: True (drift 0.0060 deg)
- state `STOPPED Test1.urp`, safety `Safetystatus: NORMAL`

## Run 2: `Test1.urp` with `/v1/stop` at 1.0 s

- program request sent 03:23:32.447 UTC
- stop sent 03:23:33.448 UTC, HTTP 200 after 0.004 s, body `{"stopped": true, "detail": {"dashboard": "Stopped", "program": "stopped"}}`
- program request: HTTP 409 after 1.189 s at 03:23:33.636 UTC
- body `{"error": "WrongStateError", "code": null, "command": "arm", "message": "program Test1.urp was stopped by /v1/stop"}`
- at rest after return: True (drift 0.0087 deg)
- joints [-88.151, -73.94, -101.619, -94.232, 90.915, 2.391]
- state `STOPPED Test1.urp`, safety `Safetystatus: NORMAL`

## Notes

Written for: whoever continues the cell6 UR bring-up (#76).

- **Setup.** No orchestrator run was active. The FR5 cell6 server
  (pid 833754) was stopped and `server/nuc2/cell6_ur.toml` was started
  on port 17064. The first no-motion checks found the robot POWER_OFF
  and in Local, MANUAL. The operator then powered it up and switched to
  Remote/AUTOMATIC, and the server was restarted so its Dashboard
  socket was opened in Remote (LearnedPatterns #60).
- **No-motion HTTP checks, all as expected.**
  - `health`: 200.
  - `diagnose`: ready, fault [0,0].
  - `arm/enable`: 200, a no-op on a healthy arm.
  - `.lua` name, a path, and a name outside `allowed_programs`: 400.
  - `jog_joint`: 409.
  - `stop` while idle: 200 `idle`.
- **Run 1.** 200 with `elapsed_s` 3.52. The HTTP call took 4.0 s,
  because the `load` replaced `<unnamed>`. It ended on Waypoint_3 within
  0.005 deg (`[-90.452, -80.228, -119.776, -69.814, 90.902, 0.111]`),
  and the arm was at rest when the answer came back.
- **Run 2.** `/v1/stop` 1.0 s in got 200 in 4 ms. The program request
  answered 409 188 ms after the stop, with the arm at rest (drift
  0.009 deg) and STOPPED/NORMAL. cell7 measured 187 ms.
- cam1 (sub stream): changed area up to 3.3 % while moving, 0.0 %
  median. Video `docs/media/m3_http_cell6_20261228.mp4` (0.31 MB).
- **Open finding.** Before the operator restored Remote, `/v1/stop` in
  Local mode answered `stopped: true` while the Dashboard had refused
  the stop ("Command is not allowed due to safety reasons..."). No
  program was running, so nothing was at risk, but the answer did not
  match what happened.
