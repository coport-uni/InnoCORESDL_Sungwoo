# ToDo.md

Append-only task log per CommonClaude §4 Task Management. Never delete or
rewrite past entries; only add new tasks below and flip checkboxes.

---

## 2026-07-03 — Add vendor submodules & apply CommonClaude repo-wide

- [x] Add `vendor/CommonClaude`, `vendor/HotplateController`,
      `vendor/SmartPlugController` as git submodules.
- [x] Copy CommonClaude hooks + `settings.json` into `.claude/`
      (added a `vendor/` skip to the ruff post-write hook).
- [x] Update `CLAUDE.md`: Conventions section now defers to
      `vendor/CommonClaude`, new Hooks section, Files table rows.
- [x] Scaffold `ToDo.md` and `claude_test/README.md`.
- [ ] Register a GitHub issue via `gh issue create` (pending user
      confirmation / gh auth).

## 2026-07-03 — Register CommonClaude §7 MCP servers

- [x] Install runtimes in the container: `uv`/`uvx` 0.11.26
      (symlinked into `/usr/local/bin`), Node 18.19 + npm (apt).
- [x] Write project-scope `.mcp.json` with **serena**, **context7**,
      and **fetch**, per CommonClaude §7.3.
- [x] Handshake-test each server over stdio (JSON-RPC `initialize`).
- [ ] Persist `jq`, `ruff`, `uv`, and Node into the container image /
      setup script so they survive a rebuild.

## 2026-07-03 — demo_scenario: motor + hotplate/plug + syringe demo

- [x] Create `demo_scenario/` package: `main.py` holds only the
      scenario flow; `devices.py` holds all open/cleanup plumbing
      (context managers) over the vendored drivers.
- [x] Scenario order (user-specified): motor home → down
      `MOTOR_DOWN_MM`; plug ON + hotplate 30 °C for 1 min; syringe
      5 µL dispense (valve ports 2→1, M05 90° rule); motor to origin;
      heater + plug OFF together.
- [x] Add `ika>=2.0` and `python-kasa>=0.7` to `requirements.txt`.
- [x] `ruff check` / `ruff format --check` pass on `demo_scenario/`
      (and all non-vendor code).
- [x] Register a GitHub issue via `gh issue create` — issue #1
      (user authenticated gh; repo Issues feature was disabled,
      enabled via `gh api`).
- [ ] Bench validation on real devices: confirm single-motor "down"
      direction (flip `coord_invert` if reversed), plug credentials
      in `vendor/SmartPlugController/secure.env`.

## 2026-07-27 — Replace vendored drivers with `external/` submodules

- [x] Rename `vendor/` → `external/` (git mv; `.gitmodules` section
      names, `.git/config`, `.git/modules/`, and the nested submodule
      gitdir pointers all repointed).
- [x] Drop the copied-in-repo drivers (`sy01b`, `entris_ii`,
      `mks_motor`, `lmc`) — deleted by the operator, staged here.
- [x] Add 5 driver submodules: `SyringePumpController`,
      `LinearMotorController`, `PrecisionScaleController`,
      `MKSServo57DCANController`, `FR5Controller`.
- [x] Replace `external/VENDORED.md` with `external/SUBMODULES.md`
      (upstreams + pinned commits + bump procedure).
- [x] Repoint path references: `.claude/hooks/post-write-lint.sh`
      skip, `external/__init__.py`, `CLAUDE.md`, `README.md`,
      `ADDING_A_CELL.md`, `requirements.txt`.
- [ ] **Rewire driver imports.** `cell/` and `demo_scenario/` still
      import the old codenames (`external.sy01b`, `external.entris_ii`,
      `external.mks_motor`, `external.lmc`) which no longer exist.
      Strategy chosen by the user: **make each upstream repo an
      installable package** and import from there.

## 2026-07-27 — Make the driver submodules installable packages

Strategy (C) for the import rewire above: each `external/` repo ships a
`pyproject.toml` and is consumed as an editable install, not copied.

- [x] `SyringePumpController` — already packaged (`sy01b`, src layout);
      no upstream change needed.
- [x] `PrecisionScaleController` — added `pyproject.toml` (`entris-ii`,
      `src/entris_ii`). Pushed to upstream `main` (3d5d031).
- [x] `LinearMotorController` — added `pyproject.toml`
      (`linear-motor-controller`, flat module). Ships only
      `LinearMotorController.py`; the Modbus variant is deliberately
      excluded (user request). Pushed to upstream `main` (3992874).
- [x] `MKSServo57DCANController` — added `pyproject.toml`
      (`mks-servo57d-can`, flat module). Pushed to upstream `main`
      (501a381). Kept for reference only; see the MKS decision below.
- [x] Verified all four build: `pip wheel --no-deps` produces wheels
      with the expected module layout.
- [x] **MKS driver API gap resolved.** The deleted `vendor/mks_motor`
      (1108 lines, pyftdi) was a *different, more advanced* fork than
      `MKSServo57DCANController/mks_motor.py` (561 lines, ftd2xx), which
      lacks `prepare_usb_nodes`, `release_ftdi_sio`, `open(serial=…)`,
      `open_xz`, `home_xz`, `stop_group_hard`, `read_position_mm`,
      `_is_at_limit` — the paired-Z interlock CLAUDE.md §3 mandates.
      User chose to add the fork's origin repo as its own submodule:
      `external/ESP32S3BOX3MotorController` (kkhyunhho, 872df98). It is
      already packaged as `mks_motor` and exports exactly the names the
      cell imports. `MKSServo57DCANController` stays for reference.
- [x] `LinearMotorController` — added `resolve_port()` upstream so a
      `"VID:PID"` string (Moxa UPort 1150, `110A:1150`) resolves to
      `/dev/ttyUSBn` at open time; `__init__` runs the port through it.
      This replaces the deleted `lmc/__init__.py` shim, keeping the fix
      upstream rather than local. Pushed to `main` (02561f8).
- [x] Rewire the imports: `sy01b`, `entris_ii`, `mks_motor`,
      `LinearMotorController` — by package name, no `external.` prefix.
      `HotplateController`/`SmartPlugController` stay path-imported.
- [x] `requirements.txt` — the four drivers as `-e ./external/<Repo>`.
- [x] Verified in a throwaway venv: all four packages install editable
      and import; `MKSMotor` exposes `open_xz`/`home_xz`/
      `stop_group_hard`/`read_position_mm`/`move_sync`; `cell.*`,
      `server`, and `demo_scenario.devices` all import clean.
- [x] Confirmed the `sy01b` wheel's top-level `server` package does not
      shadow this repo's `server/` when running from the repo root.
- [ ] `FR5Controller` — still deferred (Cython `fairino/` SDK); no cell
      imports it.
- [ ] Bench validation on real hardware — nothing here was exercised
      against a device.
- [x] Add a root `ruff.toml` (line-length 80, `extend-exclude =
      ["external"]`) -- the repo had none, so `ruff format` defaulted to
      88 cols and fought the hand-wrapped 80-col code; reformatted 6
      files. Lint `select` stays at ruff defaults (the sibling repos'
      `E,W,I,N` flags 41 pre-existing issues, mostly `N803`/`N815` on
      `/v1` field names).
- [x] Register a GitHub issue via `gh issue create` -- issue #2.

## 2026-07-27 — L2 Orchestrator: reflect `docs/L2_ORCHESTRATOR_SPEC.md`

Scope: build the orchestrator so the real-hardware verification path
(spec §9: dry run → real step_mode → real) is ready to execute the day
the devices are connected. No hardware was available for this work.

- [x] `docs/L1_AUDIT.md` (M0): A1–A8 judged from the L1 source, equipment
      mapping recorded, 4.2 smoke-test rows opened as `pending`, and six
      gaps listed (GAP-1 … GAP-6).
- [x] **GAP-1 found**: `BalanceLinearCell.stop()` is a no-op, so
      `POST /v1/stop` cannot halt the linear rail — the software e-stop is
      ineffective on the exact cell the first demo drives. Stated in the
      engine's `abort` docstring, the config, the demo scenario and
      LearnedPatterns #7. Needs user approval + `ADDING_A_CELL.md` to fix.
- [x] `orchestrator/` package (M1, M2, M4, M5): registry/config, httpx
      client, scenario models + `${...}` interpolation + safe `assert`
      evaluation, OpenAPI-driven dry-run validator, run state machine with
      per-cell locks, runlog, `/v1` FastAPI surface, `python -m
      orchestrator serve|validate|run` CLI.
- [x] `scenarios/demo_linear_move.yaml` — written from `server/routes.py`
      and `server/schemas.py`, not from the spec's draft examples
      (LearnedPatterns #5).
- [x] Deployment (M6 groundwork): `deploy/systemd/cell@.service` (one
      template unit, instance name selects the config),
      `deploy/docker-compose.orch.yml` + `Dockerfile.orch` +
      `requirements-orch.txt`, `deploy/README.md`, and the per-NUC configs
      `server/nuc1/`, `server/nuc2/`.
- [x] `claude_test/`: 27 tests over httpx `MockTransport` (M2/M4/M5
      acceptance) — all passing — plus `smoke_l1.py`, the
      operator-gated M0 smoke-test runner.
- [x] `docs/L2_ORCHESTRATOR_SPEC.md` → v0.9: the §8.1/§8.3 examples were
      corrected to the real L1 field names.
- [x] `ruff check` + `ruff format --check` pass on `orchestrator/` and
      `claude_test/`.
- [x] Register a GitHub issue via `gh issue create` — issue #4.
- [ ] **Bench verification — nothing here has touched hardware.** When the
      devices are connected: fill in the real NUC IPs and USB identifiers,
      run `claude_test/smoke_l1.py` per cell under operator supervision,
      write the measurements into `docs/L1_AUDIT.md`, calibrate the
      scenario timeouts from them, then run `demo_linear_move` as dry run →
      `--step-mode` → automatic.
- [x] GAP-2 closed in code — see the Cell D entry below.
- [ ] M7: the web scenario tab (`web/` was removed with the other pre-L2 work; git history has its last state).

## 2026-07-27 — Cell D (cell5): pump + single Z + hotplate + IR lamp

Composition confirmed by the user: syringe pump + 1 MKS motor (standalone
Z) + 1 hotplate + 1 Tapo plug. The hotplate is newly part of Cell D — it
was a TBD standalone item through spec v0.9.

- [x] Restored `server/` (user approved) — the new routes live there.
- [x] `cell/cell_protocol.py`: three new action sets (`zstage`,
      `hotplate`, `lamp`); the other two cells got defensive `_absent()`
      stubs so a misdirected call is a 409, not an AttributeError.
- [x] `cell/pump_z_thermal_cell.py` (`PumpZThermalCell`). Z motion uses
      the driver's group helpers with a **one-motor group** (that is what
      absorbs the limit-drop quirk; the paired-Z desync interlock is what
      does not apply). `stop()` kills motor + pump + heater + stirrer +
      lamp, attempting all five even if one fails.
- [x] `server/`: schemas + routes for the three action sets, optional
      Cell D fields on `StatusResponse`, `_load_pump_z_thermal()`, shape
      auto-detection from `[zstage]`/`[hotplate]`/`[lamp]`, and
      `--cell pump_z_thermal`.
- [x] `server/nuc2/cell5.toml.example` with a cell-level `max_celsius`
      ceiling checked before the driver is called.
- [x] Renamed the heater/lamp field `on` → `enabled`: YAML 1.1 resolves a
      bare `on:` **key** to a boolean, so a scenario could never address
      it (LearnedPatterns #8). Assert expressions now accept both the
      Python and the JSON spellings of the literals.
- [x] L2: `motion_prefixes` → `hazard_prefixes` (+ `zstage/`, `hotplate/`,
      `lamp/`), and the confirmation gate is now method-aware so read-only
      GETs are never gated. A heater starting unattended is gated like a
      motor starting unattended.
- [x] `scenarios/demo_cell_d_warmup.yaml`; `claude_test/smoke_l1.py` gained
      `zstage` / `hotplate` / `lamp` suites.
- [x] Tests: 32 pass, including a drift guard that compares the fake L1's
      routes **and request fields** against the real `create_app()` OpenAPI.
- [x] Verified end-to-end against the real L1 app driving a stub Cell D:
      validate → 14-step run with the operator gate → cell left safe
      (heater off, lamp off, Z home). **No hardware involved.**
- [x] Docs: spec v1.1, `docs/L1_AUDIT.md` (A1/A8/GAP-2/GAP-8 + smoke rows
      S5–S7, S10), CLAUDE.md, README, ADDING_A_CELL, deploy/README.
- [x] Register a GitHub issue via `gh issue create` — issue #5.
- [ ] **Bench bring-up (nothing here touched hardware):** fill in the Z
      motor's FTDI serial, the hotplate port (or rely on VID:PID
      auto-detect), the plug name + `secure.env`, and confirm port 17062
      against ARCHITECTURE.md. Then `smoke_l1.py --suite lamp --suite
      hotplate --suite zstage` under operator supervision.
- [ ] GAP-8 (new): the L2 lock is per cell, so two different cells sharing
      one physical workspace can still collide in a `parallel` block. Needs
      a `workspace` concept before a robot arm reaches into a cell's frame.

## 2026-07-28 — README, bench runbook, and the tools to execute it

- [x] `README.md` rewritten around **status**: what is built, what was
      verified without hardware, what has never run. Added the `/v1` action
      set table, the roadmap (M0–M7 with real states), and the two safety
      gaps up front.
- [x] `docs/L1_BRINGUP.md` — the bench runbook: safety rules that override
      everything, the TBD-collection step, per-cell start/identity/smoke
      procedure, the two contract probes, recording, and the hand-off to L2.
- [x] `claude_test/preflight.py` — read-only pre-flight: enumerates attached
      devices, resolves every config address, flags `TBD-…`, checks port
      collisions. Runs off-bench and reports what is missing.
- [x] `claude_test/smoke_l1.py` — added `--suite stop` (A4) and
      `--suite concurrency` (A7) with `--motion`, closing the two audit
      items that had no script.
- [x] **GAP-9 found while writing the stop probe** and measured off-bench:
      `POST /v1/stop` takes the same `app.state.lock` as the in-flight
      command, so it cannot preempt anything — on any cell. Move ran
      0.18→5.18 s, stop requested at 1.00 s, `cell.stop()` executed at
      5.18 s. Recorded in `docs/L1_AUDIT.md` (A4 rewritten, GAP-9, S9),
      `LearnedPatterns.md` #9, and every place that promised a software
      e-stop (engine `abort` docstring, orchestrator config, `/v1` API
      description, both demo scenarios, README).
- [x] Register a GitHub issue via `gh issue create` — issue #6.
- [ ] **Fix GAP-9** — needs user approval: serve `/v1/stop` lock-free like
      `/v1/health`, and give each driver a priority path for its stop
      command. The second half is upstream driver work.
- [ ] Bench bring-up itself (see `docs/L1_BRINGUP.md`).

## 2026-07-28 — cell4 bench bring-up attempt on NUC1 (blocked on hardware)

First attempt to bring up cell4 (balance + MINAS A6 linear rail) on NUC1
and drive `scenarios/demo_linear_move.yaml` through L2. **Blocked: the
scenario has still never run against hardware.**

- [x] Surveyed the bench: rail (Moxa `110A:1150` → `/dev/ttyUSB1`), pump
      (`1A86:7523` → `ttyUSB0`) and three FTDI adapters
      (`A10PUO5W`/`A10PUO5V`/`NTAMU6TO`) are attached. The **Entris-II
      balance (`24BC:0010`) is not on the bus at all** — no `ttyACM*`,
      and `PrecisionScaleController.find_port()` returns `None`.
- [x] Python env: no `sdl` conda env exists and conda refuses without a
      channel ToS acceptance, so built `.venv/` (already gitignored) from
      the Anaconda 3.13 interpreter and installed `requirements.txt`
      (4 editable driver installs) + `pytest`, `pytest-asyncio`,
      `ruff==0.12.0`.
- [x] Wrote `server/nuc1/cell4.toml` and `orchestrator/config.toml` for
      this bench. Corrected the address book: this bench is on
      **`192.168.0.0/24`** (NUC1 = `192.168.0.126`), not the
      `192.168.1.x` the `config.toml.example` placeholders assumed.
- [x] `pytest claude_test` 32 pass; `ruff check` + `ruff format --check`
      clean on the repo-pinned ruff 0.12.0.
- [x] **Enhanced `claude_test/preflight.py`** — it had reported
      "Pre-flight clean. Start the server" for a bench that could not
      start. Added `AUTO_DETECT` (resolves an unset `port` against the
      driver's own detector signature: balance `24BC:*`, IKA RCT
      `0483:5740`) and `_access_problem()` (`os.access` on every resolved
      port, verdict `PERM` with the exact fix). Both now count as
      blockers, so the exit code is 1. Still opens no serial handle.
      Recorded as `LearnedPatterns.md` #10; `claude_test/README.md` row
      updated.
- [ ] **BLOCKER 1 — `dialout`:** `/dev/ttyUSB*` is `root:dialout 660` and
      `getent group dialout` is empty, so the rail's port raises
      `EACCES`. Fix: `sudo usermod -aG dialout $USER`; no re-login needed
      over SSH since `sg dialout -c "…"` is setuid-root.
- [ ] **BLOCKER 2 — balance absent:** plug in the Entris-II and set the
      front panel to SBI / `AUTO W/` / `V.FAST`. `BalanceLinearCell.open()`
      requires the balance unconditionally, so cell4 cannot start without
      it even for a linear-only scenario.
- [ ] Decide whether to make the balance optional in `BalanceLinearCell`
      so the rail can be verified alone (offered to the user; not done).
- [ ] Confirm the rail's safe stroke — `demo_linear_move.yaml`
      `target_mm: 50.0` is still the spec's placeholder.
- [ ] Then: `preflight.py` (exit 0) → `python -m server` → `validate` →
      `run --step-mode`, operator at the physical e-stop (GAP-1/GAP-9:
      this rail cannot be stopped from software).
- [ ] Register a GitHub issue via `gh issue create` — **blocked on
      authentication.** `gh` was not installed, so v2.63.2 was fetched to
      `~/.local/bin/gh`; it runs, but this host has no GitHub credentials
      at all (no `~/.config/gh/hosts.yml`, no `GH_TOKEN`/`GITHUB_TOKEN`,
      no git credential helper). `gh auth login` is an interactive
      browser/device flow that only the operator can complete. Run
      `gh auth login` once, then file the issue for this entry.

## 2026-07-28 (cont.) — cell4 L1 + L2 brought up on real hardware

Continuation of the entry above, after the operator cleared the two
hardware blockers. **cell4's L1 server has now started against real
hardware for the first time, and `demo_linear_move.yaml` validates
end-to-end against it.** The motion run itself is still outstanding.

- [x] **Balance blocker resolved — charge-only USB-C cable.** Diagnosed
      from the total absence of kernel events for VID `24bc` over 7 days
      (a failing-but-present device logs enumeration errors; a dataless
      cable logs nothing). With a data cable: `usb 3-2.1 ... idVendor=24bc,
      idProduct=0010` → `cdc_acm ... ttyACM0`. See LearnedPatterns #11.
- [x] **`dialout` blocker resolved** — both `/dev/ttyUSB4` (rail) and
      `/dev/ttyACM0` (balance) now open from Python.
- [x] `claude_test/preflight.py` now reports `2/2 addresses resolve`,
      exit 0 — and the auto-detect check added earlier is what confirms
      the balance rather than deferring it.
