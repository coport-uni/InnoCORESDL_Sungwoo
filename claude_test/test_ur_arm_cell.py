"""Tests for ``cell.ur_arm_cell.UrArmCell`` against the REAL UR controller.

No fake driver, by the operator's decision (plan M2,
docs/로봇작업계획서_UR7e_cell7_20261222.md): the FR5 cell's bugs all came
from a controller answering differently than a fake assumed.

Three tiers, each opt-in so the hardware-free ``pytest claude_test`` never
reaches the robot:

* always: config parsing and shape detection, no network.
* ``UR_HOST=192.168.0.144``: connects (RTDE receive + Dashboard, never
  RTDE control) and exercises everything that does not move the arm,
  including a ``load`` of a program that does not exist.
* ``UR_HOST=... UR_MOTION=1``: **the arm moves.** Runs ``Test1.urp``
  three times (complete, stop mid-run, timeout). Only with the operator
  at the bench holding the e-stop, pendant in Remote, reach clear.

Every tier runs on a *reviewed* controller: cell7 (192.168.0.144) and,
since 2026-12-28, cell6 (192.168.0.143), each with its own Test1.urp
backed up and read (waypoints, run once). Against any other UR the
no-motion tier sends read-only Dashboard queries and RTDE receive only:
every test that sends ``load``, ``play``, ``stop`` or ``enable``, or
needs a Test1 backup, skips. A test that needs the pendant in Remote
skips when it is not.

The cell7 server must not be running against the same controller while
these run (CLAUDE.md folder rule #2).

    UR_HOST=192.168.0.144 .venv/bin/python -m pytest claude_test/test_ur_arm_cell.py -v
"""

from __future__ import annotations

import gzip
import math
import os
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cell.cell_protocol import (  # noqa: E402
    CellTimeoutError,
    DeviceFaultError,
    InvalidArgError,
    WrongStateError,
)
from cell.ur_arm_cell import (  # noqa: E402
    MODE_RUNNING,
    SAFETY_NORMAL,
    UrArmCell,
    UrArmConfig,
)

UR_HOST = os.environ.get("UR_HOST")
UR_MOTION = os.environ.get("UR_MOTION") == "1"
CELL7_HOST = "192.168.0.144"
CELL6_HOST = "192.168.0.143"
CONFIG_PATH = REPO_ROOT / "server/nuc1/cell7_ur.toml"
CELL6_CONFIG_PATH = REPO_ROOT / "server/nuc2/cell6_ur.toml"
CELL6_PORT = 17064
#: The cell config the fixture reads for each known controller.
CONFIG_BY_HOST = {CELL7_HOST: CONFIG_PATH, CELL6_HOST: CELL6_CONFIG_PATH}
TEST_PROGRAM = "Test1.urp"
#: Each reviewed controller's own Test1.urp backup. cell7's ends on
#: Waypoint_1; cell6's runs WP1 -> WP2 -> WP3 and ends on Waypoint_3.
TEST1_BACKUP_BY_HOST = {
    CELL7_HOST: REPO_ROOT / "scenarios/URRobot/Cell7_144/InnoCORE/Test1.urp",
    CELL6_HOST: REPO_ROOT / "scenarios/URRobot/Cell6_143/InnoCORE/Test1.urp",
}
MISSING_PROGRAM = "DoesNotExist_ur_arm_cell_test.urp"
JOINT_COUNT = 6
RAD_TO_DEG = 180.0 / math.pi
#: Test1 ends on its last waypoint; measured end error 0.002-0.003 deg
#: (M1, both cells).
END_POSE_TOL_DEG = 0.05
#: Test1 is 2.3 s (cell7) / 1.8 s (cell6) of motion (M1); a timeout
#: below that must fire.
SHORT_TIMEOUT_S = 0.8
#: Into the motion before the stop test calls stop().
STOP_AFTER_S = 0.6
#: A resting UR encoder reads ~1e-4 rad/s.
RESTING_RAD_S = 0.01
SETTLE_S = 0.5

needs_robot = pytest.mark.skipif(
    UR_HOST is None, reason="set UR_HOST to run against the real UR"
)
needs_motion = pytest.mark.skipif(
    UR_HOST is None or not UR_MOTION,
    reason="set UR_HOST and UR_MOTION=1 (operator at the bench)",
)


