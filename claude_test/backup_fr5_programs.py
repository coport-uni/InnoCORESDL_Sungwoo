#!/usr/bin/env python3
"""Back up everything an FR5 controller knows about its taught motion.

READ ONLY. Written before the FR5 arms are replaced by UR7e arms
(2026-12-21): the repo holds only Lua *names* and completion floors, so
the coordinates live nowhere but on the two controllers.

What is saved, per controller, under ``backup/fr5/<robot_id>/<UTC>/``:

* ``lua/``              every Lua program on the controller, byte for byte
* ``teach_points.json`` every named teaching point a program refers to
  (``x y z rx ry rz``, the six joint angles, tool and wobj numbers)
* ``teach_points.csv``  the same table, for a spreadsheet
* ``frames.json``       tool and workpiece coordinate systems, the active
  TCP / wobj, the current joint and TCP pose, the software version
* ``MANIFEST.md``       what was asked, what answered, SHA-256 per file

THIS SCRIPT DOES NOT MOVE THE ARM. It issues getters and file downloads
only -- no ``Mode()``, no ``ProgramLoad``, no ``ProgramRun``, no ``MoveJ``,
no upload, no delete. Every call is wrapped, so one failing call still
leaves the rest of the backup on disk.

    python claude_test/backup_fr5_programs.py \
        --ip 192.168.0.59 --robot-id fr5_b

The cell server owns the controller session while it is up, so **stop it
first** (CLAUDE.md Folder-specific rule #2).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

#: fairino SDK "no error".
SDK_OK = 0
#: ``fileType`` of a Lua program in the controller's file-transfer RPC.
LUA_FILE_TYPE = 0
#: One-shot TCP port the controller serves a requested file on.
FILE_PORT = 20011
FILE_TIMEOUT_S = 5.0
RECV_CHUNK = 4096
#: Download frame: head, 10-digit total size, 32-char MD5, file, tail.
FRAME_HEAD = b"/f/b"
FRAME_TAIL = b"/b/f"
SIZE_END = len(FRAME_HEAD) + 10
HEADER_LEN = SIZE_END + 32
#: The file port is not always listening the instant the RPC returns.
CONNECT_ATTEMPTS = 10
CONNECT_RETRY_S = 0.3
DOWNLOAD_ATTEMPTS = 3
DOWNLOAD_RETRY_S = 1.0
#: Pause between files so the controller can tear the port down.
DOWNLOAD_GAP_S = 0.5
#: ``flag`` argument of the pose getters: 1 = non-blocking.
READ_NONBLOCKING = 1
#: Coordinate-system slots the WebApp offers for tools and workpieces.
FRAME_SLOTS = 15
#: Fields of one teaching point, in the order the controller sends them
#: (``GetRobotTeachingPoint`` docstring in the vendored SDK).
POINT_FIELDS = (
    "x",
    "y",
    "z",
    "rx",
    "ry",
    "rz",
    "j1",
    "j2",
    "j3",
    "j4",
    "j5",
    "j6",
    "tool",
    "wobj",
    "speed",
    "acc",
    "e1",
    "e2",
    "e3",
    "e4",
)
#: Words that can sit in a Lua argument list without being a point name.
LUA_NON_POINTS = frozenset(
    {
        "and",
        "break",
        "do",
        "else",
        "elseif",
        "end",
        "false",
        "for",
        "function",
        "if",
        "in",
        "local",
        "nil",
        "not",
        "or",
        "repeat",
        "return",
        "then",
        "true",
        "until",
        "while",
    }
)
_CALL_ARGS = re.compile(r"[A-Za-z_][\w.]*\s*\(([^()]*)\)")
#: Point names may start with a digit (``1203ZensorHotPlateMid``), which
#: plain Lua identifiers cannot; a bare number is not a name.
_IDENTIFIER = re.compile(r"^(?=\w*[A-Za-z_])\w+$")
_LUA_COMMENT = re.compile(r"--.*$", re.MULTILINE)


def _try(call) -> dict:
    """Run one read and record the raw return or the exception.

    Args:
        call: Zero-argument callable issuing the read.

    Returns:
        ``{"value": ...}`` on return, ``{"error": "..."}`` on exception.
    """
    try:
        return {"value": call()}
    except Exception as exc:  # noqa: BLE001 — recording it *is* the job
        return {"error": f"{type(exc).__name__}: {exc}"}


def _ok(record: dict) -> bool:
    """True if a raw XML-RPC record came back with error code 0."""
    value = record.get("value")
    if isinstance(value, (list, tuple)) and value:
        return value[0] == SDK_OK
    return value == SDK_OK


def list_programs(rpc) -> tuple[dict, list[str]]:
    """Ask the controller which Lua programs it holds.

    Args:
        rpc: A connected ``fairino.Robot.RPC``.

    Returns:
        The raw record and the parsed program names (empty on failure).
    """
    record = _try(rpc.robot.GetLuaList)
    if not _ok(record):
        return record, []
    names = [n for n in str(record["value"][2]).split(";") if n]
    return record, names


def _fetch_lua(rpc, ip: str, name: str) -> bytes:
    """Download one Lua program's bytes, with the reason on failure.

    Re-implements the vendored SDK's ``__FileDownLoad`` because that one
    returns a bare -1 for every failure. Measured on fr5_b, 2026-12-21:
    18 of 21 files came back -1 through the SDK while 3 downloaded intact.

    Wire format: the XML-RPC ``FileDownload(0, name)`` arms a one-shot
    TCP server on ``FILE_PORT``; it sends ``/f/b`` + a 10-digit total size
    + a 32-char MD5 + the file + ``/b/f``, and expects ``SUCCESS`` back.

    Args:
        rpc: A connected ``fairino.Robot.RPC``.
        ip: Controller IP address.
        name: Lua file name on the controller.

    Returns:
        The file's bytes, MD5-verified.

    Raises:
        RuntimeError: Naming the step that failed.
    """
    rtn = rpc.robot.FileDownload(LUA_FILE_TYPE, name)
    if rtn != SDK_OK:
        raise RuntimeError(f"FileDownload RPC returned {rtn!r}")
    sock = None
    last_exc: Exception | None = None
    for _ in range(CONNECT_ATTEMPTS):
        try:
            sock = socket.create_connection(
                (ip, FILE_PORT), timeout=FILE_TIMEOUT_S
            )
            break
        except OSError as exc:
            last_exc = exc
            time.sleep(CONNECT_RETRY_S)
    if sock is None:
        raise RuntimeError(f"port {FILE_PORT} connect failed: {last_exc}")
    with sock:
        buf = bytearray()
        total = None
        while total is None or len(buf) < total:
            chunk = sock.recv(RECV_CHUNK)
            if not chunk:
                # An empty file arrives without its tail (demoA.lua on
                # fr5_b: 46 of 50 bytes). The MD5 check below still
                # decides whether what arrived is the whole file.
                if total is not None and len(buf) == total - len(FRAME_TAIL):
                    break
                raise RuntimeError(
                    f"link closed after {len(buf)} of {total} bytes"
                )
            buf += chunk
            if total is None and len(buf) >= HEADER_LEN:
                if bytes(buf[: len(FRAME_HEAD)]) != FRAME_HEAD:
                    raise RuntimeError(f"bad frame head {bytes(buf[:8])!r}")
                total = int(buf[len(FRAME_HEAD) : SIZE_END])
        want_md5 = buf[SIZE_END:HEADER_LEN].decode("ascii")
        body = bytes(buf[HEADER_LEN : total - len(FRAME_TAIL)])
        got_md5 = hashlib.md5(body).hexdigest()  # noqa: S324 — wire check
        if got_md5 != want_md5:
            sock.sendall(b"FAIL")
            raise RuntimeError(f"MD5 mismatch: {got_md5} != {want_md5}")
        sock.sendall(b"SUCCESS")
    return body


def download_programs(rpc, ip: str, names: list[str], lua_dir: Path) -> dict:
    """Download each Lua program into ``lua_dir``.

    Args:
        rpc: A connected ``fairino.Robot.RPC``.
        ip: Controller IP address.
        names: Program file names from :func:`list_programs`.
        lua_dir: Existing directory to save into.

    Returns:
        ``name -> {"ok", "detail", "sha256", "bytes"}``.
    """
    results = {}
    for name in names:
        detail = ""
        for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
            record = _try(lambda n=name: _fetch_lua(rpc, ip, n))
            if "value" in record:
                (lua_dir / name).write_bytes(record["value"])
                detail = f"attempt {attempt}"
                break
            detail = f"attempt {attempt}: {record['error']}"
            time.sleep(DOWNLOAD_RETRY_S)
        target = lua_dir / name
        saved = target.is_file()
        results[name] = {
            "ok": saved,
            "detail": detail,
            "sha256": _sha256(target) if saved else None,
            "bytes": target.stat().st_size if saved else None,
        }
        print(f"  lua  {name:<34} {'ok' if saved else 'FAILED'}  {detail}")
        time.sleep(DOWNLOAD_GAP_S)
    return results


def candidate_points(lua_dir: Path) -> dict[str, list[str]]:
    """Collect bare identifiers used as call arguments in the programs.

    FR Lua refers to a taught point by its bare name (``PTP(p1,100,-1,0)``),
    so every identifier in an argument list is a candidate. The controller
    decides which ones are real points.

    Args:
        lua_dir: Directory holding the downloaded programs.

    Returns:
        ``identifier -> sorted list of programs that use it``.
    """
    found: dict[str, set[str]] = {}
    for path in sorted(lua_dir.glob("*.lua")):
        text = path.read_text(encoding="utf-8", errors="replace")
        text = _LUA_COMMENT.sub("", text)
        for args in _CALL_ARGS.findall(text):
            for token in (a.strip() for a in args.split(",")):
                if _IDENTIFIER.match(token) and token not in LUA_NON_POINTS:
                    found.setdefault(token, set()).add(path.name)
    return {name: sorted(users) for name, users in sorted(found.items())}


def read_points(rpc, candidates: dict[str, list[str]]) -> tuple[dict, dict]:
    """Query every candidate name as a teaching point.

    Args:
        rpc: A connected ``fairino.Robot.RPC``.
        candidates: Output of :func:`candidate_points`.

    Returns:
        ``(points, misses)``: points maps a name to its field dict plus
        ``used_by``; misses maps a name to the controller's raw answer.
    """
    points: dict[str, dict] = {}
    misses: dict[str, str] = {}
    for name, users in candidates.items():
        record = _try(lambda n=name: rpc.robot.GetRobotTeachingPoint(n))
        fields = None
        if _ok(record) and len(record["value"]) > 1:
            fields = str(record["value"][1]).split(",")
        if fields is None or len(fields) != len(POINT_FIELDS):
            misses[name] = repr(record.get("value", record.get("error")))
            continue
        point = dict(zip(POINT_FIELDS, fields, strict=True))
        point["used_by"] = users
        points[name] = point
    return points, misses


def read_frames(rpc) -> dict:
    """Read coordinate systems, the live pose and the software version.

    Args:
        rpc: A connected ``fairino.Robot.RPC``.

    Returns:
        One raw record per read, keyed by a readable label.
    """
    robot = rpc.robot
    frames = {
        "GetSoftwareVersion": _try(robot.GetSoftwareVersion),
        "GetActualTCPNum": _try(
            lambda: robot.GetActualTCPNum(READ_NONBLOCKING)
        ),
        "GetActualWObjNum": _try(
            lambda: robot.GetActualWObjNum(READ_NONBLOCKING)
        ),
        "GetTCPOffset": _try(lambda: robot.GetTCPOffset(READ_NONBLOCKING)),
        "GetWObjOffset": _try(lambda: robot.GetWObjOffset(READ_NONBLOCKING)),
        "GetActualJointPosDegree": _try(
            lambda: robot.GetActualJointPosDegree(READ_NONBLOCKING)
        ),
        "GetActualTCPPose": _try(
            lambda: robot.GetActualTCPPose(READ_NONBLOCKING)
        ),
        "GetLoadedProgram": _try(robot.GetLoadedProgram),
        "tool_coords": {},
        "wobj_coords": {},
    }
    for slot in range(FRAME_SLOTS):
        frames["tool_coords"][slot] = _try(
            lambda s=slot: robot.GetToolCoordWithID(s)
        )
        frames["wobj_coords"][slot] = _try(
            lambda s=slot: robot.GetWObjCoordWithID(s)
        )
    return frames


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_points(out_dir: Path, points: dict, misses: dict) -> None:
    """Write the teaching points as JSON and as a CSV table."""
    payload = {"points": points, "not_points": misses}
    (out_dir / "teach_points.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    with (out_dir / "teach_points.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.writer(handle)
        writer.writerow(("name", *POINT_FIELDS, "used_by"))
        for name, point in points.items():
            writer.writerow(
                (
                    name,
                    *(point[f] for f in POINT_FIELDS),
                    ";".join(point["used_by"]),
                )
            )


def write_manifest(
    out_dir: Path,
    args: argparse.Namespace,
    stamp: str,
    list_record: dict,
    downloads: dict,
    points: dict,
    misses: dict,
) -> None:
    """Write MANIFEST.md: what was asked, what answered, file hashes."""
    saved = sum(1 for d in downloads.values() if d["ok"])
    lines = [
        f"# FR5 backup — {args.robot_id} ({args.ip})",
        "",
        f"- UTC: {stamp}",
        "- Read-only: getters and file downloads; no mode change, no "
        "program load or run, no motion, no upload, no delete.",
        f"- Lua programs: **{saved}/{len(downloads)} saved**.",
        f"- Teaching points resolved: **{len(points)}** "
        f"({len(misses)} argument names were not points).",
        "",
        "## raw GetLuaList()",
        "",
        "```",
        repr(list_record.get("value", list_record.get("error"))),
        "```",
        "",
        "## Lua programs",
        "",
        "| file | bytes | sha256 | result |",
        "|---|---|---|---|",
    ]
    for name, d in downloads.items():
        result = "ok" if d["ok"] else f"FAILED: {d['detail']}"
        lines.append(
            f"| `{name}` | {d['bytes'] or '-'} | "
            f"`{d['sha256'] or '-'}` | {result} |"
        )
    lines += ["", "## Teaching points", ""]
    if points:
        lines += ["| name | used by |", "|---|---|"]
        lines += [
            f"| `{name}` | {', '.join(p['used_by'])} |"
            for name, p in points.items()
        ]
    else:
        lines.append(
            "None resolved. Either the programs carry their coordinates "
            "inline, or `GetRobotTeachingPoint` does not answer on this "
            "firmware — read `teach_points.json` (`not_points`) and the "
            "Lua files to tell which."
        )
    (out_dir / "MANIFEST.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="backup_fr5_programs",
        description=(
            "Read-only backup of an FR5 controller's Lua programs, "
            "teaching points and coordinate systems. Nothing moves."
        ),
    )
    parser.add_argument("--ip", required=True, help="Controller IP address.")
    parser.add_argument(
        "--robot-id", required=True, help="Arm label, e.g. fr5_b."
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "backup" / "fr5",
        help="Backup root; a <robot_id>/<UTC>/ folder is created in it.",
    )
    args = parser.parse_args(argv)

    from external.FR5Controller.fairino.Robot import RPC

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out / args.robot_id / stamp
    lua_dir = out_dir / "lua"
    lua_dir.mkdir(parents=True)

    print(f"connecting to {args.robot_id} at {args.ip} …")
    print("read-only: nothing on this path moves the arm.")
    try:
        rpc = RPC(args.ip)
    except OSError as exc:
        print(f"ERROR: cannot reach {args.ip}: {exc}", file=sys.stderr)
        return 2

    try:
        list_record, names = list_programs(rpc)
        print(f"controller lists {len(names)} Lua program(s)")
        downloads = download_programs(rpc, args.ip, names, lua_dir)
        candidates = candidate_points(lua_dir)
        points, misses = read_points(rpc, candidates)
        print(
            f"  teaching points: {len(points)} resolved "
            f"of {len(candidates)} candidate names"
        )
        frames = read_frames(rpc)
    finally:
        try:
            rpc.CloseRPC()
        except Exception:  # noqa: BLE001 — vendored CloseRPC always raises
            pass

    write_points(out_dir, points, misses)
    (out_dir / "frames.json").write_text(
        json.dumps(frames, indent=2, ensure_ascii=False, default=repr) + "\n",
        encoding="utf-8",
    )
    write_manifest(out_dir, args, stamp, list_record, downloads, points, misses)
    print(f"wrote {out_dir}")
    failed = [n for n, d in downloads.items() if not d["ok"]]
    if failed or not names:
        print(
            f"INCOMPLETE: {len(failed)} program(s) not saved", file=sys.stderr
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