- [x] **Driver gap found and fixed upstream (LearnedPatterns #12).**
      `cell/balance_linear_cell.py` called `set_ambient()`, `tare()` and
      `flush_pending_reads()`, none of which had ever existed in
      `external/PrecisionScaleController` (checked with `git log -S`
      across all 66 commits). Implemented on branch
      `feat/ambient-tare-flush`, commit `2c6a9b1`, sourced from the
      Technical Note p.4 command table (`Esc K/L/M/N`, `Esc T`) and
      hardware-verified on BCE224I-1SKR.
- [x] **L1 cell4 up**: `/v1/health` `cell_up=true`; `/v1/diagnose`
      reports balance `Model  BCE224I-1SKR` and amp `MDDLN45SL`
      `Ver.1.016`; `/v1/status` reads the rail at `stage_x_mm = 0.391`.
- [x] **L2 validates against the live cell**:
      `orchestrator validate scenarios/demo_linear_move.yaml` →
      `demo_linear_move: ok (9 steps)`, exit 0. This exercises the real
      contract — the validator pulls cell4's `/openapi.json` and checks
      every action path and body field against it.
- [ ] **Motion run — operator only.** `--step-mode` and
      `confirm_first_motion` gate on a console `input()`; answering that
      prompt on the operator's behalf would be fabricating a safety
      confirmation, so it is deliberately not automated. Agreed plan is
      10 mm first, not the spec's 50 mm placeholder:
      `python -m orchestrator --config orchestrator/config.toml run \
       scenarios/demo_linear_move.yaml --step-mode --param target_mm=10.0`
      Note `linear/home` is `move_to_mm(0.0)`, an absolute move, not a
      limit seek — from 0.391 mm that is a 0.4 mm move.
- [ ] **Fix the AUTO W/ ID-reply race (LearnedPatterns #13).**
      `/v1/diagnose` returned `serial_number = "G     +   0.0013 g"` — an
      auto-pushed weight landing between an ID command's write and its
      read. `get_model_number`/`get_serial_number` must reject lines that
      parse as weights instead of trusting arrival order.
- [ ] **Pump port is flapping (LearnedPatterns #11 corollary).**
      `usb 3-7-port1: disabled by hub (EMI?)` × 118 since 16:07:09, with
      `device descriptor read/64, error -32` and over-current count 0.
      The pump was stable on `3-2.4` for hours before the rewiring. Does
      not affect cell4, but cell1/cell5 will drop mid-dispense until the
      cable or hub port is changed. Ports `3-2-port1/3/4` are free.
- [ ] Push `feat/ambient-tare-flush` and bump the submodule pin —
      **blocked**: no GitHub credentials on this host
      (`could not read Username for 'https://github.com'`).

### Follow-up within the same session — /v1/health regression found and fixed

- [x] **`/v1/health` was 500ing on a healthy cell.** `diagnose()` queried
      the balance model and the amp's software version **twice** each per
      request; the second read of a back-to-back pair returned `None` on
      the real amp, and `/v1/health` serves `driver_versions` from the
      cached diagnose, so one bad read poisoned every later health call.
      Fixed in `cell/balance_linear_cell.py` (read once, reuse).
      LearnedPatterns #14.
- [x] Halving the SBI traffic also fixed the #13 symptom in practice —
      `serial_number` has returned `SerNo.    0047304196` on every call
      since (8/8), where it previously returned a weight. The underlying
      race is only mitigated, not cured; #13 stays open.
- [x] `HealthResponse.driver_versions` widened to `dict[str, str | None]`
      in `server/schemas.py`. Measured after the de-duplication,
      `read_software_version()` still returns `None` about **1 call in
      5**, so the liveness probe must report an unreadable version as
      `null` rather than 500. Verified: 3 diagnose+health cycles clean.
- [ ] **Root-cause the amp's intermittent `None`.** `read_software_version()`
      failing 1-in-5 is a MINAS RS485 comms defect in
      `external/LinearMotorController`, not a schema problem. It has no
      retry — `_send_and_receive` returns `None` on a failed handshake and
      callers pass it straight through. Deliberately not touched today:
      changing the motion driver's comms layer immediately before a
      motion run is the wrong order.
- [x] `pytest claude_test` 32 pass, `ruff check` + `ruff format --check`
      clean after all of the above.

### First motion run — aborted; a fabricated-success defect found

- [x] **Ran `demo_linear_move.yaml --step-mode --param target_mm=10.0`**
      (operator at the e-stop). `home` reported ok, `verify_home` passed,
      `move_out` failed `HTTP 500`. Run
      `20260728T080648Z-demo_linear_move`, state `failed`.
- [x] **Immediate cause**: the Moxa UPort dropped off USB mid-run —
      `termios.error: (5, 'Input/output error')` from
      `reset_input_buffer()` on a handle whose device had gone. It
      re-enumerated 17 s later on a *different* root port (`3-2.2` →
      `3-1`), so the running server was left holding a dead fd. Restarting
      the server was enough to recover; `preflight.py` re-resolved
      `110A:1150` to the new `/dev/ttyUSB5` with no config change, which is
      exactly what the VID:PID form is for.
- [x] **The far more serious finding (LearnedPatterns #15)**: the `home`
      step never moved the rail, yet reported success *and* satisfied its
      own verification assert. `cell/balance_linear_cell.py` was
      converting a failed RS485 read (`None`) into a plausible number in
      three places — `status()` → `0.0`, `home_linear()` → `0.0`,
      `move_linear()` → **the requested target**. Each substituted value
      is the one that makes the scenario's `verify_*` assert pass, so a
      dead link was self-confirming rather than merely silent.
- [x] **Fixed**: `_settled_mm()` now raises `TransportError` (503) for the
      motion paths; `status()` reports `null`; `StatusResponse.stage_x_mm`
      / `stage_z_mm` widened to `float | None`. Measured live afterwards:
      five consecutive `/v1/status` calls gave `0.39, 0.39, null, 0.39,
      0.39` — roughly **1 read in 5 fails**, and each of those would
      previously have reported the rail at the origin.
- [x] `pytest claude_test` 32 pass; ruff clean.
- [ ] **BLOCKER for any further motion — fix the amp transport.**
      `LinearMotorController._send_and_receive` has no retry: one bad
      handshake becomes `None`. At a 1-in-5 failure rate a multi-step
      motion scenario cannot complete, and the cell will now (correctly)
      503 instead of pretending. Needs a bounded retry in the driver,
      upstream. Until then `demo_linear_move.yaml` will keep failing part
      way — which is the honest outcome, not a regression.
- [ ] **Also fix the physical link first.** Both the pump port
      (`3-7-port1`, "disabled by hub (EMI?)" ×118) and now the rail's Moxa
      adapter have dropped out today. A 1-in-5 protocol failure may partly
      be this. Given GAP-1/GAP-9 mean the rail has **no software e-stop**,
      losing its control link mid-move is a genuine hazard, not a nuisance.

### Transport fixed — ready for the second motion attempt

- [x] Operator re-did the bench wiring. The rail's Moxa adapter now sits
      on a **direct root port** (`3-1`) instead of a hub, and has logged
      no USB events since 17:08. The balance is stable on `3-2.1`.
      (The pump's `3-7-port1` is still flapping — 735 events in 10 min —
      but no cell4 device is on that hub port.)
- [x] Re-measured the RS485 read failure rate after the rewiring: **2 in
      20 (10%)**, down from ~20% but still fatal to a closed-loop move.
- [x] **Added a bounded retry to `external/LinearMotorController`**
      (branch `fix/rs485-read-retry`, commit `882dbb0`): the handshake is
      now `_exchange()`, and `_send_and_receive(block, attempts)` retries
      it. Applied to the four read-only commands only; writes and
      execution-rights keep single-shot semantics because they are not
      idempotent. LearnedPatterns #16.
- [x] **Verified: 30 consecutive position reads, 0 failures.**
- [x] `orchestrator validate` → `demo_linear_move: ok (9 steps)` against
      the live cell.
- [ ] Second motion attempt — operator only (console `input()` gate).
- [ ] Push both driver branches and bump the two submodule pins:
      `PrecisionScaleController` `feat/ambient-tare-flush` (2c6a9b1) and
      `LinearMotorController` `fix/rs485-read-retry` (882dbb0).
      Still blocked on GitHub credentials.

### Second motion attempt — the rail really moved; return leg stalled

Run `20260728T082028Z-demo_linear_move`, `--param target_mm=10.0`,
`--step-mode`. **8 of 9 steps passed against real hardware.** Every number
below is a genuine device reading — the fabrication paths from
LearnedPatterns #15 are gone, so this is the first run whose results can
be trusted.

| step | result |
|---|---|
| `check_status` | 0.39 mm |
| `home` | **-0.03 mm** (2.435 s) |
| `move_out` | **10.097 mm** (7.856 s) |
| `read_back` | **10.104 mm** — confirmed via a second endpoint |
| `move_back` | **0.676 mm** (9.938 s) — target was 0.0 |
| `verify_back_home` | **FAILED**: `0.676 <= 0.1` |

- [x] The retry fix held: no `None`, no 503, no transport error anywhere
      in the run. Outbound positioning was accurate to 0.097 mm.
- [x] **Root cause of the failure is `move_to_mm`'s convergence loop**,
      not the transport. It aborts the moment the residual fails to
      shrink in a *single* iteration
      (`if abs(error_mm) >= prev_abs_error: return current_mm`), with
      `max_iterations = 5`. The return leg hit that and gave up 0.676 mm
      short.
- [x] **The deeper defect**: `move_to_mm` returns `current_mm` on all
      three exits — converged, stalled, and iteration-cap — so a caller
      cannot tell success from surrender. `move_linear` therefore
      answered `200 OK` with a position that was not the commanded one.
      This is the same failure shape as #15 (a failure indistinguishable
      from success), one layer further down; #15's fix only covers
      `None`, not "returned a number but never got there". The
      scenario's `verify_back_home` assert is what caught it.
- [ ] **Fix the convergence contract** (deliberately not done today —
      the operator was mid-run and this is the motion driver): tolerate a
      few consecutive non-improving iterations before declaring a stall,
      and make the converged/stalled distinction visible to the caller so
      the cell can raise instead of reporting a false success.
- [ ] Operator asked to re-run at **50 mm** for visual confirmation
      (10 mm is hard to see). Expect `verify_back_home` to fail the same
      way — the stall is in the return leg's convergence, not distance
      dependent — while `move_out` gives the visible travel wanted.

### Convergence contract fixed (operator asked for it before the 50 mm run)

- [x] `external/LinearMotorController` branch `fix/rs485-read-retry`,
      commit `d61d51f`: `move_to_mm` now returns
      `MoveResult(position_mm, converged, reason)` from every exit
      instead of a bare float, `stall_patience=3` replaces the
      abort-on-first-non-improvement, and `max_iterations` goes 5 → 12.
      The driver's own `server.py` updated: a non-converged move reports
      `state="error"` with the position actually reached.
      **BREAKING**: return type changed; taken deliberately since the
      alternative is a silent mis-position and the driver is 0.y.z.
- [x] `cell/balance_linear_cell.py::_settled_mm` now raises
      `DeviceFaultError` (HTTP 500) naming where the rail stopped, on top
      of the existing `TransportError` for an unreadable position.
- [x] Contract verified without hardware: `converged` → position
      returned; `stalled` / `iteration_cap` → `DeviceFaultError`;
      `None` → `TransportError`. `pytest` 32 pass, ruff clean both repos.
- [x] Server restarted on the new driver; `/v1/status` reads 0.698 mm and
      `validate` → `demo_linear_move: ok (9 steps)`.
- [ ] **Not yet proven on hardware**: no move has been commanded since
      the change, so whether the return leg now converges is still
      unverified. That needs the operator-gated run.

### Stop-command defect found and fixed (the real cause of the oscillation)

- [x] **50 mm run failed** at `move_out`, stalled at 48.592 mm after
      29.9 s — but the new contract worked exactly as intended: HTTP 500
      `linear rail did not reach its target (stalled); it stopped at
      48.592 mm`, instead of silently reporting success.
- [x] **Diagnosed from the per-iteration log**: corrections moved far
      further than commanded (`+1.408 mm @ speed 6` → **+13.0 mm**), with
      travel tracking commanded speed rather than commanded distance.
- [x] **Root cause**: `move_relative`'s `finally` block discarded the
      result of the zero-speed write. Measured on the amp: single-shot
      stop succeeded **28/30** — about one stop in fifteen was lost, so
      the rail kept running at the latched speed. LearnedPatterns #18.
- [x] Fixed upstream (`fe1be36`): `_stop_motion()` retries up to 5 and
      `move_relative` raises `MotionStopError` if the amp never
      acknowledges. Verified **30/30**; 60 zero-speed writes left the
      stationary rail at 0.175 mm, confirming idempotency.
- [x] `cell/balance_linear_cell.py::_absolute_move` maps
      `MotionStopError` → `DeviceFaultError`, so the operator gets
      "THE RAIL MAY STILL BE MOVING" verbatim rather than a bare 500.
- [x] `pytest` 32 pass, ruff clean both repos.
- [x] **Corrected an earlier wrong hypothesis**: the overshoot was first
      blamed on the #16 read-retry. Measuring read latency with and
      without it (max 2020 ms vs 2084 ms; 4/40 vs 3/40 reads over 500 ms)
      showed retries were not the cause. The ~2 s worst-case read is
      inherent to `_exchange`'s timeouts and predates that change.
- [ ] **Still open — the blind window.** Even with stops working, a
      failed read inside `move_relative`'s poll loop can leave the rail
      unmonitored for ~2 s while it moves. A control loop should not use
      a 2 s read timeout; this needs a short-timeout read for polling.
- [ ] Re-run 50 mm (operator-gated) to confirm the oscillation is gone.

### Third motion attempt — outbound converged, return aborted on the rights exchange

Run `20260728T084527Z-demo_linear_move`, `--param target_mm=50.0`.
**7 of 9 steps passed.** The stop fix (LinearMotorController#22) worked:
the oscillation is gone.

| step | result |
|---|---|
| `home` | 0.043 mm |
| `move_out` | **50.03 mm** (27.7 s) — target 50.0 |
| `read_back` | **50.024 mm** — confirmed via `/v1/status` |
| `move_back` | **FAILED** HTTP 503, position unknown |

- [x] `stall_patience=3` proved load-bearing: the log shows "did not
      improve (1/3)" and "(2/3)" several times during `move_out`, each
      time recovering, converging on iteration 8. The old patience of 1
      would have abandoned the move at iteration 2.
- [x] `move_back` failed in `_acquire_execution_rights` — a single lost
      exchange aborted the whole return leg. Fixed upstream (`3a77a82`)
      by retrying the rights exchange; **the same misclassification as
      the stop write**, both from grouping commands as "writes" rather
      than by what re-sending does.
- [x] Verified before committing, per the operator's instruction:
      ruff clean in all three repos, `pytest` 32 pass, 5/5 cell contract
      cases, and on hardware acquire 39/40 → 40/40 with the rail unmoved
      across 120 exchanges.
- [x] Operator returned the rail to origin; re-verified afterwards —
      0.221 mm stable over three reads, both devices identifying, health
      green, `validate` 9/9, and zero rail/balance USB events in 5 min.
- [ ] Re-run the full 50 mm round trip; `move_back` is the step to watch.
- [ ] **Still open — per-iteration overshoot.** `move_out` needed 8
      iterations and 27.7 s because corrections overshoot badly
      (`-1.116 mm` commanded → `-8.178 mm` travelled). A failed read in
      `move_relative`'s poll loop leaves the rail unmonitored for ~2 s
      while it moves, since `_exchange` uses 2 s timeouts. A control loop
      should poll with a short timeout; tracked in
      coport-uni/LinearMotorController#23.

### PASSED — first end-to-end L1 + L2 run on real hardware

Run `20260728T085331Z-demo_linear_move`, `--param target_mm=50.0`,
`--step-mode`. **State: completed. All 9 steps passed.**

| step | result |
|---|---|
| `check_status` | 0.221 mm |
| `home` | 0.026 mm (2.7 s) |
| `move_out` | **49.959 mm** (13.9 s) |
| `verify_out` | `49.959 >= 50.0 - 0.1` |
| `read_back` | **49.95 mm** — independent confirmation via `/v1/status` |
| `verify_status_agrees` | passed |
| `move_back` | **-0.04 mm** (12.5 s) |
| `verify_back_home` | `-0.04 <= 0.1` |

- [x] **The original goal is met**: the L2 orchestrator drives cell4's
      rail over HTTP `/v1` only, out to a commanded target and back,
      with every assertion satisfied by a genuine device reading.
- [x] `move_out` fell from **27.7 s to 13.9 s** versus the previous
      attempt — the rights-exchange retry removes the lost exchanges
      that were forcing extra convergence iterations.
- [x] Every number here is trustworthy in a way earlier runs were not:
      the substitution paths (LearnedPatterns #15, #17) are gone, so a
      failed read or an abandoned move now raises rather than reporting
      a plausible number.
- [ ] Still open, not blocking: per-iteration overshoot remains large,
      because a failed read in `move_relative`'s poll loop leaves the
      rail unmonitored for up to ~2 s (`_exchange` uses 2 s timeouts).
      Tracked in coport-uni/LinearMotorController#23.
- [ ] Push the three driver branches, open PRs, bump the two submodule
      pins.

## 2026-07-28 — scenarios/demo_weigh_at_position.yaml (the first balance scenario)

Asked for after the linear demo passed: the balance had still never been
exercised through L1 or L2. `demo_linear_move.yaml` says so in its own
description — "Single cell, **no balance**" — and neither existing
scenario touches it. Operator's requested flow: zero → 50 mm → operator
loads a vial → weigh → return to origin.

- [x] Closed the L1 gap first by hand, since the four balance endpoints
      had never been called: `GET /balance/weight` → `0.0005 g stable`;
      `POST /balance/ambient very_unstable` → accepted; the same with
      `bogus` → `InvalidArgError`; `POST /balance/tare` then a re-read →
      **0.0005 g → 0.0 g**, i.e. the balance actually zeroed rather than
      the call merely not raising. This is the first proof that the three
      driver methods added earlier work through the HTTP layer, not just
      when called directly.
- [x] Wrote `scenarios/demo_weigh_at_position.yaml` (15 steps), field
      names checked against `server/routes.py` and `server/schemas.py`.
- [x] `validate` → `demo_weigh_at_position: ok (15 steps)` against the
      live cell.
- [x] **Vial loading uses the `--step-mode` pause** — the scenario
      language has no wait step (spec §8.1). Documented in the file that
      running it unattended weighs an empty pan and fails
      `verify_vial_present`.
- [x] **`verify_zeroed` reads the weight back instead of asserting on
      `balance/tare`'s response.** `BalanceLinearCell.tare()` returns a
      hardcoded `0.0` without measuring, so an assert on it would prove
      only that the code ran — the same family as LearnedPatterns #15,
      benign here but worth not building a check on.
- [x] Absolute-value checks written as paired comparisons: the assert
      evaluator allows no function calls, so `abs()` is unavailable.
- [x] Added a closing `weigh_after_return` + `verify_no_drift`: the vial
      is unchanged, so the difference from the first reading is exactly
      what carrying the balance did to the measurement. That number
      decides whether cell4 can weigh anywhere other than where it
      settles.
- [ ] **Run it** (`--step-mode`, operator at the bench). Not yet run, so
      the balance has still never been driven from L2.
- [ ] Tune the guessed parameters from the first run: `min_vial_g` (0.5)
      needs the real vial mass; `max_drift_g` (0.05) should come from the
      measured drift rather than a guess — a failure there on the first
      run is itself the datum.
- [ ] Commit once it has run and the parameters are real (operator asked
      for test-before-commit).

### Vial mass supplied; rail adapter then failed at the USB layer

- [x] Operator gave the vial mass as ~23-27 g, so the presence check
      became a bracket: `min_vial_g: 20.0`, `max_vial_g: 30.0`. A lower
      bound alone catches only an empty pan; the bracket also catches the
      wrong object. Re-validated: `demo_weigh_at_position: ok (15 steps)`.
- [x] **The Moxa UPort then went into a hard USB fault**, so the run
      could not be attempted. `/v1/status` returned `stage_x_mm: null`
      four times running — not the intermittent ~10%, but every read.
      The kernel logs `ti_usb_3410_5052_1 ttyUSB5:
      ti_bulk_out_callback - nonzero urb status, -71` (EPROTO) every 2 s,
      and with the server stopped the port cannot even be opened:
      `OSError [Errno 5] Input/output error: '/dev/ttyUSB5'`. The balance
      on the same bus answers normally, so this is the adapter alone, not
      the bus. Needs a physical re-plug; no software path recovers it.
- [x] Worth noting: the nullable `stage_x_mm` from LearnedPatterns #15 is
      what made this visible immediately. Before that change the same
      dead adapter would have reported the rail sitting at 0.0 mm.
- [x] **Third failure of this adapter today** — dropped mid-run at 17:06,
      re-enumerated on a different port at 17:08, and now this. The pump's
      `3-7-port1` is also still flapping. Something physical recurs here;
      the connectors and cables want inspecting, not just re-seating.
- [ ] Re-plug the Moxa, restart the server, then run
      `demo_weigh_at_position.yaml --step-mode` with the vial to hand.
- [ ] `max_drift_g: 0.05` is still a guess and is the one parameter that
      should come from measurement. A 23-27 g load carried 50 mm may well
      exceed it; a failure there is the datum, not a defect.

### First weighing run — reached the balance, then stalled on the move out

Run `20260728T093102Z-demo_weigh_at_position`, after the operator power
cycled the linear rail. **The balance half worked**: `home`, `tare` and
`confirm_zero` all passed, which is the first time the balance has been
driven from L2 at all. Then:

```
move_to_weigh  ->  HTTP 500: did not reach its target (stalled);
                   it stopped at 51.846 mm
```

- [x] Bench was healthy going in: rail reads **50/50**, median 25 ms,
      max 27.9 ms — 538x margin against the 15 s step timeout, so the
      earlier timeout work was not implicated.
- [x] **Every bad iteration coincides with an RS485 error inside
      `move_relative`'s poll loop**, and the failures are not uniform:

      | iter | error in the loop | commanded | actual |
      |---|---|---|---|
      | 1 | `Response block receive timeout` | +50.049 mm | overshoot 1.534 mm |
      | 2 | `Received NAK` | -1.534 mm | **-12.579 mm** |
      | 4 | NAK, Incomplete, NAK, timeout | -1.837 mm | **+0.008 mm** |

      So a lost read can leave the rail running far past target *or*
      leave it standing still — the same fault produces opposite
      outcomes depending on where in the loop it lands.
- [ ] **Unverified hypothesis**: iteration 4 looks like the speed write
      (`Pr3.04`) failing — it is the one command still left single-shot,
      and "no motion, then a 10 s poll timeout" fits what the log shows.
      Writing a speed is a register write and therefore idempotent, so
      retrying it is probably as safe as the stop write was. **Not
      changed**: the adapter died before the measurement, and this
      session has already produced two changes that were defensible on
      paper and wrong on the bench (LearnedPatterns #18, #19). Measure
      the single-shot write success rate first.
- [ ] **The deeper limit, which retries will not remove.**
      `move_relative` latches a speed and then polls position over a
      9600-baud link to decide when to stop. Stopping accuracy is
      therefore "how far the rail travelled since the last successful
      read", on a link that fails ~10% of the time and can block for
      seconds. The convergence loop hides this by iterating, but each
      iteration's error is large and random. The real fix is the amp's
      own **position-control mode**, which moves the stopping decision
      inside the amp and off the serial link — a change of control
      strategy, not a patch, and worth planning separately.
- [ ] **Adapter failed for the sixth time today**, ~10 minutes after the
      power cycle, mid-measurement. No software change can be verified at
      this rate. Next step is physical: swap the UPort, or at least its
      USB cable. The balance on the same bus has not faltered once all
      day.

### Positioning tolerance relaxed to 2.0 mm (operator's choice)

Of the three options put to the operator — retry the speed write, switch
to the amp's position-control mode, or relax the tolerance — the last was
chosen, at 2.0 mm.

- [x] The value is not arbitrary. `tolerance_mm` is handed down to
      `move_relative_mm`, whose poll loop stops as soon as the remaining
      distance is inside it, so it governs **how the rail is driven**, not
      just what counts as arrival. Set above the measured coast
      (1.5-1.8 mm at speed 25) the first coarse move lands inside
      tolerance; set below it, the loop overshoots and then enters the
      small-correction regime where every bench failure occurred.
- [x] `external/LinearMotorController` `6786366`: `move_to_mm` default
      0.1 -> 2.0, with the measurement recorded in the docstring.
- [x] Both scenarios' `params.tolerance_mm` 0.1 -> 2.0. The scenario
      value must not be tighter than the driver's, or every run fails an
      assert on a rail the driver considers arrived.
- [x] ruff clean, `pytest` 32 pass, all three scenarios parse, driver
      default and scenario params confirmed equal. Recorded failures of
      1.846, 1.408 and 0.676 mm all fall inside the new tolerance.
- [ ] **Unverified on hardware** — the adapter has been faulted since
      before the change. The premise to confirm is that one coarse move
      lands inside 2 mm, removing the correction chatter entirely.
- [ ] 2 mm is a 20x relaxation and a real loss of precision, accepted to
      buy convergence over an unreliable link. Revisit if the bench needs
      finer positioning *and* the RS485 link becomes dependable — or if
      the position-control mode is adopted, which would make the
      trade-off unnecessary.

### Balance stopped auto-pushing; SBI reply queue is one behind

Operator reported the tare step taking ~40 s. Measured through L1:

```
balance/tare   : 17.1 s (first call) / 0.001 s (second)   HTTP 200
balance/weight : 30.0 s -> HTTP 500                       (both calls)
```

- [x] The 30 s failure is `read_stable_weight` hitting the driver's
      `STABLE_READ_TIMEOUT_S`. What the operator experienced as a slow
      tare is the `confirm_zero` step that follows it, not `tare`.
- [x] **The balance is sending nothing at all.** Listening raw on
      `/dev/ttyACM1` for 20 s captured **0 lines**. Under
      `COM.OUTP = AUTO W/` it should push a value on every stability
      event, so the auto-push stream is off — and `read_stable_weight`
      is passive, so it waits forever by design.
- [x] **The link is fine, but the reply queue is one behind.** Direct
      commands answer with the *previous* command's response:

      | command | reply |
      |---|---|
      | `get_model_number()` (`Esc x1_`) | `G     -   0.0003 g` |
      | `get_serial_number()` (`Esc x2_`) | `Model  BCE224I-1SKR` |
      | `Esc kP` | `SerNo.    0047304196` |

      This is LearnedPatterns #13 — the driver trusts the first CR-LF
      line it reads rather than matching the reply to the command. With
      auto-push off there is no traffic to hide it, so the one-line skew
      is now plainly visible instead of intermittent.
- [ ] **Operator action**: check the front panel —
      `DATA.OUT. -> COM. SBI -> COM.OUTP = AUTO W/` and
      `SETUP -> BALANCE -> STAB.RNG = V.FAST`. Neither is settable over
      SBI. The USB re-plug is the likely trigger.
- [ ] **Then re-measure and set the balance step timeouts from data.**
      `tare` is currently 30 s and `confirm_zero` 40 s, the latter
      overlapping the driver's own 30 s so it is unclear which would
      fire first. Deliberately not changed yet: the 17 s tare has no
      explanation — `tare()` writes `Esc T` once and should cost ~25 ms
      — and picking numbers before understanding that would just add
      more unfounded constants.
- [ ] **Fix #13 properly while here.** The queue skew is the root of
      both the wrong `serial_number` in `/v1/diagnose` earlier and this
      confusing diagnosis. The ID readers should reject lines that parse
      as weights instead of trusting arrival order.

### Balance adapted to the bench: settling judged in software

Operator set the panel to `COM.OUTP = AUTO.W/O` (automatic output
*without* stability), so the balance now streams whether or not it
considers itself settled, and the judgement moves into the driver.

- [x] Confirmed the stream: **2.5 lines/s**, all numeric. Before the
      change, 20 s of listening captured zero lines — `AUTO W/` only
      speaks after the balance calls itself stable, which on this bench
      never happened.
- [x] `set_ambient("very_unstable")` measurably helps: sample spread over
      15 s fell from **0.0095 g to 0.0036 g**.
- [x] **Calibrated the settling tolerance against the bench.** Spread
      across 3 consecutive readings: median 0.0006 g, p90 0.0015 g, max
      0.0037 g. The driver's `SETTLE_TOLERANCE_G = 0.002` sits between
      p90 and max — most reads converge at once, an occasional one waits
      a beat. It was guessed at twice the datasheet jitter and the
      measurement happens to endorse it; recording that it is now
      measured rather than assumed.
- [x] `read_settled_weight` on hardware: **5/5**, 1.2-3.2 s.
- [x] **The 17 s tare is explained and gone.** `tare()` now measures
      **0.1 ms**, as the protocol implies. The earlier 17 s was the
      dead-stream state, where the reply queue had slipped a line — not
      a property of tare at all.
- [x] `BalanceLinearCell.read_weight` switched to `read_settled_weight`
      with an explicit 30 s budget, deliberately under the scenarios'
      40 s step timeout so the driver's timeout — which names
      `AUTO.W/O` as the likely cause — fires before a generic one.
- [x] Verified through L1: `balance/weight` **1.0-1.2 s, HTTP 200**
      (previously 30 s then HTTP 500); `tare` 0.0015 s; a tare followed
      by a read returns 0.0056 g, inside the scenario's `empty_g` 0.01.
- [x] ruff clean, `pytest` 32 pass.

### Adapter exonerated: the fault follows the USB port, not the device

The UPort 1150 was blamed for seven failures today and recommended for
replacement. It was the wrong diagnosis twice over. Full write-up in
`LearnedPatterns.md` #20 and #21.

- [x] **Moved the UPort off the root port** (`3-1`) to the hub that
      carries the balance (`3-2.2`). The `-71` EPROTO storm went from
      **336/s to zero** and `serial.Serial()` opened first try, 10/10
      exchanges including the `_reconfigure_port` call that had been
      failing. Every device that had never faulted was already behind a
      hub; only the UPort was on a root port.
- [x] **Confirmed the remaining fault is electrical, and the kernel
      names it**: `disabled by hub (EMI?), re-enabling...` on
      `3-7-port1` (pump) and `3-2-port2` (UPort). Measured over 60 s —
      pump **14** re-enumerations, UPort **3** (device number 56 -> 66
      -> 73 -> 77 -> 81), balance on the *same hub* as the UPort **0**.
      Same hub and host, so this is per-port wiring, not the hub. The
      two affected devices are the two attached to motor-driven gear.
- [x] **Explained the instant HTTP 500** that killed run
      `20260728T101550Z-demo_weigh_at_position` at its first step
      (`check_status`, 0.002 s): the server held
      `/proc/<pid>/fd/6 -> /dev/ttyUSB3 (deleted)` after the adapter
      re-enumerated to `ttyUSB4`. VID:PID is resolved once at startup,
      so re-enumeration during a run is not covered.
- [x] Verified the full cell against real hardware while the link was
      briefly quiet: `diagnose` balance `BCE224I-1SKR` /
      `SerNo. 0047304196`, stage `MDDLN45SL Ver.1.016`,
      `ok_to_initialize: true`; `status` `stage_x_mm 0.405`;
      `balance/weight` 0.0008 g stable in 0.84 s; `validate` 15 steps ok.
      **The software is ready; the link is not.**

- [x] **Pump exonerated.** Pulling its USB made the UPort *worse*, not
      better: re-enumerations went 2 -> **12** per 40 s and
      `disabled by hub` 2 -> **19**. Two devices failing together did
      not make one the cause of the other.
- [x] **The servo amp is the emitter — confirmed by switching it off.**
      With amp power down, a 40 s window gives **0** on every counter:
      UPort re-enumerations, `disabled by hub`, urb errors, balance
      events. Over a minute of total silence after 18 re-enumerations
      per minute. The pump, now on `3-2.3` beside the UPort and the
      balance, is also **0** — so the pump's 118 dropouts on
      `3-7-port1` earlier today were this same amp all along, and the
      "EMI?" in the kernel's message was literal.
- [x] **Coupling path confirmed: conducted, through the RS485 pair.**
      Three conditions, 40 s each, UPort re-enumerations:

      | amp | RS485 cable | re-enumerations |
      |---|---|---|
      | off | connected | **0** |
      | on  | connected | **15** |
      | on  | **disconnected** | **0** (silent 4 min) |

      With the amp running, pulling one serial cable stops it. The noise
      travels the signal line and ground, not the air — consistent with
      the balance and pump, which have no galvanic path to the amp,
      staying at 0 while the UPort flapped. **So shielded USB cable and
      ferrites on the USB side are the wrong purchase.**
- [x] **Mains plug position is irrelevant** — moving it changed nothing
      (15 per 40 s before and after). Revert it if convenient.
- [ ] **Fix, cheapest first** (1 and 2 cost nothing and are inspection
      only):
      1. Grounding: confirm the amp's PE is actually landed; confirm the
         RS485 run is shielded twisted pair; confirm the shield is
         terminated at **one end only** (the amp). Shield landed at both
         ends makes a ground loop, which is this symptom.
      2. Signal common: MINAS A6 RS485 has an SG terminal. If SG is not
         run between amp and UPort the two ends float relative to each
         other and common-mode swings do exactly this. Check the
         wiring diagram.
      3. Common-mode choke: 3-4 turns of the RS485 cable through a
         ferrite core. Cents, and it targets the path now proven.
      4. Only if 1-3 fail: isolation — UPort **1150I** or an inline
         RS485 isolator, 2 kV, which breaks the path physically.
- [ ] Keep the UPort **off the root port** regardless — that fix is
      independent and it holds (urb `-71` has stayed at 0 since).

- [ ] **Separate fault, not cell4's: the pump flaps on its own.** 9
      disconnect cycles in 40 s on `3-2-port3`, after 20 min of silence
      on that same port, and 118 earlier in the day on `3-7-port1`. It
      follows the device across hubs and comes and goes, so suspect the
      pump's own USB cable. Affects cell1/cell5; chase it there.
- [ ] **Deliberately not doing: auto-reopen on `EIO`.** On a link that
      drops every 20 s it would lose the port during a 14 s move, and
      the rail has no software stop (GAP-1). Revisit only once the link
      is stable enough that reconnect covers the rare case.
- [ ] `demo_weigh_at_position.yaml` still has **never completed** — it
      has not yet got past its first step. `max_drift_g` (0.05) remains
      a guess until a run produces the two weight reads.

### Software adapted to a spotty link (reads survive; moves still abort)

The wiring fault is unfixed, so the bench was made usable around it.
Design and numbers in `LearnedPatterns.md` #26.

- [x] **Startup no longer loses a race with the adapter.** `_open_serial`
      waits out an enumeration gap (20 x 0.5 s) instead of taking
      `resolve_port()`'s "no adapter connected" at face value. Was
      failing 3 starts in 4; now first try.
- [x] **Reads survive the drop.** `_exchange` reopens on the OS-level
      error and reports no-reply so the existing retry loop covers it.
      150 s of `/v1/status` across 18 re-enumerations and 14 reconnects:

      | | reads | positions | null | median |
      |---|---|---|---|---|
      | before | 30 | 0 | 30 | 6112 ms |
      | after | 959 | 959 | 0 | 30 ms |

- [x] **Moves deliberately still fail across a reconnect.**
      `link_generation` is checked after every move and read inside
      `move_to_mm`; on a change the rail is stopped and the move raises
      `LinkDroppedError` (stop landed) or `MotionStopError` (it did
      not). The cell maps the former to `TransportError` — never a
      success. Reopening is safe for a read and unsafe for a move, and
      the rail has no software stop (GAP-1).
- [x] Driver `feat/reconnect-on-link-drop` 3b8f868 (11 tests, no
      hardware); parent f6b8623 bumps the pin. ruff clean, 61 pass.

- [ ] **Expect `demo_weigh_at_position.yaml` to abort on a move** while
      the link is this bad: re-enumerations run ~8 s apart and a 50 mm
      move takes ~14 s, so most moves will straddle one. That is the
      abort rule working, not a regression. The run is now *safe* to
      attempt with the physical e-stop in reach; it is not yet likely to
      complete.
- [ ] The wiring fix is still the blocker: SG between amp and UPort,
      120R termination once per end, shield grounded at one end only.
      Tracked as issue #13, which blocks #10.

## 2026-07-28 — cell1 XZ gantry bring-up, without its syringe pump

Tracked as [#14](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/14).

Hardware for cell1 is on the bench except the SY-01B, whose USB link flaps
on its own (see the entry above). Goal: L1 + L2 driving the XZ gantry, then
a scenario that steps the frame 50 mm.

- [x] **The pump is now optional in `PumpGantryCell`.** Omit the config's
      `[pump]` table and the cell serves its gantry alone: `diagnose()`
      reports `pump.present=false`, every `/v1/pump/*` action answers 409,
      and `stop()`/`close()` skip it. Mirrors how cell4 handles its
      absent-by-design pump, so the cell does not have to be blocked on a
      device no gantry step needs. `server/nuc1/cell1.toml` written
      without the table.
- [x] **Corrected the X adapter serial: `NTAM63XD` → `NTAMU6TO`.** The
      documented value is not on this bench and `open_xz` raises on it, so
      the server would have died at startup. The two Z serials
      (`A10PUO5V`, `A10PUO5W`) were right, which is what made the wrong
      one look credible. Fixed in the `Config` default, `cell1.toml.example`
      and `CLAUDE.md`; matches upstream `bridge.py`. LearnedPatterns #22.
- [x] **Removed two fabricated-success paths from the gantry**, the same
      class #15/#17 removed from cell4's rail — found by reading the
      driver, not from a bench failure:
      - `move_gantry`/`home_gantry` returned the *commanded* target, so a
        gantry that never moved answered `200 OK` with the requested
        position. `MKSMotor.move_to` only *prints* `[ERROR] Motor failed
        to start`, and `move_sync` discards its return value. Now every
        move is confirmed by an encoder readback, with distinct errors for
        unreadable (`TransportError`), short (`DeviceFaultError`) and a
        desynced Z pair.
      - `diagnose()` hardcoded `stage.ok = True`. Now derived from a live
        read of all three motors.
      `status()` likewise serves live encoder values, `null` for an axis
      it could not read, and flags a racking Z pair in `error`.
      LearnedPatterns #24.
- [x] **21 unit tests** in `claude_test/test_pump_gantry_cell.py` (pump
      absent, silent motor, dropped move, unreadable axis, desynced Z).
      Full suite 61 passed; ruff clean.
- [x] **`scenarios/demo_gantry_step.yaml`** — home, X out 50 mm and back,
      Z out 50 mm and back, asserting the *travelled distance* between
      consecutive encoder readings rather than the endpoint, plus a
      `/v1/status` cross-check that must agree with what `gantry/move`
      returned. Dry run: 23 steps, no issues. Scoped to one 50 mm step per
      axis by operator decision — travel below Z is not yet measured.
- [x] `orchestrator/config.toml`: cell1 → `http://127.0.0.1:17054` (same
      NUC as cell4, so loopback).

- [ ] **BLOCKED on the udev rule — needs root, cannot be done from here.**
      `ftdi_sio` holds all three USB2CAN adapters and `/dev/bus/usb` nodes
      are `root:root`, so pyftdi cannot claim them and the cell server
      cannot start. `release_ftdi_sio()` is a no-op unprivileged. Install
      `SETUP_UBUNTU.md` §1's rule, then `udevadm control --reload-rules &&
      udevadm trigger`. Until then `preflight.py` reports the adapters as
      "not attached", which is a permission failure, not a missing
      adapter — LearnedPatterns #23.
- [ ] **Not yet run on hardware.** Everything above is code, dry run and
      offline tests. Still to do once the rule is in: `python -m server
      --config server/nuc1/cell1.toml`, `smoke_l1.py --suite gantry`, then
      the scenario in `--step-mode`.
- [ ] **`ARRIVAL_TOLERANCE_MM` (1.0) and `Z_DESYNC_LIMIT_MM` (1.0) are
      placeholders**, as is the scenario's `tolerance_mm`. Set all three
      from the first run's measured residual and Z spread; they must be
      tightened together or the scenario asserts and the cell's own check
      disagree.
- [ ] **X homes off the opposite end from the only validated script.**
      Three conventions exist for X and they do not agree:

      | source | `home_dir_x` | X `coord_invert` | +mm goes |
      |---|---|---|---|
      | `CVMeasure.py` (validated to 500 mm) | `0x01` | False | away from home |
      | `bridge.py` | `0x00` | False | **into the home limit** |
      | this cell | `0x00` | **True** | away from home |

      The cell is self-consistent — homing off the other end and
      inverting the coordinate cancel out, so `+mm` still travels into
      the working range. But its origin is the **opposite physical end**
      of the X rail from CVMeasure's, so any X coordinate taken from that
      script is mirrored here. `bridge.py` is the odd one out and looks
      simply untested for absolute X moves (its speed constants cite
      CVMeasure, not its directions). Nothing to change yet; confirm on
      the first run which end X homes to and write it down. If the sign
      is wrong after all, `move_to` drives into a closed limit and the
      new `_confirm` readback raises rather than reporting success.

### First end-to-end weighing run on cell4 — completed, 15/15

Run `20260728T111725Z-demo_weigh_at_position`, step-mode, git 869f8af.
The first run in which cell4's balance and rail worked together.

- [x] **The design premise is measured, and it holds.** The scenario
      exists to answer whether cell4 can weigh somewhere other than
      where it settles. Carrying the balance 50 mm and back moved the
      reading by **0.0039 g** (25.7424 -> 25.7385 g on a 25.7 g vial).
      `max_drift_g` was guessed at 0.05; the measurement is 13x smaller.
- [x] Balance: tare -> 0.001 g on an empty pan, vial 25.7424 g stable,
      both reads ~0.8-1.0 s. Rail: `move_to_weigh` 49.478 mm in 6.2 s.
- [x] **The link dropped during the run and the software absorbed it.**
      One UPort re-enumeration at 20:18:20, inside the `weigh` step. Both
      moves happened to get clean windows (20:17:42-49, 20:18:27-33) —
      partly luck, since a drop during a move would have aborted it by
      design. This run is not yet reproducible; issue #13 still blocks.

- [ ] **`home` did not move, and the run cannot tell you it did.** It
      started at 0.177 mm and returned in **29 ms**: inside the 2 mm
      tolerance, `move_to_mm` reports `already_in_tolerance` without
      issuing motion. `verify_home` passing is therefore not evidence
      that homing works. Worth a scenario that homes from a known
      non-zero position before anyone relies on it.
- [ ] **`move_home` had 0.2 mm of margin left.** It landed at
      **-1.797 mm** against a +/-2.0 mm assert, having overshot the
      origin. The 2 mm tolerance was chosen to sit *above* the measured
      coast (1.5-1.8 mm) so the first coarse move lands inside it — but
      the overshoot came in at the top of that range, so there is no
      headroom. Either widen the assert or tighten the approach speed;
      do not leave it at a value the last run nearly failed.
- [ ] Do not tighten `max_drift_g` on one sample. Repeat the run 2-3
      times once the link is fixed, then set it from the spread.

### `move_to_weigh` "stalled" was the amp refusing: POT over-travel is active

Second run of `demo_weigh_at_position.yaml` failed at `move_to_weigh`:
`linear rail did not reach its target (stalled); it stopped at
0.592 mm`. **Not the RS485 fault** — the three failing iterations logged
no link error at all.

- [x] **The rail did not move at all, three times in a row.** Commanded
      +49.408 mm at speed 25 on each iteration; position stayed at
      **exactly** 0.592 mm. Not "moved a little" — zero.
- [x] **The amp is healthy**: `Pr0.01` mode 1, `Pr3.04` speed 0,
      `Pr3.00` 1, feedback drift 0 pulses over 2 s, identity reads fine.
- [x] **The input frame says why.** `0b00101101`, stable across 5 reads:

      | SI | function | contact | input | meaning |
      |---|---|---|---|---|
      | SI1 | NOT (negative over-travel) | b | 1 | negative allowed |
      | SI2 | **POT (positive over-travel)** | **b** | **0** | **positive INHIBITED** |
      | SI6 | SRV-ON | a | 1 | servo on |

      POT is a **b-contact**, so it is *active when the input reads 0*.
      The amp is refusing positive motion, which matches the evidence
      exactly: the previous run's `move_home` (-49.486 mm) worked, and
      every positive move since has done nothing.
- [ ] **Bench check, most likely first.** The rail sits at 0.592 mm,
      near the origin, so a *position*-tripped positive limit makes no
      sense. A b-contact limit reads 0 when its circuit is **open** —
      indistinguishable from being pressed. Check the POT wiring on the
      X4 connector (SI2) before anything else; the amp was rewired
      repeatedly this evening. Then check whether the switch is
      physically pressed, and whether the -1.797 mm excursion past the
      origin disturbed something at the far end.
- [ ] **Fix the error message.** "stalled" cost an hour of looking in
      the wrong place. The amp already knew the answer and nobody asked
      it: when a move ends with zero displacement, read the input frame
      and name POT/NOT/SRV-ON in the error instead of guessing at
      oscillation. Belongs in `LinearMotorController.move_to_mm`.

### 2026-07-28 (same day, later) — cell1 gantry verified on hardware

The udev rule was installed by the operator; all three adapters came up
under pyftdi and `preflight.py` went to 3/3, clean.

- [x] **L1 verified on the real gantry.** `diagnose` → all three motors
      answered (`stage.ok` derived, not asserted); `/v1/pump/*` → 409
      "configured without a pump"; `/v1/linear/*` → 409 (wrong shape);
      `status` → live encoder values.
- [x] **All four motion types run, measured, and returned to origin:**

      | move | commanded | measured |
      |---|---|---|
      | `gantry/home` | 0 | X 0.0012, Z 0.0 (5.5 s) |
      | X out | 50 | 50.038 |
      | X back | 0 | 0.021 |
      | Z down | 50 | 50.021 |
      | Z up | 0 | 0.037 |

      Worst residual **0.038 mm**; a follow-up `status` read showed
      exactly 50.000, i.e. the servo closes the rest after the move
      returns. Worst Z-pair spread **0.020 mm**, and **0.0000 mm** at
      50 mm depth.
- [x] **RESOLVED: X's homing convention is correct as configured.**
      `x_coord_invert = true` with `home_dir_x = 0x00` drove X *away*
      from its limit and reached 50 mm exactly, so the cell's convention
      holds on this bench and the open question from the earlier entry is
      closed. `bridge.py` remains the odd one out (`0x00` with no invert)
      and still looks untested for absolute X moves — not ours to fix,
      but do not copy its X constants.
- [x] **Tolerances set from measurement, no longer placeholders.**
      `ARRIVAL_TOLERANCE_MM` and `Z_DESYNC_LIMIT_MM` 1.0 → **0.5 mm**
      (~13x the worst residual, ~25x the worst spread), and the
      scenario's `tolerance_mm` with them — the three must move together
      or the cell and the scenario disagree about what "arrived" means.
- [x] **Fixed a schema defect the dry run could not catch:**
      `GantryMoveRequest.accel_pct` was `ge=1`, rejecting `accel_pct: 0`
      with a 422 — but 0 is the MKS "no ramp" setting that both
      `bridge.py` and the validated `CVMeasure.py` use. Now `ge=0`; the
      identical defect in cell5's `ZStageMoveRequest` fixed too.
      LearnedPatterns #25.
- [x] L2 → L1 confirmed: `python -m orchestrator validate` against the
      **live** cell1 server, 23 steps ok.
- [x] Tests 66 passed, ruff clean.

- [ ] **`demo_gantry_step.yaml` has not been run end-to-end yet.** The
      operator is running it in `--step-mode` from their own terminal
      (this session has no stdin, so the engine's `input()` gate cannot
      be answered from here). Read the runlog under `runs/` afterwards
      and record the per-step timings.
- [ ] Extending past one 50 mm step per axis still needs the frame's real
      travel measured, especially below Z. Raise `max_mm` and add a
      step/verify pair per waypoint only after that.
- [ ] The cell1 server currently runs from a shell, not systemd. Enable
      `cell@nuc1-cell1` once the scenario has passed once.

### CORRECTION: POT was not the cause — Pr5.04 disables over-travel entirely

The entry above is wrong and the bench action it recommended (check the
POT wiring on X4/SI2) is a waste of time. `POT(SI2)=0` is real, but:

    Pr5.04 over-travel input setup = 1   (= inputs DISABLED / ignored)

The amp does not look at POT or NOT at all, so their state cannot inhibit
anything. I read the input frame, found an input that looked wrong, and
stopped before asking whether the amp was configured to care.

- [x] **The command path is healthy**, measured with the server stopped:
      execution rights 20/20, `Pr3.04 <- 0` writes **30/30**, feedback
      reads **30/30**. So the move command reaches the amp.
- [x] **All motion parameters are correct**: Pr0.01=1 (speed mode),
      Pr3.00=1 (internal speed), Pr3.04=0 at rest, SRV-ON input = 1.
- [x] `move_relative` **discards the speed write's return value**
      (LinearMotorController.py:776). That is a real defect and stays on
      the list, but it is not this failure: the write is landing.
- [ ] **So the amp accepts everything and does not drive.** That points
      at the amp's own state rather than at the link or the software.
      Two checks that need no protocol knowledge:
      1. **Read the front-panel display.** It shows the alarm code
         directly. An alarm disables the servo while leaving serial
         parameter access working — exactly what is observed.
      2. **Try to move the rail by hand.** Free = the servo is not
         energised, whatever the SRV-ON *input* reads. Held = energised,
         and the problem is the speed command itself.
- [ ] Probing `cmd=2 mode=0` returned `[01 52 00]` and `cmd=0 mode=2`
      returned `[10 16 00]`. These look like alarm/status registers, but
      the byte layout is not documented in this repo — do not read
      meaning into them without `MinasA6_driver_main.pdf`. Decoding them
      properly would make this diagnosable over the wire instead of by
      eye.

### 2026-07-28 (later) — `demo_gantry_stair.yaml` + the dry run learns to read bounds

- [x] **`scenarios/demo_gantry_stair.yaml`** — origin → (50,50) →
      (100,100) → (150,150) → origin, the L2 form of the driver's own
      `CVMeasure.py` stair. Asserts each 50 mm increment on **both** axes
      against the previous waypoint's readings, cross-checks every
      waypoint against `/v1/status`, bounds the far corner absolutely so
      three good steps cannot drift the origin, and closes the loop by
      comparing the parked position against the homed one. 31 steps, dry
      run ok.
      **The path is not diagonal**: `move_gantry` runs up → X → down
      whenever X changes, so Z fully retracts between every waypoint and
      the head never traverses X while lowered.
- [x] **The dry run now checks numeric bounds**, not just field names and
      types (`_check_bounds`). This is the gap that let `accel_pct: 0`
      pass validation twice and then 422 on the bench — the bound was in
      the OpenAPI document the validator had already fetched and parsed.
      Verified against the exact regression, plus valid bodies and both
      boundary values. LearnedPatterns #25.
- [x] All five scenarios re-validated under the stricter check; the four
      for cells on this bench pass (cell5's is `cell_unreachable`, as
      expected — Cell D is on NUC2).
- [x] Tests 71 passed, ruff clean.

- [ ] **`demo_gantry_stair.yaml` NEEDS A TRAVEL DECISION BEFORE IT RUNS.**
      It goes to 150 mm on both axes. The earlier run was deliberately
      capped at **50 mm** because the clearance below Z was not measured,
      and nothing on this bench has moved past 50 mm. The driver's
      `_max_travel_mm = 400` is a software clamp, not a measurement.
      Confirm 150 mm of free travel on X **and** below Z before running.
- [ ] `demo_gantry_step.yaml` still has not been run end-to-end either;
      run it first, it is the smaller of the two.

### THE ACTUAL CAUSE: Err16.0 overload — the rail was homing into its hard stop

Tracked as issue #15. Fixed in dbc87b0 (`home_mm`, default 5.0) and
driver 0e78c42; the operator actions below are still open.

Operator read the amp's front panel: **Err16.0**, motor overload
protection. That closes the chain and supersedes both earlier guesses in
this file (POT, then "the amp's own state, cause unknown").

    successful run's move_home overshot to -1.797 mm, past the origin
      -> rail pressed against the mechanical stop and kept pushing
      -> Err16.0 overload trips, servo de-energises
      -> every later move displaces exactly 0, in any direction
      -> serial parameter reads/writes keep working throughout

Everything measured fits: writes 30/30, all parameters correct, and
`SRV-ON input = 1` — which says a signal is present on the wire, not
that the servo is energised. An alarmed amp answers serial normally.

- [x] Confirmed the driver has **no alarm read and no alarm clear at
      all** (`grep alarm LinearMotorController.py` -> nothing). This is
      why `diagnose()` still answered `stage.ok: true`: model and
      version read fine, and nothing ever asks whether the amp is
      alarmed. Same "health check that cannot fail" as the hardcoded
      `ok: True` fixed in ca048f9, one level deeper.
- [ ] **Operator, in this order**: pull the rail clear of the stop by
      hand (the servo is off, so it moves freely), *then* clear the
      alarm — panel, A-CLR on SI8, or an amp power cycle. Clearing while
      still pressed re-trips it immediately.
- [ ] **Stop homing into the stop.** The origin at 0 mm sits on the
      mechanical stop and the closed loop coasts 1.5-1.8 mm past its
      target, so `move_home` *drives into it every time*. The -1.797 mm
      landing recorded above as "0.2 mm of margin left" was not a near
      miss on an assert — it was the rail pushing the stop. Fix by
      homing to a safe offset (~+3 mm) or redefining the origin; the
      value needs the measured clearance to the stop, so ask the
      operator for it rather than guessing.
- [ ] **Teach the driver about alarms.** Add an alarm read, surface it
      in `diagnose()` so `stage.ok` goes false when the amp is alarmed,
      and name it in the move error instead of "stalled". Today's
      sequence — stalled -> POT -> "amp state unknown" -> operator reads
      the panel — was three wrong turns for something the amp knew and
      could have said. `cmd=2 mode=0` returned `[01 52 00]`; decode it
      against `MinasA6_driver_sub.pdf` P.7-28~7-41 rather than guessing.

### Balance settle budget raised 30 s -> 60 s (operator request)

`confirm_zero` failed at exactly 30.003 s, hitting `SETTLE_TIMEOUT_S`.

- [x] `SETTLE_TIMEOUT_S` 30 -> 60 s, and the three `balance/weight` step
      timeouts 40/60/60 -> **75 s**, keeping the invariant that the
      driver's timeout fires first so its message ("is COM.OUTP set to
      AUTO.W/O?") reaches the operator instead of a bare "step was slow".
- [x] **Measured the balance while doing it, and it is healthy**:
      2.6 lines/s, consecutive-3 spread median 0.0005 g, p90 0.0009 g,
      and 21/23 windows inside the 0.002 g tolerance. A healthy settle
      costs ~1.2 s.
- [ ] So 30 s was never a tight budget — hitting it means the stream
      went **silent**, and 60 s of silence still fails, just later. The
      raise buys margin, not a fix. If it recurs, the question is why
      the balance stopped talking (COM.OUTP reverted? menu? standby?),
      not how long to wait.

## cell4 bring-up: closing summary (2026-07-28)

The original request was "L1 and L2 working on cell4, verified by the
scenario". Both scenarios now complete on real hardware. Recorded here so
the *verification*, not just the outcome, survives.

### What was delivered

| | Verified by |
|---|---|
| L1 serves cell4 (balance + MINAS A6 rail) over `/v1` | `diagnose` reads `BCE224I-1SKR` / `SerNo. 0047304196` and `MDDLN45SL Ver.1.016` off the wire |
| L2 runs a scenario across it | run `20260728T111725Z-demo_weigh_at_position`, **15/15**, `state: completed` |
| cell4's design premise — the balance can be carried and still weigh | 50 mm out and back moved a 25.7 g vial's reading by **0.0039 g** |
| One operator pause, not fifteen | `pause:` on the `weigh` step; run without `--step-mode` stops exactly twice |
| Measurements visible while the run happens | terminal prints each step's result and each assert's substituted expression |

### Defects this bring-up found, each fixed and re-measured

1. **Pre-flight passed a bench that could not start** — auto-detect and
   file permissions were never checked (LP #10).
2. **Three driver methods the cell called had never existed** in 66
   commits (LP #12) — the mock the cell was tested against was written
   by the same hand as the cell.
3. **`/v1/health` 500'd on a healthy cell** — `diagnose()` read every
   device twice, and the second read of a pair returned `None` (LP #14).
4. **The cell manufactured success from failed reads** — `status()`,
   `home_linear()` and `move_linear()` each substituted the value its
   own assert compared against (LP #15). A run recorded `home -> 0.0`
   passing `0.0 <= 0.1` with the rail at 0.39 mm.
5. **10% per-read RS485 failure = 100% inside a closed loop** (LP #16).
6. **`move_to_mm` returned the same type for "arrived" and "gave up"**
   (LP #17).
7. **The stop write failed 2 times in 30 and nobody checked it**
   (LP #18) — the one write whose loss leaves an axis moving.
8. **`diagnose()` hardcoded `ok: True`** — answered "healthy, safe to
   start" for an amp returning `None` to every read (ca048f9).
9. **A failed speed write was reported as "stalled"** (driver 0e78c42),
   which is what sent a day of diagnosis to the limit switches.
10. **Homing drove the rail into its mechanical stop** until the amp
    tripped Err16.0 (LP #27, issue #15) — and the assert that should
    have caught it passed, every run, at `-1.797` inside `±2.0`.

### Wrong turns, kept on the record

- Recommended **replacing the USB adapter** repeatedly across a full
  day. It was never the adapter: first a root port, then conducted EMI
  from the servo amp through the RS485 pair (LP #20).
- Shortened a timeout to "10x the median" and **halved** the success
  rate; reverted after measuring (LP #19).
- Blamed my own read-retry for an overshoot, then measured and found it
  made no difference (LP #18).
- Diagnosed **POT over-travel** as the cause of the dead rail and sent
  the operator to check X4 wiring. `Pr5.04 = 1` disables those inputs
  entirely (LP #27).
- **Refused to add link reconnection twice** on the grounds that it
  would mask a fault. Right for motion, wrong for reads; a 20-line
  change would have made the bench usable hours earlier (LP #26).

### How each hardware claim was measured

- **RS485 link**: 150 s soak, 959/959 positions, median 30 ms, across 18
  kernel re-enumerations and 14 driver reconnects.
- **Balance**: 2.6 lines/s stream, consecutive-3 spread median 0.0005 g,
  p90 0.0009 g, 21/23 windows inside the 0.002 g settle tolerance.
- **Amp command path**: execution rights 20/20, `Pr3.04` writes 30/30,
  feedback reads 30/30 — which is how "the amp accepts and does not
  drive" was established before the alarm was known.
- **EMI source**: amp off → 0 re-enumerations / 40 s; amp on → 15;
  amp on with the RS485 cable unplugged → 0. Three conditions, one
  conclusion.
- **Software**: ruff clean; 71 tests here, 16 in `LinearMotorController`
  — none of which touch hardware, which is exactly why every claim above
  is a bench measurement and not a test result.

### Deferred by decision, not by omission (operator, 2026-07-28)

- [x] **Issue #13 (RS485/EMI) — deferred to a later bench session.** The
      fix is electrical (SG between the ends, 120R termination once per
      end, shield grounded at one end only) and software cannot close
      it. What software does do is bounded and deliberate: reads
      reconnect, moves abort across a drop rather than resume. A run can
      still fail partway on a link drop; re-running it is the answer,
      and that abort is the rule working. Recorded in README under
      "Two known faults deliberately left open".
- [x] **Issue #15 (amp alarm read) — deferred deliberately.** Building
      it means *reproducing* an alarm, and the only alarm this bench
      knows how to raise is Err16.0: drive the rail into its stop until
      the motor overloads. Not worth doing repeatedly to a servo for a
      better error message. The operator carries it instead — **moves
      having no effect while `/v1/diagnose` still answers normally means
      read the front panel**, since software reports `stage.ok: true`
      throughout. In README, same section. If it is built later, decode
      the response against the manual rather than by provoking the amp.

### Still open

- The two items above are open in the tracker on purpose; "open" is the
  accurate state for deferred work, so neither issue was closed.
- `max_drift_g` (0.05) is still a guess against a single 0.0039 g
  measurement. Repeat the run 2–3 times and set it from the spread.
- Confirm the real clearance from 5 mm to the stop; raise `home_mm` if
  it is not comfortably more than the 1.8 mm coast.
- `home` has still never been proven to *move* anything: it starts
  inside tolerance, so `move_to_mm` returns `already_in_tolerance`
  without commanding motion. A scenario that homes from a known
  non-zero position is needed before homing is trusted.

## 2026-07-28 — NUC2 Cell D bring-up: pump-less shape, wait_s step, three bench demos

- [x] Verified the bench hardware: MKS Z on FTDI `NTB3EP5R`
      (NTREX USB2CAN, 0403:6001), IKA RCT digital on 0483:5740
      (`/dev/ttyACM0`, auto-detected), tapo_plug1 reachable at
      192.168.0.237 (P110M, secure.env in place). No syringe pump on the
      bus (1A86:7523 absent).
- [x] Made Cell D's pump optional: no `[pump]` table → the cell opens
      with Z + hotplate + lamp and answers 409 on pump routes
      (`cell/pump_z_thermal_cell.py`, `server/__main__.py`).
- [x] Lamp target may be a bare IP unknown to the submodule's
      device_list.md — the cell synthesises the entry
      (`_resolve_lamp`; LearnedPatterns #29).
- [x] Added the `wait_s` scenario step (local timed hold, abort-sliced,
      not hazard-gated) to `orchestrator/scenario.py` + `engine.py`;
      spec §8.1 updated; 8 new tests.
- [x] Three Cell D bench scenarios: `demo_cell_d_lamp_blink.yaml`
      (3 blinks ≈ 5 s), `demo_cell_d_hotplate_30c.yaml` (30 °C, 10 s
      soak), `demo_cell_d_z_cycles.yaml` (home + 3 top-to-bottom
      strokes). All validate + run against FakeL1 (40/40 tests pass).
- [x] Real NUC2 configs written (gitignored): `server/nuc2/cell5.toml`,
      `orchestrator/config.toml` (cell5 @ 127.0.0.1:17062).
- [x] Python env bootstrapped in `.venv/` (LearnedPatterns #28).
- [ ] Bench verification: blocked on USB permissions (dialout group +
      raw-USB udev rule need sudo), then L1 server up → validate →
      operator-gated runs of the three demos.
- [x] Register the GitHub issue for this bring-up via `gh issue create` —
      issue #8. (Needed a one-time `gh auth login` by the operator; the
      `gh` CLI itself was installed to ~/.local/bin, no sudo.)

## 2026-07-28 (cont.) — until: polled GET, lamp+heat-to-40C run, bench recovery

- [x] Root-caused the RCT wedge chain: hotplate's USB interface is
      USB-powered (hotplate power-cycle alone never resets it) and the
      shared USB hub was destabilizing it — moved to a DIRECT NUC port
      after a full drain (USB out -> power off -> 20 s -> direct port
      -> power on): sweeps went 2/10 -> 10/10. ModemManager disabled
      and udev MODE 0666 + ID_MM_DEVICE_IGNORE rules installed.
- [x] Z motor CAN silence after the hub bounces — restored by the
      operator re-powering the motor driver; SETUP OK.
- [x] Added the `until:` polled GET to the scenario language (spec
      §8.1): GET-only, `${result.*}` condition, `poll_s` interval,
      `timeout_s` bounds the whole poll, per-read cell lock so abort
      never queues. 4 new tests; FakeL1 hotplate now warms 5 C per
      state read while heating. 44/44 pass.
- [x] `scenarios/demo_cell_d_lamp_heat_40c.yaml` — lamp on, heat to
      40 C, shut heater+lamp on arrival (user-requested sequence).
- [x] Bench: diagnose ok (pump absent), hotplate/state 10/10 over
      HTTP, all four Cell D scenarios validate ok against the live L1.
- [x] Real run `cell_d_lamp_heat_40c` submitted through the
      orchestrator API; operator confirmed the hazard gate.
- [x] `until:` tolerance fix after the first real run hung at 39.0 C
      (readback granularity + control band; LearnedPatterns #32). Rerun
      COMPLETED 13/13 steps: lamp on -> 40 C -> heater+lamp off, final
      state safe. Runlog runs/20260728T093205Z-cell_d_lamp_heat_40c.
- [x] LearnedPatterns #31 (USB-powered interface + hub root cause,
      full-drain recovery, direct-port rule) and #14.
- [x] Real run `cell_d_z_cycles` COMPLETED 17/17 (z_top_mm=50 chosen by
      the operator): home 15.5 s, three 0<->50 mm strokes at ~3.6 s
      each, re-homed at the end. Runlog
      runs/20260728T093713Z-cell_d_z_cycles.
- [x] `scenarios/demo_cell_d_final.yaml` — the full user-specified
      sequence: home -> 400 mm -> home -> lamp+heater to 40 C ->
      2 min dwell -> everything off verified. Real run COMPLETED
      21/21 steps (z_up 10.5 s, wait_hot 208.9 s, dwell 120 s);
      final state z=0, heating off, lamp off. FakeL1 e2e test added
      (45/45). Runlog runs/20260728T094346Z-cell_d_final.
- [x] Documentation pass (user request): README Status rewritten around
      the Cell D bench verification (device identity -> L1 probes ->
      dry runs -> three gated real runs, with the results table and
      how-verified ladder), scenario list + wait_s/until + Cell D bench
      rules added; real NUC IPs (NUC1=192.168.0.126, NUC2=192.168.0.120)
      recorded in orchestrator/config.toml.example, the real
      config.toml (NUC1 cells staged as comments), and the spec's §2/§12
      examples.
- [x] Rename "Cell D" -> "Cell 5" repo-wide per the user's correction:
      docs (README, CLAUDE.md, spec, audit, bringup, deploy), code
      comments/docstrings, configs, and the scenario files
      (demo_cell_d_* -> demo_cell5_*, name: cell_d_* -> cell5_*).
      Historical ToDo/LearnedPatterns entries left as written
      (append-only). All 6 scenarios re-validated against the live L1;
      45/45 tests; ruff clean.
- [x] README rewritten for readers new to this kind of automation:
      layered mermaid overview, bench topology with real IPs, the
      verification ladder, a run sequence diagram, and a scenario
      mini-tutorial. (English per CommonClaude language rule.)
- [x] README: per-cell composition table added (cell1-5 -- NUC/port,
      shape class, devices with driver names, bench status, and the
      per-cell special properties).
- [x] Both PRs merged on the user's approval:
      InnoCORESDL PR #9 (feat/cell-d-bench-bringup -> main, 6 commits)
      and HotplateController PR #8 (fix/serial-robustness -> main,
      d2c4b3d). Merged branches deleted local+remote; submodule left on
      the pinned 2f3b8d6 (an ancestor of upstream main, identical
      content, so no pin-bump commit is needed).

## 2026-07-28 — Device repos updated with today's bench work

- [x] HotplateController: PR #10 merged (docs/nuc2-bench-notes) — the
      direct-USB-port rule, the full-drain wedge recovery, and the
      whole-degree readback tolerance recorded in README Troubleshooting
      + a bench-findings section; ToDo entry for the #8 verification.
      (Serial hardening itself merged earlier as PR #8.)
- [x] SmartPlugController: PR #15 merged (chore/nuc2-bench-2026-07-28) —
      device_list.md plug1 corrected to 192.168.0.237, LearnedPatterns
      §E4 (DHCP-drift rule), ToDo entry for the bench verification.
- [ ] ESP32S3BOX3MotorController: push DENIED (repo belongs to
      kkhyunhho; coport-uni has no write access). The intended ToDo
      entry (single-motor group path bench-verified; CAN silent after
      adapter USB power loss until the motor driver is re-powered) is
      recorded here instead — ask kkhyunhho for access or a fork to
      land it upstream.
- [x] Submodule pins bumped: HotplateController -> 1c2bc8b,
      SmartPlugController -> 00ef6c6.
- [x] ESP32S3BOX3MotorController forked to coport-uni (upstream write
      access denied): fork PR #2 merged with the Cell 5 bench ToDo
      entry (issue #1); submodule URL repointed to the fork in
      .gitmodules + SUBMODULES.md; pin bumped 872df98 -> f5c8089.

## 2026-07-28 — cell1 XZ gantry: bench-verified, 4/4 runs

Closes the bring-up opened earlier today. cell1 now runs its XZ gantry
through the full L1 + L2 stack, **without its syringe pump**.

### Result

| Run | Scenario | Steps | Result |
|---|---|---|---|
| `20260728T115546Z` | `demo_gantry_step` | 23 (8 calls + 15 asserts) | ✅ completed |
| `20260728T115738Z` | `demo_gantry_stair` | 31 (10 calls + 21 asserts) | ✅ completed |
| `20260728T120806Z` | `demo_gantry_stair` | 31 | ✅ completed |
| `20260728T120935Z` | `demo_gantry_stair` | 31 | ✅ completed |

**116 steps, zero failures.** The stair ran three times deliberately — one
run cannot tell you whether a tolerance is right (see "the correction").

### Measured (all from `runs/*/vars.json`, not estimated)

| Quantity | Value |
|---|---|
| Homing (Z pair, then X) | 5.64–5.74 s |
| X residual after homing | **0.0006 mm, identical across all 3 stair runs** |
| Move to (50,50) / (100,100) / (150,150) | 3.4 s / 5.2 s / 7.1 s |
| Return 150→origin | 7.05 s |
| Worst residual from target (20 waypoints) | **0.145 mm** |
| Worst 50 mm increment error | **0.094 mm** |
| Worst paired-Z spread | **0.020 mm** (0.003 mm typical, incl. at 150 mm depth) |
| X parked position after return | consistently **−0.10 mm** (past the origin) |

Move duration scales with travel, as it must: each stair waypoint retracts
Z fully before traversing X, so the frame covers more ground each step.

### The correction that matters

`ARRIVAL_TOLERANCE_MM` was first justified as "worst residual 0.038 mm,
~13x margin" — measured from **one** manual 50 mm move. Twenty waypoints
across four runs put the worst at **0.145 mm**, so the real margin is
**~3.5x**, not 13x. The tolerance value (0.5 mm) still stands and did not
change; the reasoning behind it was wrong by four times. Corrected in
`cell/pump_gantry_cell.py` and both scenarios. LearnedPatterns #33.

### Wrong turns, in the order they happened

1. **Documented X adapter serial did not exist on this bench.**
   `NTAM63XD` → `NTAMU6TO`. `open_xz` raises on a missing serial, so the
   server would have died at startup. The two Z serials were correct,
   which is exactly what one swapped adapter looks like. #22
2. **`preflight.py` reported the adapters as "not attached"** while
   `lsusb` showed all three. A permission failure (`ftdi_sio` bound +
   root-only `/dev/bus/usb`), not a missing device — it reads FTDI
   through libusb while the pump and balance go through pyserial, and
   only the libusb path was blocked. #23
3. **The gantry reported the position it was *asked* for.** `move_gantry`
   returned the commanded target and `diagnose()` hardcoded
   `stage.ok = True`, so an unpowered gantry answered `200 OK` with
   `x_mm: 50.0`. Found by reading the driver, not from a failure:
   `MKSMotor.move_to` *prints* `[ERROR]` and returns instead of raising,
   and `move_sync` discards the return value. #24
4. **The dry run passed twice, then the first real move was a 422.**
   `accel_pct: 0` against a wrong `ge=1` — and 0 is what both upstream
   reference scripts use. The bound was in the OpenAPI document the
   validator had already parsed; nothing looked at it. Fixed the schema
   **and** taught the validator to read bounds. #25
5. **The bounds checker's own first version flagged every valid field.**
   `(10).__lt__(1.0)` returns `NotImplemented`, which is truthy. Caught
   only by running it against a body known to be good. #25

### Resolved

- **X's homing direction.** Three conventions disagreed
  (`CVMeasure.py` / `bridge.py` / this cell). This cell's
  `home_dir_x=0x00` + `x_coord_invert=true` is correct on this bench —
  X reached 50 mm rather than driving into its limit. `bridge.py` is the
  odd one out and looks untested for absolute X moves.
- **Travel.** 150 mm on both axes is proven on this frame. It is *not*
  the frame's limit, which still nobody has measured.

### Still open

- [ ] **X parks ~0.10 mm past the origin** (negative) on every return,
      very repeatably, then `/v1/status` reads it back at +0.04 mm. Inside
      tolerance and the limit switch is right there, so it is harmless
      today. Worth understanding before anything depends on X = 0 exactly.
- [ ] **The pump is still off cell1.** Restore the `[pump]` table
      (`server/nuc1/cell1.toml.example` shows it) once its USB link is
      trusted; its flapping is a separate fault, chased in its own entry.
- [ ] **Frame travel beyond 150 mm is unmeasured.** The driver's
      `_max_travel_mm = 400` is a software clamp, not a measurement.
- [ ] **cell2 / cell3 are the same shape and still unrun.** They should
      need only their own adapter serials — which, per #22, must be read
      off the bus rather than copied from any doc.
- [x] GitHub issue (CommonClaude §4) — **issue #14** already covered this
      bring-up (opened earlier today, before the runs), so no duplicate was
      filed. Commented with the 4-run verification, the resolved X homing
      direction, the `_check_bounds` follow-up (which supersedes the
      issue's own "the dry run cannot catch this" claim) and the tolerance
      correction, then **closed it** — matching #10's precedent for cell4.
      The remaining bullets above are follow-ups, not part of the bring-up.

## 2026-07-29 — cell1 pump under L1/L2 YAML control (issue #21)

- [x] `scenarios/demo_pump_cycle.yaml`: pump init + 10 aspirate→dispense
      cycles valve 3 → 1 (1 unrolled + asserted leg by leg, 9 via
      `pump/cycle`), final `/v1/status` witness. Header documents the
      M05 gotcha: ports 3/1 are 180° apart = the SAME fluid state, so
      this validates the control path, not a fluid-path change.
- [x] `claude_test/conftest.py`: fake L1 gained `/v1/pump/initialize` +
      `/v1/pump/cycle` (schemas mirrored from `server/schemas.py`, held
      honest by the OpenAPI drift guard), a `/v1/diagnose` responder,
      and stateful valve/plunger answers.
- [x] `claude_test/test_orchestrator.py`: scenario validates, runs to
      completion (call sequence + 1+9=10 asserted), aborts before
      `pump/cycle` on an injected aspirate fault.
- [x] Dry-run against the live cell1: `demo_pump_cycle: ok (19 steps)`.
- [ ] **Hardware run blocked**: the SY-01B CH340 re-enumerates every
      ~10-15 s untouched (LearnedPatterns #35), so `[pump]` stays out of
      `server/nuc1/cell1.toml`. Fix cable/port/power, watch the devnum
      hold still, restore the table (block is in the config header),
      then `python -m orchestrator run scenarios/demo_pump_cycle.yaml
      --step-mode` with a vessel under the tip.

## 2026-07-29 — pump link stabilized; scenario flipped to 1 → 3 (issue #21)

- [x] After the bench's servo-driver power was tidied, the CH340 held one
      devnum (017) across a 60 s untouched watch AND six /v1/status
      valve queries — the ~10-15 s flapping of LearnedPatterns #35 is
      gone. `[pump]` restored in `server/nuc1/cell1.toml`; live
      diagnose: fw 8.33, 24.0 V, ok=true.
- [x] `demo_pump_cycle.yaml` ports swapped per request: source 1,
      dispense 3 (same fluid state either way — M05 gotcha unchanged).
      Dry-run against live cell1: ok (19 steps); pytest 87 passed.
- [x] Hardware run: needs the operator at the console for the
      first-motion gate —
      `.venv/bin/python -m orchestrator run scenarios/demo_pump_cycle.yaml`
      → **completed 2026-07-29**, run `20260729T103557Z-demo_pump_cycle`,
      19/19 steps, ~53 s, link held (devnum 017 throughout). Record:
      `claude_test/smoke_cell1_pump_20260729.md`.

## 2026-07-29 — valve commands corrected to the fluid-moving pair (issue #21)

- [x] The 1 → 3 run moved no liquid (water oscillating in one line) —
      the operator's report, exactly LearnedPatterns #1: commands 180°
      apart share a fluid state. Current plumbing pinned down: reservoir
      on PHYSICAL port 1, tip on PHYSICAL port 3.
- [x] `demo_pump_cycle.yaml` switched to the 90° command pair: aspirate
      **command 1** (syringe↔physical 1, reservoir), dispense
      **command 2** (syringe↔physical 3, tip); volume 100 µL.
      CLAUDE.md's valve paragraph updated with the command↔physical
      mapping and the new plumbing.
- [x] Hardware run `20260729T104717Z-demo_pump_cycle`: 19/19 steps,
      ~1 mL moved, **liquid transfer confirmed by the operator's eye**
      (reservoir drawn down, expelled at the tip). Record updated:
      `claude_test/smoke_cell1_pump_20260729.md`.

## 2026-07-29 — RS485 EMI evidence pack for the isolator purchase (issue #13)

Operator is buying an RS485 isolator for the UPort 1150 and asked for the
bench record compiled as a submittable justification.

- [x] **`docs/RS485_EMI_evidence_20260729.xlsx`** — 7 sheets, generated
      from this repo's own records: summary, the A/B/A switching test,
      the same-bus device comparison, 16 link-quality measurements, all
      29 `runs/` executions, the 11 actions already tried plus the
      remaining ladder, and a source index back to each
      LearnedPatterns entry.
- [x] The run history sheet is **extracted mechanically** from
      `runs/*/meta.json` + `run.jsonl` (state, step counts, failing step,
      HTTP response, duration), so the numbers are the logs, not prose.
      Cause classification comes from the contemporaneous diagnosis in
      LearnedPatterns / ToDo.
- [x] Headline figures: cell4 20 runs, 5 completed / 15 failed (75%);
      **9 failures attributable to the RS485/EMI link** (45% of runs,
      60% of failures). cell1 (no RS485) 9 runs, 9 completed.
- [x] **Deliberately not attributed to EMI**: 4 balance settle timeouts
      (all exactly 30.00 s = `SETTLE_TIMEOUT_S`) and 2 Err16.0 overload
      trips (LP #27) are labelled separate causes. Overstating the EMI
      share would cost the document its credibility with a reviewer.
- [x] The workbook records the adapter-replacement recommendation as a
      **misdiagnosis** (LP #20), so the isolator request reads as the
      outcome of root-causing rather than parts-swapping.
- [ ] **Before submitting**: ladder steps 1-2 (amp PE landed, shield
      terminated one end only, SG run between the ends, 120 Ω once per
      end) are still recorded as *not yet done*. They are free and a
      reviewer will ask. Do the inspection, then update sheet 6's status
      column.
- [ ] Generator script kept in the session scratchpad
      (`build_emi_xlsx.py`), not committed — re-run it to refresh the
      workbook as more runs land. Promote it to `claude_test/` if the
      workbook needs regenerating routinely.

## 2026-07-29 — new solution primed through the pump (issue #21)

- [x] Fresh solution loaded in the reservoir; three consecutive
      demo_pump_cycle runs on the 1 → 2 command pair
      (`20260729T104717Z`, `104844Z`, `105016Z` — all completed) put
      **30 cycles / ~3 mL** through the reservoir→tip line. Operator
      declared the syringe pump successfully primed; cell1 is
      dispense-ready. Recorded in
      `claude_test/smoke_cell1_pump_20260729.md`.

## 2026-07-29 — docs pass and merge: off-by-one, EMI evidence (issue #21)

- [x] `remaining_cycles` = desired total − 1 recorded at the param site,
      in the scenario header, README's scenario tips, and
      LearnedPatterns #37; the orchestrator test now pins the total
      (1 + 29 = 30). Batched-step timeout raised to 600 s (~3x the
      measured ~7 s/cycle × 29).
- [x] `docs/RS485_EMI_evidence_20260729.xlsx` committed — the cell4
      RS485/EMI case (A/B/A switch tests, per-device comparison, run
      ledger, isolator purchase request) compiled from LearnedPatterns
      #15–#26; referenced from README's EMI bench note.
- [x] README status updated: cell1 is now a finished cell (gantry +
      pump verified, primed); scenario tip for the off-by-one added.
- [x] PR #22 merged to main.

## 2026-07-29 — document the init_force code (issue #21 follow-up)

- [x] `init_force` (`Z<force>` homing code) documented where it is set
      and read: syringe-size table (0 full / 1 half / 2 one-third /
      10–40 S-code) with the 125 µL rationale in README's scenario
      tips, `server/nuc1/cell1.toml.example`, and the
      `demo_pump_cycle.yaml` param comment.

## 2026-07-29 20:23 — bench noise re-measured; the pump link has regressed

Operator asked for a live noise check. Read-only throughout: kernel log
plus `/sys/bus/usb/devices/*/devnum`, no serial port opened (no cell
server was running), no motion commanded.

- [x] **The NUC rebooted at 20:13:38**, so all counts below are from a
      single 9.5-minute boot window — worth stating, because a
      bus-wide re-enumeration at boot looks exactly like an EMI event
      in a `--since` query that straddles it.
- [x] Counts this boot (`disabled by hub (EMI?)` / re-enumerations):

      | port | device | disabled | re-enum | last 3 min |
      |---|---|---|---|---|
      | 3-2.3 | pump CH340 | 105 | 110 | 48 (16/min) |
      | 3-2.2 | UPort 1150 (rail) | 20 | 24 | 4 (1.3/min) |
      | 3-7.2 | FTDI Z `A10PUO5W` | 7 | 8 | 0 |
      | 3-2.1 | balance | **0** | 5 (boot) | 0 |
      | 3-7.3 / 3-7.4 | FTDI Z `A10PUO5V` / X | 0 | 1 (boot) | 0 |

- [x] **The EMI fault is live**, not historical: UPort re-enumerated at
      20:22:06, 20:22:26, 20:22:55, 20:23:00. Issue #13 stands.
- [x] **The balance is still the perfect control** — same hub as the
      UPort, zero `disabled by hub`. The sheet-3 argument of the
      evidence workbook reproduces after a reboot.
- [x] `urb -71` only 1 this boot, so the root-port relocation (LP #20)
      continues to hold.
- [x] **Method note, worth keeping**: a 60 s `devnum` watch landed in a
      quiet gap and reported the UPort as stable at devnum 73 — while
      the kernel log showed it flapping minutes either side. On a fault
      this bursty the devnum watch (LP #35/#36) is not sufficient on its
      own; count the kernel events over a window instead, or the watch
      will happily certify a broken link.
- [ ] **Open question blocking interpretation**: whether the servo amp
      was powered during this window is unknown from software. The
      UPort's 1.3/min is well below the recorded 15 per 40 s (≈22/min),
      which is either amp-off (condition A of the A/B/A test) or a
      different load. Ask the operator before adding this window to
      sheet 4 of `docs/RS485_EMI_evidence_20260729.xlsx`.

### The pump's CH340 link has regressed (issue #24, LearnedPatterns #36 undone)

- [x] Opened as **issue #24** — separate from #13, which is the amp
      coupling into its own RS485 pair.
- [ ] LP #36 declared this fixed — devnum 017 held across a 60 s watch,
      ~20 min idle, and a full 53 s motion run. It is now the **worst**
      device on the bench: 110 re-enumerations in 9.5 min, 105
      `disabled by hub`, and 27 × `device descriptor read/64, error -32`
      (enumeration failing outright, not just a dropped session).
- [ ] **Do not start cell1 with `[pump]` in the config** until this is
      chased: any fd dies EIO within seconds, and because `status()`
      queries the valve whenever a pump is configured, the dead pump fd
      takes the gantry's probes down with it (LP #35).
- [ ] Chase order, from LP #35/#36: watch the devnum with nobody holding
      the port, then look at what shares the pump's power and ground
      (that is what fixed it last time), then its own USB cable. Re-run
      the same measurement after any physical change before declaring
      it fixed.

## 2026-07-29 — Verification Gate: nothing enters git before the bench says so

**Issue**: #26 · **Branch**: `docs/verification-gate` · Upstream:
coport-uni/CommonClaude#29 (PR #30, merged as `b7957c5`)

Operator's request: forbid commit / push / PR / merge before the work —
real-hardware work above all — has been verified. The rule belongs
upstream in CommonClaude so every project inherits it, and is restated
here in bench terms.

### Work items
- [x] Register GitHub issue (#26)
- [x] `git checkout -b docs/verification-gate` (from `main`, 2c8bfea)
- [x] Record this ToDo entry
- [x] Upstream `CommonClaude/CLAUDE.md` §5.1 Verification Gate — mandatory
      banner, per-change-type table, 7 rules; §5.2 = the old test-quality
      rules; §4 workflow gains a verification step before the first
      commit; §8 declares the gate not waivable; §12.1 + §15.2 PR
      template demand the real output; README summary
- [x] Upstream committed, pushed, PR #30 opened and **merged to main**
- [x] Bump `external/CommonClaude` pin to `b7957c5`
- [x] `CLAUDE.md` Folder-specific rule 4 — what "verified" means for
      `cell/` / `server/` / `scenarios/` / `external/`, what to do when
      the device is unavailable (leave it in the working tree; never
      self-start motion or heat), docs claims need the same evidence,
      a failed or skipped verification blocks the merge
- [x] `CLAUDE.md` Conventions paragraph names the gate
- [ ] Commit, push, open PR, close #26

### Note on scope
This branch carries only `CLAUDE.md` and the submodule pin. The
in-progress EMI work (`cell/pump_gantry_cell.py`,
`claude_test/test_pump_gantry_cell.py`, the `*_shinyeong.py` probes and
the two smoke notes) stays uncommitted in the working tree — it is
hardware code that has not passed the gate this entry installs.

## 2026-07-29 — EMI-robust pump link, verified under the amp (issue #25)

- [x] Cell-layer link guard for the pump: patient open, reconnect +
      re-issue, settle probes (skip re-issue when the MCU finished the
      interrupted command), error-15 busy-wait, dead-link-stays-503.
      6 new unit tests (29 total in test_pump_gantry_cell.py).
- [x] Hardware verification with the amp ON and the CH340 flapping:
      demo_pump_cycle 19/19 (run 20260729T114000Z, 30 cycles x 100 uL,
      ~250 s) — 65/65 drops absorbed, 55 skipped re-issues, 2 busy
      waits, 0 unhandled 500s. Record:
      claude_test/smoke_cell1_pump_emi_20260729.md.
- [ ] The electrical fix ladder + isolator purchase still stand
      (docs/RS485_EMI_evidence_20260729.xlsx) — the guard is a
      mitigation, not the cure.

## 2026-07-29 — rail home under EMI: operator workaround recorded

- [x] Four consecutive cell4 `home` failures with the amp on were four
      correct aborts (reads healthy throughout; moves straddled the
      periodic link drops — GAP-1 design). Workaround confirmed on the
      bench and recorded (LearnedPatterns #39, README bench note):
      push the carriage near home by hand before the run so the homing
      travel fits between drops. Interim until the RS485 isolator.

## 2026-08-11 — cell6 / cell7: ArmReplayCell (docs/SPEC_ARM_REPLAY_CELL.md)

Two FR5 arms as L1 cells. Operator-assigned addresses: cell6 =
synthesis stage `192.168.0.58`, cell7 = analysis stage `192.168.0.59`.
Replay target chosen by the operator:
`coport-uni/FR5_task3_turn_the_sliver_air_valve_90_degress_counterclockwise_200`
episode 10 (200 episodes, 20 fps, ~723 frames ≈ 36 s).

- [x] Pin `external/FR5ControllerVLA` as a submodule (D4) and record the
      "pinned but not installed" + "own conda env" exceptions in
      `external/SUBMODULES.md`.
- [x] `cell/arm_replay_cell.py`: `ArmReplayCell` + `ArmReplayConfig`,
      `prefetch_episode` / `start_replay` / `await_replay`, two-stage
      `stop()`, SDK session hand-over around the subprocess.
- [x] `Cell` protocol + `_no_arm` stubs in the three existing cells.
- [x] Server: `arm/prefetch` + `arm/replay` routes, schemas,
      `_load_arm_replay`, `--cell arm_replay`, `[arm]` shape inference.
- [x] Make the cell imports in `server/__main__.py` lazy — an arm cell
      has no serial device and must not need `entris_ii` installed.
- [x] `server/nuc2/cell6.toml.example`, `server/nuc1/cell7.toml.example`.
- [x] `claude_test/smoke_arm.py` (T1) and `scenarios/demo_arm_replay.yaml`
      (T4); `arm/` added to the orchestrator's hazard prefixes.
- [x] T0 unit tests green (61 arm + 57 orchestrator = 118), `ruff check`
      + `ruff format --check` clean.
- [x] **Bench, read-only (2026-08-11)**: both controllers reachable;
      cell6 server up on 17064 against the real arm; `health`,
      `diagnose`, 10× `status`, the seven wrong-action 409s, the D6
      prefix 400, the schema 422, the no-env 503 and `stop` (13–33 ms)
      all verified. Console output kept for the PR.
- [x] Two real SDK defects found and fixed — `LearnedPatterns.md` #40
      (joint read via a stream cell6 does not serve; wrapper hard-codes
      error 0) and #41 (`MoveJ`/`StopMotion` spin forever on a latched
      `reconnect_flag`; `POST /v1/stop` hung and wedged shutdown).
- [x] **T1 given a YAML path**: `arm/jog_joint` (ONE joint, RELATIVE,
      capped at 15° / 30% in the cell) + `scenarios/test_arm_jog10.yaml`,
      21 steps, dry run 0 issues. A deliberate narrowing of spec D8,
      which wanted the 10° test kept out of `/v1`: the trade is one
      bounded route for the orchestrator's operator gate and a runlog.
      Asserts the MEASURED increment and the other-axis coupling, never
      an endpoint (LearnedPatterns #33).
- [x] **T1 first attempt ran (operator, 2026-08-11) and FAILED**:
      `arm/jog_joint -> HTTP 500: MoveJ rejected with SDK error 154`.
      Root cause was not the cell: the controller held a latched fault
      (`GetRobotErrorCode -> main=1 sub=1`) with servos down, and it
      accepts reads in that state. Fixed by adding a readiness gate
      (409 naming the cause), `POST /v1/arm/enable` as an explicit
      fault-clearing action that reports `error_before`, and an honest
      `diagnose` (`fault` + `ready`, verified on the arm: `ok=True`,
      `ready=False`, `fault=[1,1]`). LearnedPatterns #42.
- [x] **`sdl` conda env created** (conda-forge, python 3.12 + fastapi
      0.141.1 + uvicorn), so CLAUDE.md's documented
      `python -m server --config …` works on this NUC. The arm cell
      needs no driver packages thanks to the lazy imports.
- [x] **T1 second attempt (operator, 2026-08-11): still 154 — and that
      corrected the diagnosis.** `enable` reported
      `error_before [1,1] → error_after [0,0]`, then the next
      `arm/jog_joint` failed in 0.011 s with 154, and a read right after
      showed `[0,1,1]` again (10/10 polls). ResetAllError only masks the
      condition. Located by comparing the two arms:
      cell6 `GetRobotCurJointsConfig -> [14, 0]` (**error 14**,
      "RobotMotionError" per FR5Controller.py) with 20004 closed, vs
      cell7 `[0, 7]`, error `[0,0]`, 20004 open. #40's "cell6 does not
      serve 20004" was the same fault, not a separate quirk.
      LearnedPatterns #42 corrected.
- [x] **Scenario bug of mine, found by the real T3 run**:
      `assert: "${diag.arm.robot_id} == 'fr5_a'"` cannot work —
      `assert:` interpolates UNQUOTED, so a string becomes a bare name
      and the grammar allows only comparisons plus
      true/false/none/null. `validate` cannot catch it (no values to
      interpolate, so the finished expression is never parsed) —
      LearnedPatterns #25's shape again. Removed, with the reason in the
      file.
- [x] `scenarios/test_arm_jog10_cell7.yaml` + cell7 registered in
      `orchestrator/config.toml`; cell7's server verified up on 17066
      with `ok=True, ready=True, fault=[0,0]`.
- [x] **Third T1 attempt settled it: 154 is NOT the latched fault.**
      `runs/20260811T031205Z-test_arm_jog10` shows `enable` reading
      `[1,1] → [0,0]`, the gate reading `(0,0)`, and MoveJ still
      answering 154. So the code stopped claiming what it cannot know:
      `prepare_arm` now returns `fault_cleared` + an `error_settled`
      re-read instead of `ready: true`. LearnedPatterns #42, second
      correction.
- [x] **The readiness gate did its job on hardware**: it refused
      `arm/replay` with a 409 before spawning any subprocess
      (`runs/20260811T031226Z-demo_arm_replay`), and prefetch in the same
      run returned `{cached: true, frames: 715, fps: 20}`.
- [x] **cell6's fault localised to the motion subsystem** (operator
      reported a joint command-point error on the pendant). Sharp
      pattern: every motion query answers **error 14**
      (`GetRobotCurJointsConfig`, `GetTargetPayload`) while every state
      and kinematics query answers 0 — joint reads, torques, speeds,
      soft limits, and both `GetForwardKin` and `GetInverseKin` on the
      exact rejected target. The commanded point is kinematically valid
      and inside the soft limits; the subsystem refuses *any* target.
- [x] **Found while diagnosing: the two arms have different joint-6 soft
      limits** — cell6 `[-175, +175]`, cell7 `[-360, +360]`, everything
      else identical. A dataset recorded on cell7 can contain a wrist
      angle cell6 refuses mid-trajectory. LearnedPatterns #43.
- [ ] Consider pre-scanning an episode's joint column against
      `GetJointSoftLimitDeg` in the probe, if cross-arm replay is
      wanted. One extra XMLRPC call; the action column is already read.
- [ ] **cell6's CONTROLLER is down, not just faulted**: error 14 on
      motion queries, a fault that re-latches after every refused MoveJ,
      no port 20004 ever, and by the end of the session no port 20003
      either (ConnectionRefused while ICMP still replied). Needs a power
      cycle and the teach pendant. Not a software problem.
- [x] **T1 PASSED ON cell7, 3/3** (operator, run
      `20260811T031924Z-test_arm_jog10_cell7`). Worst increment error
      **0.0013°** against ±0.5° (~380x margin), worst other-axis
      movement 0.0004°, `arm/enable` clean before/after/settled. Report
      committed at `claude_test/smoke_arm_fr5_b_20260811T031924Z.md`.
      This proves the whole motion path on real hardware: the
      `arm/jog_joint` route, the XMLRPC `GetForwardKin` → `MoveJ` path
      that replaced the unusable SDK wrappers (#40/#41), the encoder
      read-back, and the increment-based verdict.
- [x] **`SDK error 154` root-caused and fixed: a hard-coded `tool=0`.**
      `GetForwardKin` answers in the controller's ACTIVE tool frame, so
      the `desc_pos` passed to `MoveJ` alongside the joint target lives
      in that frame. `GetActualTCPNum(1)` → cell6 **1**, cell7 **0**. On
      cell7 the literal happened to match and the point was accepted; on
      cell6 the joint target and the Cartesian pose described points in
      different frames, which the pendant shows as a joint command-point
      error. `_move_j` now reads the frame and raises rather than
      guessing. LearnedPatterns #44 — and note two earlier diagnoses of
      154 (latched fault, controller down) were wrong; both were real
      conditions, neither was the cause.
- [x] **T1 ACCEPTANCE MET — both arms 3/3** (spec §7 T1):
      cell7 `20260811T031924Z-test_arm_jog10_cell7`, worst increment
      error 0.0013°; cell6 `20260811T033622Z-test_arm_jog10`, worst
      0.0010° (best round 0.00005°). Reports committed at
      `claude_test/smoke_arm_fr5_b_20260811T031924Z.md` and
      `claude_test/smoke_arm_fr5_a_20260811T033622Z.md`.
- [ ] DoD items still open: T3 (replay E2E + stop measurement), T4
      (step-mode scenario run), and the `docs/L1_AUDIT.md` entry.
- [ ] T3 replay: blocked behind the same cell6 fault; re-target at cell7
      or wait for cell6. Needs the operator
      at the bench with the hardware e-stop. This is the spec's
      acceptance test; nothing merges without it.
- [x] **lerobot env built (2026-08-11)**: conda's Anaconda ToS gate
      (LearnedPatterns #28) sidestepped by using conda-forge only —
      the ToS is the user's to accept, not mine. Needed a compiler too:
      this NUC has no `gcc`, and `evdev` is a hard Linux dep of lerobot,
      so `c-compiler` (gcc 14.4.0) went into the env from conda-forge.
      `lerobot 0.5.1 + torch 2.10.0`, `lerobot-replay` on PATH. Installed
      non-editable on purpose so the submodule stays clean.
- [x] **`arm/prefetch` verified on the real network**: episode 10 →
      `{cached: true, frames: 715, fps: 20, duration_s: 35.75}` in 22 s.
      Cross-checked against the dataset's own `meta/episodes` parquet
      read straight from HuggingFace: 715 frames — the two agree, so the
      number is not just the cell repeating itself.
- [ ] **T3 replay — NOT RUN**: it is motion, so same gate as T1.
      Note the cell's computed budget for this episode: 715/20 × 1.5 =
      **53.6 s**.
- [x] **Approach cap added after a real measurement**: the arm sat
      **97.2 deg** from episode 10's first frame (joint 6 at −98.1 vs
      −1.0). The spec's step-4 pre-move would have answered a replay
      request with a right-angle wrist swing, so `start_replay` now
      refuses past `MAX_START_APPROACH_DEG` (30°) and names the pose to
      jog to. Same reasoning as LearnedPatterns #39.
- [ ] T4 step-mode run of `demo_arm_replay.yaml` (follows T3).
- [x] **`scenarios/demo_arm_replay_cell7.yaml` written** — T4 re-targeted
      at cell7, since cell6 is blocked on its controller fault (#42). A
      separate file, not a param: `cell:` is resolved against the
      registry before interpolation, same reason `test_arm_jog10_cell7`
      exists. Adds one assert the cell6 file does not have,
      `diag.arm.ready == True`, so a latched fault fails the run at a
      read instead of at the replay launch; clearing it stays manual
      (`POST /v1/arm/enable`), because a scenario that cleared faults on
      its way past them would re-issue the move that caused one.
      `validate` passes (9 steps).
- [x] **T4 on cell7 RAN, and FAILED — correctly** (operator, run
      `20260811T033044Z-demo_arm_replay_cell7`).
      `replay ended 12.68 deg from the episode's last frame`. The arm
      did not move at all: `lerobot-replay` exited 0 after the full
      38 s, the gripper cycled the whole time, and every ServoJ tick
      raised `Fault -502: 'Format string requests 8 items from array,
      but array has only 7 items.'` The cell's encoder check is the only
      thing that caught it. Full write-up: LearnedPatterns #45.
- [ ] **Fix upstream in `external/FR5ControllerVLA`** (its own repo, its
      own ToDo + issue): `fairino_follower.py:437` sends 7 params to
      `ServoJ`; cell7's controller (`v3.9.3.1` / `V3.9.15-QX`) wants 8,
      cell6's (`v3.8.1` / `V3.7.78`) is the one the 7-param form was
      pinned for. Probe the arity once at `connect()` and cache it — a
      blind switch to 8 just moves the breakage to the other arm. Then
      bump the submodule pin here and re-run T4.
- [x] **`claude_test/episode_joint_range.py`** — answers #43's question
      before anything moves: per-joint travel of an episode vs the
      target controller's soft limits, read-only, exit 1 when a joint
      leaves them. Run against **cell6** 2026-08-11: episode 10 of the
      task3 dataset is **within limits**, worst margin +26.46° (joint
      1). So cell6 is a legitimate host for the arity experiment above —
      the #43 hazard does not bite for this episode. Indexed in
      `claude_test/README.md`; `ruff check` + `ruff format --check`
      pass.
- [ ] **T4 on cell7 — still unproven, and blocked on the arm's position
      once the ServoJ arity is fixed.** The
      dataset is a SYNTHESIS-stage recording; on the analysis arm it
      plays the same joint trajectory into a different workcell, so the
      reach has to be walked before the confirmation is given. The arm
      also has to be parked within 30° of episode 10's first frame or
      `arm/replay` refuses (it was 97.2° away when last measured) —
      `arm/jog_joint`, 15° per step, is the way in. Operator at the
      bench with the hardware e-stop.
- [x] GitHub issue registered: **#30** "cell6/cell7: ArmReplayCell — two
      FR5 arms as L1 cells (SPEC_ARM_REPLAY_CELL)", opened 2026-08-11.
      Every item in this section — T1, T3, T4, the approach cap, the
      cell7 scenario — belongs to it; do not open a second one.
- [x] **T1's two per-arm scenarios merged into one** (user request):
      `scenarios/test_arm_jog10.yaml` now drives cell6 then cell7 in a
      single run, 42 steps, `validate` clean. `test_arm_jog10_cell7.yaml`
      deleted. Rationale: the spec's acceptance is "each arm 3/3", so one
      runlog covering both is the artifact that proves it, instead of two
      files someone has to remember to run in pairs. The arms stay
      STRICTLY SEQUENTIAL — never a `parallel` block, since their reach
      overlap is unmeasured (GAP-8). Confirmed there is no way to
      parameterise this: `step.cell` is checked against the registry
      before any interpolation, and the loader has no repeat construct.
      T4's two files stay split on purpose — a replay is episode-specific
      and the arms differ in joint-6 limits and tool frame (#43, #44), so
      pairing them would imply a compatibility nobody has established.
- [x] **`scenarios/test_arm_jog30_par.yaml`** (user request): both arms
      jog joint 1 by ±30° **at the same time**, twice, 27 steps,
      `validate` clean. Written as a SIBLING file, not an edit to
      `test_arm_jog10.yaml`: that file is the T1 acceptance artifact and
      two committed bench reports name the runs it produced, so turning
      it parallel would break that correspondence.
      **This file knowingly breaks GAP-8** (spec §8.4), which forbids
      cell6 and cell7 in one `parallel:` block until their reach overlap
      is measured. It cannot be checked in software: each controller
      reports poses in its OWN base frame (`GetRobotInstallAngle` is
      [0, 135] on both — a mounting ANGLE, not a position), so nothing
      can compute the distance between the two arms. Running the file
      asserts, on the operator's eye alone, that they cannot touch in a
      ±30° joint-1 sweep. The file says so in a box at the top and
      carries a `pause:` before EACH concurrent block, because
      `confirm_first_motion` fires once per run and is spent on the first
      `arm/enable`. Enables and diagnoses stay one-at-a-time; only the
      jogs are concurrent.
- [x] **`MAX_JOG_DEG` raised 15° → 30°** (user request) plus the schema
      bound, after T1 passed 3/3 on both arms at 10° with a worst
      increment error of 0.0013°. Still a real cap — a bound a request
      can lift is not a bound. Joint 1 is the base rotation, so 30° is a
      substantial sweep and the operator gate does the real work.
      Added the tests the cap never had: 30° exactly is accepted, past it
      is `InvalidArgError` with nothing commanded, and an over-speed
      request is **clamped** rather than rejected (the safe answer to "go
      faster than allowed" on a commissioning move is "go at the limit",
      not a 400 that tempts someone to raise the limit).
      Caught by the dry run first: the running servers were still serving
      `±15`, so `validate` failed with `body_mismatch` until they were
      restarted — the dry run doing exactly its job.
- [x] **Parallel ±30° jog VERIFIED on hardware** (operator, run
      `20260811T040822Z-test_arm_jog30_par`): 2/2 rounds, all 8 moves,
      worst increment error **0.0007°** at triple T1's displacement,
      worst other-axis movement 0.0004°. Report at
      `claude_test/smoke_arm_par30_20260811T040822Z.md`. Concurrency is
      proven from the runlog rather than assumed — each pair took the
      *same* 18.8 s instead of summing, and the children finished out of
      submission order. This also exercises the raised 30° cap on real
      hardware. It still does NOT measure reach overlap, so GAP-8 stands.

- [x] **Second arm motion path: run a `.lua` job program on the
      controller** (`POST /v1/arm/program`). replay is untouched and both
      paths coexist; they refuse each other with a 409, because a servo
      session and a job program are two owners of the same axes. The
      controller does the planning here, so the PC leaves the real-time
      loop — and the trade is that the cell never reads the script, so it
      has no expected end pose and cannot claim the arm arrived anywhere.
      `docs/SPEC_ARM_LUA_PROGRAM.md` §6.4 says so and the response schema
      repeats it. Scope is deliberately **execute-only**: `LuaUpload` /
      `LuaDelete` / `LoadDefaultProgConfig` are all out, so nothing here
      writes to the controller's filesystem or arms a boot-time motion.
      Guarded by a bare-name check (no `/`, `\`, `..`) plus a config
      allow-list, the same shape as `allowed_repo_prefixes`.
- [x] **Phase-0 probe VERIFIED on cell6**
      (`claude_test/probe_arm_lua_fr5_a_20260811T042141Z.md`, 7/7
      read-only, no motion). Settled three things that had been assumed:
      raw `GetProgramState()` really is `(error, state)`; `GetLuaList()`
      really is `(error, count, "a;b;c;")` with a trailing `;`; and the
      program is **`Test1.lua` with a capital T** — there is no lowercase
      `test1.lua` on that arm, and `ProgramLoad` takes the name literally.
      It also **disproved** a claim the spec draft had made from reading
      the SDK alone: the `GetProgramState()` wrapper does not raise on
      this controller, because its port-20004 stream is alive. The
      wrapper is still unusable (it reads `robot_state`, a different
      field, and hard-codes success), but for the reason measured, not
      the one guessed. Spec §4.1 carries the correction.
- [x] **`Test1.lua` RUN on cell6 hardware — and it found two real bugs.**
      The first `POST /v1/arm/program` answered `200 completed:true` in
      **2.8 ms** for a program that then ran **23.6 s** and swung joint 1
      through **91.27°**. `ProgramRun` returns on acceptance and the
      state does not reach "running" for 160 ms, so the first poll read
      the pre-start idle as "finished"; separately `GetCurrentLine`
      resets to 0 at the end, so `last_line` was always 0. Fixed with
      `_confirm_started()` (poll until the controller leaves the stopped
      state, 5 s grace vs 160 ms measured, `DeviceFaultError` if it never
      does) and a high-water mark for `last_line`. Both pinned by
      regression tests whose fake now reproduces the lag and the reset.
      Written up as LearnedPatterns #46.
- [x] **`arm/program` VERIFIED on both arms** after the fix
      (`claude_test/bench_arm_program_20260811.md`). cell6 `Test1.lua`
      23.789 s / `last_line` 18; cell7 `Cell7Test1.lua` 25.298 s /
      `last_line` 13; no fault on either, `busy` false afterwards, and
      the HTTP response now arrives when the program ends rather than
      2.8 ms in. Both programs return to their own start pose (within
      0.002–0.004°), which is worth remembering: **`last_line` is the
      only evidence the script ran** — a pose check would pass on an arm
      that never moved. Still open: `POST /v1/stop` has not been timed
      against a running program, so GAP-9 is not disproved for this
      path, and `scenarios/demo_arm_program.yaml` validates (0 issue)
      but has not been run end to end — the operator gate wants a
      console confirmation and auto-answering it would defeat the gate.
- [ ] **`allowed_programs` is read once, at server start.** Adding a
      program to the allow-list needs a restart; leaving the list empty
      permits any `*.lua` the controller holds and needs neither a
      restart nor a config change. That trade — a person in the loop vs.
      scenario-only iteration — is currently resolved toward the person
      on both cells. Revisit if the bench starts iterating on programs
      often enough that the restart is what gets skipped.
- [x] **lerobot replay path REMOVED from L1** (user request), with the
      record written *before* the deletion so the reasoning survives it:
      **LearnedPatterns #47** covers why it went — the PC never left the
      arm's real-time loop, only recorded motions could be expressed, and
      a second conda env plus torch isolation plus HF caching plus a
      prefetch route plus a start-pose guard was a lot of machinery for
      "move the arm" — and, deliberately, **what it was better at**:
      executing a *learned policy* (nothing to pre-load onto a
      controller) and stronger completion evidence (an episode has a last
      recorded frame to check against; a job program has no end pose the
      cell can know). `docs/SPEC_ARM_REPLAY_CELL.md` keeps the design
      under a superseded banner and `external/FR5ControllerVLA` stays
      pinned, so VLA rollouts come back from git rather than from
      scratch.
      Removed: `cell/arm_replay_cell.py` → **`cell/arm_cell.py` /
      `ArmCell`** (1940 → 1254 lines), `LerobotRunner`, `start_replay` /
      `await_replay` / `prefetch_episode` / `_approach_start`,
      `POST /v1/arm/prefetch` and `/v1/arm/replay` with their schemas,
      `demo_arm_replay*.yaml`, `episode_joint_range.py`, the 11 replay
      config keys, and the replay stubs on the other three cells.
      `--cell arm_replay` → `--cell arm`. `from_toml` now ignores unknown
      keys so a bench TOML still carrying the old ones starts instead of
      refusing to.
      `ruff` clean, `pytest claude_test/test_arm_cell.py` 68 passed.
- [x] **Re-verified on both arms AFTER the rename** — a refactor of a
      motion path is not verified by the tests that survived it
      (CLAUDE.md rule 4). Both servers restarted on `cell/arm_cell.py`;
      `arm/prefetch` and `arm/replay` are gone from the OpenAPI and
      `diagnose` no longer carries a `replay` block. cell6 `Test1.lua`
      **23.786 s / line 18**, cell7 `Cell7Test1.lua` **25.293 s / line
      13** — both within ~10 ms of the pre-refactor numbers, so the
      removal changed the surface and not the behaviour. Rejection gates
      re-checked with no motion (case / traversal / extension → 400) and
      `orchestrator validate` ok, 10 steps.

## 2026-08-27 — cell2/cell3 from a TOML config, not a claude_test launcher (issue #32)

- [x] **Why it could not be done before.** `PumpGantryCell.open` opened
      the gantry through `MKSMotor.open_xz(serial_x)`, which names X and
      takes **whichever two FTDI adapters remain** for the Z pair. That
      is right on a bus carrying one cell (cell1) and wrong on NUC2,
      which carries seven adapters across three cells: cell2 started
      that way grabs cell3's or cell5's Z motors, and starting both
      gantries at once is impossible because the second takes motors the
      first already drives. `claude_test/test_gantry_server_shinyeong.py`
      worked around it by naming all three adapters and handing the
      opened cell to `server.app.create_app`.
- [x] `cell/pump_gantry_cell.py`: `Config.motor_serial_z_a` /
      `motor_serial_z_b` (default `None`) + `_open_gantry`. Both set →
      three explicit `MKSMotor.open` calls; either unset → `open_xz`,
      unchanged. Deliberately all-or-nothing: naming one Z and letting
      the other be auto-assigned is the same shared-bus mistake wearing
      a configured look. A named adapter that will not open raises
      `TransportError` naming the serial — pyftdi says only "no device",
      and on a shared bus the likely cause is another cell's server
      holding it, not an unplugged cable — and closes the adapters
      already opened instead of leaking them.
- [x] `server/__main__.py`: `_load` reads `stage.serial_z_a` /
      `stage.serial_z_b`.
- [x] `server/nuc2/cell2.toml.example` / `cell3.toml.example`: the real
      serials from the 2026-07-29 bus census, replacing the
      `TBD-CELL2-X` placeholders. **`[pump]` removed from both** — no
      syringe pump is on either bench, and the synthesis scenario
      asserts `d2.pump.present == False` / `d3.pump.present == False`,
      which a present-but-unopenable pump would break.
- [x] `ruff check` + `ruff format --check` clean; `pytest claude_test`
      **162 passed**. `_load` on both examples yields the three serials,
      `pump_port=None`, ports 17056/17058; `server/nuc1/cell1.toml`
      still parses to `Z_A=None Z_B=None`, so cell1's path is untouched.
      `_open_gantry` dispatch exercised against a mocked `MKSMotor` in
      all four shapes (named / unset / half-named / missing adapter).
- [ ] **NOT VERIFIED ON THE BENCH — CLAUDE.md rule 4.** The gantries are
      on NUC2 and this session runs on NUC1, so nothing here has opened
      a real adapter. Stays in the working tree, uncommitted, until
      cell2 and cell3 have been served from their TOML files on NUC2 and
      moved. What to watch there is exactly what the launcher checks and
      `python -m server` does not: that each server opens its own three
      adapters and leaves the other cell's alone.
- [ ] Decide what happens to `claude_test/test_gantry_server_shinyeong.py`
      once the TOML path is verified. It still does two things the server
      does not — prints the whole bus with each adapter labelled by owner,
      and refuses to serve unless all three motors answer an encoder read
      (LearnedPatterns #24). Folding the encoder check into
      `PumpGantryCell.open` would help every gantry cell, not just NUC2's.

## 2026-08-27 — cell1 pump re-verified on the bench; gravimetric CV deferred

- [x] **The pump is back on cell1 and works.** `1A86:7523` enumerated
      (bus 003 dev 019), `server/nuc1/cell1.toml` still carries its
      `[pump]` table, and cell1's server answers `pump_ok: true`.
      `diagnose`: fw **8.33**, serial **32656**, supply **24.0 V**,
      config `4 way|9600|100K|TSY|high|XLP|AUTO`. This is the first
      bench use since the link was left flapping (see the 2026-07-29
      entries); the MINAS amp was OFF for all of it, and no
      `[pump-link] reopened` appeared in either run.
- [x] `scenarios/test_pump_prime_1cycle.yaml` — new. `demo_pump_cycle`
      with the batched `pump/cycle` step removed. That step's schema is
      `cycles: ge=1`, so the demo's floor is two cycles (1 unrolled + 1
      batched); this file exists for the single-shot case. Every other
      step and assert is the demo's, unchanged.
- [x] **Bench run, 1 cycle @ 125 uL** (`20260827T063233Z-test_pump_prime_1cycle`,
      `--step-mode`): completed, 16/16. Measured per step —
      `initialize` 6.17 s (returns `valve: "4"`), valve move 0.56 s,
      `aspirate` 125 uL 3.27 s, `dispense` to 0 3.12 s. One cycle is
      therefore **~7.5 s**, not the ~7.0 s at 100 uL recorded on
      2026-07-29.
- [x] **Bench run, 20 cycles @ 125 uL** (`20260827T064658Z-demo_pump_cycle`,
      params `volume_uL: 125.0`, `remaining_cycles: 19`): completed,
      19/19. Batched step **155.78 s** for 19 cycles = **8.20 s/cycle**,
      `cycles_done: 19`, `final_valve: "2"`, syringe left empty.
      Total transferred ~2.5 mL. The operator edited those two params
      into `demo_pump_cycle.yaml` rather than passing `--param`.
- [x] 125.0 uL is the **full stroke** of this syringe and the boundary
      of the driver's accepted range (`[0, Config.syringe_uL]`, closed).
      It is accepted and arrives; `init_force: 2` (one-third) is the
      right homing code for the 125 uL barrel's top stop.
- [ ] **Fix the stale comment.** Both scenarios say "A full-stroke
      plunger home is ~24 s at the init speed" above `initialize`'s
      `timeout_s: 60.0`. Measured twice today at **6.2-6.4 s** with
      `init_force: 2`. The 60 s timeout is still right (the driver's own
      settle budget is 30 s); only the prose is wrong. Check whether the
      24 s figure came from a different force code before rewriting it.

## 2026-08-27 — NEXT: gravimetric check that 100 uL really is 100 uL (CV)

Deferred by the user. Everything below was established this session so a
later run does not have to re-derive it.

- [ ] **Goal.** Dispense 100 uL onto the cell4 balance N times and
      compute the CV of the delivered mass. Needs three cells' devices
      at once: cell1's pump AND gantry, cell4's rail AND balance.
- [ ] **BLOCKER — cell4's rail is down.** Measured today:
      `health` → `stage_ok: false`, `driver_versions.linear: null`;
      `diagnose` → `stage: {model: null, version: null, ok: false}`,
      `ok_to_initialize: false`; `status` → `stage_x_mm: null`. The
      **balance is fine** (`G     -   0.0005 g`, SerNo 0047304196), as
      is cell1's gantry (x=0, z=0, `error: null`). Nothing can be
      weighed at a position until the MINAS amp is powered and
      `stage.ok` reads true.
- [ ] **The blocker's fix reintroduces the EMI storm.** Powering the
      MINAS amp is what brings back the LP #20 conducted-noise coupling
      that knocks the pump's CH340 off USB — i.e. enabling the balance
      degrades the very link being measured. `PumpGantryCell` reconnects
      and re-issues, so expect `[pump-link] reopened` lines mid-run and
      do not read them as a failure. Rail workaround unchanged:
      hand-park the carriage near home, split long moves into <=50 mm.
- [ ] **No existing scenario weighs a dispense.** The motion skeleton is
      already written in `scenarios/shinyeong_test/test_synthesis_seq_shinyeong.yaml`
      (rail -> cell1 station -> gantry X -> descend -> `pump/cycle` ->
      retract), but its only dispense assert is
      `${disp.cycles_done} == 1` — a control-path check, not a mass one.
      The balance calls to graft in are in
      `scenarios/demo_weigh_at_position.yaml`: `balance/tare` (POST) and
      `balance/weight` (GET -> `{weight_g, stable}`).
- [ ] **Taught coordinates to reuse** (from the synthesis scenario,
      measured 2026-08-13): `rail_cell1_mm: 470.772`, `c1_x_mm: 260.0`,
      `c1_z_mm: 215.0`, `z_up_mm: 3.0`. **Z is 215, NOT the taught
      223.654** — 223.654 drove the head into the vial: the descent
      stalled at 222.27, the paired Z motors ended 1.40 mm apart, and
      the balance read 29.2 g of head resting on it. A taught Z is only
      valid for the pan loading it was taught with.
- [ ] **Design constraint 1: the CV cannot be computed in the YAML.**
      `_ALLOWED_ASSERT_NODES` (`orchestrator/scenario.py`) has no
      `ast.Call`, so no `abs()`, no `sqrt()` — which is why every
      "within +/- x" in the repo is written as two comparisons.
      Arithmetic (`+ - * / %`) IS allowed, so a per-dispense difference
      (`${w2.weight_g} - ${w1.weight_g}`) can be asserted; mean, SD and
      CV must be computed outside, from `run.jsonl`. There is also no
      loop, so N replicates get unrolled.
- [ ] **Design constraint 2: tare and weigh must share one rail
      position.** `demo_weigh_at_position.yaml` budgets
      `max_drift_g: 0.05` for what carrying the balance does to a
      reading — **50 mg, half of a 100 uL dispense**. So the rail moves
      to the cell1 station ONCE and does not move again until the last
      weight is read.
- [ ] **Proposed shape.** Pre-flight both cells -> `linear/home` ->
      `linear/move(470.772)` -> `gantry/home` -> `gantry/move(x=260)` ->
      `gantry/move(z=215)` -> `balance/tare` -> confirm ~0 -> N x
      [`pump/cycle(cycles=1, volume_uL=100)` + `balance/weight`
      `save_as: w1..wN`] -> `gantry/move(z=3)`. Tare ONCE and read
      cumulative mass; dispense i = `w_i - w_(i-1)`. Assert only a sane
      per-dispense range in the YAML (e.g. 90-110 mg); do the statistics
      afterwards.
- [ ] **Measurement notes.** Balance readability 0.5 mg contributes a CV
      floor of only ~0.14 % at 100 mg (d/sqrt(12)), so it is not the
      limiting term. **Evaporation is** — 10-20 cycles is several
      minutes with the vial open. Use a lid or an evaporation trap, or
      accept a downward drift in the later replicates.
- [ ] **Open decisions.** How many replicates (10 is the ISO 8655
      count); whether the amp can be powered for this bench session.

## 2026-08-27 — branch hygiene before the pump bench work

- [x] The working tree carried **37 uncommitted files** on
      `feat/arm-cell` (arm cell rename + Lua specs + shinyeong's
      cell2/cell3 tests and synthesis scenarios). Created
      `test/cell1-pump-bench` off it and committed them as `efba65f`,
      a restore point — **local only, nothing pushed**; origin still has
      only `main`, and `feat/arm-cell` still sits at `a6dc89f`.
- [x] Checked that `efba65f` does not touch the pump path: its
      `server/routes.py` and `server/schemas.py` hunks are arm-only (no
      pump/aspirate/dispense/valve/cycle lines either side), and its
      `cell/pump_gantry_cell.py` change is the gantry's
      `motor_serial_z_a`/`_z_b` + `_open_gantry` work. So pump commits
      made here can be cherry-picked onto a clean branch off
      `origin/main` without conflict when it is time to push.

## 2026-09-17 — land test/cell1-pump-bench on main (issue #33)

- [x] Working tree at session start: `_shinyeong` synthesis scenarios
      moved by the operator into `scenarios/shinyeong_test/` (with the
      six `test_gantry_*_shinyeong.yaml` already there); two new ones
      (`test_synthesis_noarm_shinyeong.yaml`,
      `test_synthesis_to_analysis_shinyeong.yaml`); 2026-09-13/15 rows
      in `claude_test/taught_positions_shinyeong.md`; `demo_pump2_cycle`
      / `demo_pump3_cycle` `remaining_cycles` retuned to 20 / 21 on the
      bench; new `claude_test/test_cell4_server_shinyeong.py` and the
      2026-09-15 fr5_b Lua probe.
- [x] `pytest claude_test` had one failure: `test_pump_cycle_demo` still
      pinned `1 + remaining_cycles == 30` while `ad91a81` set the demo
      to 20 cycles. Pin moved to 20. 162 passed, ruff clean.
- [x] Indexed the two new `claude_test/` files in `claude_test/README.md`;
      fixed the moved-scenario path in the 2026-08-27 CV notes above.
- [x] Verification for the PR (`## Testing`): pytest + ruff only in this
      session. Bench evidence on the branch: arm replay + jog
      (`claude_test/smoke_arm_*`), cell1 pump 2026-08-27, taught
      positions 2026-09-13/15. **NOT bench-verified**: the Lua program
      path (`arm/program`), the cell4 one-step launcher, and the two new
      synthesis scenarios (dry-run only). Merged on the operator's
      explicit instruction with that status stated in the PR.

## 2026-09-17 — nuc2: sync the Sungwoo checkout to shinyeong (issue #35)

- [x] NUC2 has two checkouts under `~/workspace/InnoCOREServer/`:
      `InnoCORESDL_Sungwoo` (main 5585025, real `external/` submodules)
      and `InnoCORESDL_shinyeong` (main f72da9d, `external` symlinked
      into the Sungwoo one; cell2/cell3 servers run from it since
      2026-09-13). Operator asked for Sungwoo to match shinyeong.
- [x] Backup `backup_Sungwoo_20260917T095406.tar.gz`, then
      `git merge --ff-only` 5585025 -> f72da9d and `rsync -a` (no
      delete) of the untracked scripts, logs, bench notes and
      `server/nuc1/*.toml`. Re-run dry-run: no remaining diff. Servers
      left running.
- [x] Kept Sungwoo's NUC2 `orchestrator/config.toml` (shinyeong's is a
      NUC1 config) — copied beside it as `config.toml.shinyeong`.
- [ ] `git submodule update` in the Sungwoo checkout once the cell2/cell3
      servers are stopped: three pins (CommonClaude, LinearMotorController,
      PrecisionScaleController) differ from the checked-out drivers.
- [ ] Both NUC2 checkouts are still behind `origin/main` (86425c8).
- [x] README: added "Repository state (2026-09-17)" and, per the operator's
      note, an HTTP section ordered as: start the cell servers a YAML
      names (ssh + systemctl, the non-HTTP step) -> read each server's
      state -> run the YAML remotely -> read the run's state. Also (what landed since
      2026-07, with evidence pointers and the NOT-verified items called
      out) and "Controlling the system over HTTP" (curl for health /
      validate / run / confirm-by-resume / pause / abort, direct cell
      commands, a browser fetch sketch behind a reverse proxy because
      neither server sends CORS, and an httpx snippet). Route bodies
      checked against `server/schemas.py` and `orchestrator/routes.py`;
      `/v1/health`, `/v1/cells`, `/v1/scenarios/validate` exercised
      against a hardware-free orchestrator on :17199 (cell4 registered
      but down -> `reachable: false`, `cell_unreachable` issue).

## 2026-09-21 — shinyeong bench backup: repair the CAN id scan tool, index the cell3 tools (issue #37)

Proposed from the `sosadTT` fork as pull requests; nothing is pushed to
`coport-uni/InnoCORESDL_Sungwoo` directly. Work happens in a separate
clone (`InnoCORESDL_pr_sosadTT`) so the bench checkout — which the
cell1/cell4/cell6/cell7 servers run from — keeps its branch, its files
and its git identity. No hardware is touched by any step here.

PR-A `fix/can-id-scan-duplicate`
- [x] `claude_test/test_can_id_scan_shinyeong.py` on `main` is 313 lines
      with two shebangs, and it does not run at all: `from __future__
      import annotations` appears at line 55 and again at line 202, and
      a `__future__` import is only legal at the top of a file, so the
      whole module fails to compile.

          $ python claude_test/test_can_id_scan_shinyeong.py --help
          SyntaxError: from __future__ imports must occur at the
          beginning of the file          (exit 1)

      `ast.parse` accepts it — the `__future__` rule is enforced when
      compiling to bytecode, not while building the tree — which is why
      a syntax check alone does not catch it. `ruff check` does: 9
      errors, F811 redefinitions among them.
- [x] History of the file: 143 lines at `7e7fe66`, 169 at `b685748`,
      313 at `57de7af` (fix_merge). The merge left the corrected
      169-line version in place and appended the old 143-line one after
      it (169 + 1 blank + 143 = 313). The appended copy carries the
      verdict "the id hypothesis is EXCLUDED. Look at the CAN wiring",
      which was measured wrong on 2026-09-02 and was replaced by
      "INCONCLUSIVE" in the 169-line version.
- [x] Drop the appended copy, keeping lines 1-169 unchanged (checked
      byte-identical to the copy NUC2 has been running, which is how the
      bench has had a working tool all along).
- [x] Verify: `ruff check` 9 errors -> clean; `ruff format --check`
      clean; `py_compile` exit 1 -> exit 0; one shebang; 169 lines;
      0 x "EXCLUDED", 1 x "INCONCLUSIVE"; file mode unchanged (664).
      `--help` needs the `external/` driver (`mks_motor`, `ftd2xx`),
      which this clone does not check out, so it was run on NUC2, whose
      copy has the same sha256 (ee16a2d5...): exit 0 with the usage
      text; the 313-line file there exits 1 with the SyntaxError.
      `--help` returns from `parse_args` (line 131) before the first
      hardware call (line 139), so no device was touched.

PR-C `docs/shinyeong-bench-notes`
- [ ] Index the four cell3 tools missing from `claude_test/README.md`:
      `test_cell3_z_sync`, `test_cell3_home_switch`,
      `test_cell3_switch_height`, `test_cell3_zb_only`.
- [ ] Add LearnedPatterns entries (#48 on) for the September findings
      not yet recorded, each checked against #1-#47 first so nothing is
      duplicated.
- [ ] Check every figure against a runlog, a server log or
      `taught_positions_shinyeong.md`, and name the source in the PR. A
      claim that cannot be traced is left out or marked "not verified".
- [ ] Keep the PR under 400 lines; split README / LearnedPatterns if not.

Out of scope, recorded so it is not lost: the three submodule pins
(CommonClaude b7957c5, LinearMotorController 0e78c42,
PrecisionScaleController 622a688) are ahead of what `main` records and
stay uncommitted in the bench checkout. All three commits are on their
remotes, so nothing can be lost, but a fresh clone gets the old drivers
and cell4 dies at startup on `scale.set_ambient`.

## 2026-09-30 — cell5: a fan on a second Tapo plug (new `fan` action set)

Operator request: add the fan's smart plug to cell5. The plug is
`plug2`, found at 192.168.0.77 — `ip neigh` on nuc1 shows that address
as `18:69:45:71:02:7c`, the MAC `device_list.md` lists for `plug2`
(tapo p110m) under its stale 192.168.1.79. So the config names the bare
IP and the cell synthesises the entry, as it does for the lamp
(see LP #29); nothing changes inside `external/`.

- [x] `cell/pump_z_thermal_cell.py`: `fan_target` in the config (None =
      no fan, `[fan]` table optional), `read_fan` / `set_fan`, a `fan`
      block in `diagnose()`, `fan_on` in `status()`. The lamp's plug
      helpers become shared by both plugs rather than copied.
- [x] `cell/cell_protocol.py` + the 409 stubs in the other three cells.
- [x] `server/`: `FanRequest` / `FanResponse`, `GET /v1/fan/state`,
      `POST /v1/fan/switch`, `[fan]` in `_load_pump_z_thermal` and in
      the shape inference, the OpenAPI tag.
- [x] `stop()` and the operator gate (`fan/` in the hazard prefixes):
      both are the operator's call — asked before coding.
      Answers: `stop()` switches the fan OFF with everything else;
      `fan/` is NOT a hazard prefix (no first-motion gate).
- [x] `server/nuc2/cell5.toml.example`: `[fan] target = "192.168.0.77"`.
- [x] `claude_test/`: fake L1 + orchestrator tests, the arm cell's 409
      list, a `fan` suite in `smoke_l1.py`, `preflight.py`.
      Plus `test_pump_z_thermal_cell.py` (14 unit tests over fakes).
      The `smoke_l1.py` fan suite is only DEFINED — the operator
      said not to run the smoke test this session, and it was not.
- [x] `scenarios/demo_cell5_fan_blink.yaml` for the bench run.
- [x] Docs: README, CLAUDE.md, ADDING_A_CELL.md action-set table.
- [ ] `pytest claude_test` + `ruff check`.
- [ ] Bench verification on NUC2 with the operator (the fan visibly
      starts and stops; `fan/state` agrees). cell5 is not registered in
      the orchestrator and its Z motor is unpowered, so this waits on
      the bench. **Nothing is committed before that run** (rule 4).

## 2026-10-12 — cell5 fan: serve the fan routes from the NUC2 test server

Follow-up to #39. `demo_cell5_fan_blink.yaml` failed dry-run
(`unknown_action fan/state`): the cell5 server on NUC2 ran from the
`InnoCORESDL_shinyeong` checkout (f72da9d, no fan code) via
`claude_test/test_cell5_server_shinyeong.py`, which also never opened
the Tapo plugs (`plug=None`).

- [x] `test_cell5_server_shinyeong.py`: read `[lamp]`/`[fan]` from
      cell5.toml and open `SmartPlugController.from_files()` as
      `PumpZThermalCell.open()` does (fallback `plug=None` → 409).
      ruff passes.
- [x] Stage on NUC2 `InnoCORESDL_Sungwoo` (same HEAD as local):
      `cell/pump_z_thermal_cell.py`, `cell/cell_protocol.py`,
      `server/{routes,schemas,app}.py`, the test server, and a new
      `server/nuc2/cell5.toml` (pump/zstage from the shinyeong
      checkout; lamp = plug1, fan = plug2 by IP, never "all").
      Checksums match; config parses; app builds.
- [ ] Operator restarts the cell5 server from `InnoCORESDL_Sungwoo`
      (stop the shinyeong-checkout process first — one owner per port).
- [ ] `/v1/fan/state` 200, `orchestrator validate` clean.
- [ ] Bench run of `demo_cell5_fan_blink.yaml` with the operator
      watching the IR lamp (lamp lights ⇒ targets swapped ⇒ abort).
- [x] `claude_test/README.md` row for `test_cell5_server_shinyeong.py`
      (issue #40).
- [x] Restarted cell5 on NUC2 from `InnoCORESDL_Sungwoo` (operator's
      go, PID 493522): `fan/state` 200 (plug2), `lamp/state` 200
      (plug1), `orchestrator validate` ok (10 steps).
- [x] The IKA RCT digital **is** attached today (`/dev/ttyACM0`, reads
      "RCT digital", plate 19 °C, heater off) — switched to the full
      `python -m server` (operator's go, PID 494108) with
      `[hotplate] max_celsius = 60.0` in cell5.toml: `hotplate/state`,
      `fan/state`, `lamp/state` all 200, diagnose pump/stage ok,
      `orchestrator validate` ok (10 steps).
- [x] Bench run of `demo_cell5_fan_blink.yaml` by the operator: three
      runs `completed` (runlogs `20261012T115241Z`, `115837Z`,
      `115853Z`), operator confirmed the fan blinked, `fan/state` and
      `lamp/state` both off afterwards. Issue #40 closed.
- [x] LearnedPatterns #48 (which checkout the server runs from; a
      `[fan]` table needs an explicit `[lamp]` target).
- [x] **No commit / PR** — the operator's decision (2026-10-12); the
      change stays in the working tree. Issue #40 closed.

## 2026-10-13 — cell5 hotplate routes 500 after the IKA's USB link re-enumerates

Diagnosis only (no device touched, no restart), issue #41.

- [x] Found the cause on NUC2: kernel logged a full USB disconnect of
      the IKA (0483:5740, port 3-4.1) at 10-12 23:04:33 (→ `ttyACM1`)
      and 10-13 10:03:38 (→ `ttyACM0`). The server started 10-12 23:58
      (PID 506729) still holds `/dev/ttyACM1 (deleted)`; every hotplate
      read fails in `rct_digital._flush_input` with
      `termios.error (5, Input/output error)`; `_hotplate_call` maps
      only `RctError`, so `hotplate/state` and `status` answer 500 (5×).
- [x] Code fix (`cell/pump_z_thermal_cell.py`): `_hotplate_call` catches
      `OSError` + `termios.error` (not an OSError subclass), closes the
      dead handle, reopens once via `[hotplate] port` / `find_rct_port()`
      and retries; no RCT, failed open, or a second failure →
      `TransportError`; every reopen logs a stderr line with the last
      commanded heater/stirrer state. 5 unit tests
      (`test_pump_z_thermal_cell.py`, `DeadHotplate`); 147 tests pass,
      ruff clean. Copied to NUC2 `_Sungwoo` (md5 verified).
- [x] Restarted cell5 on NUC2 (operator's go): PID 527753 holds
      `/dev/ttyACM0` + `/dev/ttyUSB1`; `hotplate/state` and `status`
      answer 200 again.
- [ ] The reconnect path itself is verified only by unit tests — the
      bench proof is the next USB drop: look for `hotplate link lost …
      reopened on` in `claude_test/server_cell5.log` instead of a 500.
- [ ] Operator: find what happened at the bench at 10-12 23:04 and
      10-13 10:03 (power cycle, cable/hub, EMI) — the drop is physical.
- [ ] No commit / PR (operator's standing decision this week).

## 2026-10-13 — how cell2/cell3 are launched on NUC2 vs `python -m server` (issue #42)

Investigation only, no file under `cell/` / `server/` / `claude_test/`
changed, no device touched. NUC2 inspected over ssh (read-only).

- [x] Both paths end in the same `server.app.create_app` +
      `PumpGantryCell`; routes, schemas, error mapping are identical.
      The launcher differs only in how the cell is opened: all three
      FTDI serials hard-coded in `WIRING`, bus census printed with each
      adapter's owner, refusal unless all three motors answer an
      encoder read (LearnedPatterns #24), pump opened by by-path and
      refused unless its `?202` serial is the recorded 50487 / 30308,
      motors opened before the pump. `python -m server` does none of
      these; the TOML path can name both Z serials since 2026-08-27
      (issue #32) but is still unverified on the bench, and the example
      TOMLs carry no `[pump]` table.
- [x] NUC2 state today: cell2 (PID 192343) and cell3 (PID 187461) have
      been served by the launcher for ~12 days; cell5 (PID 527753) by
      `python -m server`. No `server/nuc2/cell2.toml` / `cell3.toml`
      exist — only the `.example` files.
- [x] The launcher at HEAD (`57de7af fix_merge`) does not compile:
      `_open_pump` defined twice (lines 315-316), duplicated docstring,
      two consecutive `pump = _open_pump(...)` calls. Same on NUC1 and
      NUC2. The running processes hold the pre-merge code in memory, so
      a restart of either gantry server fails on both paths. Issue #42.
- [ ] Choose: strip the merge duplicates from the launcher (restores
      the known-good path), or create the two TOMLs and bench-verify
      #32 on NUC2 — do it BEFORE stopping either running process.

## 2026-10-14 — resolve the add/add conflict on two cell5 shinyeong tools, GitHub version wins (issue #45)

The in-progress merge of `origin/main` (570edd8, PR #44) into the bench
checkout (`1f530fb backup`) left `claude_test/test_cell5_dispense_seq_shinyeong.py`
and `claude_test/test_cell5_z_shinyeong.py` in `AA` state. Operator
decision: take the GitHub version of both. No hardware touched; nothing
under `cell/` / `server/` changed.

- [x] `git checkout --theirs` + `git add` on both files.
- [x] Staged content byte-identical to `origin/main`
      (`git diff origin/main --` on the two paths shows no change).
- [x] `ruff check` clean, `ruff format --check` clean on both files.
- [x] `git commit` to finish the merge — done by the operator while
      this entry was being written: `15bfd00 Merge branch 'main'`
      (parents 1f530fb + 570edd8); both files in it are identical to
      `origin/main`. This ToDo entry itself is staged, not committed.

## 2026-10-14 — analysis_1014: soak hold, heater-off + drying hold (issue #47)

Operator-requested edits to `scenarios/shinyeong_test/analysis_1014.yaml`.
No code under `cell/` / `server/` changed; the file is still untracked.

- [x] `cell5_soak`: 300 s `wait_s` between `verify_cell5_home` and
      `arm7_zensor_wash` (param `c5_soak_s`).
- [x] `cell5_heater_off_dry`: `hotplate/heater enabled=false` right after
      `cell5_fan_on`, retried x2, asserted on `heating == False`. The
      closing `cell5_heater_off` stays as the retried safety net.
- [x] `cell5_dry`: 300 s `wait_s` with the fan on, between the heater-off
      and `arm7_init_head` (param `c5_dry_s`).
- [x] `python -m orchestrator validate` passes (44 steps).
- [ ] Bench-verify with one gated run, operator present (rule 4); then
      commit the scenario + this entry.
- [x] 2026-10-14 later: both holds cut to 60 s (`c5_soak_s`, `c5_dry_s`
      were 300) at the operator's request; files now live under
      `scenarios/production/`. Validate passes (44 steps).
- [x] 2026-10-14 later: the same four steps + two params mirrored into
      `scenarios/production/1cycle_1014.yaml` (now 108 top-level steps,
      was 104). Comment-stripped step bodies of 1cycle and
      init+synthesis+analysis differ only by the per-stage re-checks;
      params identical. Validate passes.
- [x] 2026-10-14 later: IR lamp (plug 1, `lamp/switch`) on before the
      `cell5_soak` hold and off (retried x2) after it, asserted on
      `is_on`, in both `analysis_1014.yaml` (48 steps) and
      `1cycle_1014.yaml` (112 top-level steps). Validate passes.
- [x] 2026-10-14 later: fan block regrouped at the operator's request —
      `cell5_fan_on` → `cell5_heater_off_dry` → `cell5_dry` (60 s) →
      `cell5_fan_off` (retry x2, asserted `is_on == False`) →
      `arm7_init_head`. The late `cell5_fan_off` after the shutdown
      block and its `verify_fan_heater_off` are removed; the closing
      `cell5_heater_off` safety net stays. Both files; validate passes
      (analysis 48, 1cycle 112).

## 2026-10-15 — cell2 gantry/home intermittent timeout: Z_A never sees its home switch (issue #48)

Diagnosis only; no hardware commanded. Evidence from the orchestrator
runlogs (`runs/`) and the cell2 server log on NUC2.

- [x] Runlogs: four 180 s timeouts on cell2 `gantry/home`; `z_a_mm`
      steps -7875 → -15510 → -23144 across them, `z_b_mm` stays 0.
- [x] NUC2 log: 8 of 83 Z homes end in `Motor not responding` after the
      driver's 250 s wait; both motors answered `Running` first.
- [x] Arithmetic: 7634 mm per failure = 180 rpm × 10 mm/turn × ~254 s —
      the Z_A shaft (NTAFT1KQ) really turned, switch never tripped.
- [x] LearnedPatterns #49, issue #48.
- [ ] Operator: inspect cell2 Z_A home switch / cable (IN_1) and the Z_A
      screw coupling; home from Z ≈ 3 mm while watching.
- [ ] Decide whether driver `home()` should raise on `_wait()` timeout
      (upstream ESP32S3BOX3MotorController change, then bump the pin).

## 2026-10-15 — restart all seven cell servers (operator's request); NUC2 blocked on a wedged USB2CAN adapter (issue #49)

- [x] Pre-check: all cells idle, no active orchestrator run, server
      startup commands no motion or power (only USB node prep +
      encoder reads).
- [x] NUC1: cell4, cell1, cell6, cell7 SIGINT → relaunched with their
      original commands (logs in this session's scratchpad), all
      `/v1/health` 200, positions unchanged.
- [x] NUC2: cell3, cell2, cell5 stopped; relaunch fails in
      `Ftdi.list_devices()` because adapter NTA4FH8Q (cell3 Z_A, bus 003
      dev 056, port 3-7.2.1) answers every descriptor read with
      `Pipe error` — the same fault that aborted cell3's last descend.
- [ ] Reset or replug NTA4FH8Q on NUC2 (ioctl USBDEVFS_RESET was
      prepared; remote write denied by policy → operator's call), then
      relaunch cell3/cell2/cell5 with `restart_cells.sh`.
- [ ] cell3 is racked 3.75 mm with the head down (Z_A 222.98 / Z_B
      219.23 at X 243): inspect before any motion.
- [x] 2026-10-15 later: reset approved; the adapter had already left the
      bus (sysfs 3-7.2.1 gone, hub present) and did not return in 60 s.
      cell2 and cell5 relaunched and healthy (6 of 7 servers up).
- [ ] Replug NTA4FH8Q at hub port 3-7.2.1 on NUC2, then launch cell3
      with `restart_cells.sh` (cell3 only).
- [x] 2026-10-15 later: after the reconnect the kernel sees a device on
      3-7.2 port 1 but it fails enumeration (descriptor read error -32,
      not accepting address -71, "unable to enumerate"). Adapter or its
      cable is faulty at the USB level; cell2 restarted once more after
      the reseat re-enumerated its adapters (diagnose OK).
- [ ] Try NTA4FH8Q on another port/cable; if dead, fit a spare USB2CAN
      and update `serial_z_a` (launcher + cell3.toml), then launch cell3.
- [x] 2026-10-15 15:57: operator rebooted NUC2. Same enumeration failure
      on 3-7.2 port 1 (error -71) on a fresh kernel → adapter/cable
      fault. cell2 and cell5 relaunched after the reboot, diagnose OK.

## 2026-11-04 — 1cycle without cell2; bring cell5 and cell3 back online

- [x] `scenarios/production/1cycle_1014_no_cell2.yaml`: 1cycle_1014 with
      every cell2 step/param/assert term removed (96 top-level steps,
      was 112; rail goes cell1 → cell3 directly; 4 mL into the vial).
      YAML/schema validate OK.
- [x] NUC2 had been rebooted 14:24 with no servers up. cell3's Z_A
      adapter NTA4FH8Q enumerates again (issue #49); cell2's three
      adapters are absent from the bus. cell5 (pid 2912) and cell3
      (pid 2987) launched, diagnose OK. cell3 encoders read 0/0/0 after
      the power cycle — NOT proof the head is up; look before homing.
- [ ] Bench-verify 1cycle_1014_no_cell2 with the operator; commit after.
- [x] 2026-11-04: `scenarios/production/init_1014_no_cell2.yaml` — init_1014
      minus diag_cell2 / init_home_cell2 / their asserts and the three
      cell2 params; pairs with 1cycle_1014_no_cell2. Validate OK.
- [x] 2026-11-04: first no-cell2 runs failed at cell6 — Task1_original.lua
      exited at line 12 (9.2 s), then faulted main=1 sub=21 at line 14.
      Diagnosed as controller/arm-side (post-power-cycle, gripper step),
      not the cell server; arm parked mid-path. Issue #50 (see number
      printed above). Operator to read the pendant fault and re-home the
      arm before any retry.
- [x] 2026-11-04: restarted cell4 (:17060) at operator request. The
      balance had re-enumerated at 16:42 (ttyACM0 -> ttyACM1) and the
      server kept the stale fd, so `/v1/diagnose` returned 500 with
      `termios.error: (5, 'Input/output error')` (LearnedPatterns #21,
      same mechanism as the rail). After restart diagnose is 200,
      balance + stage ok. Issue #51; no code change.
- [ ] 2026-11-05: operator asked to run init_1014 then 1cycle_1014. Blocked:
      cell2 server refuses to serve because Z_B (NTA0X8KN) does not answer
      setup/encoder read after the 01:34 adapter replug (adapter opens;
      motor side silent). Five relaunch attempts (last at 01:47 after the
      operator reconnected twice); read-only census also says NO REPLY.
      Sixth launch ~01:58 same; CAN id sweep 1..16 on NTA0X8KN: no answer
      (inconclusive by design). ~02:02 seventh launch refused: Z_A adapter
      NTAFT1KQ off the bus since 01:57:23 (never re-enumerated).
      09:30 eighth and 09:33 ninth launch, all adapters back: Z_B still silent.
      Operator was reseating the Z_A adapter,
      not Z_B's. Issue #52. Side effect: census probed cell3's adapter under the
      running server -> cell3 diagnose 500; cell3 restarted, healthy.
      Other six cells + orchestrator (:17100) are up. Runs not started.
- [x] 2026-11-05: restarted cell3 (NUC2 :17058) after my census probe
      opened its Z_B adapter under the running server and left diagnose
      at 500. Relaunched: all axes setup OK, diagnose 200. Issue #53,
      LearnedPatterns #51. Follow-up: argparse/--serial for the census.
- [x] 2026-11-05 09:41: cell2 back after the operator fixed internal Z_B
      wiring (all axes setup OK, diagnose 200); issue #52 closed. cell3's Z_B
      adapter dropped during that work -> cell3 restarted again (#53); its
      status now reports Z_A 2.98 / Z_B 0.00 mm (desync > 0.5 mm limit).
      Operator to check cell3 gantry level by eye before init. init_1014 and
      1cycle_1014 validate ok; runs handed to the operator terminal.
- [ ] 2026-11-05: init_1014 failed at verify_all_gantries_up because cell1's
      head was left down (Z 223 mm) by the aborted 1cycle run (abort during
      cell1_dispense, before cell1_retract; cell1 stop timed out, GAP-9).
      Operator to home cell1 and rerun init. Issue #54.
- [ ] 2026-11-05: init_1014 / init_1014_no_cell2 — moved verify_all_gantries_up
      after the homing block, reading new post_home_diag_cell* diagnose steps
      (p1/p2/p3) instead of the start-of-run d1/d2/d3 (issue #54). Validates
      (32 / 28 steps). Then extended to all gantries (check after cell5 home
      too, h5 term) and to 1cycle_1014 / 1cycle_1014_no_cell2 (115 / 98
      steps). All validate; awaiting bench run.
- [x] 2026-11-05: restarted cell4 again at operator request. Balance
      re-enumerated at 10:13 (ttyACM1 -> ttyACM0), same stale-fd 500 as
      2026-11-04. Diagnose 200 after restart. Issue #55 (root cause
      tracked on #51).
- [x] 2026-11-16: push blocked by a half-finished merge with origin/main.
      Cause: PR #46 renamed the 1014 stage files inside
      scenarios/shinyeong_test/ while local backup commits moved the same
      files to scenarios/production/ (rename/rename). Resolved to the local
      tree (remote copies were older versions; synthesis_1014 + README
      identical). Merge 4dd8988 == b908edd tree; pushed. Issue #56.
      Scenarios themselves still not bench-verified.
- [ ] 2026-11-16: device timeout -> 7 min. cell6/cell7 max_program_s
      300 -> 420 (live tomls + examples); production scenarios arm/program
      timeout_s 360 -> 480 (kept above L1 so the cell's ProgramStop fires
      first), pump/cycle 360 -> 420. All production scenarios validate.
      Pending: restart cell6/cell7 servers (running since Nov 04 with
      300 s) and a bench run of a >5 min program. Issue #57.
- [ ] 2026-11-16: new scenarios/production/1cycle_1116.yaml (copy of
      1cycle_1014). Synthesis dispenses 3 / 2 / 1 mL at cell1/2/3
      (c1/c2/c3_dispense_cycles 30/20/10). Between zensor.lua and the cell5
      dispense: hotplate/state check (heating, target_c) and a 300 s
      pre-heat with the lamp off (c5_preheat_s). Post-dispense lamp soak
      c5_soak_s 60 -> 300 s. Validates (118 steps); awaiting bench run
      (--step-mode first). Issue #58.
- [x] 2026-11-16 19:33: restarted cell6 (:17064) and cell7 (:17066) so
      max_program_s = 420 takes effect (no active run). Both health 200,
      diagnose arm ok/ready, fault [0,0]. Issue #57; bench run of a >5 min
      program still pending.
- [x] 2026-11-16: track live bench tomls in git (user request). Removed
      server/*.toml, server/*/*.toml, orchestrator/config.toml from
      .gitignore; added NUC1's cell1/cell4/cell7/cell6 tomls +
      orchestrator/config.toml after a full read (no credentials; Tapo
      login stays in secure.env). Docs + in-file comments updated.
      NUC2's cell2/3/5.toml still to add from NUC2. Issue #59.
- [x] 2026-11-17: restarted cell4 (:17060, launcher
      claude_test/test_cell4_server_shinyeong.py; PID 63887 -> 651419).
      The old process was stuck on termios.error EIO on the rail port, so
      run one_cycle_1014 failed with diagnose HTTP 500. No active run at the
      time. After restart, diagnose shows balance + stage ok and
      ok_to_initialize true. Issue #60.
- [ ] cell4: reopen the rail serial port after an I/O error (no manual
      restart) and surface the link fault in /v1/status. Issue #60.
- [x] 2026-11-17: restarted cell4 again at the user's request (PID
      651419 -> 654074). No active run (the last two runs were aborted);
      the rail was idle at 977.27 mm. After restart, diagnose shows balance
      + stage ok and ok_to_initialize true. Issue #60.
- [ ] 2026-11-17: L1Server.sh (repo root): one start line per cell with a
      comment, `./L1Server.sh <cell>`, logs to logs/ (gitignored),
      duplicate-config guard. bash -n ok; the guard refused the running
      cell1/4/6/7. Fresh start and NUC2 lines not yet run. Issue #61.
- [x] 2026-11-17: cell4 linear rail zero shifted (analysis stage). The
      rail counts from the amp's power-on origin, and every rail_*_mm
      assumes 0 = the mechanical stop (taught 2026-09-30). Today's runs
      land within ±2 mm, so the origin itself has likely moved. Fix A:
      power the amp on with the carriage at the stop. Fix B: offset the
      rail_*_mm values. Waiting on operator input + bench verification.
      Issue #62.
- [x] 2026-11-17: correction to the entry above. The shifted zero is the
      cell5 analysis ball-screw Z, not the cell4 rail. The operator wants no
      code change. Moved cell5 Z to c5_z_dispense_mm 421.0 (HTTP 200,
      8.7 s) so the operator can line the hardware up to it. Issue #62.
- [x] 2026-11-17: one test dispense on cell5 at Z 421.0 (50 uL, port
      1 -> 2, HTTP 200, 3.8 s, cycles_done 1, plunger 0). Issue #62.
- [x] 2026-11-17: no liquid came out of the single cell5 dispense, so ran
      5 cycles (50 uL, 1 -> 2, HTTP 200, 23.0 s). Operator to confirm flow.
      Issue #62.
- [x] 2026-11-17: the no-flow was likely the missing intake vial. Placed
      one and reran 5 cycles (HTTP 200, 23.0 s). Operator to confirm flow.
      Issue #62.
- [x] 2026-11-17: 4 mL prime on cell5 (32 x 125 uL, port 1 -> 2) to
      clear air in the dispense line. The operator interrupted the client
      request partway; the server kept cycling under its lock (/v1/status
      timed out at 09:09 UTC). /v1/stop was NOT sent: it waits on the same
      lock and would also switch off the hotplate. Outcome (cycles done,
      volume) unconfirmed; waiting on the operator. Issue #62.
- [x] 2026-11-17: follow-up to the 4 mL prime. The server finished on its
      own; /v1/status answers again (busy false, plunger 0, valve 2,
      Z 421.0). The client was cut off, so the cycle count is not on
      record. Hotplate read 122 C against a 100 C target. Issue #62.
- [x] 2026-11-17: cell5 Z homed (zstage/home, HTTP 200, 16.2 s). Ran the
      reduced-volume full cycle scenarios/production/1109_2ml_1cycle.yaml
      (12 uL x 1 per cell1/2/3) through the orchestrator API: validate ok,
      run 20261117T091103Z-one_cycle_2ml_1109 submitted. Outcome pending.
      Issue #62.
- [x] 2026-11-17: the operator confirmed the first-motion gate
      (init_home_cell1). Resumed run 20261117T091103Z-one_cycle_2ml_1109
      after 13 pre-flight steps with no errors; motion is now running.
      Outcome pending. Issue #62.
- [x] 2026-11-17: run 20261117T091103Z-one_cycle_2ml_1109 completed
      (118 steps, 09:11-09:22 UTC, no error). cell1/2/3 and cell5 each
      returned cycles_done 1. cell5 Z went 421.0 -> 0. Rail back at
      18.487. Heater and fan off. Operator still to judge the cell5 flow
      by eye. Issue #62.
- [x] 2026-11-17: the operator confirmed the cell5 dispense at the
      re-aligned Z 421.0 ("굿"). Issue #62 closed. LearnedPatterns #52.

## 2026-11-19 — cell6 arm completion floors after Task1_original.lua edit

- [x] Diagnosed `verify_arm_done` failure in run
      20261119T024128Z-one_cycle_2ml_1109 (line 19 / 15.24 s vs floors
      29 / 20 s). Cause: the operator edited the Lua script on the
      controller; start pose moved 1-2 deg on J4-J6. Issue #63.
- [x] Set `arm_last_line: 19`, `arm_min_elapsed_s: 12.0` in
      scenarios/production/1cycle_1116.yaml, 1cycle_1014.yaml,
      1109_2ml_1cycle.yaml; all three pass `orchestrator validate`.
      LearnedPatterns #53. Issue #63.
- [x] Bench re-run with the operator to confirm the new floors: runs
      20261119T025033Z, 025832Z, 030833Z all passed verify_arm_done
      (line 19, 15.24 s each); 030833Z completed end to end. Issue #63.
- [ ] Decide whether synthesis_1014.yaml (same program, still 29 / 20 s)
      gets the same change. Issue #63.

## 2026-11-19 — Raise arm program timeout 7 -> 17 min (L2 8 -> 18 min)

- [x] cell6/cell7 `max_program_s` 420 -> 1020 s in the live tomls and
      the `.toml.example` copies. Issue #57.
- [x] scenarios/production/*.yaml: all 24 `arm/program` steps
      `timeout_s` 480 -> 1080 s (kept 60 s above the cell, so the cell
      times out first and issues ProgramStop). pump/cycle 420 s left
      unchanged. All six files pass `orchestrator validate`. Issue #57.
- [x] Restarted cell6 (pid 785102) and cell7 (pid 785108) via
      L1Server.sh after confirming no active run; health 200, busy false,
      no error, tomls read 1020.0. Issue #57.

## 2026-11-23 — RTSP stream check, 4x Hikvision DS-2DE2A404IWG1-E

- [x] Ping + TCP 554/80 reachable on 192.168.0.24, .94, .199, .250.
- [x] RTSP DESCRIBE/SETUP/PLAY with Digest auth (stdlib-only client in
      the session scratchpad; no ffmpeg/cv2/gst decoders in container).
      Main 101: H264 ~30 fps, 1.1-2.2 Mbps on all four. Sub 102: H264
      ~30 fps, 94-227 kbps. Read-only diagnostic, no repo code changed.
- [x] Decoded-image check: one frame per camera via OpenCV (lerobot
      env, FFmpeg backend), sub 102 = 704x480, real scenes on all four.
- [x] tools/camera_viewer.py: 2x2 browser viewer (per-camera OpenCV
      thread -> MJPEG over stdlib HTTP, auto-reconnect, /status). ruff
      check + format pass. Server run itself NOT yet verified (launch
      was denied by the permission check; operator to run).
- [ ] cam4 (192.168.0.250) OSD clock reads 11-21 Sat — set NTP.
- [ ] Viewer has no auth: LAN only; do not port-forward 8090.
- [x] GitHub issue #64 opened for the viewer work.
- [x] Port forwards on 10.72.12.56 verified from this host: 6806->.24,
      6808->.94, 6810->.199, 6812->.250 (mapping confirmed by image
      match vs direct 554). Main 101 + sub 102 H264 ~30 fps on all four.
      Not tested from outside the 10.72.x network.
- [x] One-page A4 PDF address sheet (tools/camera_rtsp_addresses.pdf; HTML -> headless Chrome). Password left as a
      placeholder. Issue #64.

## 2026-11-25 — Temporary no-hotplate scenarios (hotplate out of service)

- [x] scenarios/production/1cycle_1109_2ml_nocell5.yaml: 1cycle_1109_2ml
      cut to the synthesis stage (69 steps) — no cell5, no cell7, no
      shutdown block; ends with the rail at rail_end_mm. `validate` ok.
- [x] scenarios/production/init_1014_nocell5.yaml: init_1014 without
      cell5 (24 steps; cell7 pre-flight kept). `validate` ok.
- [x] Bench-verified 2026-11-25 with the operator present: init run
      20261125T012032Z completed 24/24; synthesis run 20261125T012731Z
      completed 69/69 (12 uL x 1 at cell1/2/3, rail ended 977.419 mm).
      The earlier run 20261125T012604Z stopped at verify_arm_done (Task1
      exited at line 5 after 1.16 s); the guard worked as intended.
      Renamed _nohotplate -> _nocell5. Issue #65.
- [x] 2026-11-25: second init run 20261125T014150Z-init_1014_nocell5
      (orchestrator API, :17100) completed 24/24 after the operator cleared
      the first-motion gate. Gantries cell1-3 homed to X/Z 0.0, rail 18.413
      mm. Monitored only; no confirm sent from here. Issue #65.
- [ ] Delete both files once the hotplate is back. Issue #65.

## 2026-11-27 — Restart all cell servers

- [x] Restarted the NUC1 cell servers (cell1, cell4, cell6, cell7) with
      `L1Server.sh`. No orchestrator run was active. cell1, cell6 and
      cell7 are back up (`/health` 200). NUC2 cell2/3/5 answer `/health`
      but were not restarted (no shell access to NUC2 from here).
- [x] cell4 fails at startup with `Serial port is not open` on the
      balance: `lsusb` lacks `24bc:0010` and there is no `/dev/ttyACM*`.
      This is likely also why 4 runs this morning failed with
      `cell4 GET diagnose -> HTTP 500`. Reconnect or power the balance,
      then run `./L1Server.sh cell4`. Operational only; no code change,
      so no gh issue.
- [x] Operator reconnected the balance (`24bc:0010` → `/dev/ttyACM0`);
      cell4 restarted and `/health` on 17060 returns `cell_up: true`.
- [ ] cell2 (NUC2, :17056): `/health` returns 200 but `/status` and
      `/diagnose` return 500, so it cannot report X/Z and cannot be
      moved to the dispense position (c2_x_mm 250.004, c2_z_mm 223.0).
      Check `logs/cell2.log` on NUC2 and restart cell2 there. No motion
      sent from here.

## 2026-11-30 — Restart all cell servers

- [x] Restarted the NUC1 cell servers (cell1, cell4, cell6, cell7) with
      `L1Server.sh`. No orchestrator run was active and every cell
      reported `busy: false` beforehand. All four answer `/v1/status`
      afterwards (new PIDs 286002, 286237, 286007, 286012). No motion
      sent. Operational only; no code change. Issue #67.
- [ ] cell2 (NUC2): the last run `20261129T234826Z-init_1014_nocell5`
      failed with `cell2 GET diagnose -> HTTP 500`. Restart cell2 on
      NUC2 with `./L1Server.sh cell2`; not reachable from here. Issue #67.
- [x] Root cause of cell2/cell3 500: on NUC2 the FTDI USB2CAN adapters
      re-enumerated 2026-11-27 23:18-23:24 (kernel log), so both
      servers held stale handles (`FtdiError: [Errno 19] No such
      device`). Restarted both launchers (`InnoCORESDL_shinyeong`,
      `test_gantry_server_shinyeong.py --cell cellN`). Both REFUSED at
      startup and are now down. Issue #67.
- [x] cell2: adapter `NTA0X8KN` (Z) does not enumerate; only 6 of 7
      FTDI adapters are on the bus. Check its power and USB cable.
      Fixed 2026-11-30 08:55 (adapters reseated). cell2 relaunched and
      serving on :17056: all 3 axes and the pump answer. Encoders read
      0.000 mm (power-cycled), so home before the next run.
- [x] cell3: X motor (`NTB3FXCE`) fails `setup()` and the encoder
      read. Z reads -0.000 mm, so the motors were likely power-cycled.
      Check X motor power and CAN wiring, then relaunch. Fixed
      2026-11-30 08:58: relaunched and serving on :17058, all 3 axes
      and the pump answer. Encoders 0.000 mm, so home before a run.
- [ ] cell2/cell3: home both gantries (operator present) before the
      next scenario run; positions were lost in the power cycle.

## 2026-11-30 — Move cell2 + rail to cell2's synthesis dispense position

- [x] Aborted run `20261130T005328Z-init_1014_nocell5` (paused at the
      first-motion gate since 09:53, no motion). Stop broadcast reached
      all 7 cells. Issue #67.
- [x] Operator present (confirmed 22:4x KST). Rail (cell4) moved
      977.564 -> 729.846 mm (target 729.246, +0.6, tol 2.0). cell2 then
      lowered to X 250.004 / Z_A 222.996 / Z_B 223.008 (target 250.004 /
      223.0, tol 0.5) at speed 10 %. Direct /v1 calls, no scenario.
      cell2 is left DOWN at Z 223 — raise to Z 3.0 before the rail moves.

## 2026-11-30 — Move cell3 + rail to cell3's synthesis dispense position

- [x] Operator watching (confirmed). Direct /v1 calls at speed 10 %:
      cell2 raised to Z 3.003/3.010; rail 729.846 -> 946.761 mm (target
      947.5, -0.74, tol 2.0) with cell1/cell3 Z confirmed up first;
      cell3 X 0 -> 242.999 at Z up, then lowered to X 243.003 /
      Z_A 222.980 / Z_B 222.997 (target 243.0 / 223.0, tol 0.5).
      cell3 is left DOWN at Z 223 — raise to Z 3.0 before the rail
      moves. Issue #67.

## 2026-11-30 — Test dispense 75 uL on cell3

- [x] Operator present. cell3 at X 243.002 / Z 222.98-223.00, rail at
      946.83 mm. `pump/initialize` (force 2) -> plunger 0, then
      `pump/cycle` 1 x 75 uL, source port 1 -> dispense port 2:
      cycles_done 1, final valve 2, plunger 0.0, no error.
- [x] Balance read 8.4191 / 8.4202 g after the dispense, vs 8.4011 g
      read hours earlier at the rail end (stale baseline, vial possibly
      repositioned): only +0.019 g against ~0.075 g expected. Check by
      eye whether liquid reached the vial (line priming / air in tip?).
      Tare before the next test dispense. Issue #67.

## 2026-11-30 — Initialize after the cell3 test dispense

- [x] Operator confirmed the 75 uL landed in the vial (closes the
      balance-check item above).
- [x] Raised cell3 to Z 2.981/2.999 first, so homing never started
      with the tip in the vial. Then ran `init_1014_nocell5` via the
      orchestrator (`20261130T134945Z-init_1014_nocell5`), resumed the
      first-motion gate on operator approval: completed 24/24. cell1-3
      homed to X/Z 0.0, rail 946.8 -> 18.35 mm (home 17.98). Issue #67.

## 2026-12-02 — Restart all cell servers (cell4 diagnose 500)

- [x] Run `20261202T053522Z-init_1014_nocell5` failed on
      `cell4 GET diagnose -> HTTP 500`: the balance re-enumerated
      (`/dev/ttyACM0` -> `/dev/ttyACM1`), so cell4 held a stale handle
      (`termios.error: (5, 'Input/output error')`).
- [x] No active run, every cell `busy: false`. Restarted all 7 cell
      servers: NUC1 cell1/4/6/7 via `L1Server.sh`, NUC2 cell2/3/5 via
      their `InnoCORESDL_shinyeong` launchers. All 7 answer `/v1/status`
      (error null) and `/v1/diagnose` 200. Encoders kept their positions
      (no motor power cycle). No motion sent. Issue #67.

## 2026-12-02 — Restart all cell servers (cell3 USB drop mid-home)

- [x] Run `20261202T061115Z-init_1014_nocell5` failed on
      `cell3 POST gantry/home -> HTTP 500`: a cell3 USB2CAN adapter
      dropped off USB during homing (`FtdiError: [Errno 19] No such
      device`). The driver logged `[SAFETY] home fault ... emergency-
      stopping the group`. Kernel log also shows a re-enumeration of
      3-7.2.1 at 15:20:41. The 06:43 retry then failed on diagnose 500.
- [x] No active run, every cell `busy: false`. Restarted all 7 cell
      servers (NUC1 via `L1Server.sh`, NUC2 via the shinyeong
      launchers). All 7 answer and `/v1/diagnose` is 200. No motion.
- [ ] **cell3 paired Z out of sync: Z_A 2.980 mm, Z_B 0.000 mm (spread
      2.98, limit 0.5).** The cell reports "the gantry may be racking;
      do not command further motion". Likely Z_B finished homing while
      Z_A's link was down. Needs operator inspection and a recovery
      decision before any cell3 motion. Issue #67.
- [x] Operator power-cycled the motors (~15:48; NUC2 FTDI adapters
      re-enumerated). cell3 restart then failed twice with `The device
      has no langid`: adapter `NTA4FH8Q` (cell3 Z_A, USB 3-7.2.1, the
      same one that dropped mid-home) stopped answering libusb string
      requests. A software USB reset (pyusb `dev.reset()`) recovered
      it; cell3 then served with all 3 axes + pump OK, encoders
      X/Z_A/Z_B = 0.000/-0.001/0.000 (desync error cleared).
- [ ] cell2 also reads X/Z 0.000 now (was X 250 / Z 3 before the power
      cycle), so its positions were lost too. Home cell2 AND cell3
      (operator present) before any run; homing also takes out any
      physical racking left on cell3, since each Z homes to its own
      switch.
- [ ] `NTA4FH8Q` (USB 3-7.2.1) dropped twice today: check or replace its
      cable / hub port.

## 2026-12-02 — synthesis-stage arm-only scenario

- [x] `scenarios/production/synthesis_arm_only_1109.yaml`: cell6 runs
      Task1_original.lua alone (diagnose, enable, program, asserts copied
      from 1cycle_1109_2ml.yaml). Does not move the rail; reads cell4
      status and aborts unless the rail is within 2 mm of home (17.98).
      `orchestrator validate` OK (8 steps).
- [ ] Bench run with the operator present (`--step-mode` first). NOT
      VERIFIED on the bench; not committed. Issue #68.
- [x] `scenarios/production/analysis_arm_only_1109.yaml`: cell7 alone runs
      vial -> head -> zensor -> ZensorWash -> init_head (asserts copied from
      1cycle_1109_2ml.yaml). All cell5 steps were dropped. At the operator's
      request it does not check the rail position (cell4 not used).
      Run 20261202T072424Z: pick_and_place_vial.lua stopped at line 11
      after 6.7 s, so verify_arm7_vial failed. For the demo, every
      last_line / elapsed floor was removed; only `completed` is checked.
      `orchestrator validate` OK. Issue #68.
- [ ] Bench run for the analysis arm-only file (`--step-mode`; check by
      eye that cell5 Z and the cell3 head are up). NOT VERIFIED.

## 2026-12-02 — cell5 without hotplate; 1cycle_1202_2ml_no_hotplate

- [x] `PumpZThermalCell`: hotplate optional (`hotplate_enabled`; no
      `[hotplate]` table → hotplate routes 409, diagnose
      `{present: False, ok: True}`, status `hotplate_c` null, stop/close
      skip it). `server/__main__.py` sets it from the table's presence.
- [x] `server/nuc2/cell5_nohotplate.toml.example` (loader: shape
      `pump_z_thermal`, `hotplate_enabled=False`).
- [x] `scenarios/production/1cycle_1202_2ml_no_hotplate.yaml` (copy of
      `1cycle_1109_2ml.yaml`, which is unchanged): every `hotplate/*` step
      and `hotplate_target_c` removed, shutdown parallel block → serial
      (cell1/2/3 home, then rail home), lamp hold 5 s, fan dry 5 s.
      `orchestrator validate` OK (113 steps).
- [x] 3 new tests in `claude_test/test_pump_z_thermal_cell.py`; that file
      + `test_cell5_server_shinyeong.py` 22 passed. ruff check/format OK.
      Pre-existing, unrelated: `test_gantry_server_shinyeong.py` has a
      SyntaxError (committed in 57de7af); 23 orchestrator tests fail on
      `scenarios/demo_*.yaml` paths that no longer exist.
- [ ] Bench run with the operator present (`--step-mode` first), cell5
      started from the no-hotplate config. NOT VERIFIED; not committed.
      Issue #69.

## 2026-12-03 — 1203 scenario versions with new zensor / wash programs

- [x] `scenarios/production/1203_analysis_arm_only_1202.yaml` and
      `1203_1cycle_1202_2ml_no_hotplate.yaml`: copies that run
      `1203zensor.lua` / `1203ZensorWash.lua` on cell7. Originals
      unchanged. `orchestrator validate` OK (14 and 113 steps).
- [x] Before running: confirm both programs exist on the cell7
      controller, add them to `allowed_programs` in
      `server/nuc1/cell7.toml`, restart cell7. Issue #70.
      Done 2026-12-03 14:08 KST (probe_arm_lua_fr5_b_20261203T050820Z.md).
- [x] Analysis run held before any motion: the balance reads -0.085 g
      (empty; a vial reads ~8.4 g) although the vial was reported placed.
      Rail still at 18.4 mm, must go to 978.0 first. Issue #70.
- [x] Bench run of the 1203 analysis file (result below). Issue #70.
- [x] 2026-12-03 14:10 KST: operator said go. Rail moved 18.4 -> 977.832
      mm (target 978.0, tol 2.0). Balance still read -0.085 g, so the
      vial was not confirmed by weight. Issue #70.
- [x] Run `20261203T051100Z-analysis_arm_only_1203`: completed 14/14
      (14:11-14:16 KST). Lines / seconds: vial 25 / 29.8, head 32 / 36.4,
      1203zensor 15 / 30.8, 1203ZensorWash 62 / 177.1, init_head 29 / 22.3.
      Issue #70.
- [x] Vial pick NOT confirmed in this first run (probably no vial on
      the balance); confirmed by weight in the two later runs. Balance read -0.085 g before and
      -0.0017 g after; a tared vial being removed would leave about
      -8.4 g unless the balance re-zeroed. Operator to check by eye.
- [x] 1203 1cycle file: `analysis_zensor_last_line` 16 -> 14 (new program
      ends at line 15, so the old floor would have failed the run).
      `orchestrator validate` OK (113 steps).
- [x] Balance USB dropped during the rail move (14:10:45), leaving cell4
      with a stale handle. Restarted cell4; diagnose 200. Issue #70.
- [ ] Bench run of the 1203 1cycle file. NOT VERIFIED. Issue #70.
- [x] Repeat for filming: run `20261203T052516Z-analysis_arm_only_1203`
      completed 14/14 (14:25-14:30 KST), same line counts as the first.
      Balance 8.1286 g before, -0.0029 g after: the arm did take the vial
      off the balance this time. Issue #70.
- [x] 2026-12-03 15:25 KST: on request, cell5 ball-screw Z homed, then
      lowered to the stored dispense position 421.0 mm at 10 % (motor
      reported Complete; `z_mm` is the commanded value, not an encoder
      readback). Left DOWN: home it before cell7 moves. Issue #70.
- [x] cell5 Z jogged on request, 421.0 -> 371.0 -> 386.0 mm, to re-teach the
      dispense position. Operator confirmed 386.0; saved as
      `c5_z_dispense_mm` in the 1203 1cycle file only (other scenarios
      keep 421.0). `orchestrator validate` OK. Issue #70.
- [x] cell5 Z homed again (0.0 mm, origin switch reached); no longer
      blocking cell7. Issue #70.
- [x] Run `20261203T063337Z-analysis_arm_only_1203`: completed 14/14
      (15:33-15:38 KST), same line counts as before. Balance 8.121 g
      before, -0.0027 g after (vial taken). Issue #70.
- [x] 2026-12-03 15:40 KST: cell5 Z lowered to the re-taught dispense
      position, 386.0 mm, on request. Left DOWN: home it before cell7
      moves. Issue #70.
- [x] Operator checked the 386.0 mm position; cell5 Z homed again
      (0.0 mm), no longer blocking cell7. Issue #70.
- [ ] 2026-12-03: restart the cell3 server, on request. NOT DONE from
      NUC1: cell3 runs on NUC2 (192.168.0.120) and SSH there is refused
      (port 22). cell3 `/v1/health` answered 200 before the attempt.
      Handed the operator the NUC2 commands; noted that config.toml says
      cell2/cell3 use `test_gantry_server_shinyeong.py` while
      `L1Server.sh cell3` starts `python -m server`. Issue #71.
- [x] cell3 restarted over SSH (`innocore_nuc_2`, port 6800 per
      ~/.ssh/config; the earlier "SSH refused" was port 22). Old server
      (test_gantry_server_shinyeong.py, pid 121116) had lost its X adapter
      (`FtdiError: [Errno 19] No such device`); /v1/status gave 500 and two
      init runs failed on cell3 diagnose timeouts. Issue #71.
- [ ] cell3 server REFUSES TO START, twice: X motor (adapter NTB3FXCE,
      present on USB) does not answer an encoder read; Z_A/Z_B read fine.
      Needs a check of X motor power and CAN wiring at the bench. cell3 is
      DOWN until then. Issue #71.
- [ ] cell3 relaunch, third attempt on request: same REFUSED (X on
      NTB3FXCE unread, Z_A/Z_B fine). Still DOWN. Issue #71.
- [ ] cell3 relaunch, fourth attempt: same REFUSED. NTB3FXCE now
      enumerates at USB 3-7.4.1 (wiring note says 3-7.3.1). Issue #71.
- [x] cell3 relaunch, fifth attempt: server UP (pid 133746 on NUC2).
      All three axes read at start (X -0.000, Z_A -0.001, Z_B 0.001 mm),
      Uvicorn on :17058, health 200. Issue #71.
- [x] cell2 restarted on request over SSH. Old server (pid 120234) had
      the same lost-adapter error (`FtdiError: [Errno 19] No such
      device`, /v1/status 500). New pid 134503: all axes read (X 250.004,
      Z_A 2.998, Z_B 3.009 mm — the head was left at its cell2 station,
      raised), health 200. Issue #71.
- [x] `c2_x_mm` 250.004 -> 245.0 in the 1203 1cycle 12ul file only, on
      request. `orchestrator validate` run. NOT VERIFIED on the bench:
      cell2 has not been driven to X 245. Issue #71.
- [x] 1203 1cycle 12ul file: c5_soak_s and c5_dry_s 5 -> 15 s (lamp hold
      and fan dry), on request. `orchestrator validate` OK (113 steps).
- [x] New `1203_1cycle_1202_12ul_no_hotplate_cell1_dispense.yaml`: copy of
      the above with cell2/cell3 pump init + dispense (+ asserts) removed;
      their heads still descend and retract. Validate OK (105 steps).
      NOT VERIFIED on the bench. Issue #71.
- [x] `..._cell1_dispense.yaml` reworked on request to NOT USE cell2/cell3
      at all (31 steps removed: diagnose, homing, rail stops, descents,
      cell3 X-home, shutdown homes; their clauses dropped from
      verify_all_gantries_up / verify_shutdown). Rail goes cell1 ->
      rail_end in one move (~486 mm; the 960 mm shutdown move took 40.6 s,
      timeout 240 s). Added an operator `pause` on rail_home: confirm
      cell2/cell3 heads UP and cell3 at X 0. Validate OK (74 steps).
      NOT VERIFIED on the bench. Issue #71.
- [x] `..._cell1_dispense.yaml`: on request, cell2/cell3 get back ONLY the
      initial gantry/home + verify (heads up, X 0); the operator pause on
      rail_home is removed since homing now guarantees that. Validate OK
      (78 steps). NOT VERIFIED on the bench. Issue #71.
- [x] Both 1203 12ul files: c5_soak_s / c5_dry_s 15 -> 5 s on request.
      Validate OK (113 / 78 steps).
- [x] Both 1203 12ul files: c5_soak_s / c5_dry_s 5 -> 10 s on request.
      Validate OK (113 / 78 steps).
- [x] Summarised the init section (steps up to rail_park_home) of
      `scenarios/opening_ceremony/3DispenseFullwash_1203.yaml` on request;
      no file changed. Noted: identical to the production 1203 12ul file;
      redundant `rail_park_home`; stale "215" Z comment; sibling
      `init_1203.yaml` is init_1014_nocell5 (no cell5); `name` not renamed.
      Issue #71.
- [x] `opening_ceremony/3DispenseFullwash_1203.yaml`: removed the shutdown
      (cell1-3 gantry/home, rail_home_shutdown, verify_shutdown) and final
      witnesses (final_rail, final_cell1, verify_end_state), which overlap
      init_1203.yaml. Run now ends with the rail at rail_end_mm; init_1203
      must follow. Validate OK (105 steps). NOT VERIFIED on the bench.
      Issue #71.
- [x] New `scenarios/opening_ceremony/fan_only_1203.yaml` and
      `lamp_only_1203.yaml`: cell5 plug on, 5 s hold, off (retried), then
      a fresh GET witness. Both validate (8 steps).
- [x] fan_only_1203 VERIFIED on the bench: run
      `20261203T104501Z-fan_only_1203` completed 8/8; plug reported on at
      10:45:01.8Z, off at 10:45:07.2Z, state GET off afterwards.
- [x] lamp_only_1203 VERIFIED on the bench by the operator (who
      confirmed the lamp gate): run `20261203T104544Z-lamp_only_1203`
      completed 8/8; plug1 on at 10:45:48.0Z, off at 10:45:53.4Z, state
      GET off afterwards. Issue #71.
- [x] `1203ZensorWashFast.lua` added to `allowed_programs` in
      server/nuc1/cell7.toml, on request (run
      `20261203T105025Z-analysis_arm_only_1203` had failed with HTTP 400
      "not in allowed_programs"). The toml parses.
- [x] cell7 server restarted on request (old pid 390152, idle, no active
      run; new pid 411819). Health 200; diagnose: arm ok/ready, and
      `program.allowed` now lists 1203ZensorWashFast.lua.
- [ ] Presence of 1203ZensorWashFast.lua on fr5_b still unconfirmed
      (not in the 05:08Z probe; diagnose does not list controller files).
      First run of it will show. Issue #71.
- [x] `opening_ceremony/one_dispense_fastwash_1203.yaml`: removed the
      shutdown (init_cell1_shutdown, rail_home_shutdown, verify_shutdown)
      and final witnesses (final_rail, final_cell1, verify_end_state),
      which overlap init_1203.yaml. Run ends with the rail at rail_end_mm;
      init_1203 must follow. Validate OK (72 steps). NOT VERIFIED on the
      bench. Issue #71.
- [x] Run `20261203T110914Z-one_dispense_fastwash_1203` failed at
      verify_arm7_wash: 1203ZensorWashFast.lua completed at line 53 /
      152.5 s (same as run 20261203T110140Z), but the file's
      analysis_wash_last_line is 61 (set for 1203ZensorWash.lua). Set to
      52 on the operator's OK; validate OK (72 steps). NOT VERIFIED by a
      re-run. Fan/dry and init_head.lua did not run;
      rail left at rail_end_mm. Issue #71.
- [x] cell4 restarted on request. Run
      `20261203T112242Z-three_dispense_fullwash_1203` had failed at the
      start on "cell4 GET diagnose -> HTTP 500" (log: termios
      Input/output error, balance serial dropped again). No active run;
      rail idle at 18.6 mm. Old pid 391598 -> new 414513
      (test_cell4_server_shinyeong.py via L1Server.sh). Issue #71.
- [x] New `opening_ceremony/one_dispense_fastwash_after_arm_1203.yaml`:
      one_dispense_fastwash_1203 starting after cell6 has placed the vial
      (order: init_1203 -> synthesis_arm_only_1203 -> this). Dropped cell6
      steps and the init steps init_1203 does (cell1-3 homes, rail home);
      kept read-only pre-flight, cell5 Z home + pump init, and a fresh
      cell1-3 read asserting all six Z motors up before the rail moves.
      Validate OK (59 steps). NOT VERIFIED on the bench. Issue #71.
- [ ] Opening-ceremony scenario set tracked in issue #72 (supersedes
      the #71 tags on the scenario entries above; #71 stays the ops log).
      Bench run of one_dispense_fastwash_after_arm_1203 pending.
- [x] Misread corrected: the operator meant "after cell7's
      pick_and_place_vial.lua", not after cell6. Deleted
      `one_dispense_fastwash_after_arm_1203.yaml` (mine, untracked, never
      run) and wrote `one_dispense_fastwash_after_vial_1203.yaml`:
      pre-flight cell7+cell5, cell5 Z home + pump init, arm7_enable, then
      the source tail from arm7_pick_and_place_head to init_head. Only
      cell7/cell5 called. Validate OK (34 steps). NOT VERIFIED on the
      bench. Issue #72.
- [x] Full-project ruff surfaced a committed parse error in
      claude_test/test_gantry_server_shinyeong.py (merge debris from
      57de7af: the old 2-arg `def _open_pump` line and the old 2-arg call
      left beside the new pump-serial versions). Deleted the two stale
      lines; ruff check + format --check clean, py_compile OK. Not run on
      NUC2 (it serves its own older copy in InnoCORESDL_shinyeong).

- [x] 2026-12-04 ops: 전체 셀서버 재시작 (#71). 활성 런 없음 확인 후 NUC1 cell1/4/6/7 (L1Server.sh), NUC2 cell2/3/5 (InnoCORESDL_shinyeong, 기존 인자·로그 그대로) kill → 재기동. 20 s 후 7개 모두 /v1/health cell_up=true. 모션 없음.
- [x] 2026-12-04 ops: cell4 재시작 (#71). 저울 시리얼 termios I/O error(USB 재열거, Bus003 Dev017) 후 재기동 → health cell_up, diagnose 저울 BCE224I·레일 MDDLN45SL ok, ok_to_initialize=true.
- [x] 2026-12-07 scenarios: shortcut_analysis.yaml 로봇 모션 타이밍 params 정리 (#72) — cell7 4개 Lua를 실행 순서대로 묶고 주석 축약, 미사용 cell6(Task1_original)·vial params 제거, description 갱신. 값·스텝 변경 없음, validate ok (34 steps). 벤치 미검증.
- [x] 2026-12-07 scenarios: full_cycle.yaml / shortcut.yaml 로봇 모션 타이밍 params를 shortcut_analysis와 같은 형식으로 정리 (#72) — cell6 Task1_original + cell7 5개 Lua 실행 순서대로, 실측값 한 줄 주석, cell5 params 분리. params·steps 값 동일 확인, validate ok. 벤치 미검증.
- [x] 2026-12-07 ops: 전체 셀서버 재시작 (#71). 활성 런 없음 확인 후 NUC1 cell1/4/6/7 + NUC2 cell2/3/5 재기동, 20 s 후 7개 모두 cell_up=true. 모션 없음.
- [x] 2026-12-07 scenarios: analysis_head_last_line 31 -> 15 in full_cycle/shortcut/shortcut_analysis (#72). pick_and_place_head.lua가 컨트롤러에서 수정돼 16줄로 끝남 (runs 20261207T054051Z/054333Z/055224Z, 31-37 s, 시작 자세로 복귀). validate ok. 벤치 미검증.
- [x] 2026-12-07 scenarios: analysis_init_head_last_line 28 -> 14 in full_cycle/shortcut/shortcut_analysis (#72). init_head.lua 컨트롤러에서 수정돼 15줄 / 23.3 s로 끝남 (run 20261207T060653Z, 이전 29줄 / 22.3 s), 시작 자세 복귀. validate ok. 벤치 미검증.
- [x] 2026-12-07 ops: 전체 셀서버 재시작 (#71), 오후 2회차. 활성 런 없음 확인 후 7개 재기동, 모두 cell_up=true. 모션 없음.
- [x] 2026-12-09 ops: cell4 재시작 (#71). 저울 시리얼 termios I/O error 재발 (USB 재열거 Dev017→019, 4번째). 재기동 후 diagnose 저울·레일 ok.
- [ ] 2026-12-09 feat(cell4): 저울 USB 끊김 자동 재연결 (#73). cell/balance_linear_cell.py _balance_call (termios.error/OSError → close, VID로 재탐색, reopen, ambient 재적용, 1회 재시도; calibrate 재시도 없음; diagnose balance.reconnects). 단위 테스트 7개 추가 (15 passed), ruff clean. LearnedPatterns #54. 벤치 검증(USB 뽑았다 꽂기) 대기 — 커밋 안 함.
- [ ] 2026-12-09 scenarios: shortcut_analysis_zig2/3/4.yaml 추가 (#74, #72). shortcut_analysis.yaml 복사본, 차이는 name과 cell7 센서 Lua 2개뿐: 1203zensorZigN.lua / 1203ZensorWashFastZigN.lua. *_last_line·*_min_s는 원본 스크립트 실측값 그대로(ZigN 미측정). validate ok (각 34 steps). 컨트롤러에 ZigN Lua 존재 여부 미확인, 벤치 미검증 — 커밋 안 함.
- [ ] 2026-12-09 config: server/nuc1/cell7.toml allowed_programs에 1203zensorZig2/3/4.lua, 1203ZensorWashFastZig2/3/4.lua 추가 (#74, 요청). toml 파싱 + ArmCell._check_program 오프라인 검사로 zig2/3/4 시나리오의 Lua 12개 모두 통과. 실행 중 cell7 서버(pid 508189)는 미재기동이라 아직 옛 목록. 컨트롤러 Lua 존재·줄 수(last_line) 확인 미수행 — 커밋 안 함.
- [x] 2026-12-09 ops/config (#74, 요청): cell7 중지 → fr5_b GetLuaList + LuaDownLoad (읽기 전용, 모션 없음) → 재기동. 컨트롤러에 6개 ZigN 파일 모두 존재. 단 Zig3 센서는 1203ZensorZig3.lua (대문자 Z) → cell7.toml·shortcut_analysis_zig3.yaml 수정, validate ok, cell7 재기동 후 diagnose allowed 확인 (pid 602751, arm ok/ready, fault 0,0). 다운로드는 1203zensorZig4.lua(17줄 ≥ last_line 14 통과)만 성공, 나머지는 -1 (20011 소켓) → 줄 수 미측정. LearnedPatterns #55.
- [x] 2026-12-09 scenarios: analysis_wash_last_line 52 -> 45, analysis_wash_min_s 55.0 -> 40.0 in shortcut/shortcut_analysis/shortcut_analysis_zig2-4 (#72, #74). 작업자가 1203ZensorWashFast.lua를 의도적으로 단축 (run 20261209T095318Z: 46줄 / 55.0 s로 verify_arm7_wash 실패, 이전 53줄 / 152.5 s). ZigN wash는 미측정, 같은 값 적용. validate ok 5개, 실패 assert 새 값으로 재계산 True. 재실행 미검증.
- [x] 2026-12-09 scenarios: zig4 run 20261209T101537Z verify_arm7_wash 실패 (1203ZensorWashFastZig4.lua 44줄 / 51.0 s, 기준 45). analysis_wash_last_line 45 -> 43 in shortcut_analysis_zig2/3/4 (zig4 실측, zig2/3은 zig4 값 준용·미측정). validate ok, 재계산 True. zig4 센서 1203zensorZig4.lua 17줄 / 15.2 s 통과 (#74).
- [x] 2026-12-09 scenarios (요청 정정): zig2/3 analysis_wash_last_line 43 -> 45 복원 (runs 20261209T100235Z / 100636Z 45줄로 통과, 주석에 실측 기록). zig4만 43 -> 39 (실측 44줄, 5줄 여유). validate ok, zig4 실패 assert 재계산 True (#74).
- [x] 2026-12-09 scenarios: zig2/3 analysis_wash_last_line 45 -> 39 / 40 (작업자: 스크립트 44 / 45줄, 5줄 여유; zig4와 같은 방식). validate ok (#74).
- [x] 2026-12-21 chore: FR5 → UR7e 교체 전 좌표 백업 (75 번 이슈). claude_test/backup_fr5_programs.py (읽기 전용). backup/fr5/fr5_b/20261221T063932Z (Lua 21/21, 교시점 29), backup/fr5/fr5_a/20261221T064001Z (Lua 10/10, 교시점 14). 시나리오 참조 Lua 18개 전부 포함, 전후 관절각 동일. cell6/cell7 서버 내렸다가 재기동 (cell_up). LearnedPatterns #55. 미커밋.
- [x] 2026-12-21 chore: fr5_b WebApp 교시점 DB(1221_backup.db, 46점) 수령·대조 (#75). SDK 백업 29점 전부 일치 (최대 차 0.000027), DB에만 있는 점 17개 (실좌표 14, 빈 시스템 점 3). backup/fr5/fr5_b/로 이동, README 추가. fr5_a DB는 미수령.
- [x] 2026-12-21 chore: fr5_b 설치위치(기본 회전 135°, 베이스 틸트 0°) 등 WebApp 화면 값을 backup/fr5/fr5_b/WEBAPP_SETTINGS.md에 기록 (#75). 출처: 작업자 스크린샷.
- [ ] 2026-12-21 chore: UR7e LAN 연결 확인 (#75). 192.168.0.0/24 읽기 전용 스캔 (UR 포트 29999, 30001–30004, 30020): 응답 호스트 없음, UR 미발견. 192.168.0.59(fr5_b)는 ping·20003 무응답, 192.168.0.58(fr5_a)은 정상. 정체 미상 호스트 .30/.69/.87/.172 (확인한 포트 전부 닫힘). 펜던트의 IP·보안 설정 확인 대기.
- [ ] 2026-12-21 chore: UR7e 다른 대역 여부 탐색 (#75). IPv6 링크 로컬 멀티캐스트(ff02::1, enp1s0) 응답 MAC은 전부 기존 192.168.0.x 장치, 신규 MAC 없음. tcpdump ARP 캡처는 root 권한 없어 실패. 정체 미상 후보 .30/.69/.87/.172 (MAC 기록은 이슈 댓글). 이전 스캔 기준선 없어 신규 여부 판단 불가. 펜던트 IP 확인 대기.
- [ ] 2026-12-21 chore: 펜던트 이더넷 활성화 후 UR7e 재스캔 (#75). 192.168.0.0/24 전체 재스캔 (UR 포트 + 22/80/443/502) 및 IPv6 멀티캐스트: 장치 목록(MAC 17개)이 활성화 전과 동일, UR 포트 응답 없음. 여전히 미발견. 펜던트 표시 IP·링크 상태 확인 대기.
- [x] 2026-12-21 chore: UR7e LAN 연결 확인 완료 (#75). 192.168.0.144 (MAC 00:30:d6:50:60:34)에서 29999 배너 "Connected: Universal Robots Dashboard Server", 30001–30004·30020 열림. 읽기 전용, 명령 전송 없음.
- [x] 2026-12-21 chore: UR7e 대시보드 읽기 전용 조회 (#75). 192.168.0.144:29999 — PolyScopeVersion "URSoftware 5.26.3.140631", get robot model "UR5", robotmode "RUNNING", loaded program "/programs/<unnamed>.urp". 동작 명령 전송 없음. 모델이 UR7e가 아닌 UR5로 응답: 펜던트 정보 화면 확인 대기. Robotiq Hand-E + Wrist Camera는 USB 연결이라 툴 I/O가 아닌 URCap(UCG/UCC) 설치 필요하다고 안내.
- [x] 2026-12-22 plan: FR5 → UR7e 전환 개발 계획·검증 방법 정리 (#76). URRobotController 저장소(미추가, 스크래치에 clone해 읽기만)와 cell/arm_cell.py·server·orchestrator 대조. M0 서브모듈 → M1 URScript 실행 프로브(upstream T07/T10 미검증) → M2 UrArmCell → M3 L1 벤치 → M4 Lua→URScript 포팅 → M5 L2 연동 → M6 정리. 미결정: 스크립트 위치(.script in repo 권장 vs .urp), UR 한 대가 cell6+cell7 모두 대체 여부, arm/jog_joint 유지 여부. 코드 변경 없음, 벤치 실행 없음.
- [x] 2026-12-22 plan: UR 전환 범위 결정 기록 (#76). 작업자: FR5 2대 모두 교체 예정이나 지금은 cell7(분석)만 작업. cell6은 FR5 Lua 셀 유지 → ArmCell과 UR 셀 병존, cell7 포트·cell id 유지. 코드 변경 없음.
- [x] 2026-12-22 plan: UR 프로그램 위치 결정 기록 (#76). 작업자: cell6도 교체하되 테스트는 추후. 스크립트는 로봇에 있는 것이 원본, 저장소에는 scenarios 폴더 아래 로봇별로 백업. → 셀은 컨트롤러에 저장된 프로그램을 이름으로 실행(저장소에서 전송 안 함), M1 프로브 대상은 Dashboard load/play 경로. 코드 변경 없음.
- [x] 2026-12-22 chore: UR(192.168.0.144) Test1 존재 확인 (#76). Dashboard 읽기 전용 조회(load/play 미전송): loaded program /programs/KINGSTON/InnoCORE/Test1.urp, STOPPED, saved true, remote control false, robotmode RUNNING, safety NORMAL, model 응답 여전히 UR5. SSH 22 열림이나 키 로그인 거부(root/ur) → 파일 내용 미확인. 경로가 KINGSTON(USB로 추정) 아래. 작업자 결정: 백업은 scenarios/URRobot/Cell7_144/ 구조, 요청 시 Claude가 스크립트(속도·스무딩 등) 수정 가능.
- [ ] 2026-12-22 chore: UR 매뉴얼 저장 + SSH 재시도 (#76). docs/에 UR_e-Series_Software_Handbook_PolyScope5_SW5.19_en.pdf, UR_Connectivity_Kit_PolyScope5X_723-162-00_en.pdf 복사 (출처: URRobotController 저장소 docs/, 미커밋). 192.168.0.144 SSH(OpenSSH 6.7p1)에 작업자가 알려준 기본 비밀번호로 root/ur/easybot 계정 각 1회 시도 → 전부 Permission denied (비밀번호 인증은 전송됨). 파일 목록·내용 미확인. 펜던트의 Admin 비밀번호 확인 대기.
- [x] 2026-12-22 docs: UR Software Handbook SW5.19 → SW5.26 교체 (#76). docs/UR_e-Series_Software_Handbook_PolyScope5_SW5.26_en.pdf (universal-robots.com manuals/EN/PDF/SW5_26, 2026-11-26 빌드, 첫 페이지 "SW 5.26" 확인; SW5_27/5_28 경로 404 → 5.26이 최신). 미커밋. upstream URRobotController에도 같은 교체: 이슈 5번, 브랜치 docs/handbook-sw526, PR 생성(미병합).
- [ ] 2026-12-22 chore: upstream URRobotController PR 6 병합 완료(요청, 2026-12-22T08:13Z). 이어서 192.168.0.144 SSH를 작업자 제안 비밀번호로 재시도하려 했으나 22·29999·30001·30002·30004 전부 Connection refused (ping은 응답) → 비밀번호 검증 자체가 안 됨. 직전까지 22·29999 열려 있었음. 원인 미확인(컨트롤러 재시작 중이거나 펜던트 보안 설정 변경 추정). (#76)
- [ ] 2026-12-22 chore: 작업자 "열었다" 통보 후 192.168.0.144 재확인 (#76). NUC(enp1s0 192.168.0.126, wlo1 192.168.0.23)에서 22/80/443/502/4242/29999/30001–30004/30020/63352 전부 Connection refused, ping 응답, MAC 00:30:d6:50:60:34 동일. /24 전체 29999 스캔에서도 응답 호스트 없음(IP 변경 아님). SSH 비밀번호 재시도 미수행(연결 자체 불가). 펜던트 보안 설정 확인 대기.
- [x] 2026-12-22 chore: UR cell7(192.168.0.144) 프로그램 첫 백업 (#76). 작업자가 알려준 비밀번호로 root SSH 로그인 성공(ur 계정은 거부). 읽기 전용 scp → scenarios/URRobot/Cell7_144/: InnoCORE/Test1.urp, default.installation, default.variables, default_1.installation, default_1.variables. 로봇 측 sha256과 5개 모두 일치. Test1.urp = gzip XML, 5.26.3에서 작성, installation default_1, MoveL(0.25 m/s, 1.2 m/s²) 1개에 Waypoint_1→2→3→1, runOnlyOnce. 로봇에 .script/.txt 동반 파일 없음. /programs/KINGSTON은 끊긴 심볼릭 링크(USB 제거됨), 프로그램은 내부 저장소 /programs/InnoCORE로 옮겨져 있음. 동작 명령 전송 없음. 미커밋.
- [x] 2026-12-22 chore: UR 백업 스크립트 + SSH 키 등록 (#76, 작업자 승인). NUC의 ~/.ssh/id_ed25519.pub를 192.168.0.144 /root/.ssh/authorized_keys에 추가(로봇에 대한 유일한 쓰기), 키 로그인 확인. claude_test/backup_ur_programs.py 작성(읽기 전용: ssh find/sha256sum/tar -c + Dashboard getter만), claude_test/README.md 행 추가. ruff check + format --check 통과. 실행: 5 files, mismatch 0, scenarios/URRobot/Cell7_144/MANIFEST.md 생성. 서비스 포트 22/29999/30001/30002/30004/63352/4242 모두 열림, is in remote control = true. Dashboard "get loaded program"은 /programs/Test1.urp로 응답하나 파일은 /programs/InnoCORE/Test1.urp에만 있음(불일치 원인 미확인). 동작 명령 전송 없음. 미커밋.
- [x] 2026-12-22 plan: UR cell7 개발·검증 계획 개정 (#76). 근거: 192.168.0.144 실측(PolyScope 5.26.3, 서비스 포트 전부 열림, remote control true, root 키 로그인), Test1.urp가 펜던트 Move 노드 프로그램(.script 없음), 프로그램 원본은 로봇·백업은 scenarios/URRobot/Cell7_144. 백업 재실행: 5 files, mismatch 0, 파일 위치 /programs/InnoCORE/Test1.urp 그대로, Dashboard loaded program 응답은 /programs/Test1.urp(작업자: 경로는 본인이 바꿈). 모델명 UR5 응답은 작업자 판단으로 그대로 둠. 단계: M0 서브모듈 → M1 Dashboard load/play 프로브(Test1) → M1b .urp 수정본 수용 여부 → M2 UrArmCell → M3 L1 벤치 → M4 fr5_b 프로그램 이식 → M5 L2 시나리오 → M6 정리. 코드 변경 없음.
- [ ] 2026-12-22 chore(harness): CommonClaude b7957c5 → b229afc 동기화 (#77, 요청). 서브모듈 포인터 이동, .gitmodules에 branch = main. 훅 3개(pre-write-guard, pre-read-env-guard, post-write-debug-remind)에 upstream의 Windows 역슬래시 경로 정규화 반영 → 4개 훅이 upstream과 동일, post-write-lint.sh는 external/ 스킵 유지, settings.json은 permissions 블록 유지(upstream과 그 외 동일). bash -n 5개 통과, 차단·통과 입력으로 3개 훅 동작 확인. 중간에 내 삽입 스크립트가 훅 2개를 깨뜨려 upstream 파일로 복구함. CLAUDE.md에 §1.1 파일 삭제 금지 요약 추가. 미결: RepoSetup.md 구조(훅 in-place 실행, settings 자동 생성, sync 스크립트)로의 이전 여부, README 새 기준 점검. 미커밋.
- [x] 2026-12-22 docs: 로봇 작업계획서 작성 (#76). docs/로봇작업계획서_UR7e_cell7_20261222.md — 범위, 실측 현황, 역할, 안전 조치, 카메라 검증(C1–C4)·mp4 녹화, 단계 M0–M7, M1 측정 항목, 중단 기준, 산출물, 미결 4건. 작업자 결정 반영: 검증에 카메라+mp4 녹화 포함, README Quick Start 주제는 "셀 서버 기동 + shortcut_analysis 실행"(#77). 근거 실측: 손목 카메라 http://192.168.0.144:4242/current.jpg?type=color → 200, 640x480 JPEG 38 kB, 화면은 과다 노출·초점 흐림; NUC1에 /dev/video* 없음. 로봇에 동작 명령 전송 없음. 미커밋.
- [x] 2026-12-22 docs: 작업계획서 개정 (#76, #77, 요청). 촬영을 손목 카메라 → 실험실 cam2(docs/camera_rtsp_addresses.pdf, 192.168.0.94)로 변경, 손목 카메라 미사용. mp4는 10 MB 이하면 docs/media/에 커밋, 초과는 runs/video/. README Quick Start 주제를 shortcut_analysis → fan.yaml로 변경(M0r). 실측: 192.168.0.94 554·80 포트 열림, NUC1에 ffmpeg 없음, sdl에 cv2 없음. cam2 비밀번호 미확보, 시야 미확인. 장치 동작 없음. 미커밋.
- [x] 2026-12-22 docs: 작업계획서 범위 축소 (#76, 요청). 프로그램 이식(구 M4)과 L2 시나리오 전환(구 M5)은 추후 작업자가 수행 → 설치 단계에서 제외, 계획서에 "이번 범위에서 뺀 것"으로 이동. 설치 단계는 M0, M0c, M0r, M1, M1b, M2, M3, 정리(M4)까지. 장치 동작 없음. 미커밋.
- [x] 2026-12-22 docs: 작업계획서 M2 검증 변경 (#76, 요청). 가짜 드라이버 단위 테스트 → 실제 URRobotController로 192.168.0.144에 연결한 테스트. 무동작 묶음(입회 불필요)과 동작 묶음(입회·승인·녹화)으로 분리, 주소를 명시해야만 실행, 실제로 만들 수 없는 고장 상황은 "테스트되지 않음"으로 기록. 장치 동작 없음. 미커밋.
- [x] 2026-12-22 chore: cam2 접속 확인 + 작업계획서 최종화 (#76). 작업자가 저장소 루트 .env에 cam2 계정 기록 → .env가 git 무시 대상이 아니어서 .gitignore에 .env 추가, chmod 600. 값은 읽지 않고 키 이름(id, password)만 확인. ISAPI 서브 채널 정지 화면(192.168.0.94, digest 인증) 200, 704x480 39 kB: UR 팔 전체와 cell5 팬이 한 화면에 보임, OSD 표기는 "Camera3". 메인 채널 정지 화면은 503. RTSP 녹화는 ffmpeg 없어 미수행. 계획서 상태를 "최종 계획(실행 전)"으로 갱신. 장치 동작 없음. 미커밋.
- [x] 2026-12-22 docs: 작업계획서에 M0r(README Quick Start, fan.yaml 기준) 절차·검증 기준 추가 (#76, #77, 요청). 근거(읽기 전용): cell5 /v1/health cell_up true, 오케스트레이터 /v1/health active_run null, `python -m orchestrator validate scenarios/opening_ceremony/fan.yaml` → fan: ok (8 steps). 기존 README "Quick start"는 733행. 팬 전원 미조작. 미커밋.
- [x] 2026-12-22 M0 (#76): external/URRobotController 서브모듈 추가(61bf37e, upstream PR 6 병합 커밋), sdl에 editable 설치(ur_rtde, opencv 5.1.0), requirements.txt·external/SUBMODULES.md·CLAUDE.md 표 갱신. 검증: `main.py --ip 192.168.0.144 status` → motion/gripper/camera/dashboard 4개 OK, PolyScope 5.26.3, RUNNING, NORMAL, remote control True, 관절·TCP 읽힘. 그리퍼는 연결되나 POS ? (활성화 전으로 추정) → status가 FAILED로 끝남. 동작 없음. 미커밋.
- [x] 2026-12-22 M0c (#76): ffmpeg 9.0.2를 sdl에 conda-forge로 설치(sudo 불필요). claude_test/record_cam.py 작성(RTSP → mp4 -c copy, 명령 감싸기, --analyse, 변화 면적 % 측정), README 행 추가, ruff 통과. cam2 정지 10 s: sub 0.191 MB / main 2.966 MB, 343 frames, 둘 다 변화 0.000 %. 평균 차이 지표는 조명 깜빡임 띠 때문에 정지 상태에서도 8.7까지 커져 폐기, LearnedPatterns #56. 영상은 runs/video/ (gitignored).
- [ ] 2026-12-22 M0r (#77): README 맨 앞에 fan.yaml Quick Start 초안, 기존 "Quick start"는 "(all cells)"로 이름 바꾸고 링크. 검증: 새 클론(--recurse-submodules) 성공, 3단계 curl health/fan state 정상(is_on false), 새 클론 코드로 fan.yaml validate ok (8 steps). 미검증: 2단계(cell5 서버는 NUC2에서 InnoCORESDL_shinyeong 테스트 런처로 이미 실행 중이라 재기동 안 함), 4단계 run(팬 전원, 승인 대기), 새 클론에는 fan.yaml이 없음(원격은 fan_only_1203.yaml, 로컬 이름 변경 미커밋). 영상 미추가.
- [x] 2026-12-22 M0r 벤치 실행 (#77, 작업자 승인): record_cam.py(main, ROI 팬 영역)로 감싸 `python -m orchestrator run scenarios/opening_ceremony/fan.yaml` 실행 → run 20261222T090432Z-fan completed, 8/8 ok, fan_on 09:04:32.73Z, fan_off 09:04:38.18Z, 최종 is_on false. 영상 4.693 MB, 13.5 s, sha256 0b13ca74…: 팬 영역 변화 0–4.5 s 0.000 %, 5.0 s부터 1.1–4.2 %, 끈 뒤에도 관성 회전으로 영상 끝(13.5 s)까지 변화 지속(프레임 육안 확인). docs/media/quickstart_fan_20261222.mp4 + .gif(2.15 MB) 추가, README Quick Start에 GIF·실제 콘솔 출력 반영. 남은 것: fan.yaml(fan_only_1203.yaml 이름 변경) 미커밋이라 새 클론에서는 4단계 실패, 2단계(cell5 서버 기동)는 재기동하지 않아 미재현. 미커밋.
- [x] 2026-12-22 PR #78 병합 (요청): 이번 세션 작업분만 골라 커밋(ToDo·LearnedPatterns·claude_test/README는 12-22 항목만 스테이징, 이전 세션 미커밋 변경과 camera_rtsp_addresses.pdf는 제외), fan_only_1203.yaml → fan.yaml 포함. 커밋 전 검사: ruff 통과, 훅 bash -n 통과, fan.yaml validate ok, pytest 23 failed / 171 passed — 깨끗한 main 클론에서도 같은 23개 실패(test_orchestrator.py가 scenarios/_old/로 옮겨진 시나리오를 옛 경로로 찾음, 기존 문제). 로컬 main = 9b46715.
- [ ] 2026-12-22 M1 준비 (#76): claude_test/probe_ur_program.py 작성(--yes 없으면 읽기 전용, RTDE control 안 엶), README 행 추가, ruff 통과. record_cam.py에 started_utc 추가. 읽기 전용 실행: remote control True, STOPPED, 팔은 Test1 Waypoint_1에서 최대 12.414° 떨어져 있음(관절 [-98.6, -54.9, -110.0, -102.9, 89.4, -1.8]). 작업자 현장 확인 대기, 팔 동작 없음.
- [x] 2026-12-22 M1 벤치 실행 (#76, 작업자 현장 확인 후): probe_ur_program.py --yes --stop-test, cam2 서브 녹화. load 절대 경로 수용(응답에 default_1.installation 표기). 1차: play 응답 41 ms, 엔코더 움직임 112 ms, PLAYING 133 ms, 정지 2.446 s, STOPPED 2.533 s, 끝 자세 WP1과 0.002°. 2차: stop 1.109 s → 정지 65 ms 후, STOPPED 259 ms 후, WP3에서 멈춤(감속 지연은 측정 안 됨, 웨이포인트 정착 중 도달로 추정). 보호정지·폴트 없음. 카메라: 로봇 영역 정지 0.01 %, 동작 15–34 %, 엔코더와 일치하나 영상이 약 1.2 s 늦음. 기록 claude_test/probe_ur_program_cell7_20261222.md, 영상 docs/media/m1_test1_cell7_20261222.mp4(0.36 MB), LearnedPatterns #57. 미측정: 전속 중 정지 지연, 보호정지, Local 거부. 미커밋.
- [x] 2026-12-22 M1 고속 정지 재시험 (#76, 작업자 승인): probe_ur_program.py를 "최고 속도의 80 %에서 stop"으로 수정, cam2 녹화와 함께 실행. 1차 전체 최고 속도 0.919 rad/s, 2차 0.770 rad/s에서 stop(WP2→3 구간 중간) → 193 ms 후 정지, base 4.55° 더 이동, STOPPED 215 ms 후. 폴트 없음, 카메라 일치. 기록 claude_test/probe_ur_stop_at_speed_cell7_20261222.md, 영상 docs/media/m1_stop_at_speed_cell7_20261222.mp4. 작업자 결정: Local 제어 거부 시험은 생략(자동화 시 펜던트를 Remote로 둠). 보호정지 복구는 M3로 미룸.
- [ ] 2026-12-22 M2 (#76): cell/ur_arm_cell.py(UrArmCell, FR5 셀과 같은 응답 형식, PLAYING 또는 엔코더 움직임 확인 후 종료 판정, 잠금 없는 stop, jog 없음), server/__main__.py에 [ur_arm] 형태 추가, server/nuc1/cell7_ur.toml(포트 17066, Test1.urp만 허용), .venv에도 드라이버 설치. claude_test/test_ur_arm_cell.py(실제 로봇, 가짜 없음): 로봇 없이 2 passed/16 skipped, UR_HOST 무동작 15 passed. 누락 프로그램 load 응답 "File not found: <path>". ruff 통과. 남은 것: 동작 묶음 3개(UR_MOTION=1, 작업자 입회), M3. 미커밋.
- [x] 2026-12-22 M2 동작 테스트 (#76, 작업자 입회·승인): 1차 16 passed / 2 failed — start를 엔코더로 확인한 뒤 await가 이전 STOPPED를 읽고 0.1 s 만에 "완료" 반환(팔은 계속 움직임), 테스트의 stop()이 idle로 보였지만 Dashboard stop은 보내져 팔은 구간 중간에 정지, 이어진 3번 테스트는 PLAYING 잔상으로 409(동작 없음). 수정: PLAYING을 본 뒤에만 STOPPED를 종료로 인정(못 봤으면 5 s 유예 후 엔코더 정지 시), 테스트에 "완료 시 정지 상태" 단언과 시작 전 대기 추가. 재실행 18/18 passed(완료 2.61 s, 중간 정지 1.28 s, 타임아웃 1.45 s), 로봇 STOPPED/NORMAL. 영상 docs/media/m2_motion_tests_cell7_20261222.mp4, LearnedPatterns #58. 미커밋.
- [x] 2026-12-22 M3 L1 벤치 (#76, 작업자 승인): 활성 런 없음 확인 후 FR5 cell7 서버(pid 833704) 중지, UR 셀 서버 server/nuc1/cell7_ur.toml 기동(포트 17066). 무동작 HTTP: diagnose 200 ready, arm/enable 200 no-op, .lua·경로·비허용 이름 400, jog 409, 유휴 stop 200 idle. 동작(cam2 녹화) 1차: 완료 200/2.51 s, WP1 도착; stop 1.0 s → 409가 45 ms 뒤 반환, 이후 0.3 s에 1.8° 더 움직임(LearnedPatterns #59). 수정: await_program이 stopped/timeout 응답 전 엔코더 정지(최대 2 s) 대기, 테스트는 즉시 정지 확인. 서버 재기동 후 재실행: 완료 200/2.70 s, WP1과 0.008°; stop → 409 187 ms 뒤, 이후 변위 0.011°(스크립트 기준 0.01°를 근소 초과, 그대로 기록), STOPPED/NORMAL. claude_test/bench_ur_http.py, 기록 bench_ur_http_cell7_20261222.md, 영상 docs/media/m3_http_cell7_20261222.mp4. 수정 후 UR_MOTION=1 pytest 재실행 18/18 passed (UR 서버 잠시 중지 후 재기동, 영상 docs/media/m3_motion_tests_cell7_20261222.mp4). 미실행: 보호정지 복구. UR 서버(17066) 가동 중, FR5 cell7 서버는 내려진 상태. 미커밋.
- [x] 2026-12-28 M1b 준비 (#76, 작업자 요청): Test1.urp 감속 사본 Test1_slow.urp 작성(이름과 MoveL speed 0.25 -> 0.125 m/s만 변경, crcValue 원본 유지) → cell7 /programs/InnoCORE/에 업로드(sha256 d797c337… 일치, 덮어쓰기 없음). server/nuc1/cell7_ur.toml allowed_programs에 추가, UR 셀 서버 재기동(pid 954481), scenarios/URRobot/Cell7_144 백업 갱신(6개). Dashboard load 시도는 펜던트 Local 모드라 거부("not allowed due to safety reasons"), 로봇 상태 변화 없음(Test1 로드, STOPPED/NORMAL). 동작 없음. 미검증: CRC 불일치 수용 여부, 실행 시간, 끝 자세 — Remote 전환 대기. 미커밋.
- [x] 2026-12-28 M1b 벤치 (#76, 작업자 입회·Remote): Test1_slow.urp를 HTTP로 실행해 컨트롤러가 수정본을 수용함을 확인(crcValue 불일치 무시). 같은 WP1 출발 원본 1.911 s / 감속본 2.624 s(+37 %, 2배 아님: 가감속 구간 비중), 끝 자세 WP1과 0.01° 이내, 응답 시 정지, STOPPED/NORMAL. 1차 시도는 Local 때 연 Dashboard 소켓이 Remote 전환 뒤에도 load 거부(500, 동작 없음) → 서버 재기동으로 해결, LearnedPatterns #60. 기록 claude_test/bench_ur_m1b_cell7_20261228.md, 영상 docs/media/m1b_pair_cell7_20261228.mp4, bench_ur_http.py에 --no-stop-run 추가. 남은 것: 셀의 Dashboard 자동 재접속(드라이버에 공개 재접속 메서드 필요). 미커밋.
- [ ] 2026-12-28 cell6 UR (#76): 192.168.0.143 확인(작업자 정정). 읽기 전용: PolyScope 5.25.2, 시리얼 20265701900, RUNNING/NORMAL, Remote false, MANUAL, <unnamed>. 현재 자세가 cell7 Test1 WP1과 손목3 173°·어깨 30°·팔꿈치 26° 차이 → Test1 복사 실행 보류(충돌·케이블 위험, 기구 보정도 cell7 것). server/nuc2/cell6_ur.toml 작성(포트 17064, allowed_programs 비움, 파싱 확인). SSH 호스트 키·공개키 등록은 권한 단계에서 거부되어 미실행 → 프로그램 백업·업로드 불가. 동작 없음.
- [x] 2026-12-28 cell6 UR 연결 확인 (#76): 192.168.1.143 / 192.168.0.143 모두 ping·22·29999·30004 무응답. NUC는 192.168.0.0/24만 연결. 작업자에게 IP 대역(펜던트 IP 변경 권장)과 cell6 카메라 확인 요청. cell7 웨이포인트를 cell6에 그대로 쓰면 충돌 위험 — 연결 후 읽기 전용 거리 확인 먼저. 동작 없음. → 이후 192.168.0.143 응답(윗줄 cell6 UR 항목).
- [x] 2026-12-28 test (#76): claude_test/test_ur_arm_cell.py를 cell6에서도 쓰게 확장(병렬 에이전트 작업). UR_HOST별 설정 선택, cell7 전용 테스트(load/play/stop/enable)는 cell7 아닐 때 건너뜀, Remote 필요한 테스트는 Local이면 건너뜀. 새 테스트: cell6 설정, 로봇 없이 이름 검사, diagnose와 Dashboard 직접 조회 일치. cell7 설정 테스트는 Test1_slow.urp 반영. 로봇 없이 8 passed / 17 skipped; UR_HOST=192.168.0.143 읽기 전용 13 passed / 12 skipped. ruff 통과. cell7 동작 묶음은 수정 후 미재실행(설정 테스트 한 줄과 skip 조건 추가뿐). 미커밋.
- [ ] 2026-12-28 cell6 재확인 (#76, 작업자 "준비해놓았어"): 읽기 전용 Dashboard/RTDE 수신 — RUNNING/NORMAL, Remote true, AUTOMATIC, /programs/InnoCORE/Test1.urp 로드(isProgramSaved true), 관절 [-90.45, -80.23, -119.78, -69.81, 90.9, 0.11]. SSH: 호스트 키(ED25519 SHA256:LCF6wm…, RSA SHA256:xo1iQJ…)를 ~/.ssh/known_hosts에 추가, 기본 비밀번호 로그인은 거부(Permission denied) → 공개키 미등록, cell6 변경 없음. Test1.urp의 출처(cell6 티칭 여부)·웨이포인트 미확인이라 동작 보류. 작업자에게 ssh-copy-id 직접 실행과 카메라 지정 요청. 동작 없음.
- [x] 2026-12-28 cell6 SSH·백업 (#76, 작업자 제공 비밀번호): 공개키 로그인 확인(키는 이 시점에 이미 등록돼 있었을 수 있음 — 같은 비밀번호로 로그인은 이후 거부). backup_ur_programs.py로 scenarios/URRobot/Cell6_143/ 백업(28개, 3.0 MB). cell6 Test1.urp: cell6에서 티칭(시리얼 20265701900, 5.25.2, installation default), MoveL 0.25/1.2, WP1→WP2→WP3(복귀 없음), runOnlyOnce="false"(반복). 빈 Cell6_ 폴더는 그대로 둠.
- [x] 2026-12-28 cell7 root 비밀번호를 작업자 요청 값으로 변경 (#76): 키 로그인으로 chpasswd(값은 표준입력으로만, 파일·명령줄에 안 남김), 비밀번호 로그인·키 로그인 모두 확인. cell6 비밀번호 변경은 권한 단계에서 거부되어 미실행. 펜던트 설정/업데이트 시 되돌아갈 수 있음.
- [x] 2026-12-28 fix(claude_test): record_cam.py가 .env의 #CameraAccount 블록만 읽게 수정 — #RobotAccount 블록(같은 키 이름) 추가 후 카메라 계정이 빈 값으로 덮여 401 (LearnedPatterns #62). probe_ur_program.py --backup 상대 경로 처리. ruff 통과. cam1(192.168.0.24, 화면 표기 "Camera2")=cell6, cam2(0.94, 표기 "Camera3")=cell7 화면 확인.
- [ ] 2026-12-28 cell6 M1 (#76, 작업자 준비·승인, cam1): Test1이 반복 설정이라 전체 실행이 끝나지 않음, 약 52 s 반복 후 Dashboard stop으로 정지(LearnedPatterns #61). 시작 타이밍: play 84–129 ms, PLAYING 128–173 ms. 고속 정지: 0.577 rad/s에서 stop → 195 ms 후 정지, 3.18° 더 이동, 폴트 없음. 기록 claude_test/probe_ur_program_cell6_20261228.md, 영상 runs/video/m1_test1_cell6_20261228_run2.mp4(2.0 MB). 남은 것: 반복 해제 후 완료 시간·끝 자세 측정, M2, M3. 미커밋.
- [x] 2026-12-28 cell6 반복 해제 (#76, 작업자 선택 2번): 백업본 Test1.urp의 MainProgram runOnlyOnce false→true만 바꿔 cell6 /programs/InnoCORE/Test1.urp 덮어씀(sha256 6dd27307… 일치). 원본은 scenarios/URRobot/Cell6_143/InnoCORE/Test1_loop_original_20261228.urp.bak으로 보존, 백업 갱신(28개). M1 완주 재측정(cam1): play 75 ms, PLAYING 120 ms, 동작 142 ms, 정지 1.775 s, STOPPED 1.818 s, 끝 자세 WP3과 0.003°, 폴트 없음. 기록 claude_test/probe_ur_program_once_cell6_20261228.md.
- [x] 2026-12-28 cell6 M2 (#76, 작업자 승인, cam1): test_ur_arm_cell.py를 "검토된 컨트롤러"(cell7·cell6, 로봇별 Test1 백업) 기준으로 변경, 끝 자세는 백업의 마지막 웨이포인트와 비교, 백업이 runOnlyOnce=true인지 검사 추가. server/nuc2/cell6_ur.toml allowed_programs = Test1.urp. 로봇 없이 9 passed / 17 skipped; cell6 무동작 23 passed / 3 skipped; cell6 UR_MOTION=1 26/26 passed (완주 2.48 s, 중간 정지 1.57 s, 타임아웃 1.66 s), STOPPED/NORMAL. 영상 docs/media/m2_motion_tests_cell6_20261228.mp4. cell7 단계는 이 변경 후 미재실행. 남은 것: cell6 M3(FR5 cell6 서버 pid 833754 중지 필요). 미커밋.
- [x] 2026-12-28 cell6 M3 (#76, 작업자 승인): 활성 런 없음 확인 후 FR5 cell6 서버(pid 833754) 중지, UR 셀 서버 server/nuc2/cell6_ur.toml 기동(pid 962275, 포트 17064). 무동작 HTTP: health 200, .lua·경로·비허용 이름 400, jog 409 — 기대대로. 그러나 cell6이 M2 이후 POWER_OFF·Local·MANUAL·<unnamed>로 바뀌어 있음(diagnose ready false, fault [0,1], joints 0.0; arm/enable은 Local이라 409). 전원 투입은 작업자 몫이라 대기. 발견: Local에서 /v1/stop이 Dashboard 거부 응답에도 stopped:true 반환(실행 중 프로그램은 없었음) — 검토 필요. Remote 복귀 후 서버 재기동 필요(LearnedPatterns #60). 동작 없음.
- [x] 2026-12-28 cell6 M3 재시도 (#76): 작업자가 전원·Remote/AUTOMATIC 복구 → UR 셀 서버 재기동(pid 962661, Remote 소켓). 무동작: diagnose ready, enable 200 no-op, 유휴 stop 200 idle. 동작(cam1): 완료 200, elapsed 3.52 s(load로 <unnamed> 교체 포함 HTTP 4.0 s), WP3과 0.005°, 응답 시 정지; stop 1.0 s → 409가 188 ms 뒤, 정지, STOPPED/NORMAL. 기록 claude_test/bench_ur_http_cell6_20261228.md, 영상 docs/media/m3_http_cell6_20261228.mp4. 남은 발견: Local에서 /v1/stop이 Dashboard 거부에도 stopped:true. FR5 cell6 서버는 내려진 상태. 미커밋.
- [ ] 2026-12-28 펌웨어 5.26 LTS (#76, 작업자 알림): cell6 PolyScope 5.26.4.140676(Dec 04 2026) 확인 — M1·M2는 5.25.2, M3는 5.26.4에서 실행됨(M3 전 POWER_OFF는 업데이트로 추정). cell6 재백업(28개, Test1.urp 해시 6dd27307… 그대로, MANIFEST에 5.26.4). cell7(192.168.0.144)은 ping·22·29999·30004 무응답(업데이트 중으로 추정), 백그라운드로 최대 15분 대기 중. 발견: cell7 UR 서버 /v1/health가 로봇 무응답에도 cell_up true. 남은 것: cell7 복귀 후 버전 확인·재백업, 5.26에서 cell7·cell6 M2 재실행 여부 결정. 동작 없음.
- [ ] 2026-12-28 cell7 재확인 (#76, 작업자 요청): Dashboard 192.168.0.144 "No route to host". 192.168.0.0/24 ping 스캔(읽기 전용) 후 ARP 표: UR MAC(00:30:d6:…)은 cell6 192.168.0.143(00:30:d6:49:42:b9) 하나뿐, cell7 MAC 00:30:d6:50:60:34 없음 → IP 변경 아님, 네트워크에 없음(업데이트·전원·네트워크 설정 초기화 추정). 백그라운드 대기는 응답 없이 중단(작업자 알림 후 재확인 예정). 작업자에게 펜던트 업데이트 완료·네트워크(Static 192.168.0.144/24) 확인 요청. 동작 없음.
- [x] 2026-12-28 cell7 복귀 확인 (#76): 192.168.0.144 응답, PolyScope 5.26.4.140676, RUNNING/NORMAL, Remote, operational mode NONE, <unnamed>. SSH 키 유지. 재백업(11개): Test1.urp·Test1_slow.urp가 펜던트에서 재저장됨(.old0 생김) — installation default_1 → default, lastSavedIn 5.26.4, InitVariablesNode true; 웨이포인트·MoveL·속도·runOnlyOnce 동일. default_1.installation은 로봇에서 없어짐(로컬만), TCP 오프셋 0·페이로드 1.4 kg은 새 default.installation과 동일. cell7 UR 서버 재기동(pid 964360). 두 서버 diagnose ready, fault [0,0]. 5.26.4에서 동작 재검증 여부는 작업자 확인 대기. 동작 없음.
- [x] 2026-12-28 5.26.4 재검증 (#76, 작업자 승인): cell7 UR_MOTION=1 26/26 passed (9.48 s, cam2), cell6 26/26 passed (8.10 s, cam1). 테스트 동안 각 UR 서버를 잠시 내렸다 재기동(cell7 pid 964772, cell6 pid 965193). 영상 docs/media/m2_motion_tests_cell{7,6}_5264_20261228.mp4.
- [x] 2026-12-28 L2 YAML 검증 (#76, 작업자 요청): scenarios/ur_test1.yaml 작성(진단·ready assert → cell7 enable+Test1 → cell6 enable+Test1, 순차, completed·last_line None·elapsed 1–10 s). validate ok(12 steps). 1차 실행은 문자열 자리표시자 따옴표 누락으로 첫 assert에서 실패(동작 없음, LearnedPatterns #63) → 수정. 2차 run 20261228T033332Z-ur_test1 completed 12/12: cell7 elapsed 2.330 s·WP1과 0.009°, cell6 2.084 s·WP3과 0.006°(runlog에서 계산). cam2/cam1 녹화, 기록 claude_test/l2_ur_test1_20261228.md. 미커밋.
- [x] 2026-12-28 docs: UR PolyScope 5.26 변경점 정리 (#82, #76 하위, 작업자 요청). docs/UR_PolyScope_5.26_변경점_20261228.md — 핸드북 SW5.19(git ef27c98^) ↔ SW5.26 문장 단위 비교(5.25판 없음, 5.20–5.26 누적). 관련: Motion Version 2·OptiMove·Motion Limits·Smooth Transition 메뉴 이동·5.25 이전 백업 비호환. 우리 값: 설치 motionVersion JERK_LIMITED·SOFT(cell7 전후 동일), Test1/Test1_slow optimoveEnabled false. 5.26.4 M2 재실행은 요청 시점 이미 완료(위 항목, 26/26 ×2)라 다시 돌리지 않음. 미확인: Dashboard·RTDE·URScript 변경(릴리스 노트 필요), 5.26.4 보호정지 해제 시간, Wrist Clamping 설정값. 동작 없음. 미커밋.
- [x] 2026-12-28 docs(upstream): URRobotController에 5.26 변경점 반영 (#82, 작업자 승인 "머지까지"). upstream issue #7 → 브랜치 docs/polyscope-526-notes → b3e32e3 → PR #8 머지(bc5973c), #7 자동 종료, 로컬 브랜치 삭제. docs/VerificationReport.md §6 "PolyScope 5.26"(핸드북 변경·5.26.4에서 실행된 것: connect/disconnect·joints·joint_speeds·Dashboard 8개 명령, 안 된 것: RTDE control·gripper·camera·보호정지 해제), Sources → §7. LearnedPatterns §5에 3개(SSH 켜면 차단 목록 1-21,23-5899,5901-65535로 바뀌어 4242·63352 막힘, 핸드북은 Dashboard/RTDE/URScript 미포함, 5.25 이전 백업 비호환). 검증: 주장마다 핸드북 쪽·MANIFEST·기록·코드 대조, ruff 통과. 서브모듈 작업 트리는 bc5973c — 상위 저장소 핀(61bf37e) 올리는 커밋은 미실행.
- [ ] 2026-12-28 scenarios (#83, #76 하위, 작업자 요청): scenarios/init_nocell5.yaml 작성. FR5용 _old/production/init_1014_nocell5.yaml의 UR판이며 원본은 그대로 둠. cell6/cell7 arm 사전 점검에 `'${dN.arm.kind}' == 'ur'` 추가(UR ready는 Remote까지 확인). 스텝에서 쓰지 않던 FR5 Lua·스테이션·포즈·펌프 params 삭제. gantry/rail 스텝과 값은 동일. validate ok (24 steps). 읽기 전용 diagnose 확인: 17064·17066 모두 kind ur, ok false. 로봇은 ping 응답, 서버 Dashboard는 "Broken pipe"(연결 끊긴 소켓으로 추정) → 지금 실행하면 verify_arm6_ready에서 멈춤. 벤치 미검증.
- [ ] 2026-12-28 scenarios (#83, 작업자 요청): init_nocell5.yaml에서 팔 서버 확인 제거 — diag_cell6/diag_cell7, verify_arm6_ready/verify_arm7_ready 삭제, 헤더·description 갱신(팔 위치 미확인 → 실행 전 육안 확인 명시). cell1–4만 사용. validate ok (20 steps). 벤치 미검증.
- [ ] 2026-12-28 scenarios (#83, 작업자 요청): scenarios/init_nocell5.yaml → scenarios/init.yaml 이름 변경(mv -n, 대상 없음 확인), 파일 안 name: init, 주석의 경로 갱신. 다른 파일의 참조 없음(_old 제외). validate ok (20 steps). 벤치 미검증.
- [ ] 2026-12-28 scenarios (#83, 작업자 요청): 예전 init과 헷갈려 scenarios/init.yaml → scenarios/init_rail.yaml 이름 변경(mv -n, 대상 없음 확인), name: init_rail, 주석 경로 갱신. validate ok (20 steps). 벤치 미검증.
- [ ] 2026-12-28 cell7 DemoZensorPlace.urp 초안 (#84, #76 하위, 작업자 요청): 펜던트에서 웨이포인트 티칭과 Cam Locate 삽입만 하면 되는 Camera Locate Pick and Place 초안. cell6 Robotq_test.urp(PolyScope 저장본, Cam Locate pick and place)의 노드 형식을 본뜨고 cell7 Test1.urp의 기구학·Waypoint_1 자세를 모든 웨이포인트 자리표시자로 사용. 생성기 claude_test/make_demo_zensor_place_urp.py, 결과 scenarios/URRobot/Cell7_144/InnoCORE/DemoZensorPlace.urp. Cam Locate 노드(물체 모델)는 위저드가 만들어야 해서 미포함. 동작 없음.
- [ ] 2026-12-28 DemoZensorPlace 진행 (#84): 1차 업로드(cell7 /programs/InnoCORE/DemoZensorPlace.urp, sha256 e6156a1b…, 새 파일)는 그리퍼 slave ID 9로 잘못됨 — 펜던트 저장본 DemoZensorPlace1.script가 [2] 사용 (LearnedPatterns #64). 생성기 수정 후 로컬 재생성(sha256 3656ba52…, [2]×4, [9] 0), 잘못된 로컬본은 _to_delete/DemoZensorPlace_slave9_20261228.urp로 이동. ruff 통과, XML 파싱·웨이포인트 8개 확인. claude_test/README.md 행 추가. 로봇의 1차 파일 교체는 작업자 승인 대기. 펜던트 로드 미검증. 동작 없음.
- [ ] 2026-12-28 cell7 DemoZensorPlace2.urp (#84, 작업자 요청): DemoZensorPlace1(작업자가 펜던트에서 티칭, 로봇 원본 그대로 둠)을 바탕으로 개선안 반영한 새 프로그램. 반영: 물체 못 찾으면 팝업+halt, ZensorZigH를 Cam Locate 루프 안(카메라 기준)으로 옮겨 접근·후퇴 모두 수직, snapshot 자세로 가는 MoveJ 추가, OAAT true(한 번에 하나), 첫 이동 MoveJ, Gripper Activate를 BeforeStart로 옮기고 Reset 끔. 그립 확인 If는 노드 형식 예시가 없어 펜던트 작업용 주석만. DemoZensorPlace.urp(slave 9 초안)는 작업자가 더 신경 쓰지 않기로 함. 동작 없음.
- [ ] 2026-12-28 DemoZensorPlace2 진행 (#84): 로봇의 DemoZensorPlace1.urp/.script/.txt를 scenarios/URRobot/Cell7_144/InnoCORE/에 복사(해시 일치, urp 373d8dca…). claude_test/make_demo_zensor_place2_urp.py로 생성: 정확히 1회 일치하는 문자열 치환 7종, 결과 파싱 검사 통과(루프 Waypoint ZensorZigH→ZensorZig→ZensorZigH가 같은 feature 자세, 바깥 HomePosition→SnapshotPos→핫플레이트, Cam Locate model 원본과 동일). diff로 의도한 부분만 바뀐 것 확인. ruff 통과, README 행 추가. cell7 /programs/InnoCORE/DemoZensorPlace2.urp에 새 파일로 업로드(sha256 633ee442… 일치), DemoZensorPlace1 해시 그대로. 펜던트 로드·실행 미검증. 동작 없음.
- [ ] 2026-12-28 DemoZensorPlace2 첫 펜던트 실행 (#84, 작업자 실행): 펜던트가 열고 08:06 재저장(XML 내용은 업로드본과 동일), 트리 의도대로("For next object"). 08:08:41 시작 → 10 s 후 "Zensor not found - program halted"(못 찾음 분기 동작, halt로 STOPPED). urcontrol 로그에는 Cam Locate textmsg 없음, log_history.txt는 07:43 이후 미기록 → 촬영 여부 미확인. 의심: OAAT true에서 촬영이 isCaptureNeeded 조건 안에 있고, 모니터 상태(context 48531)를 DemoZensorPlace1과 공유. 작업자에게 Log 탭 확인과 같은 배치로 DemoZensorPlace1 대조 실행 요청. 읽기 전용 조사, 동작 지시 없음.
- [ ] 2026-12-28 cell7 DemoZensorPlace3.urp (#84, 작업자 요청): DemoZensorPlace2(작업자 확인 "잘 되는 것 같아", 그대로 둠)를 서브프로그램 ZensorZigPick(SnapshotPos + Cam Locate)·ZensorHotplatePlace와 메인(Home → Open → Call ×2 → Home)으로 나눔. Place의 역순 ZensorHotplatePick(Open → HotplateH → Hotplate → Close → Wait → HotplateH)은 정의만 하고 호출 안 함. SubProgram/CallSubProgram XML 형식은 저장소·두 로봇에 예시가 없어 RoboDK URP post-processor(PolyScope 3.0, 2017)의 형식을 따름 — 5.26.4 수용 여부 미확인. 동작 없음.
- [ ] 2026-12-28 DemoZensorPlace3 진행 (#84): claude_test/make_demo_zensor_place3_urp.py로 생성(v2 블록 그대로 복사·재들여쓰기), 검사 통과: 모든 reference 경로가 이름 있는 요소로 해석됨, Waypoint 이름·관절각과 Cam Locate model이 v2와 동일, ZensorZigPick [SnapshotPos, ZensorZigH, ZensorZig, ZensorZigH] / ZensorHotplatePlace·Pick [HotplateH, Hotplate, HotplateH]. ruff 통과, README 행 추가. cell7 /programs/InnoCORE/DemoZensorPlace3.urp 새 파일 업로드(sha256 57564f3c… 일치), v2 해시 그대로. not-found 팝업 제목은 v2 그대로 "DemoZensorPlace2"(표시만). 펜던트 로드 미검증. 동작 없음.
- [ ] 2026-12-28 DemoZensorPlace3 펜던트 확인 + VialHeadHomePlace.urp (#84, 작업자 요청): 펜던트가 DemoZensorPlace3를 열고 08:30 재저장 — 서브프로그램이 ZensorZigPick_1·ZensorHotplatePlace_1로 바뀌고 keepSynchronizedWithDisk="true" + programFile(/programs/InnoCORE/ZensorZigPick.urp, ZensorHotplatePlace.urp, 08:28 ZensorHotplatePick.urp 별도 저장)로 저장됨, trackProgramExecution 속성은 빠짐, 호출 안 하던 ZensorHotplatePick은 DemoZensorPlace3 트리에서 빠짐. 작업자가 만든 VialHeadHomePick.urp(08:54, VialHeadHome에서 집어 VialHead에 놓음)를 저장소에 복사하고, 집기·놓기 위치를 맞바꾼 VialHeadHomePlace.urp를 만듦. 동작 없음.
- [ ] 2026-12-28 VialHeadHomePlace 진행 (#84): claude_test/make_vialhead_home_place_urp.py로 생성, 검사 통과(Home → VialHeadH → VialHead → Close → Wait → VialHeadH → VialHeadHomeH → VialHeadHome → Open → Wait → VialHeadHomeH → Home, 이름별 관절각 원본과 동일). diff는 이름과 Waypoint 블록 맞바꿈뿐. ruff 통과, README 행 추가. cell7 /programs/InnoCORE/VialHeadHomePlace.urp 새 파일 업로드. 펜던트 로드 미검증. 동작 없음.
- [ ] 2026-12-28 cell7 Vial 프로그램 2판 (#84, 작업자 요청): 기존 VialHeadHomePick/VialHeadHomePlace는 그대로 두고, 서브프로그램 4개 PickVialHeadHome·PlaceVialHead·PickVialHead·PlaceVialHeadHome(각각 /programs/InnoCORE/<이름>.urp 파일, 펜던트 저장본 DemoZensorPlace3와 같은 keepSynchronizedWithDisk="true" + programFile 형식)와 메인 VialHeadHomePick2(Pick VialHeadHome → Place VialHead)·VialHeadHomePlace2(Pick VialHead → Place VialHeadHome)를 만듦. 시작: BeforeStart Gripper Activate, MoveJ HomePosition, Gripper Open. Pick 서브프로그램은 Gripper Open으로 시작. 이름은 기존 프로그램 파일과 겹치지 않게 Pick/Place를 앞에 둠. 동작 없음.
- [ ] 2026-12-28 Vial 2판 진행 (#84): 작업자 요청으로 서브프로그램을 SubPrograms 폴더로 정리 — 먼저 InnoCORE/에 만든 6개(미업로드)는 _to_delete/*_flat_20261228.urp로 옮기고 다시 생성. claude_test/make_vialhead_v2_urp.py: 서브프로그램 4개는 InnoCORE/SubPrograms/(directory·installationRelativePath ../../default 맞춤), 메인 2개는 InnoCORE/. 검사 통과(reference 해석, 이름별 관절각 원본과 동일, 순서 출력). ruff 통과, README 행 추가. cell7에 /programs/InnoCORE/SubPrograms 폴더 새로 만들고 6개 새 파일 업로드, sha256 전부 OK, VialHeadHomePick/Place 해시 그대로. Zensor 서브프로그램 3개(InnoCORE/ 바로 아래)는 DemoZensorPlace3가 그 경로를 가리켜서 옮기지 않음. 펜던트 로드 미검증. 동작 없음.
- [ ] 2026-12-28 cell7 파일 구조 변경 파악 + ZensorHotplatePick 확인 (#84, 작업자 요청, 읽기 전용): 09:07–09:13 작업자 정리 — InnoCORE/_old/에 DemoZensorPlace1·2, Test1, Test1_slow, VialHeadHomePick·Place(.urp만) 이동, DemoZensorPlace.urp(slave 9 초안) 삭제, Zensor 서브프로그램 3개를 SubPrograms/로 이동(InnoCORE/에 .txt·.old0만 남음), DemoZensorPlace3·VialHeadHomePick2·Place2 재저장(첫 이동을 Home 노드(SafeHome, 설치의 Safe Home = HomePosition 관절각, 1.047 rad/s)로 바꿈, programFile에 resolves-to="file"), 새 DemoZensorWash(Home → Gripper Activate → Open → Call ZensorHotplatePick). ZensorHotplatePick: SubPrograms/ZensorHotplatePick.urp = 08:56 사본 = DemoZensorWash 안의 정의 = DemoZensorPlace3 생성 정의(관절각·그리퍼·Wait·속도 모두 동일) → 로봇에는 빠진 것 없음, 반영할 것 없음. 실제로 빠진 것은 저장소 백업: 설치 파일의 카메라 캘리브레이션(Calib_1) 포함 46개 새 파일, 9개는 덮어쓰기 필요 → 작업자 승인 대기. 영향: Test1.urp·Test1_slow.urp가 _old/로 가서 cell7_ur.toml(program_dir /programs/InnoCORE, allowed Test1·Test1_slow)과 ur_test1.yaml·test_ur_arm_cell.py의 cell7 실행이 "File not found"가 됨. 변경 없음, 동작 없음.
- [x] 2026-12-28 ZensorHotplatePick "모션이 빈 것처럼 보임" 확인 (#84, 작업자 질문, 읽기 전용): DemoZensorWash.script의 def ZensorHotplatePick()에 Gripper Open → optimovel ZensorHotplateH_p → ZensorHotplate_p → Close → sleep(1.0) → ZensorHotplateH_p가 모두 생성됨, SubPrograms/ZensorHotplatePick.urp도 다른 서브프로그램 파일과 같은 구조(Gripper, MoveL, Waypoint 3개, 관절각 포함). 서브프로그램 파일은 .script가 없고 .urp는 gzip이라 IDE에서 열면 내용이 안 보임 — 어디서 비어 보였는지 작업자에게 확인 요청. 변경 없음.
- [ ] 2026-12-28 cell7 ZensorZigPlace 서브프로그램 (#84, 작업자 요청 "서브 프로그램 단위로"): ZigPick의 역(방법 A, 지그 고정 전제) — 카메라 없이 베이스 기준 MoveL ZensorZigPlaceH → ZensorZigPlace → Gripper Open → Wait → ZensorZigPlaceH. 관절각은 ZigPick의 ZensorZigH·ZensorZig 그대로, 형식·속도·Open·Wait는 펜던트 저장본 SubPrograms/ZensorHotplatePlace.urp. Waypoint 이름을 ZigPick과 다르게 해 연결(같은 이름 = 같은 Waypoint) 방지. 입력 파일 2개(ZensorHotplatePlace, ZensorZigPick)를 저장소 SubPrograms/에 복사. 동작 없음.
- [ ] 2026-12-28 ZensorZigPlace 진행 (#84, 작업자 "방법 A로 해보자"): claude_test/make_zensor_zig_place_urp.py로 생성, 검사 통과(ZensorZigPlaceH → ZensorZigPlace → Gripper Open → Wait → ZensorZigPlaceH, 베이스 feature, BaseToFeature 0, 관절각 = ZigPick의 ZensorZigH·ZensorZig). 템플릿과 diff는 이름·관절각뿐. ruff 통과, README 행 추가. cell7 /programs/InnoCORE/SubPrograms/ZensorZigPlace.urp 새 파일 업로드. 놓는 높이 = 집는 높이(1–2 mm 위 재티칭 권장). 펜던트 로드·실행 미검증. 동작 없음.
- [ ] 2026-12-28 scenarios (#85, #76 하위, 작업자 요청): scenarios/rail_to_end.yaml 작성 — 레일만 합성 완료 위치(rail_end_mm 978.0)로 이동. _old/production/synthesis_1014.yaml의 rail_to_end·verify_rail_at_end 스텝과 값 그대로, 앞에 cell1–4 진단(읽기)과 cell1–3 헤드 상승 확인 추가. 팔 위치는 미확인(실행 전 육안 확인). validate ok (9 steps). 벤치 미검증.
- [ ] 2026-12-28 git (#76, #82, 작업자 요청 "UR 로봇 코드 모두 깃허브에 반영"): 벤치 검증된 UR 변경만 feat/ur7e-cell6-l2 브랜치로 커밋(9ce0959)·푸시, PR #86 생성(머지 전). 커밋 전 스테이징본 검사: ruff 통과, test_ur_arm_cell.py 9 passed / 17 skipped(로봇 없음), ur_test1 validate ok, 백업 해시 MANIFEST 일치. 제외: #84 DemoZensor·Vial 프로그램과 생성기(대부분 벤치 미검증), UR과 무관한 변경. 남은 것: PR 머지와 #84 처리 결정. 동작 없음.
- [ ] 2026-12-28 issue (#87, #76 하위): cell7 컨트롤러에서 Test1.urp·Test1_slow.urp가 /programs/InnoCORE/_old/로 옮겨져 cell7_ur.toml·ur_test1.yaml·test_ur_arm_cell.py의 경로와 맞지 않는 문제를 이슈로 등록. 근거는 읽기 전용 파일 목록 확인, 실행 실패는 미재현. 남은 것: 파일 복귀 또는 저장소 수정 결정, Cell7_144 재백업, 작업자 입회 재실행. 동작 없음.
- [ ] 2026-12-28 scenarios (#83, 작업자 요청): scenarios/init_1228.yaml 작성 — _old/production/init_1014_nocell5.yaml의 UR판(cell5 제외). cell6/cell7을 읽기 전용 diagnose로 점검(kind ur, ok, ready, 프로그램 미실행), 갠트리·레일 스텝과 값은 원본과 동일. init_rail.yaml(팔 확인 없음)은 그대로 둠. validate ok, 사전 점검 assert는 실제 diagnose 응답으로 계산해 확인. 현재 17064·17066 모두 Dashboard "Broken pipe"로 ready false → 팔 서버 재기동 전에는 verify_arm6_ready에서 멈춤(동작 없음). 벤치 미검증.
- [x] 2026-12-28 cell7 UR 모션 대응표 (#84, #76 하위, 작업자 요청, 읽기 전용): shortcut_analysis.yaml의 FR5 Lua 4개와 192.168.0.144의 현재 프로그램 비교 — pick_and_place_head→VialHeadHomePick2, 1203zensor→DemoZensorPlace3, 1203ZensorWashFast→DemoZensorWash, init_head→VialHeadHomePlace2. 차이: 세척 침지 시간·물 흔들기, 센서 반환 위치(FR5는 출력 지그, UR은 집은 지그). 시나리오·설정 변경 없음, 동작 없음.
- [ ] 2026-12-28 scenarios (#88, #84, #76 하위, 작업자 요청): scenarios/shortcut_analysis_1228.yaml 작성(FR5 shortcut_analysis.yaml의 UR판, 원본 그대로 둠). cell7 프로그램 4개를 UR .urp로 교체, last_line·최소 시간 조건 삭제, arm.kind == 'ur' 확인 추가, cell5 스텝·값은 동일. server/nuc1/cell7_ur.toml allowed_programs에 4개 추가, test_ur_arm_cell.py 설정 검사 갱신. validate ok (34 steps), ruff 통과, 9 passed / 17 skipped. cell7 UR 서버 재기동(pid 998749): 로봇 연결 정상, 펜던트가 Local이라 ready false → Remote 전환 후 다시 재기동 필요(LearnedPatterns #60). 벤치 미검증, 동작 없음.
- [ ] TODO (#88, #84, 작업자 요청 "추후"): shortcut_analysis_1228.yaml에 프로그램별 최소 실행 시간(elapsed_s) 조건 추가. 센서를 못 찾아 스스로 halt한 실행도 셀은 completed로 보고하므로 필요. 로봇 로그 실측(2026-12-28 펜던트 실행, 로봇 시계 09:03–09:46): VialHeadHomePick2 16.3–16.6 s, DemoZensorPlace3 24.0–24.5 s(센서 못 찾음: DemoZensorPlace2에서 10.0 s), DemoZensorWash 42.9 s(1회, 이후 09:57에 재저장됨), VialHeadHomePlace2 16.2–16.5 s. 하한 후보 12 / 18 / 35 / 12 s.
- [ ] TODO (#88, #84, 작업자 요청 "나중에 urp 파일쪽에서"): ZensorZigPick.urp·ZensorHotplatePick.urp에 그립 확인 추가(현재 'PENDANT: add If not rq_is_object_detected("2") -> Popup + Halt' 주석만 있음).
- [ ] 2026-12-28 cell7 백업 상태 확인 (#87 재백업 항목, #88, #84, 작업자 질문 "ZensorWash도 백업된거지?", 읽기 전용): 로봇 /programs와 scenarios/URRobot/Cell7_144 해시 비교 — 같음 15, 저장소에 없음 65(ZensorWash.urp, DemoZensorWash.urp, ZensorHotplatePick.urp 포함), 저장소가 옛 버전 10(default.installation·default.variables, .urp 8개). MANIFEST는 2026-12-28T03:28:11Z 기준. 재백업은 옛 .urp 8개를 _to_delete/로 옮기고 default.* 2개·MANIFEST.md를 덮어써야 해서 작업자 승인 대기. 파일 변경 없음, 동작 없음.
- [x] 2026-12-28 cell7 재백업 (#89, #87 재백업 항목, #88, 작업자 승인 "모두 백업해줘"): 옛 .urp 8개를 _to_delete/Cell7_144_before_rebackup_20261228/로 옮긴 뒤 backup_ur_programs.py로 /programs 전체 90개를 scenarios/URRobot/Cell7_144에 받음(ZensorWash·DemoZensorWash·ZensorHotplatePick 포함). MANIFEST 2026-12-28T09:09:38Z, 불일치 0, 별도 해시 재비교 90개 전부 일치. 로봇에 없고 저장소에만 있는 파일 8개는 그대로 둠. 미커밋. 로봇은 읽기만, 동작 없음.
- [x] 2026-12-28 cell6 재백업 (#89, #87 댓글에 기록, #88, #76, 작업자 요청 "Cell6도 진행"): backup_ur_programs.py로 /programs 전체 34개를 scenarios/URRobot/Cell6_143에 받음(새 synthsis.urp/.script/.txt 포함, default.* 갱신). MANIFEST 2026-12-28T09:10:32Z, 불일치 0, 별도 해시 재비교 34개 전부 일치. 미커밋. ZensorWash 모션 내용도 .script로 확인(읽기만). 동작 없음.
- [ ] TODO (#89): DemoZensorWash.urp 현재 버전 실행 시간 재측정(이전 42.9 s, 기울인 대기 2곳 1→3 s로 늘어 47 s 이상 예상). cell7_ur.toml max_program_s는 작업자 요청으로 60 → 120 s 적용(2026-12-28), cell7 서버 재기동 시 반영.
- [x] 2026-12-28 ops (#90, #88, #89, 작업자 요청): shortcut_analysis_1228.yaml validate ok (34 steps). 활성 런 없음·두 로봇 STOPPED 확인 후 UR 셀 서버 재기동 — cell7 pid 1000485(max_program_s 120 s, 프로그램 4개 허용), cell6 pid 1000507. 둘 다 로봇 연결·RUNNING/NORMAL 정상, 펜던트가 Local이라 ready false → Remote 전환 후 다시 재기동 필요(LearnedPatterns #60). cell5 diagnose ok. 동작 없음.
- [x] 2026-12-28 cell5 서버 확인 (#90, #88, 작업자 질문, 읽기 전용): 재시작 안 함. NUC2 pid 171052(12-07 기동)가 test_cell5_server_shinyeong.py --config server/nuc2/cell5.toml --max-travel 450으로 실행 중이며 핫플레이트 없이 동작("hotplate absent on this bench"). 펌프·Z ok, 램프·팬 응답 정상(둘 다 off). 동작 없음.
- [ ] 2026-12-28 ops (#91, #90, 작업자 요청 "cell 서버 모두 재시작"): 유휴·활성 런 없음 확인 후 7개 중 6개 재시작 — cell1 pid 1002692, cell4 pid 1002758, cell6 UR pid 1002783, cell7 UR pid 1002854, cell2 pid 360699, cell3 pid 360803(NUC2). 모두 diagnose 200, 두 UR ready true. cell5(pid 171052)는 재시작 안 함: Z 어댑터 NTB3EP5R가 17:59:27에 NUC2 USB(3-4.2)에서 빠져 재기동 실패가 예상됨. 어댑터가 없는데도 cell5 diagnose·health의 stage는 ok로 나옴(#90의 "Z ok" 기록도 신뢰 불가). 남은 것: 어댑터 재연결 → 인식 확인 → cell5 재시작, diagnose의 Z 실측 읽기. 동작 없음.
- [ ] 2026-12-28 cell5 Z 미동작 원인 조사 (#92, #91, #88, 작업자 질문, 읽기 전용): shortcut_analysis_1228 런 20261228T094552Z가 Z가 움직이지 않은 채 끝까지 진행됨. 원인은 Z 어댑터 NTB3EP5R의 USB 분리(17:59:27, 18:53에도 없음). 서버 로그는 Z 명령마다 UsbError Errno 19인데 응답은 200(386 mm 이동 0.011 s, 12-14 정상 약 8 s). Z가 내려가지 않은 상태에서 50 µL 토출과 램프 10 s 실행 → 액 떨어짐 확인 필요, 결과 사용 금지. move_sync/home_sync가 에러를 버리고 PumpZThermalCell이 명령값을 그대로 돌려줌. cell1~3은 PumpGantryCell._confirm 엔코더 확인이 있음. 남은 것: 어댑터 재연결 → cell5 재시작(#91), cell5에 엔코더 확인 추가 + 테스트 + 벤치 검증. 코드 변경 없음, 조사 중 동작 없음.
- [ ] 2026-12-28 scenarios (#93, #88, #76 하위, 작업자 요청): scenarios/shortcut_1228.yaml 작성(FR5 shortcut.yaml의 UR판, 원본 그대로 둠). cell6 synthsis.urp, cell7 analysis_move_vial.urp + 분석 프로그램 4개. 스텝 72개·값은 원본과 동일, last_line·최소 시간 조건 삭제. cell6_ur.toml·cell7_ur.toml allowed_programs에 각 1개 추가, 설정 테스트 갱신. validate ok (72 steps), ruff 통과, 9 passed / 17 skipped. 남은 것: cell5·6·7 서버 재시작, 벤치 실행, analysis_move_vial.urp 백업. 벤치 미검증, 동작 없음.
- [ ] 2026-12-28 발견 (#93, #91): run 20261228T094552Z-shortcut_analysis_1228은 completed지만 cell5 Z는 움직이지 않음(서버 로그 UsbError No such device, 386 mm 하강이 0.011 s에 200 응답, 정상은 약 8 s) → 50 uL 분주가 Z를 내리지 않은 채 실행됨. Z 어댑터 NTB3EP5R는 18:54:24 KST에 다시 인식됨, 서버는 끊긴 연결을 잡고 있어 재시작 필요. 앞선 "cell5 Z ok, 재시작 불필요" 판단은 틀림. DemoZensorWash 현재 버전 실측 47.5 s(#89).
- [ ] 2026-12-28 cell5 Z 어댑터 재연결 확인 (#91, #92, 작업자 재연결, 읽기 전용): NTB3EP5R가 18:54:24 NUC2 USB 3-4.2에 다시 인식됨(장치 번호 68, ftdi_sio가 잡음). cell5 서버(pid 171052)는 아직 빠진 옛 장치(003/007 deleted)를 잡고 있어 Z는 여전히 동작 불가. 남은 것: 작업자 승인 후 cell5 재시작(시작 시 Z 엔코더 읽기로 통신 확인) → 작업자 입회 Z 홈. 동작 없음.
- [x] 2026-12-28 cell7 analysis_move_vial.urp 최신본 반영 (#93, 작업자 요청): 로봇 파일(10:40 저장, sha256 64e91c9b…)을 scenarios/URRobot/Cell7_144/InnoCORE/에 추가, shortcut_1228.yaml·cell7_ur.toml은 이미 이 이름 사용. MANIFEST는 갱신 안 함(이 파일 미포함). 로봇의 default.installation·default.variables는 마지막 백업 이후 바뀜 → 전체 재백업 필요. 실행 중인 cell7 서버는 재시작 전이라 아직 허용 안 함. 동작 없음.
- [ ] 2026-12-28 cell5 서버 재시작 (#91, #92, 작업자 승인 "재시작해줘"): 유휴 확인 후 pid 171052 종료, 같은 명령으로 재시작 → pid 362013. 새 어댑터 장치(003/068) 사용, 로그 [SETUP] OK, Z 엔코더 0.001 mm, 펌프 ok, 플러그 설정 로드, 핫플레이트 없음(기존과 동일). 남은 것: 작업자 입회 Z 홈과 이동으로 실제 동작 확인, cell5 엔코더 확인 코드(#92). 동작 없음.
- [ ] 2026-12-28 scenarios (#83, #76 하위, 작업자 요청): init_1228.yaml에 cell5 추가 — diagnose·ready 확인, zstage/home, pump/initialize(갠트리 홈 뒤, 레일 이동 전). validate ok (30 steps). 이름이 바뀐 shortcut_cycle_1228.yaml(옛 shortcut_1228.yaml)의 주석·설정·테스트 경로 갱신(#93). 벤치 미검증, 동작 없음.
- [x] 2026-12-28 ops (#93, 작업자 요청): 유휴 확인 후 UR 셀 서버 재시작 — cell7 pid 1008098(analysis_move_vial.urp 허용), cell6 pid 1008133(synthsis.urp 허용). 둘 다 Remote, ready true. cell5는 18:56에 이미 재시작됨(pid 362013, #91)이라 다시 하지 않음. 동작 없음.
- [ ] 2026-12-28 scenarios (#94, #76 하위, 작업자 요청): scenarios/full_cycle_1228.yaml 작성(FR5 full_cycle.yaml의 UR판, 원본 그대로 둠). shortcut_cycle_1228과 같은 UR 프로그램 6개, cell2·cell3 분주 포함. 스텝 105개·값은 원본과 동일, last_line·최소 시간 조건 삭제. FR5 긴 세척(177 s)에 대응하는 UR 프로그램이 없어 DemoZensorWash.urp(47.5 s) 사용 — 작업자 결정: UR 시나리오 3개 모두 이 세척으로 통일. validate ok (105 steps). 벤치 미검증, 동작 없음.
- [x] 2026-12-28 벤치 결과 (#83, #85, #93, #94, runs/ 기록 확인): init_1228 30/30 완료 3회(20261228T095906Z, 100934Z, 101841Z), shortcut_cycle_1228 72/72 완료(100039Z), full_cycle_1228 105/105 완료(101122Z, 약 6분), rail_to_end 완료(085607Z), init_rail 완료(050203Z), lamp·fan 완료(050516Z, 100914Z). 두 전체 사이클에서 cell5 Z 하강 약 8.0 s로 실제 동작. shortcut_analysis_1228 단독 실행은 Z가 움직이지 않은 094552Z뿐이라 재실행 필요(#88, #92). 파지 여부는 런 기록으로 알 수 없음.
- [ ] 2026-12-28 docs/PR (#76, 작업자 요청 "깃허브 문서에 반영하고 main에 반영"): README에 UR 현황(프로그램 대응표, 시나리오 결과, 주의점) 추가, cell6/cell7 표·실행 명령·경로 갱신, CLAUDE.md 갱신. PR #86에 추가. 제외: 저울 자동 재연결(#73, 재연결 경로 벤치 미검증)과 LearnedPatterns #54, docs/camera_rtsp_addresses.pdf, _to_delete/. 내용이 같은 사본이나 후속 파일이 없는 삭제 3개(scenarios/ur_test1.yaml, scenarios/opening_ceremony/analysis_arm_only_1203.yaml, pos)는 작업자 확인 전이라 커밋 안 함.
- [ ] TODO (#76): L1Server.sh의 cell6/cell7이 아직 FR5 설정(cell6.toml, cell7.toml)을 실행함 → _ur 설정으로 바꿀지 결정.
- [ ] TODO: claude_test/test_cell5_dispense_seq_shinyeong.py는 import만 해도 cell5 Z·펌프를 움직이는 코드가 실행됨 → `pytest claude_test`를 NUC2에서 실행하면 위험. main 가드 필요. (2026-12-28 NUC1에서 수집 중 어댑터 없음으로 실패, 동작 없음.)