def _is_reviewed() -> bool:
    """Whether UR_HOST is a controller whose Test1.urp has been reviewed."""
    return UR_HOST in TEST1_BACKUP_BY_HOST


#: For tests that send a state-changing command (load, play, stop,
#: enable) or rely on the controller's Test1.urp and its backup.
reviewed_only = pytest.mark.skipif(
    UR_HOST is not None and not _is_reviewed(),
    reason=(
        f"reviewed controllers only ({', '.join(TEST1_BACKUP_BY_HOST)}): "
        f"sends load/play/stop/enable or needs Test1.urp; no program on "
        f"{UR_HOST} has been reviewed"
    ),
)


def _remote(cell) -> bool:
    """Whether the pendant is in Remote Control, asked of the Dashboard."""
    reply = cell._robot.dashboard_command("is in remote control")
    return "true" in reply.lower()


def _require_remote(cell) -> None:
    """Skip the calling test when the pendant is in local control."""
    if not _remote(cell):
        pytest.skip(
            f"pendant of {UR_HOST} is in local control; this test needs "
            "Remote Control"
        )


def _last_waypoint_deg() -> list[float]:
    """The joint angles of the last waypoint in UR_HOST's Test1 backup."""
    backup = TEST1_BACKUP_BY_HOST[UR_HOST]
    root = ET.fromstring(gzip.decompress(backup.read_bytes()))
    last = list(root.iter("Waypoint"))[-1]
    angles = last.find("./position/JointAngles").get("angles")
    return [float(v) * RAD_TO_DEG for v in angles.split(",")]


def test_reviewed_test1_backups_run_once() -> None:
    # A looping program never reaches STOPPED (LearnedPatterns #61).
    for host, backup in TEST1_BACKUP_BY_HOST.items():
        root = ET.fromstring(gzip.decompress(backup.read_bytes()))
        main = root.find("./children/MainProgram")
        assert main.get("runOnlyOnce") == "true", host


# ── no network ──────────────────────────────────────────────────────────
def test_config_types_and_defaults() -> None:
    cfg = UrArmConfig.from_toml(
        {"ip_address": "10.0.0.1", "max_program_s": 30, "program_dir": "/p/"}
    )
    assert cfg.ip_address == "10.0.0.1"
    assert isinstance(cfg.max_program_s, float)
    assert cfg.program_dir == "/p"
    assert cfg.allowed_programs == ()


def test_cell7_ur_config_selects_the_ur_shape() -> None:
    from server.__main__ import _infer_cell, _load_ur_arm

    assert _infer_cell(CONFIG_PATH) == "ur_arm"
    cfg, server = _load_ur_arm(CONFIG_PATH)
    assert server.port == 17066
    # Test1_slow.urp: the M1b speed-edited copy (2026-12-28).
    # The rest: shortcut_analysis_1228.yaml (#84).
    assert cfg.allowed_programs == (
        TEST_PROGRAM,
        "Test1_slow.urp",
        "VialHeadHomePick2.urp",
        "DemoZensorPlace3.urp",
        "DemoZensorWash.urp",
        "VialHeadHomePlace2.urp",
        "analysis_move_vial.urp",
    )
    # The FR5 config must still select the FR5 cell.
    assert _infer_cell(REPO_ROOT / "server/nuc1/cell7.toml") == "arm"


def test_cell6_ur_config_selects_the_ur_shape() -> None:
    from server.__main__ import _infer_cell, _load_ur_arm

    assert _infer_cell(CELL6_CONFIG_PATH) == "ur_arm"
    cfg, server = _load_ur_arm(CELL6_CONFIG_PATH)
    assert server.port == CELL6_PORT
    assert cfg.ip_address == CELL6_HOST
    # cell6's own Test1 (taught on cell6, set to run once 2026-12-28);
    # cell7's Test1 is a different program and is not on this list.
    # synthsis.urp: the synthesis step of shortcut_cycle_1228.yaml.
    assert cfg.allowed_programs == (TEST_PROGRAM, "synthsis.urp")
    cell7_cfg, _ = _load_ur_arm(CONFIG_PATH)
    assert cfg.ip_address != cell7_cfg.ip_address


@pytest.mark.parametrize(
    "name",
    ["Test1.lua", "InnoCORE/Test1.urp", "../Test1.urp", "Other.urp", ""],
)
def test_bad_program_names_are_refused_without_a_controller(name) -> None:
    # No robot at all: a name check that reached the controller would
    # raise AttributeError here instead of InvalidArgError.
    robotless = UrArmCell(None, UrArmConfig(allowed_programs=(TEST_PROGRAM,)))
    with pytest.raises(InvalidArgError):
        robotless.start_program(name)
    assert robotless._program is None


