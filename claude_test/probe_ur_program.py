#!/usr/bin/env python3
"""M1 probe: run a stored UR program through the Dashboard and time it.

Plan: docs/로봇작업계획서_UR7e_cell7_20261222.md §7. The cell will start
programs the controller already holds (``load`` + ``play`` on the
Dashboard server, port 29999), so before any cell code is written this
measures what that path actually does on the cell7 UR (192.168.0.144):

1. which path form ``load`` accepts for a program in a sub-folder
2. the delay from ``play`` being accepted to the controller reporting
   ``PLAYING`` -- the FR5's 160 ms gap once made the cell report a
   motion as finished before it had started (LearnedPatterns #46)
3. which end-of-program signal is trustworthy (``programState`` vs
   ``running``) compared against the encoder actually coming to rest
4. what happens when the arm is not at the program's first waypoint
5. what ``load`` says about the program's installation
6. (``--stop-test``) the delay from ``stop``, sent at speed, to the arm
   at rest, and how far the arm travels after it

Without ``--yes`` it is **read-only**: Dashboard getters, the RTDE
*receive* interface (encoder and speeds), and the backed-up ``.urp``
parsed for its waypoints. It never opens RTDE *control*.

With ``--yes`` the ARM MOVES. ``--yes`` exists because this tool runs
where nobody can type at a prompt; pass it only after the operator has
confirmed in person that they are at the bench, holding the e-stop, and
that the arm's reach is clear (CLAUDE.md folder rules #3 and #4).

    python claude_test/probe_ur_program.py                 # read-only
    python claude_test/probe_ur_program.py --yes --stop-test \\
        --log claude_test/probe_ur_program_cell7_<UTC>.md

Every event is timestamped in UTC so it can be lined up with the cam2
recording (``claude_test/record_cam.py`` writes ``started_utc``).
"""

from __future__ import annotations

import argparse
import gzip
import math
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

from URRobotController import URRobotController

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_HOST = "192.168.0.144"
DEFAULT_PROGRAM = "/programs/InnoCORE/Test1.urp"
DEFAULT_BACKUP = REPO_ROOT / "scenarios/URRobot/Cell7_144/InnoCORE/Test1.urp"
#: Driver settings this controller needs (upstream README, "Settings for
#: this cell"). The gripper and camera are not used by the probe.
DRIVER_SETTINGS = dict(
    polyscope_x=False,
    use_ext_urcap=False,
    rtde_frequency=125.0,
    gripper_enabled=False,
    camera_enabled=False,
)
POLL_S = 0.02
#: A joint faster than this counts as moving, rad/s. The encoder speed
#: of a resting UR reads ~1e-4; the program moves at 0.25 m/s.
MOVING_RAD_S = 0.01
#: How long the arm must read below MOVING_RAD_S to count as at rest.
REST_HOLD_S = 0.3
PLAY_TIMEOUT_S = 10.0
RUN_TIMEOUT_S = 90.0
#: Stop test: ``stop`` is sent when the fastest joint first reaches this
#: share of the full run's peak joint speed, so it lands mid-segment at
#: speed rather than while the arm settles at a waypoint. The first stop
#: test (1 s after motion began) landed at Waypoint_3 and so measured no
#: deceleration (claude_test/probe_ur_program_cell7_20261222.md).
STOP_AT_PEAK_SHARE = 0.8
RAD_TO_DEG = 180.0 / math.pi


def utc() -> str:
    """Current UTC time, millisecond resolution."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Log:
    """Print and keep every line for the markdown record."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def __call__(self, text: str = "") -> None:
        print(text, flush=True)
        self.lines.append(text)

    def write(self, path: Path) -> None:
        """Write everything logged so far as a fenced markdown block."""
        body = "\n".join(self.lines)
        path.write_text(
            "# UR program probe (M1)\n\n"
            "Written by `claude_test/probe_ur_program.py`.\n\n"
            f"```text\n{body}\n```\n"
        )


