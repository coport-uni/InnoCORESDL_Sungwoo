"""cell7 (and later cell6): one UR arm, behind the ``Cell`` interface.

The UR counterpart of :class:`cell.arm_cell.ArmCell` (FR5), serving the
same ``/v1`` arm routes with the same response shapes, so the L2
orchestrator does not need to know which arm a cell holds.

============  =============================================================
Motion        a ``.urp`` program already stored on the controller, started
              with the Dashboard server's ``load`` + ``play`` (port 29999)
Reads         ``URRobotController`` (``external/URRobotController``): the
              RTDE *receive* interface for the encoder, the Dashboard for
              program and safety state. RTDE *control* is never opened,
              because it would take the robot away from the stored
              program.
============  =============================================================

Programs are authored on the pendant and live on the controller; the
repo keeps a backup under ``scenarios/URRobot/`` (the operator's decision,
2026-12-22). A request names a program file in ``program_dir``, never a
pose.

What this cell is designed on, measured on cell7's UR (192.168.0.144,
PolyScope 5.26.3) by ``claude_test/probe_ur_program.py``, 2026-12-22:

- ``play`` answers ``Starting program`` in 29-41 ms, but ``programState``
  still reads ``STOPPED`` for 30-90 ms after that, and once the encoder
  moved before it said ``PLAYING``. So a start is confirmed by
  ``PLAYING`` **or** encoder motion before any ``STOPPED`` is read as
  "finished" (LearnedPatterns #57, the UR twin of the FR5's #46).
- The end signal is honest: ``programState`` turns ``STOPPED`` 87 ms
  after the arm is at rest.
- ``stop`` from 0.77 rad/s brings the arm to rest in 193 ms.

Like the FR5 cell, a program is two calls (``start_program`` +
``await_program``) so ``POST /v1/stop`` is not queued behind the motion
it aborts (GAP-9), and a 200 means the program ended with the controller
healthy and the encoder read, not that the arm reached a pose the cell
knows: it never reads the program.

There is no ``arm/jog_joint`` here (plan decision 4): jogging needs RTDE
control, which conflicts with the stored-program path. Commission with a
small stored program instead (``Test1.urp``).

Verified on the bench, not in CI: ``claude_test/test_ur_arm_cell.py``
runs against the real controller when ``UR_HOST`` is set.
"""

from __future__ import annotations

import math
import sys
import threading
import time
from dataclasses import dataclass

from .cell_protocol import (
    Cell,
    CellTimeoutError,
    DeviceFaultError,
    InvalidArgError,
    TransportError,
    WrongStateError,
)

JOINT_COUNT = 6
RAD_TO_DEG = 180.0 / math.pi

DEFAULT_IP = "192.168.0.144"
#: Where the cell7 programs live. A sub-folder of ``/programs`` keeps the
#: cell's programs apart from whatever else is on the controller.
DEFAULT_PROGRAM_DIR = "/programs/InnoCORE"
PROGRAM_SUFFIX = ".urp"
#: Driver settings this controller needs (upstream README, "Settings for
#: this cell"): PolyScope 5 naming, no External Control URCap, and an RTDE
#: rate the controller keeps up with.
RTDE_FREQUENCY_HZ = 125.0

#: Dashboard replies, as measured.
REPLY_LOADING = "loading program:"
REPLY_STARTING = "starting program"
STATE_PLAYING = "PLAYING"
STATE_STOPPED = "STOPPED"
STATE_PAUSED = "PAUSED"
MODE_RUNNING = "RUNNING"
MODE_POWER_OFF = "POWER_OFF"
MODE_IDLE = "IDLE"
SAFETY_NORMAL = "NORMAL"
SAFETY_PROTECTIVE = "PROTECTIVE_STOP"

#: How long ``start_program`` waits for PLAYING or motion. Measured
#: 73-133 ms; 5 s is ~40x that.
PROGRAM_START_GRACE_S = 5.0
START_POLL_S = 0.02
#: A joint faster than this counts as moving, rad/s (resting encoder
#: noise is ~1e-4 rad/s).
MOVING_RAD_S = 0.01
#: ``prepare_arm``: how long to wait for power-on and brake release.
POWER_UP_TIMEOUT_S = 30.0
POWER_POLL_S = 0.25
#: Re-read the state this long after ``prepare_arm`` to catch a stop
#: that re-latches (the FR5 did; the UR is unmeasured, so the check
#: stays).
SETTLE_WATCH_S = 1.0
#: After a stop or a timeout, how long ``await_program`` waits for the
#: encoder to read at rest before it answers. Measured 193 ms from
#: 0.77 rad/s (M1); 2 s is ~10x that.
STOP_SETTLE_MAX_S = 2.0


