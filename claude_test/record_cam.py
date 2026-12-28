#!/usr/bin/env python3
"""Record a lab camera to mp4, optionally around a command, and measure it.

The bench's verification video (docs/로봇작업계획서_UR7e_cell7_20261222.md
§5). The camera is one of the lab's fixed Hikvision cameras
(docs/camera_rtsp_addresses.pdf); cam2 at 192.168.0.94 sees the UR arm
and the cell5 fan in one frame. The wrist camera is deliberately not
used.

Two ways to run it:

    # fixed length, nothing else runs
    python claude_test/record_cam.py --seconds 10 --out runs/video/idle.mp4

    # record for as long as a command runs, plus a lead-in and a tail
    python claude_test/record_cam.py --out runs/video/fan.mp4 -- \\
        python -m orchestrator run scenarios/opening_ceremony/fan.yaml

The stream is copied, not re-encoded (``ffmpeg -c copy``), so the mp4 is
exactly what the camera sent and recording costs almost no CPU. ffmpeg
is stopped with ``q`` on its stdin so the file is finalised properly.

After recording, the script reads the mp4 back and reports:

* size, duration, frame count, SHA-256
* **motion**: the share of the frame (or a ``--roi``), in percent, whose
  grey level changed by more than ``CHANGE_LEVEL`` between frames
  sampled ``--sample-s`` apart. A moving arm or fan blade shows as a
  few percent or more; a still scene reads 0.
* **return**: the same measure between the first and the last sample,
  for programs that end where they started.

Why a changed *area* and not a mean difference: on this bench the
lighting flickers against the camera's exposure, and the picture carries
slow horizontal bands of +/-20 grey levels that drift through the frame
(measured 2026-12-22 on a 10 s still recording, LearnedPatterns). A mean
difference grows from 0.2 to 8.7 over those 10 s with nothing moving; the
share of pixels changed by more than 30 levels stays at 0.000 % for every
pair of frames. The pass/fail thresholds for a moving arm (plan §5, C1 and
C2) are still to be measured, not guessed.

The camera account is read from the repo-root ``.env`` (``id=`` and
``password=`` lines, inside its ``#CameraAccount`` block when the file
has one). It is never printed; the RTSP URL in every message
has the password masked. It does reach ffmpeg's argv, so it is visible
to ``ps`` on this machine for as long as the recording runs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import cv2
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = REPO_ROOT / ".env"

DEFAULT_HOST = "192.168.0.94"  # cam2, docs/camera_rtsp_addresses.pdf
RTSP_PORT = 554
#: Hikvision channel paths: 101 = main (2560x1440), 102 = sub (704x480).
CHANNEL_PATH = {"main": "101", "sub": "102"}
DEFAULT_STREAM = "sub"

#: Recording before the command starts and after it ends, so the mp4
#: covers the whole run even with ffmpeg's start-up latency.
DEFAULT_LEAD_S = 3.0
DEFAULT_TAIL_S = 3.0
#: How long ffmpeg may take to finalise the file after ``q``.
FFMPEG_STOP_TIMEOUT_S = 15.0
#: How long to wait for the first bytes before calling the camera dead.
FIRST_BYTES_TIMEOUT_S = 15.0
POLL_S = 0.2

DEFAULT_SAMPLE_S = 0.5
#: Analysis works on a downscaled grey image; motion is a coarse signal
#: and full resolution only adds sensor noise and time.
ANALYSIS_WIDTH = 320
#: Blur before differencing, to drop compression texture (pixels, odd).
BLUR_KERNEL = 5
#: Grey-level change that counts as "changed". Measured on cam2's sub
#: stream, 2026-12-22, still scene, 10 s: 20 levels marks 1.4 % of the
#: frame changed by lighting flicker alone, 30 marks 0.000 %.
CHANGE_LEVEL = 30.0
PERCENT = 100.0
HASH_CHUNK = 65536
BYTES_PER_MB = 1_000_000
EXIT_OK = 0
EXIT_FAILED = 1
#: ``.env`` header line naming the camera account's block.
CAMERA_SECTION = "CameraAccount"


def read_account(path: Path) -> tuple[str, str]:
    """Read the camera account from a ``key=value`` file.

    The file may hold more than one account under ``#`` header lines
    (since 2026-12-28 it also has ``#RobotAccount`` with the same key
    names). When a ``#CameraAccount`` header is present, only the keys
    in its block count; the block ends at the next ``#`` header. A file
    with no such header is read whole, as before.

    Args:
        path: The ``.env`` file.

    Returns:
        ``(user, password)``.

    Raises:
        SystemExit: The file or one of the two keys is missing or empty.
    """
    if not path.is_file():
        sys.exit(f"camera account file not found: {path}")
    lines = [raw.strip() for raw in path.read_text().splitlines()]
    has_header = any(
        line.lstrip("#").strip() == CAMERA_SECTION for line in lines
    )
    in_block = not has_header
    values: dict[str, str] = {}
    for line in lines:
        if line.startswith("#"):
            if has_header:
                in_block = line.lstrip("#").strip() == CAMERA_SECTION
            continue
        if not in_block or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("'\"")
    try:
        account = (values["id"], values["password"])
    except KeyError as exc:
        sys.exit(f"{path} has no {exc.args[0]}= line")
    if not all(account):
        sys.exit(f"{path}: the camera account has an empty value")
    return account


def rtsp_url(host: str, stream: str, user: str, password: str) -> str:
    """Build the camera's RTSP URL, credentials percent-encoded.

    Args:
        host: Camera address on the LAN.
        stream: ``main`` or ``sub``.
        user: Account name.
        password: Account password.

    Returns:
        The URL ffmpeg opens.
    """
    auth = f"{quote(user, safe='')}:{quote(password, safe='')}"
    channel = CHANNEL_PATH[stream]
    return f"rtsp://{auth}@{host}:{RTSP_PORT}/Streaming/Channels/{channel}"


def masked(url: str, password: str) -> str:
    """Return ``url`` with the password replaced by ``***``."""
    return url.replace(quote(password, safe=""), "***")


def start_ffmpeg(url: str, out: Path) -> subprocess.Popen:
    """Start copying the RTSP stream into ``out``.

    Args:
        url: RTSP URL including credentials.
        out: mp4 to write; its folder is created.

    Returns:
        The running ffmpeg process, stdin open for the ``q`` that stops
        it.
    """
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        sys.exit(
            "ffmpeg not on PATH (conda install -n sdl -c conda-forge ffmpeg)"
        )
    out.parent.mkdir(parents=True, exist_ok=True)
    argv = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-rtsp_transport",
        "tcp",
        "-i",
        url,
        "-c",
        "copy",
        "-an",
        # Write the index up front so a file cut short still plays.
        "-movflags",
        "+faststart",
        "-n",  # never overwrite an existing recording
        str(out),
    ]
    return subprocess.Popen(  # noqa: S603 -- fixed argv, no shell
        argv,
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def wait_first_bytes(proc: subprocess.Popen, out: Path) -> None:
    """Block until ffmpeg has written something, or fail.

    Raises:
        SystemExit: ffmpeg exited or nothing arrived in time.
    """
    deadline = time.monotonic() + FIRST_BYTES_TIMEOUT_S
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            err = proc.stderr.read().decode(errors="replace").strip()
            sys.exit(f"ffmpeg exited before recording: {err}")
        if out.exists() and out.stat().st_size > 0:
            return
        time.sleep(POLL_S)
    stop_ffmpeg(proc)
    sys.exit(f"no video after {FIRST_BYTES_TIMEOUT_S:.0f} s")


def stop_ffmpeg(proc: subprocess.Popen) -> str:
    """Ask ffmpeg to finish the file, then wait for it.

    Returns:
        ffmpeg's stderr, for the report.
    """
    if proc.poll() is None:
        try:
            proc.stdin.write(b"q")
            proc.stdin.flush()
        except BrokenPipeError:
            pass
        try:
            proc.wait(timeout=FFMPEG_STOP_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=FFMPEG_STOP_TIMEOUT_S)
    return proc.stderr.read().decode(errors="replace").strip()


def sha256(path: Path) -> str:
    """SHA-256 of a file, hex."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(HASH_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def parse_roi(text: str | None) -> tuple[float, float, float, float] | None:
    """Parse ``x,y,w,h`` given as fractions of the frame (0-1)."""
    if text is None:
        return None
    parts = tuple(float(v) for v in text.split(","))
    if len(parts) != 4 or not all(0.0 <= v <= 1.0 for v in parts):
        sys.exit("--roi wants four fractions x,y,w,h between 0 and 1")
    return parts


