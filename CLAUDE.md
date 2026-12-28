# CLAUDE.md

This file guides Claude Code (claude.ai/code) when working in the
**InnoCORESDL** folder.

## Overview

The Phase-1 **cell** project: device drivers composed behind a `Cell`
interface, exposed over an L1 FastAPI `/v1` server, with a React web UI. Two
cell shapes live here (the SDLClaude reference implementations):

- **pump + gantry cell** (cell1–3): syringe pump (`sy01b`) + XZ gantry (the
  ESP32 `mks_motor`, paired-Z interlock). No balance.
- **balance + linear cell** (cell4): MINAS A6 linear rail (`lmc`) + the
  **single** Entris-II balance (`entris_ii`) that shuttles under cell1–3 to
  weigh each dispense.
- **pump + Z + thermal cell** (cell5, "Cell 5"): syringe pump + **one** MKS
  motor as a standalone Z axis + an IKA hotplate + an IR lamp on a Tapo
  plug. Four devices, one server; its own `zstage` / `hotplate` / `lamp`
  action sets, and the only cell whose `stop()` also kills heat and power.
  An optional fifth device, a **fan** on a second Tapo plug (`[fan]`
  table, `fan` action set, issue #39), is switched off by `stop()` too
  but is *not* a hazard prefix in the orchestrator.

- **UR arm cell** (cell6, cell7): a UR7e running `.urp` programs stored on
  its controller (`cell/ur_arm_cell.py`, configs `cell6_ur.toml` /
  `cell7_ur.toml`). It replaced the FR5 `ArmCell`, whose configs and code
  stay for reference and share the same ports.

**Drivers as submodules.** Every hardware driver is its own upstream repo,
tracked as a **git submodule** under `external/`. The four the cells use
are installable packages (plus `URRobotController`), wired into `requirements.txt` as editable
installs, so the import name is the *package* name, not the repo name:

| Repo under `external/` | Import | Device |
|---|---|---|
| `SyringePumpController` | `sy01b` | pump |
| `PrecisionScaleController` | `entris_ii` | balance |
| `ESP32S3BOX3MotorController` | `mks_motor` | XZ gantry |
| `LinearMotorController` | `LinearMotorController` | MINAS A6 linear rail |
| `URRobotController` | `URRobotController` | UR7e arms (cell6, cell7; replaced the FR5) |

Also present: `HotplateController` and `SmartPlugController` (imported by
path as `external.<Repo>.<module>`), `FR5Controller` (robot arm, not
packaged yet), and `MKSServo57DCANController` (a second, `ftd2xx`-based
MKS driver kept for reference — it lacks the paired-Z interlock, so the
gantry runs on `ESP32S3BOX3MotorController`).

Setup:

```bash
git submodule update --init --recursive
pip install -r requirements.txt
```

`git submodule status` is the authority on pins; `external/SUBMODULES.md`
explains what each repo is. Never make local-only edits under `external/`
— commit upstream, push, then bump the pin.

## Conventions

Shared conventions come from **CommonClaude**, tracked as a submodule at
`external/CommonClaude/` — read its `CLAUDE.md` for the full ruleset: MIT
code style (80-col, 4-space, `snake_case`, Google-style docstrings, no
magic numbers), debug files in `claude_test/` (never `tests/`),
ToDo.md + `gh` issue/branch/PR task workflow, the **§5.1 Verification
Gate** (nothing enters git before it is verified — see Folder-specific
rule 4), Conventional Commits, GitHub Flow, and SemVer. Per its §1 Rule
Priority, this project-level file wins on conflict.

Those conventions are enforced by hooks in `.claude/settings.json` (copied
from CommonClaude; see "Hooks" below).

**No file deletion** (CommonClaude §1.1, added 2026-12; it overrides every
other rule and a project file may tighten but never relax it). Never run
`rm`, `rmdir`, `git clean`, `shutil.rmtree`, `os.remove` or
`Path.unlink`, in a command or in a script, scratch paths included. To
clear something away, move it into `_to_delete/` inside this project
with `mv -n`, one full path at a time, never by glob, and report what
moved; the user does the deleting. Overwrites and moves need the target
paths shown and approved first. `git rm` of a tracked file needs the
user's approval of the full path.

SDL-specific terminology still follows **SDLClaude**
(`kkhyunhho/SDLClaude`): **Level** = control-code depth; **Phase** = SDL
hardware stage; composition = device → **cell** → Phase-system.

## Hooks

`.claude/settings.json` wires CommonClaude's enforcement hooks
(scripts in `.claude/hooks/`):

| Hook | Event | Enforces |
|---|---|---|
| `pre-write-guard.sh` | PreToolUse (Write/Edit) | blocks `debug_*`/`scratch_*`/`tmp_*`/`experiment_*` files in `tests/` — they belong in `claude_test/`. |
| `pre-bash-secret-scan.sh` | PreToolUse (Bash) | blocks commands containing likely secret literals (API keys, `password=` …). |
| `pre-read-env-guard.sh` | PreToolUse (Read) | blocks reads of `.env` / `*.key` / `*.pem` credential files. |
| `post-write-lint.sh` | PostToolUse (Write/Edit) | `ruff check` + `ruff format --check` on every written `.py`; **skips `external/`** (driver submodules keep upstream style). |
| `post-write-debug-remind.sh` | PostToolUse (Write/Edit) | reminds to index new `claude_test/` files in `claude_test/README.md`. |
| Stop prompt hook | Stop | verifies ToDo.md entry, `gh` issue, and ruff pass before finishing. |

## L2 Orchestrator

Above the cells sits the **L2 orchestrator** (`orchestrator/`), which runs
scenario files across the cells of both NUCs. Its design document is
`docs/L2_ORCHESTRATOR_SPEC.md`; the M0 adequacy audit of L1 is
`docs/L1_AUDIT.md`. Three rules bind work there:

1. **HTTP only.** L2 never imports a driver — a serial port has one owner
   and that owner is the cell server (Folder-specific rule #2 below).
2. **One orchestrator, one active run.** A second run submission is a 409.
3. **No unattended motion.** The first motion-bearing step of a run waits
   for an operator confirmation, and `POST /v1/runs/{id}/abort` broadcasts
   the *software* e-stop — which, per `docs/L1_AUDIT.md` GAP-1, does
   **not** stop cell4's linear rail.

## Files

| Path | Purpose |
|---|---|
| `cell/` | the **cell layer** (package): the `Cell` interface + cell implementations. |
| `cell/cell_protocol.py` | `Cell` protocol + `CellError` hierarchy the server maps to HTTP. |
| `cell/pump_gantry_cell.py` | `PumpGantryCell` (cell1–3) — pump (`sy01b`) + XZ gantry (ESP32 `mks_motor`, paired-Z interlock), no balance. |
| `cell/balance_linear_cell.py` | `BalanceLinearCell` — real cell4: MINAS A6 linear rail (`lmc`) + Entris-II balance, no pump. Run with `python -m server --config server/nuc1/cell4.toml` (shape auto-detected from the `[linear]` table). |
| `cell/pump_z_thermal_cell.py` | `PumpZThermalCell` — Cell 5 (cell5): pump + single Z (`mks_motor`) + hotplate (`external/HotplateController`) + IR lamp on a Tapo plug (`external/SmartPlugController`). Optional fan on a second Tapo plug (`[fan]` table). Shape auto-detected from the `[zstage]`/`[hotplate]`/`[lamp]`/`[fan]` tables. |
| `server/` | FastAPI **L1 `/v1` server** — thin HTTP bridge over the cell (mirrors `sy01b-server`). `server/nuc1/`, `server/nuc2/` hold the per-NUC cell config examples. |
| `orchestrator/` | the **L2 orchestrator** (package): registry, cell client, scenario loader + dry-run validator, run engine, runlog, `/v1` API, CLI. |
| `scenarios/` | scenario YAML files. The current set is `init_1228`, `full_cycle_1228`, `shortcut_cycle_1228` and `shortcut_analysis_1228`; `tools/` has rail-only moves. `URRobot/` and `FRRobot/` are controller backups, and `_old/` holds FR5-era and demo files, including `demo_linear_move.yaml`, the first real-hardware demo (spec §8.3). |
| `deploy/` | `systemd/cell@.service` (one template unit for every cell on both NUCs), the orchestrator's Docker Compose + image, and `deploy/README.md` (NUC setup, first-run procedure). |
| `docs/` | `L2_ORCHESTRATOR_SPEC.md` (the L2 design) and `L1_AUDIT.md` (the M0 audit + the bench smoke-test checklist). |
| `external/` | All hardware driver repos as git **submodules** — see the Overview table above and `external/SUBMODULES.md`. Also holds `CommonClaude` (conventions). |
| `.claude/` | Hook scripts + `settings.json` copied from `external/CommonClaude` (see "Hooks"). |
| `.mcp.json` | Project-scope MCP servers required by CommonClaude §7: **serena** (semantic code nav), **context7** (library docs), **fetch** (web pages as Markdown). Needs `uvx` + `npx` on PATH. |
| `README.md` | User-facing usage + bench notes. |
| `ADDING_A_CELL.md` | Step-by-step guide to add a new hardware cell (the *how*; SDLClaude has the *why*). |
| `requirements.txt` | The four driver submodules as editable installs (`-e ./external/<Repo>`), plus runtime deps (`pyserial`, `pyftdi`, `fastapi`, …). |
| `LearnedPatterns.md` | Running log of gotchas (see below). |

- **Shared conda env `sdl`** (Python 3.12); new terminals activate it. All
  drivers live under `external/` as submodules; run
  `git submodule update --init --recursive` after cloning. (As of
  2026-07-27 no `sdl` env exists in this container — `conda env list`
  shows `base`/`peallab`/… and bare `python3` is the Debian 3.12, which
  is PEP 668 externally-managed. Create `sdl`, or use a venv, before
  `pip install -r requirements.txt`.)
- Runs in a Docker container; the container's `/dev` is a private tmpfs, so
  USB device nodes can go stale after re-enumeration / a Docker restart. The
  `mks_motor` driver's `prepare_usb_nodes()` / `release_ftdi_sio()` rebuild
  the FTDI nodes + detach `ftdi_sio` at startup.

## Commands

| Purpose | Command |
|---|---|
| Run a cell server | `cp server/nuc1/cell1.toml.example server/nuc1/cell1.toml` then `python -m server --config server/nuc1/cell1.toml` |
| Run the orchestrator | `cp orchestrator/config.toml.example orchestrator/config.toml` then `python -m orchestrator serve` |
| Dry-run a scenario | `python -m orchestrator validate scenarios/_old/demo_linear_move.yaml` |
| Run a scenario, operator-gated | `python -m orchestrator run scenarios/_old/demo_linear_move.yaml --step-mode` |
| L1 smoke test (bench) | `python claude_test/smoke_l1.py --base-url http://127.0.0.1:17060 --suite linear` |
| Orchestrator tests | `pytest claude_test` (no hardware; httpx `MockTransport`) |
| Lint | `ruff check cell/ server/ orchestrator/ claude_test/` |
| Format check | `ruff format --check .` |
| List serial ports | `python -m serial.tools.list_ports -v` |

New code must still satisfy the shared Python style
(80-col, 4-space, `snake_case`, Google-style docstrings, no magic numbers).

## Hardware & ports (this bench)

Identify devices by **stable USB VID:PID**, not `/dev/ttyUSB*` numbers
(which renumber across reboots). The cell configs take either a device path
or a `"VID:PID"` string, resolved at runtime; the balance can also
auto-detect by the Sartorius vendor ID.

| Device | VID:PID | Notes |
|---|---|---|
| Balance (Entris-II BCE224I) | `24BC:0010` | USB-C, Sartorius CDC → `ttyACM*`; omit `scale_port` to auto-detect. Must be passed into the container (`lsusb` shows `24bc:0010`). |
| Pump (SY-01B) | `1A86:7523` | CH340 USB-serial → `ttyUSB*`; `pump.port = "1A86:7523"`. |
| XZ motors (3× MKS SERVO57D) | `0403:6001` | FTDI USB2CAN adapters, addressed by **serial**: X = `NTAMU6TO`, the other two (`A10PUO5V`, `A10PUO5W`) are the paired Z. Driven via pyftdi (`mks_motor` from **`external/ESP32S3BOX3MotorController`**, the sole XZ gantry reference — *not* `MKSServo57DCANController`, which lacks the group-interlock API). Needs the udev rule below — pyftdi speaks libusb, so `ftdi_sio` must not hold the adapters. |
| MINAS A6 linear rail | `110A:1150` | Moxa UPort 1150 RS-485 adapter is the linear's serial link (NOT a TI USB3410, NOT the balance). `linear_port = "110A:1150"` resolved at runtime from the VID:PID. |
| ESP32-S3 | `303A:1001` | Other project; unrelated. |

### XZ gantry prerequisite: keep `ftdi_sio` off the adapters (host, one-time)

`mks_motor` drives the USB2CAN adapters through **pyftdi/libusb**, but the
kernel auto-binds `ftdi_sio` to every FTDI chip on plug and the
`/dev/bus/usb` nodes are root-only. Until the udev rule is installed,
`Ftdi.list_devices()` fails with *"The device has no langid (permission
issue…)"* and the cell cannot open the gantry at all. `release_ftdi_sio()`
cannot fix this from inside an unprivileged process — it needs root to
write the `unbind` file. Install once per NUC
(`external/ESP32S3BOX3MotorController/SETUP_UBUNTU.md` §1):

```bash
sudo tee /etc/udev/rules.d/99-ftdi-usb2can.rules >/dev/null <<'EOF'
SUBSYSTEM=="usb", ATTRS{idVendor}=="0403", ATTRS{idProduct}=="6001", \
    MODE="0666", \
    RUN+="/bin/sh -c 'echo $kernel > /sys/bus/usb/drivers/ftdi_sio/unbind 2>/dev/null'"
EOF
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Note `claude_test/preflight.py` reports these adapters as **not attached**
while `ftdi_sio` still holds them — that is the same permission failure,
not a missing adapter. The pump and balance are unaffected (CH340 and CDC
go through pyserial, which is happy with the `dialout` group).

### Valve port gotcha (critical)

The pump's valve is a Runze **M05 Bi-pass** valve with only **two** fluid
states 90° apart (`C-1/2-3` and `C-3/1-2`). Driven as a 4-way distribution
valve, firmware ports **1 & 3 map to the same fluid state** (and 2 & 4 to
the other) due to 180° rotor symmetry. So `move_valve_to_port` changing the
`?6` digit does **not** prove the fluid path changed. Command digits are
not physical fittings: command 1 (=3) connects the syringe to **physical
port 1**, command 2 (=4) to **physical port 3**. Source and sink commands
must be **90° apart, not 180°** — on this bench (2026-07-29 plumbing) the
reservoir hangs on physical port 1 and the tip on physical port 3, so
aspirate with **command 1** and dispense with **command 2**
(`scenarios/demo_pump_cycle.yaml`). Verify with the eye (which tube moves
liquid), not `?6`. Full write-up in `LearnedPatterns.md` #1.

### Balance prerequisites (front panel, menu-only)

The Entris-II must be in SBI mode with stable-weight auto-push before a run
(not settable over the wire): `DEVICE → (USB or RS232) → DAT.REC = SBI`,
`DATA.OUT. → COM. SBI → COM.OUTP = AUTO W/`, `STAB.RNG = V.FAST`. A
balance returning `0x15` (NAK) to SBI commands is in xBPI mode — wrong
interface menu. SBI serial defaults: 9600 / ODD / 8 / 1.

### MINAS A6 amp prerequisites (linear rail)

The linear (Y) rail runs on the **MINAS standard serial protocol over RS485**
(`external/LinearMotorController/LinearMotorController.py`), not Modbus. Amp
parameters: `Pr5.37 = 0`
(standard protocol), `Pr5.30 = 2` (9600 bps), `Pr5.31 = 1` (slave ID); serial
9600 / 8N1. `move_to_mm` runs a software closed loop whose per-iteration speed
is set by the driver's `PIDController` (P-tuned; see `LinearMotorController.py`
`class PIDController`), converging to ±0.1 mm and aborting if the residual
stops shrinking — this replaced the earlier fixed step schedule and fixes the
overshoot without switching to Modbus.

## Folder-specific rules

1. **LearnedPatterns.md is mandatory.** Record every non-obvious problem
   solved here using the **Problem / Cause / Fix / Rule** format, newest at
   the bottom. Read it before debugging. (Standing user request.)

2. **One owner of each serial port.** A device's port can be held by only one
   process at a time — stop the cell server before any standalone use of the
   same pump/balance/motor port (and vice versa).

3. **XZ gantry is the highest-stakes subsystem.** `PumpGantryCell` moves a
   physical gantry via the ESP32 `mks_motor` driver. That driver *does* have
   a paired-Z desync interlock (`move_sync` / `home_xz` / `stop_group_hard`),
   so always drive the gantry through those high-level group helpers — never
   `MKSMotor._send` directly, which also bypasses the `_is_at_limit()`
   pre-send that absorbs the MKS firmware's "first motion command after a
   limit-stop is dropped" quirk. Clear the frame and keep an e-stop handy on
   first runs; never auto-run the motors from a tool without the operator
   ready. The driver's `release_ftdi_sio()` detaches the kernel `ftdi_sio`
   (FTDI adapters only — the CH340 pump and CDC balance are unaffected).

4. **The bench verifies before git does** (CommonClaude §5.1 Verification
   Gate). No `git commit`, `git push`, `gh pr create`, or `gh pr merge`
   until the change has been verified — and on this project almost
   everything is hardware, so verification means a **run on the bench
   with the operator present**, not a passing `pytest claude_test` and
   not a clean `ruff check`. Concretely:

   - A change under `cell/`, `server/`, `scenarios/`, or `external/` is
     unverified until the affected cell has actually moved, dispensed,
     weighed, or heated on the real device, with the console output kept
     for the PR's `## Testing` section.
   - If the device is powered down, held by another process (rule 2), or
     otherwise unavailable, the work stays in the working tree or on an
     unpushed branch. Ask the operator to run it; never start motion,
     heat, or power switching to satisfy this rule on your own.
   - Documentation and bench notes are verified against the log,
     measurement, or code they describe — a claim about the hardware
     needs the same evidence whether it lands in `.py` or in `.md`.
   - A failed, partial, or skipped verification blocks the merge. Say so
     plainly in the PR body; an honest "NOT VERIFIED on the bench" is
     correct, an optimistic summary is a defect.

## Research before coding

Before calling into a driver, read its actual method in `external/<Repo>/`
(and that driver's upstream CLAUDE.md / LearnedPatterns) rather than
guessing — they have hardware quirks documented there (e.g. SY-01B `Q`-only
busy polling, balance AUTO W/ jitter, MKS first-command drop at limits).
