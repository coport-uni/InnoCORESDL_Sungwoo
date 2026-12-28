"""M3 bench of the UR cell's L1 HTTP path (cell7, issue #76).

Talks only to a running UR cell server (``python -m server --config
server/nuc1/cell7_ur.toml``); it never opens the robot itself, so the
server stays the one owner (CLAUDE.md rule #2).

Without ``--yes`` it only reads ``GET /v1/diagnose``. **With ``--yes``
the arm moves**: it runs the program to completion with
``POST /v1/arm/program``, then runs it again and sends ``POST /v1/stop``
``--stop-after-s`` into the request, from a second thread, while the
first request is still waiting (skip that with ``--no-stop-run``).
Pass ``--yes`` only after the operator has confirmed in person (bench,
e-stop in hand, reach clear).

Example::

    python claude_test/record_cam.py -- \\
        python claude_test/bench_ur_http.py --yes --log out.md
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from datetime import datetime, timezone

import httpx

DEFAULT_BASE_URL = "http://127.0.0.1:17066/v1"
DEFAULT_PROGRAM = "Test1.urp"
DEFAULT_STOP_AFTER_S = 1.0
SETTLE_BETWEEN_RUNS_S = 2.0
REST_CHECK_GAP_S = 0.3
REST_TOLERANCE_DEG = 0.01
PROGRAM_TIMEOUT_S = 120.0
SHORT_TIMEOUT_S = 15.0


def _utc() -> str:
    """Return the current UTC time with milliseconds."""
    return datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3]


def _post(client: httpx.Client, path: str, body: dict | None = None):
    """POST and return (status, json, seconds)."""
    t0 = time.monotonic()
    r = client.post(path, json=body, timeout=PROGRAM_TIMEOUT_S)
    return r.status_code, r.json(), time.monotonic() - t0


def _at_rest(client: httpx.Client) -> tuple[bool, float, dict]:
    """Read diagnose twice; report whether the joints stayed put."""
    a = client.get("/diagnose", timeout=SHORT_TIMEOUT_S).json()
    time.sleep(REST_CHECK_GAP_S)
    b = client.get("/diagnose", timeout=SHORT_TIMEOUT_S).json()
    ja, jb = a["arm"]["joints_deg"], b["arm"]["joints_deg"]
    drift = max(abs(x - y) for x, y in zip(ja, jb))
    return drift < REST_TOLERANCE_DEG, drift, b


def _full_run(client: httpx.Client, program: str, out: list[str]) -> None:
    """Run the program to completion over HTTP."""
    out.append(f"## Run 1: `{program}` to completion\n")
    out.append(f"- request sent {_utc()} UTC")
    code, body, dt = _post(client, "/arm/program", {"name": program})
    out.append(f"- HTTP {code} after {dt:.3f} s at {_utc()} UTC")
    out.append(f"- body `{json.dumps(body)}`")
    rest, drift, diag = _at_rest(client)
    out.append(f"- at rest after return: {rest} (drift {drift:.4f} deg)")
    out.append(
        f"- state `{diag['program']['controller_state']}`, "
        f"safety `{diag['arm']['safety']}`\n"
    )


def _stop_run(
    client: httpx.Client, program: str, stop_after_s: float, out: list[str]
) -> None:
    """Run the program and stop it mid-run from a second thread."""
    out.append(
        f"## Run 2: `{program}` with `/v1/stop` at {stop_after_s:.1f} s\n"
    )
    result: dict = {}

    def run() -> None:
        result["sent"] = _utc()
        result["resp"] = _post(client, "/arm/program", {"name": program})
        result["done"] = _utc()

    th = threading.Thread(target=run)
    th.start()
    time.sleep(stop_after_s)
    stop_sent = _utc()
    s_code, s_body, s_dt = _post(client, "/stop")
    th.join(PROGRAM_TIMEOUT_S)
    code, body, dt = result["resp"]
    out.append(f"- program request sent {result['sent']} UTC")
    out.append(
        f"- stop sent {stop_sent} UTC, HTTP {s_code} after "
        f"{s_dt:.3f} s, body `{json.dumps(s_body)}`"
    )
    out.append(
        f"- program request: HTTP {code} after {dt:.3f} s at "
        f"{result['done']} UTC"
    )
    out.append(f"- body `{json.dumps(body)}`")
    rest, drift, diag = _at_rest(client)
    out.append(f"- at rest after return: {rest} (drift {drift:.4f} deg)")
    out.append(f"- joints {[round(j, 3) for j in diag['arm']['joints_deg']]}")
    out.append(
        f"- state `{diag['program']['controller_state']}`, "
        f"safety `{diag['arm']['safety']}`\n"
    )


def main() -> None:
    """Parse arguments and run the bench."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL)
    ap.add_argument("--program", default=DEFAULT_PROGRAM)
    ap.add_argument("--stop-after-s", type=float, default=DEFAULT_STOP_AFTER_S)
    ap.add_argument(
        "--no-stop-run",
        action="store_true",
        help="only the run to completion, no mid-run /v1/stop",
    )
    ap.add_argument(
        "--yes",
        action="store_true",
        help="MOVE THE ARM (operator confirmed in person)",
    )
    ap.add_argument("--log", help="also write the record here (markdown)")
    args = ap.parse_args()

    out = [f"# UR cell HTTP bench, {_utc()} UTC, {args.base_url}\n"]
    with httpx.Client(base_url=args.base_url) as client:
        diag = client.get("/diagnose", timeout=SHORT_TIMEOUT_S).json()
        out.append(
            f"- diagnose before: ready {diag['arm']['ready']}, "
            f"fault {diag['arm']['fault']}, state "
            f"`{diag['program']['controller_state']}`\n"
        )
        if args.yes:
            _full_run(client, args.program, out)
            if not args.no_stop_run:
                time.sleep(SETTLE_BETWEEN_RUNS_S)
                _stop_run(client, args.program, args.stop_after_s, out)
    text = "\n".join(out)
    print(text)
    if args.log:
        with open(args.log, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")


if __name__ == "__main__":
    main()