def _flag(text: str, healthy: str) -> int:
    """0 when a Dashboard reply names the healthy state, 1 otherwise."""
    return 0 if healthy in text.upper() else 1


@dataclass(frozen=True, slots=True)
class UrArmConfig:
    """Bench wiring for one UR arm (the ``[ur_arm]`` table of a cell TOML)."""

    robot_id: str = "ur_cell7"
    ip_address: str = DEFAULT_IP
    program_dir: str = DEFAULT_PROGRAM_DIR
    #: Empty means any ``*.urp`` in ``program_dir``.
    allowed_programs: tuple[str, ...] = ()
    #: Timeout for one program run; the cell cannot derive it.
    max_program_s: float = 300.0
    #: How often ``await_program`` polls ``programState``.
    program_poll_s: float = 0.1

    @classmethod
    def from_toml(cls, table: dict) -> UrArmConfig:
        """Build a config from a parsed ``[ur_arm]`` table.

        Args:
            table: The table. Unknown keys are ignored.

        Returns:
            The config, every field coerced to its declared type.
        """
        return cls(
            robot_id=str(table.get("robot_id", "ur_cell7")),
            ip_address=str(table.get("ip_address", DEFAULT_IP)),
            program_dir=str(
                table.get("program_dir", DEFAULT_PROGRAM_DIR)
            ).rstrip("/"),
            allowed_programs=tuple(
                str(p) for p in table.get("allowed_programs", ())
            ),
            max_program_s=float(table.get("max_program_s", 300.0)),
            program_poll_s=float(table.get("program_poll_s", 0.1)),
        )


@dataclass
class _ProgramPending:
    """A launched program that has not been collected yet."""

    name: str
    timeout_s: float
    started_at: float
    #: Set by ``stop()`` so ``await_program`` does not call an aborted run
    #: "completed".
    stopped: bool = False
    #: Whether ``programState`` has said PLAYING since this ``play``. Until
    #: it has, a STOPPED reading is the previous run's (LearnedPatterns
    #: #57), even if the encoder already shows motion.
    seen_playing: bool = False


def _no(device: str) -> WrongStateError:
    return WrongStateError(f"UR arm cell has no {device}", command=device)