def waypoints(urp: Path) -> list[tuple[str, list[float]]]:
    """Read the waypoint joint angles out of a backed-up ``.urp``.

    Args:
        urp: gzip-compressed PolyScope program.

    Returns:
        ``(name, joints_rad)`` in program order.
    """
    root = ET.fromstring(gzip.decompress(urp.read_bytes()))
    found = []
    for wp in root.iter("Waypoint"):
        angles = wp.find("./position/JointAngles")
        if angles is not None:
            values = [float(v) for v in angles.get("angles").split(",")]
            found.append((wp.get("name"), values))
    return found


def deg(values: list[float]) -> str:
    """Format radians as a degree vector."""
    return "[" + ", ".join(f"{v * RAD_TO_DEG:+8.3f}" for v in values) + "]"


def max_delta_deg(a: list[float], b: list[float]) -> float:
    """Largest per-joint difference, degrees."""
    return max(abs(x - y) for x, y in zip(a, b, strict=True)) * RAD_TO_DEG


def snapshot(robot: URRobotController, log: Log) -> None:
    """Log the controller's read-only state."""
    for name, call in (
        ("robotmode", robot.robot_mode),
        ("safetystatus", robot.safety_status),
        ("remote control", robot.remote_control),
        ("loaded program", robot.loaded_program),
        ("programState", lambda: robot.dashboard_command("programState")),
    ):
        log(f"  {name:15s}: {call()}")
    log(f"  {'joints deg':15s}: {deg(robot.joints())}")


def run_once(
    robot: URRobotController, log: Log, stop_at_speed: float | None
) -> dict:
    """Send ``play`` and follow the run until the arm is at rest.

    Args:
        robot: Connected controller.
        log: Logger.
        stop_at_speed: Send ``stop`` once the fastest joint reaches this
            many rad/s; None lets the program finish.

    Returns:
        Measured event times, seconds from the ``play`` send.
    """
    start_q = robot.joints()
    t0 = time.monotonic()
    log(f"  {utc()} play sent")
    reply = robot.dashboard_command("play")
    t_reply = time.monotonic() - t0
    log(f"  {utc()} play reply after {t_reply * 1000:.0f} ms: {reply!r}")

    events: dict[str, float | None] = {
        "reply": t_reply,
        "playing": None,
        "running_true": None,
        "motion": None,
        "stop_sent": None,
        "state_stopped": None,
        "running_false": None,
        "rest": None,
    }
    last_state = None
    rest_since = None
    peak = 0.0
    stop_q = None
    deadline = t0 + RUN_TIMEOUT_S
    while time.monotonic() < deadline:
        now = time.monotonic() - t0
        state = robot.dashboard_command("programState")
        running = robot.program_running()
        speed = max(abs(v) for v in robot.joint_speeds())
        peak = max(peak, speed)
        if state != last_state:
            log(f"  {utc()} t={now:6.3f}s programState -> {state!r}")
            last_state = state
        if events["playing"] is None and state.startswith("PLAYING"):
            events["playing"] = now
        if events["running_true"] is None and running:
            events["running_true"] = now
        if events["motion"] is None and speed > MOVING_RAD_S:
            events["motion"] = now
            log(f"  {utc()} t={now:6.3f}s motion begins ({speed:.3f} rad/s)")
        if (
            stop_at_speed is not None
            and events["stop_sent"] is None
            and speed >= stop_at_speed
        ):
            stop_q = robot.joints()
            events["stop_sent"] = now
            log(f"  {utc()} t={now:6.3f}s stop sent at {speed:.3f} rad/s")
            log(f"    reply: {robot.dashboard_command('stop')!r}")
        started = events["playing"] is not None
        if started and events["state_stopped"] is None:
            if state.startswith("STOPPED"):
                events["state_stopped"] = now
        if started and events["running_false"] is None and not running:
            events["running_false"] = now
        if speed < MOVING_RAD_S:
            rest_since = rest_since if rest_since is not None else now
        else:
            rest_since = None
        if (
            events["motion"] is not None
            and rest_since is not None
            and now - rest_since >= REST_HOLD_S
            and events["state_stopped"] is not None
        ):
            events["rest"] = rest_since
            break
        if (
            events["playing"] is None
            and events["motion"] is None
            and now > PLAY_TIMEOUT_S
        ):
            log(f"  {utc()} never started within {PLAY_TIMEOUT_S:.0f} s")
            break
        time.sleep(POLL_S)
    else:
        log(f"  {utc()} still running after {RUN_TIMEOUT_S:.0f} s: stop")
        log(f"    reply: {robot.dashboard_command('stop')!r}")

    end_q = robot.joints()
    log(f"  start joints : {deg(start_q)}")
    log(f"  end joints   : {deg(end_q)}")
    log(f"  moved (max joint) : {max_delta_deg(start_q, end_q):.3f} deg")
    log(f"  peak joint speed  : {peak:.3f} rad/s")
    if stop_q is not None:
        log(f"  joints at stop    : {deg(stop_q)}")
        log(
            "  travel after stop : "
            f"{max_delta_deg(stop_q, end_q):.3f} deg (max joint)"
        )
        if events["rest"] is not None:
            took = events["rest"] - events["stop_sent"]
            log(f"  stop -> at rest   : {took * 1000:.0f} ms")
    log("  events, s after play sent:")
    for key, value in events.items():
        shown = "-" if value is None else f"{value:7.3f}"
        log(f"    {key:14s} {shown}")
    events["end_q"] = end_q
    events["peak"] = peak
    return events


