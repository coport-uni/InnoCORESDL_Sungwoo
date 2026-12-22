#!/usr/bin/env python3
"""Mirror a UR controller's ``/programs`` folder into the repo.

READ ONLY on the robot. The programs (``.urp``), the installations they
depend on (``.installation`` / ``.variables``) and any ``.script`` files
live on the controller; this copies them, byte for byte, to
``scenarios/URRobot/<cell folder>/`` so they are versioned with the
scenarios that name them.

What is written under ``--out``:

* the controller's ``/programs`` tree, same relative paths
* ``MANIFEST.md``   when, from where, SHA-256 per file, and the
  Dashboard's read-only answers (software version, loaded program)

THIS SCRIPT DOES NOT MOVE THE ARM. Over SSH it runs ``find``,
``sha256sum`` and ``tar -c`` only; over the Dashboard it sends getters
only -- no ``load``, no ``play``, no ``stop``, no upload, no delete.

    python claude_test/backup_ur_programs.py \
        --host 192.168.0.144 --out scenarios/URRobot/Cell7_144

Authentication is the SSH key of the user running this (registered in
the controller's ``/root/.ssh/authorized_keys``); the script never asks
for or stores a password.

Two things it deliberately does not do:

* **Follow symlinks.** A USB stick appears as a link under ``/programs``
  (``KINGSTON -> /media/...``); it is not controller storage and it
  dangles once the stick is pulled.
* **Delete local files.** A file that is in ``--out`` but no longer on
  the robot is listed in the manifest and left alone -- removing it is a
  decision for whoever reads the diff.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import socket
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

#: Where PolyScope keeps programs and installations on the controller.
REMOTE_PROGRAM_DIR = "/programs"
#: The only account the controller's sshd accepted on this bench.
SSH_USER = "root"
SSH_CONNECT_TIMEOUT_S = 5
#: Ceiling on one SSH command. The whole tree is a few kilobytes today;
#: this only has to outlast a slow link.
SSH_COMMAND_TIMEOUT_S = 120
DASHBOARD_PORT = 29999
DASHBOARD_TIMEOUT_S = 5.0
RECV_CHUNK = 4096
#: Dashboard commands that only report. Anything that changes the
#: controller's state (``load``, ``play``, ``stop``, ``power on``,
#: ``brake release``, ``unlock protective stop``) must never be added.
DASHBOARD_GETTERS = (
    "PolyscopeVersion",
    "get robot model",
    "get serial number",
    "robotmode",
    "safetystatus",
    "get loaded program",
    "programState",
    "is in remote control",
)
MANIFEST_NAME = "MANIFEST.md"
HASH_CHUNK = 65536
#: ``sha256sum`` prints the digest, two separator characters, the path.
SHA256_HEX_LEN = 64
SHA256_PATH_OFFSET = SHA256_HEX_LEN + 2
EXIT_OK = 0
EXIT_FAILED = 1


def run_ssh(host: str, command: str, stdin: bytes | None = None) -> bytes:
    """Run one command on the controller over key-authenticated SSH.

    Args:
        host: Controller address.
        command: Shell command line to run remotely.
        stdin: Bytes fed to the remote command, if it reads any.

    Returns:
        The command's standard output, raw.

    Raises:
        RuntimeError: SSH failed or the command exited non-zero.
    """
    argv = [
        "ssh",
        "-o",
        "BatchMode=yes",
        "-o",
        f"ConnectTimeout={SSH_CONNECT_TIMEOUT_S}",
        f"{SSH_USER}@{host}",
        command,
    ]
    done = subprocess.run(  # noqa: S603 -- fixed argv, no shell here
        argv,
        input=stdin,
        capture_output=True,
        timeout=SSH_COMMAND_TIMEOUT_S,
        check=False,
    )
    if done.returncode != 0:
        detail = done.stderr.decode(errors="replace").strip()
        raise RuntimeError(f"ssh {command!r} failed: {detail}")
    return done.stdout


def remote_hashes(host: str) -> dict[str, str]:
    """Hash every regular file under the program folder, on the robot.

    Symlinks are neither listed nor followed (``find -type f`` without
    ``-L``), which is what keeps a mounted USB stick out.

    Args:
        host: Controller address.

    Returns:
        Relative path -> SHA-256 hex digest.
    """
    out = run_ssh(
        host,
        f"cd {REMOTE_PROGRAM_DIR} && find . -type f -print0 "
        "| sort -z | xargs -0 -r sha256sum",
    )
    hashes: dict[str, str] = {}
    for line in out.decode().splitlines():
        digest = line[:SHA256_HEX_LEN]
        path = line[SHA256_PATH_OFFSET:]
        hashes[path.removeprefix("./")] = digest
    return hashes


def fetch_tree(host: str, paths: list[str], out_dir: Path) -> None:
    """Copy the listed files into ``out_dir`` through one tar stream.

    Extraction uses the ``data`` filter, so an entry cannot escape
    ``out_dir`` or arrive as a link or a device node.

    Args:
        host: Controller address.
        paths: Relative paths under the program folder.
        out_dir: Local destination; created if missing.
    """
    # The list travels on stdin, NUL-separated, so no file name is ever
    # interpolated into the remote command line.
    blob = run_ssh(
        host,
        f"cd {REMOTE_PROGRAM_DIR} && tar -cf - --null -T -",
        stdin="\0".join(paths).encode(),
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(blob)) as archive:
        archive.extractall(out_dir, filter="data")


def local_hash(path: Path) -> str:
    """SHA-256 of a local file.

    Args:
        path: File to hash.

    Returns:
        Hex digest.
    """
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(HASH_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def dashboard_report(host: str) -> dict[str, str]:
    """Ask the Dashboard server the read-only questions.

    Never raises: the file backup is the point, and it must not be lost
    because the Dashboard service is switched off.

    Args:
        host: Controller address.

    Returns:
        Command -> reply, or a single ``error`` entry.
    """
    report: dict[str, str] = {}
    try:
        with socket.create_connection(
            (host, DASHBOARD_PORT), timeout=DASHBOARD_TIMEOUT_S
        ) as sock:
            sock.settimeout(DASHBOARD_TIMEOUT_S)
            sock.recv(RECV_CHUNK)  # greeting banner
            for command in DASHBOARD_GETTERS:
                sock.sendall(f"{command}\n".encode())
                report[command] = sock.recv(RECV_CHUNK).decode().strip()
    except OSError as exc:
        report["error"] = f"dashboard unreachable: {exc}"
    return report


def write_manifest(
    out_dir: Path,
    host: str,
    hashes: dict[str, str],
    mismatched: list[str],
    local_only: list[str],
    dashboard: dict[str, str],
) -> None:
    """Write ``MANIFEST.md`` describing this backup.

    Args:
        out_dir: Backup folder.
        host: Controller address.
        hashes: Remote relative path -> SHA-256.
        mismatched: Paths whose local copy differs from the robot's.
        local_only: Paths present locally but not on the robot.
        dashboard: Read-only Dashboard answers.
    """
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [
        "# UR program backup",
        "",
        f"- Taken: {stamp}",
        f"- Source: `{SSH_USER}@{host}:{REMOTE_PROGRAM_DIR}` (read only)",
        f"- Files: {len(hashes)}, hash mismatches: {len(mismatched)}",
        "",
        "## Controller",
        "",
    ]
    lines += [f"- `{key}`: {value}" for key, value in dashboard.items()]
    lines += ["", "## Files", "", "| Path | SHA-256 | Copy |", "|---|---|---|"]
    for path, digest in sorted(hashes.items()):
        verdict = "MISMATCH" if path in mismatched else "ok"
        lines.append(f"| `{path}` | `{digest}` | {verdict} |")
    if local_only:
        lines += ["", "## In the repo but no longer on the robot", ""]
        lines += [f"- `{path}`" for path in local_only]
    (out_dir / MANIFEST_NAME).write_text("\n".join(lines) + "\n")


def main() -> int:
    """Run the backup.

    Returns:
        Process exit code: 0 when every copy matches the robot's hash.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", required=True, help="controller address")
    parser.add_argument(
        "--out",
        required=True,
        type=Path,
        help="backup folder, e.g. scenarios/URRobot/Cell7_144",
    )
    args = parser.parse_args()

    hashes = remote_hashes(args.host)
    if not hashes:
        print(f"no files under {REMOTE_PROGRAM_DIR}", file=sys.stderr)
        return EXIT_FAILED
    fetch_tree(args.host, sorted(hashes), args.out)

    mismatched = [
        path
        for path, digest in hashes.items()
        if local_hash(args.out / path) != digest
    ]
    local_only = sorted(
        str(path.relative_to(args.out))
        for path in args.out.rglob("*")
        if path.is_file()
        and path.name != MANIFEST_NAME
        and str(path.relative_to(args.out)) not in hashes
    )
    write_manifest(
        args.out,
        args.host,
        hashes,
        mismatched,
        local_only,
        dashboard_report(args.host),
    )

    for path in sorted(hashes):
        mark = "MISMATCH" if path in mismatched else "ok"
        print(f"  {mark:8s} {path}")
    for path in local_only:
        print(f"  local-only {path}")
    print(f"{len(hashes)} files -> {args.out}")
    return EXIT_FAILED if mismatched else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