class UrArmCell(Cell):
    """One UR arm running stored programs, behind the ``Cell`` interface."""

    def __init__(self, robot, config: UrArmConfig) -> None:
        self._robot = robot
        self._cfg = config
        self._program: _ProgramPending | None = None
        self._last_program: dict | None = None
        #: Guards the launch only. ``stop()`` never takes it (GAP-9).
        self._launch_lock = threading.Lock()

    @property
    def config(self) -> UrArmConfig:
        return self._cfg

    @classmethod
    def open(cls, config: UrArmConfig) -> UrArmCell:
        """Connect to the controller and prove the encoder answers.

        Raises:
            TransportError: RTDE receive or the Dashboard is unreachable,
                so the server must not start.
        """
        from URRobotController import URRobotController, WorkCellError

        robot = URRobotController(
            config.ip_address,
            rtde_frequency=RTDE_FREQUENCY_HZ,
            use_ext_urcap=False,
            polyscope_x=False,
            gripper_enabled=False,
            camera_enabled=False,
        )
        try:
            robot.connect()
        except (WorkCellError, OSError) as exc:
            raise TransportError(
                f"cannot reach the UR controller at {config.ip_address}: {exc}",
                command="arm",
            ) from exc
        cell = cls(robot, config)
        cell._read_joints()
        return cell

    # ── low-level reads ─────────────────────────────────────────────────
    def _dash(self, line: str) -> str:
        """One Dashboard exchange; any failure is a 503."""
        try:
            return self._robot.dashboard_command(line)
        except Exception as exc:  # noqa: BLE001 — driver raises its own
            raise TransportError(
                f"dashboard {line!r} failed: {exc}", command="arm"
            ) from exc

    def _read_joints(self) -> list[float]:
        """Six joint angles in degrees, from the encoder (RTDE receive)."""
        try:
            q = self._robot.joints()
        except Exception as exc:  # noqa: BLE001
            raise TransportError(
                f"encoder read failed: {exc}", command="arm"
            ) from exc
        if len(q) != JOINT_COUNT:
            raise TransportError(f"encoder returned {q!r}", command="arm")
        return [v * RAD_TO_DEG for v in q]

    def _max_speed(self) -> float:
        """Fastest joint speed now, rad/s; 0.0 if it cannot be read."""
        try:
            return max(abs(v) for v in self._robot.joint_speeds())
        except Exception:  # noqa: BLE001 — a hint, not a verdict
            return 0.0

    def _state(self) -> str:
        """``programState`` reply, e.g. ``STOPPED Test1.urp``."""
        return self._dash("programState")

    def _health(self) -> dict:
        """Robot mode, safety status and remote control, as replied."""
        mode = self._dash("robotmode")
        safety = self._dash("safetystatus")
        remote = "true" in self._dash("is in remote control").lower()
        return {
            "robot_mode": mode,
            "safety": safety,
            "remote_control": remote,
            # [safety not NORMAL, robot mode not RUNNING], in the shape of
            # the FR5's [main, sub] so ArmPrepareResponse and the
            # scenarios' asserts keep one meaning: [0, 0] = healthy.
            "fault": [
                _flag(safety, SAFETY_NORMAL),
                _flag(mode, MODE_RUNNING),
            ],
        }

    # ── Discovery ───────────────────────────────────────────────────────
    def diagnose(self) -> dict:
        reachable = True
        detail = None
        health: dict = {}
        joints: list[float] = []
        try:
            joints = self._read_joints()
            health = self._health()
        except TransportError as exc:
            reachable = False
            detail = str(exc)
        fault = health.get("fault")
        return {
            "arm": {
                "ok": reachable,
                "kind": "ur",
                "robot_id": self._cfg.robot_id,
                "ip": self._cfg.ip_address,
                "reachable": reachable,
                "gripper": False,
                "joints_deg": joints,
                "fault": fault,
                "robot_mode": health.get("robot_mode"),
                "safety": health.get("safety"),
                "remote_control": health.get("remote_control"),
                "ready": bool(
                    reachable
                    and fault == [0, 0]
                    and health.get("remote_control")
                ),
                "detail": detail,
            },
            "program": {
                "running": self._program is not None,
                "name": self._program.name if self._program else None,
                "last": self._last_program,
                "dir": self._cfg.program_dir,
                "allowed": list(self._cfg.allowed_programs),
                "controller_state": self._state() if reachable else None,
            },
            "pump": {"present": False, "ok": True},
            "balance": {"present": False, "ok": True},
            "stage": {"present": False, "ok": True},
            "ok_to_initialize": True,
            "versions": {},
        }

    def status(self) -> dict:
        return {
            "weight_g": 0.0,
            "valve": "-",
            "plunger_uL": 0.0,
            "stage_x_mm": None,
            "stage_z_mm": None,
            "busy": self._program is not None,
            "error": None,
            "joints_deg": self._read_joints(),
            "last_program": self._last_program,
        }

    # ── enable ──────────────────────────────────────────────────────────
    def _require_remote(self) -> None:
        if "true" not in self._dash("is in remote control").lower():
            raise WrongStateError(
                "the pendant is in local control; the controller refuses "
                "Dashboard load/play until it is switched to Remote",
                command="arm",
            )

    def _wait_mode(self, wanted: str) -> None:
        deadline = time.monotonic() + POWER_UP_TIMEOUT_S
        while time.monotonic() < deadline:
            if wanted in self._dash("robotmode").upper():
                return
            time.sleep(POWER_POLL_S)
        raise CellTimeoutError(
            f"robot mode did not reach {wanted} within "
            f"{POWER_UP_TIMEOUT_S:.0f} s",
            command="arm",
        )

    def prepare_arm(self) -> dict:
        """Clear a protective stop, power on and release the brakes.

        On a controller that is already RUNNING and NORMAL this sends
        nothing that changes state; that is the only path verified on the
        bench (2026-12-22). The protective-stop unlock and the power-on /
        brake-release branches follow the Dashboard manual and are **not
        yet verified on this arm**. Brake release can move the arm
        slightly.

        Returns:
            ``error_before`` / ``error_after`` / ``error_settled`` as
            ``[safety not NORMAL, mode not RUNNING]``, ``fault_cleared``,
            ``joints_deg``.

        Raises:
            WrongStateError: A program is in flight, or local control.
            DeviceFaultError: A safety state the Dashboard cannot clear
                (emergency stop, fault, violation), or one that came back.
        """
        if self._program is not None:
            raise WrongStateError(
                "a program owns the controller", command="arm"
            )
        self._require_remote()
        before = self._health()
        safety = before["safety"].upper()
        if SAFETY_PROTECTIVE in safety:
            self._dash("close safety popup")
            self._dash("unlock protective stop")
        elif SAFETY_NORMAL not in safety:
            raise DeviceFaultError(
                f"{before['safety']}: not something the Dashboard may "
                "clear; resolve it on the pendant",
                command="arm",
            )
        mode = self._dash("robotmode").upper()
        if MODE_POWER_OFF in mode:
            self._dash("power on")
            self._wait_mode(MODE_IDLE)
            mode = self._dash("robotmode").upper()
        if MODE_IDLE in mode:
            self._dash("brake release")
            self._wait_mode(MODE_RUNNING)
        after = self._health()["fault"]
        time.sleep(SETTLE_WATCH_S)
        settled = self._health()["fault"]
        if after != [0, 0] or settled != [0, 0]:
            raise DeviceFaultError(
                f"arm not healthy after enable (after={after}, "
                f"settled={settled}); see the pendant",
                command="arm",
            )
        return {
            "error_before": before["fault"],
            "error_after": after,
            "error_settled": settled,
            "fault_cleared": True,
            "joints_deg": self._read_joints(),
        }

    def jog_joint(
        self, joint: int, delta_deg: float, *, speed_pct: float | None = None
    ) -> dict:
        raise WrongStateError(
            "the UR cell has no jog: it would need RTDE control, which "
            "conflicts with stored programs. Run a small stored program "
            "instead.",
            command="arm",
        )

    # ── programs ────────────────────────────────────────────────────────
    def _check_program(self, name: str) -> str:
        if not name or not name.endswith(PROGRAM_SUFFIX):
            raise InvalidArgError(
                f"program name must end in {PROGRAM_SUFFIX}: {name!r}",
                command="arm",
            )
        if any(token in name for token in ("/", "\\", "..")):
            raise InvalidArgError(
                f"program name must be a bare file name, not a path: {name!r}",
                command="arm",
            )
        allowed = self._cfg.allowed_programs
        if allowed and name not in allowed:
            raise InvalidArgError(
                f"{name!r} is not in allowed_programs ({', '.join(allowed)})",
                command="arm",
            )
        return name

    def start_program(self, name: str) -> dict:
        """Load a stored program and start it; return once it has started.

        **This moves the arm, and the cell cannot bound where**: it never
        reads the program. The first move goes from wherever the arm is
        to the program's first waypoint (measured: no pendant dialog).

        Raises:
            InvalidArgError: Bad name.
            WrongStateError: A program is in flight or the controller is
                not STOPPED, local control, or the arm is not healthy.
            DeviceFaultError: ``load`` or ``play`` refused, or the program
                never started.
        """
        if not self._launch_lock.acquire(blocking=False):
            raise WrongStateError(
                "a program is already starting", command="arm"
            )
        try:
            if self._program is not None:
                raise WrongStateError(
                    f"program {self._program.name} is already running; "
                    "POST /v1/stop first",
                    command="arm",
                )
            name = self._check_program(name)
            self._require_remote()
            fault = self._health()["fault"]
            if fault != [0, 0]:
                raise WrongStateError(
                    f"arm not healthy (fault={fault}); POST /v1/arm/enable "
                    "after checking why",
                    command="arm",
                )
            state = self._state()
            if not state.upper().startswith(STATE_STOPPED):
                raise WrongStateError(
                    f"controller program state is {state!r}; POST /v1/stop "
                    "first",
                    command="arm",
                )
            path = f"{self._cfg.program_dir}/{name}"
            reply = self._dash(f"load {path}")
            if not reply.lower().startswith(REPLY_LOADING):
                raise DeviceFaultError(
                    f"load {path} refused: {reply!r}", command="arm"
                )
            loaded = self._dash("get loaded program")
            if path not in loaded:
                raise DeviceFaultError(
                    f"asked for {path}, controller has {loaded!r}",
                    command="arm",
                )
            started_at = time.monotonic()
            reply = self._dash("play")
            if not reply.lower().startswith(REPLY_STARTING):
                raise DeviceFaultError(
                    f"play refused: {reply!r}", command="arm"
                )
            how = self._confirm_started(name)
            self._program = _ProgramPending(
                name=name,
                timeout_s=float(self._cfg.max_program_s),
                started_at=started_at,
                seen_playing=how == "state",
            )
        finally:
            self._launch_lock.release()
        return {
            "name": name,
            "path": path,
            "timeout_s": self._cfg.max_program_s,
            "started_by": how,
        }

    def _confirm_started(self, name: str) -> str:
        """Wait for PLAYING or encoder motion after ``play``.

        ``programState`` keeps reading STOPPED for up to ~90 ms after
        ``play`` answers, and the encoder can move first (LearnedPatterns
        #57); without this a fast poll would call the run finished.

        Returns:
            ``"state"`` or ``"encoder"``: which signal confirmed it.

        Raises:
            DeviceFaultError: Neither within the grace period.
        """
        deadline = time.monotonic() + PROGRAM_START_GRACE_S
        while time.monotonic() < deadline:
            if self._state().upper().startswith(STATE_PLAYING):
                return "state"
            if self._max_speed() > MOVING_RAD_S:
                return "encoder"
            time.sleep(START_POLL_S)
        self._dash("stop")
        raise DeviceFaultError(
            f"{name} did not start within {PROGRAM_START_GRACE_S:.0f} s "
            "of play",
            command="arm",
        )

    def await_program(self) -> dict:
        """Wait out the running program; read the arm afterwards.

        A 200 means: the controller went back to STOPPED, the arm is
        healthy (safety NORMAL, mode RUNNING), and the encoder answered.
        Not that the arm reached a pose the cell knows.

        Raises:
            WrongStateError: Nothing in flight, or ``/v1/stop`` ended it.
            CellTimeoutError: Ran past ``max_program_s``; it is stopped.
            DeviceFaultError: The arm was not healthy when it ended (for
                example a protective stop halted it).
        """
        pending = self._program
        if pending is None:
            raise WrongStateError("no program in flight", command="arm")
        while True:
            if pending.stopped:
                self._wait_at_rest()
                raise WrongStateError(
                    f"program {pending.name} was stopped by /v1/stop",
                    command="arm",
                )
            state = self._state().upper()
            if state.startswith(STATE_PLAYING):
                pending.seen_playing = True
            elif state.startswith(STATE_STOPPED) and self._has_ended(pending):
                break
            if time.monotonic() - pending.started_at > pending.timeout_s:
                self._dash("stop")
                self._wait_at_rest()
                self._finish(pending, "timeout")
                raise CellTimeoutError(
                    f"program {pending.name} exceeded "
                    f"{pending.timeout_s:.1f} s; stopped",
                    command="arm",
                )
            time.sleep(self._cfg.program_poll_s)
        if pending.stopped:
            self._wait_at_rest()
            raise WrongStateError(
                f"program {pending.name} was stopped by /v1/stop",
                command="arm",
            )
        elapsed = time.monotonic() - pending.started_at
        health = self._health()
        if health["fault"] != [0, 0]:
            self._finish(pending, f"fault {health['fault']}", elapsed)
            raise DeviceFaultError(
                f"program {pending.name} ended with the arm not healthy: "
                f"{health['safety']}, {health['robot_mode']}",
                command="arm",
            )
        joints = self._read_joints()
        self._finish(pending, "completed", elapsed)
        return {
            "completed": True,
            "name": pending.name,
            "elapsed_s": elapsed,
            # A stored UR program reports no line number over the
            # Dashboard. None is what the schema allows for "unreadable".
            "last_line": None,
            "joints_deg": joints,
        }

    def _wait_at_rest(self) -> bool:
        """Block until the encoder reads at rest, at most a bounded time.

        Measured 2026-12-22 (M3 HTTP bench): ``/v1/stop`` 1.0 s into
        Test1 made ``/v1/arm/program`` answer 409 45 ms later, and the
        joints then moved another 1.8 deg. A caller that reads the
        answer as "the arm is still" would be wrong for ~0.2 s, so the
        stopped and timeout answers wait for rest first. Never raises
        (``_max_speed`` swallows read errors): it is on the stop path.

        Returns:
            True if the arm read at rest within ``STOP_SETTLE_MAX_S``.
        """
        deadline = time.monotonic() + STOP_SETTLE_MAX_S
        while time.monotonic() < deadline:
            if self._max_speed() < MOVING_RAD_S:
                return True
            time.sleep(START_POLL_S)
        return False

    def _has_ended(self, pending: _ProgramPending) -> bool:
        """Whether a STOPPED reading means this program has ended.

        Measured 2026-12-22: confirming the start by encoder motion and
        then reading STOPPED let ``await_program`` call a run "completed"
        ~0.1 s after ``play`` while the arm kept moving (M2 bench test).
        So STOPPED counts only after PLAYING was seen, or, for a program
        too short to be seen playing, once the start grace has passed and
        the encoder is at rest.
        """
        if pending.seen_playing:
            return True
        waited = time.monotonic() - pending.started_at
        return waited > PROGRAM_START_GRACE_S and (
            self._max_speed() < MOVING_RAD_S
        )

    def _finish(
        self,
        pending: _ProgramPending,
        outcome: str,
        elapsed: float | None = None,
    ) -> None:
        if self._program is pending:
            self._program = None
        self._last_program = {
            "name": pending.name,
            "outcome": outcome,
            "elapsed_s": elapsed,
        }

    # ── the action sets this cell does not have ─────────────────────────
    def tare(self) -> float:
        raise _no("balance")

    def calibrate(self) -> float:
        raise _no("balance")

    def read_weight(self) -> tuple[float, bool]:
        raise _no("balance")

    def set_ambient(self, level: str) -> str:
        raise _no("balance")

    def initialize(self, *, force: int = 2, ccw: bool = False) -> dict:
        raise _no("pump")

    def move_valve(self, port: int) -> str:
        raise _no("pump")

    def aspirate(self, target_uL: float) -> float:  # noqa: N803
        raise _no("pump")

    def dispense(self, target_uL: float = 0.0) -> float:  # noqa: N803
        raise _no("pump")

    def cycle(self, *args, **kwargs) -> dict:
        raise _no("pump")

    def home_gantry(self) -> tuple[float, float]:
        raise _no("stage")

    def move_gantry(self, *args, **kwargs) -> tuple[float, float]:
        raise _no("stage")

    def home_linear(self) -> float:
        raise _no("stage")

    def move_linear(self, y_mm: float) -> float:
        raise _no("stage")

    def home_zstage(self) -> float:
        raise _no("stage")

    def move_zstage(self, *args, **kwargs) -> float:
        raise _no("stage")

    def read_hotplate(self) -> dict:
        raise _no("hotplate")

    def set_hotplate_temperature(self, celsius: float) -> float:
        raise _no("hotplate")

    def set_hotplate_heater(self, *, enabled: bool) -> dict:
        raise _no("hotplate")

    def set_hotplate_speed(self, rpm: float) -> float:
        raise _no("hotplate")

    def set_hotplate_stirrer(self, *, enabled: bool) -> dict:
        raise _no("hotplate")

    def read_lamp(self) -> dict:
        raise _no("lamp")

    def set_lamp(self, *, enabled: bool) -> dict:
        raise _no("lamp")

    def read_fan(self) -> dict:
        raise _no("fan")

    def set_fan(self, *, enabled: bool) -> dict:
        raise _no("fan")

    # ── safety / lifecycle ──────────────────────────────────────────────
    def stop(self) -> dict:
        """Stop the running program. Takes no lock and never raises.

        Measured 2026-12-22: from 0.77 rad/s the arm is at rest 193 ms
        after the Dashboard ``stop``. This is a software stop; the
        pendant e-stop is the safety stop.

        Returns:
            ``{"program": ..., "dashboard": ...}`` outcome strings.
        """
        result: dict[str, str] = {}
        pending = self._program
        if pending is not None:
            pending.stopped = True
        try:
            result["dashboard"] = self._robot.dashboard_command("stop")
        except Exception as exc:  # noqa: BLE001 — an e-stop never raises
            result["dashboard"] = f"failed: {exc}"
        if pending is not None:
            self._finish(pending, "stopped")
            result["program"] = "stopped"
        else:
            result["program"] = "idle"
        return result

    def close(self) -> None:
        if self._program is not None:
            print(
                f"warning: stopping program {self._program.name}: "
                f"{self.stop()}",
                file=sys.stderr,
            )
        try:
            self._robot.disconnect()
        except Exception as exc:  # noqa: BLE001
            print(f"warning: disconnect failed: {exc}", file=sys.stderr)