def grey_small(frame: np.ndarray, roi) -> np.ndarray:
    """Crop to the ROI, downscale and convert to grey float."""
    if roi is not None:
        height, width = frame.shape[:2]
        x, y, w, h = roi
        frame = frame[
            int(y * height) : int((y + h) * height),
            int(x * width) : int((x + w) * width),
        ]
    scale = ANALYSIS_WIDTH / frame.shape[1]
    small = cv2.resize(
        frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA
    )
    grey = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
    return cv2.GaussianBlur(grey, (BLUR_KERNEL, BLUR_KERNEL), 0)


def changed_pct(before: np.ndarray, after: np.ndarray) -> float:
    """Percent of pixels whose grey level moved by more than the level."""
    return float(np.mean(np.abs(after - before) > CHANGE_LEVEL)) * PERCENT


def analyse(path: Path, sample_s: float, roi) -> dict:
    """Read the mp4 back and measure duration and motion.

    Args:
        path: Recorded mp4.
        sample_s: Seconds between compared frames.
        roi: Region of interest as fractions, or None for the frame.

    Returns:
        A report dict (see module docstring).
    """
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
    frames = 0
    samples: list[tuple[float, np.ndarray]] = []
    next_t = 0.0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
        frames += 1
        if t >= next_t:
            samples.append((t, grey_small(frame, roi)))
            next_t = t + sample_s
    cap.release()
    duration = samples[-1][0] if samples else 0.0
    motion = [
        (round(t1, 2), round(changed_pct(a, b), 3))
        for (_, a), (t1, b) in zip(samples, samples[1:], strict=False)
    ]
    values = [m for _, m in motion]
    report = {
        "frames": frames,
        "fps_reported": round(fps, 2),
        "duration_s": round(duration, 2),
        "samples": len(samples),
        "change_level": CHANGE_LEVEL,
        "motion_pct_median": round(statistics.median(values), 3)
        if values
        else None,
        "motion_pct_max": round(max(values), 3) if values else None,
        "return_first_last": round(
            changed_pct(samples[0][1], samples[-1][1]), 3
        )
        if len(samples) >= 2
        else None,
        "motion_series": motion,
    }
    return report