# ── real controller, no motion ──────────────────────────────────────────
@pytest.fixture(scope="module")
def cell():
    from server.__main__ import _load_ur_arm

    cfg, _ = _load_ur_arm(CONFIG_BY_HOST.get(UR_HOST, CONFIG_PATH))
    cfg = UrArmConfig(
        robot_id=cfg.robot_id,
        ip_address=UR_HOST,
        program_dir=cfg.program_dir,
        allowed_programs=(*cfg.allowed_programs, MISSING_PROGRAM),
        max_program_s=cfg.max_program_s,
        program_poll_s=cfg.program_poll_s,
    )
    opened = UrArmCell.open(cfg)
    yield opened
    opened.close()


@needs_robot
def test_diagnose_health_matches_the_dashboard(cell) -> None:
    # Holds on any UR, Remote or local: only read-only queries.
    mode = cell._robot.dashboard_command("robotmode")
    safety = cell._robot.dashboard_command("safetystatus")
    remote = _remote(cell)
    report = cell.diagnose()
    arm = report["arm"]
    assert arm["reachable"] is True, arm
    assert arm["kind"] == "ur"
    assert arm["ip"] == UR_HOST
    assert arm["detail"] is None
    assert len(arm["joints_deg"]) == JOINT_COUNT
    healthy = SAFETY_NORMAL in safety.upper() and MODE_RUNNING in mode.upper()
    assert (arm["fault"] == [0, 0]) is healthy, (arm, mode, safety)
    assert arm["remote_control"] is remote
    assert arm["ready"] is (healthy and remote)
    if not remote:
        assert arm["ready"] is False
    assert report["program"]["running"] is False
    assert report["program"]["name"] is None
    assert isinstance(report["program"]["controller_state"], str)
    assert report["program"]["controller_state"]


@needs_robot
def test_diagnose_reports_a_ready_arm(cell) -> None:
    _require_remote(cell)
    report = cell.diagnose()
    arm = report["arm"]
    assert arm["reachable"] is True
    assert arm["kind"] == "ur"
    assert len(arm["joints_deg"]) == JOINT_COUNT
    assert arm["fault"] == [0, 0], arm
    assert arm["remote_control"] is True
    assert arm["ready"] is True
    assert report["program"]["running"] is False
    assert report["program"]["controller_state"].startswith("STOPPED")


@needs_robot
def test_status_reads_the_encoder_twice_independently(cell) -> None:
    first = cell.status()["joints_deg"]
    second = cell.status()["joints_deg"]
    assert len(first) == JOINT_COUNT
    # Same pose within encoder noise, but read twice, not cached.
    assert max(abs(a - b) for a, b in zip(first, second, strict=True)) < 0.01


@needs_robot
@reviewed_only
@pytest.mark.parametrize(
    "name",
    ["Test1.lua", "InnoCORE/Test1.urp", "../Test1.urp", "Other.urp", ""],
)
def test_bad_program_names_are_refused_before_the_controller(
    cell, name
) -> None:
    with pytest.raises(InvalidArgError):
        cell.start_program(name)
    assert cell.diagnose()["program"]["running"] is False


@needs_robot
@reviewed_only
def test_a_missing_program_is_a_device_fault_and_nothing_moves(cell) -> None:
    _require_remote(cell)
    before = cell.status()["joints_deg"]
    with pytest.raises(DeviceFaultError, match="load"):
        cell.start_program(MISSING_PROGRAM)
    time.sleep(SETTLE_S)
    after = cell.status()["joints_deg"]
    assert max(abs(a - b) for a, b in zip(before, after, strict=True)) < 0.01
    assert cell.diagnose()["program"]["running"] is False


@needs_robot
def test_await_without_a_program_is_wrong_state(cell) -> None:
    with pytest.raises(WrongStateError):
        cell.await_program()


@needs_robot
@reviewed_only
def test_stop_when_idle_never_raises(cell) -> None:
    result = cell.stop()
    assert result["program"] == "idle"
    assert "dashboard" in result


@needs_robot
def test_jog_is_not_offered(cell) -> None:
    with pytest.raises(WrongStateError, match="no jog"):
        cell.jog_joint(1, 1.0)