def main() -> int:
    """Read-only checks, then (with --yes) load, run, optionally stop."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--program", default=DEFAULT_PROGRAM)
    parser.add_argument("--backup", type=Path, default=DEFAULT_BACKUP)
    parser.add_argument(
        "--yes",
        action="store_true",
        help="operator confirmed in person: load and play (ARM MOVES)",
    )
    parser.add_argument(
        "--stop-test",
        action="store_true",
        help="after the full run, run again and stop it at speed",
    )
    parser.add_argument("--log", type=Path, help="write a markdown record")
    args = parser.parse_args()
    # relative_to(REPO_ROOT) below needs an absolute path.
    args.backup = args.backup.resolve()
    log = Log()

    wps = waypoints(args.backup)
    log(f"probe {utc()}  host {args.host}  program {args.program}")
    log(f"backup {args.backup.relative_to(REPO_ROOT)}: {len(wps)} waypoints")
    for name, q in wps:
        log(f"  {name:11s} {deg(q)}")

    with URRobotController(args.host, **DRIVER_SETTINGS) as robot:
        log("\n[A] read-only state")
        snapshot(robot, log)
        here = robot.joints()
        first = wps[0][1]
        log(
            f"  distance to {wps[0][0]}: "
            f"{max_delta_deg(here, first):.3f} deg (max joint)"
        )
        if not robot.remote_control():
            log("  NOT in remote control: load/play would be refused")
        if not args.yes:
            log("\nread-only run finished; --yes not given, nothing sent")
            if args.log:
                log.write(args.log)
            return 0

        log("\n[B] load")
        for form in (args.program, args.program.removeprefix("/programs/")):
            reply = robot.dashboard_command(f"load {form}")
            log(f"  {utc()} load {form!r} -> {reply!r}")
            log(f"    loaded program: {robot.loaded_program()!r}")
            if "loading program" in reply.lower():
                break
        else:
            log("  no path form was accepted; stopping here")
            if args.log:
                log.write(args.log)
            return 1
        snapshot(robot, log)

        log("\n[C] full run")
        full = run_once(robot, log, stop_at_speed=None)
        log(
            f"  end vs {wps[-1][0]}: "
            f"{max_delta_deg(full['end_q'], wps[-1][1]):.3f} deg (max joint)"
        )
        snapshot(robot, log)

        if args.stop_test:
            log("\n[D] stop test")
            threshold = STOP_AT_PEAK_SHARE * full["peak"]
            log(
                f"  stop when a joint reaches {threshold:.3f} rad/s "
                f"({STOP_AT_PEAK_SHARE:.0%} of the full run's peak)"
            )
            run_once(robot, log, stop_at_speed=threshold)
            snapshot(robot, log)

    log(f"\nprobe finished {utc()}")
    if args.log:
        log.write(args.log)
    return 0


if __name__ == "__main__":
    sys.exit(main())