def main() -> int:
    """Record, run the optional command, stop, analyse, report."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument(
        "--stream", choices=sorted(CHANNEL_PATH), default=DEFAULT_STREAM
    )
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--seconds",
        type=float,
        help="fixed length; required when no command is given",
    )
    parser.add_argument("--lead-s", type=float, default=DEFAULT_LEAD_S)
    parser.add_argument("--tail-s", type=float, default=DEFAULT_TAIL_S)
    parser.add_argument("--sample-s", type=float, default=DEFAULT_SAMPLE_S)
    parser.add_argument("--roi", help="x,y,w,h as fractions of the frame")
    parser.add_argument("--env", type=Path, default=ENV_PATH)
    parser.add_argument(
        "--json", type=Path, help="also write the report here as JSON"
    )
    parser.add_argument(
        "--analyse",
        type=Path,
        help="only measure an existing mp4; nothing is recorded",
    )
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.analyse is not None:
        result = analyse(args.analyse, args.sample_s, parse_roi(args.roi))
        print(json.dumps(result, indent=2))
        return EXIT_OK
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if args.out is None:
        parser.error("--out is required when recording")
    if not command and args.seconds is None:
        parser.error("give --seconds or a command after --")
    if args.out.exists():
        parser.error(f"{args.out} exists; recordings are never overwritten")

    user, password = read_account(args.env)
    url = rtsp_url(args.host, args.stream, user, password)
    print(f"recording {masked(url, password)} -> {args.out}", flush=True)

    proc = start_ffmpeg(url, args.out)
    wait_first_bytes(proc, args.out)
    started = time.monotonic()
    started_utc = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    command_rc = None
    try:
        if command:
            time.sleep(args.lead_s)
            print(f"running: {' '.join(command)}", flush=True)
            command_rc = subprocess.call(command)  # noqa: S603
            time.sleep(args.tail_s)
        else:
            time.sleep(args.seconds)
    finally:
        wall = time.monotonic() - started
        err = stop_ffmpeg(proc)

    report = {
        "file": str(args.out),
        "stream": args.stream,
        "host": args.host,
        "started_utc": started_utc,
        "wall_s": round(wall, 2),
        "size_mb": round(args.out.stat().st_size / BYTES_PER_MB, 3),
        "sha256": sha256(args.out),
        "command": command or None,
        "command_rc": command_rc,
        "roi": args.roi,
        "ffmpeg_stderr": err or None,
    }
    report.update(analyse(args.out, args.sample_s, parse_roi(args.roi)))
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n")
    summary = {k: v for k, v in report.items() if k != "motion_series"}
    print(json.dumps(summary, indent=2))
    if command_rc not in (None, 0):
        return EXIT_FAILED
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