@needs_robot
@reviewed_only
def test_enable_on_a_healthy_arm_changes_nothing(cell) -> None:
    _require_remote(cell)
    out = cell.prepare_arm()
    assert out["error_before"] == [0, 0]
    assert out["error_settled"] == [0, 0]
    assert out["fault_cleared"] is True
    assert len(out["joints_deg"]) == JOINT_COUNT


@needs_robot
def test_other_action_sets_are_wrong_state(cell) -> None:
    for call in (cell.tare, cell.home_linear, cell.read_fan):
        with pytest.raises(WrongStateError):
            call()


# ── real controller, THE ARM MOVES ─────────────────────────────────────
def _at_rest(cell) -> bool:
    return max(abs(v) for v in cell._robot.joint_speeds()) < RESTING_RAD_S


#: How long a motion test waits for the previous run's stop to land
#: (STOPPED is reported 215-259 ms after a stop, M1).
IDLE_WAIT_S = 3.0


def _wait_idle(cell) -> None:
    """Block until the controller reads STOPPED and the arm is at rest."""
    deadline = time.monotonic() + IDLE_WAIT_S
    while time.monotonic() < deadline:
        state = cell.diagnose()["program"]["controller_state"]
        if state.startswith("STOPPED") and _at_rest(cell):
            return
        time.sleep(0.1)
    pytest.fail(f"controller not idle after {IDLE_WAIT_S} s")


@needs_motion
@reviewed_only
def test_program_runs_to_completion_and_ends_on_its_last_waypoint(
    cell,
) -> None:
    _wait_idle(cell)
    started = cell.start_program(TEST_PROGRAM)
    assert started["started_by"] in ("state", "encoder")
    result = cell.await_program()
    # The M2 bug: await returned "completed" while the arm still moved,
    # because the start was confirmed by the encoder and the stale
    # STOPPED was then read as the end.
    assert _at_rest(cell), "await_program returned while the arm moved"
    assert result["completed"] is True
    assert result["last_line"] is None
    # Test1 is 1.8-2.3 s of motion; a "completed" in milliseconds would
    # be the start race (LearnedPatterns #46/#57).
    assert result["elapsed_s"] > 1.0
    last = _last_waypoint_deg()
    error = max(
        abs(a - b) for a, b in zip(result["joints_deg"], last, strict=True)
    )
    assert error < END_POSE_TOL_DEG, error
    assert cell.diagnose()["program"]["last"]["outcome"] == "completed"


@needs_motion
@reviewed_only
def test_stop_mid_run_ends_await_as_stopped(cell) -> None:
    import threading

    _wait_idle(cell)
    cell.start_program(TEST_PROGRAM)
    outcome: dict = {}

    def waiter() -> None:
        try:
            outcome["result"] = cell.await_program()
        except Exception as exc:  # noqa: BLE001 — asserted below
            outcome["error"] = exc

    thread = threading.Thread(target=waiter)
    thread.start()
    time.sleep(STOP_AFTER_S)
    stopped = cell.stop()
    thread.join(timeout=10.0)
    assert stopped["program"] == "stopped"
    assert isinstance(outcome.get("error"), WrongStateError), outcome
    # Checked at once, not after SETTLE_S: the M3 HTTP bench saw the 409
    # come back 45 ms after stop while the arm still decelerated.
    assert _at_rest(cell), "stopped answer returned while the arm moved"
    time.sleep(SETTLE_S)
    assert cell.diagnose()["program"]["controller_state"].startswith("STOPPED")
    assert cell.diagnose()["program"]["last"]["outcome"] == "stopped"


@needs_motion
@reviewed_only
def test_timeout_stops_the_program(cell) -> None:
    short = UrArmCell(
        cell._robot,
        UrArmConfig(
            ip_address=UR_HOST,
            program_dir=cell.config.program_dir,
            allowed_programs=(TEST_PROGRAM,),
            max_program_s=SHORT_TIMEOUT_S,
            program_poll_s=cell.config.program_poll_s,
        ),
    )
    _wait_idle(cell)
    short.start_program(TEST_PROGRAM)
    with pytest.raises(CellTimeoutError):
        short.await_program()
    assert _at_rest(cell), "timeout answer returned while the arm moved"
    time.sleep(SETTLE_S)
    assert cell.diagnose()["program"]["controller_state"].startswith("STOPPED")
