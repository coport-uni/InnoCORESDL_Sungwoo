# InnoCORESDL

**A self-driving laboratory (SDL), one layer at a time.** This repository
teaches two lab computers (NUC1, NUC2) to run chemistry-lab hardware —
syringe pumps, motorized stages, a balance, a hotplate, an IR lamp — from
**scenario files** instead of a human clicking buttons.

## Quick Start — switch a fan on and off from a scenario file

The smallest real run on this bench: a **scenario file** (a YAML list of
steps) asks the **orchestrator** (the program that reads scenarios) to
tell **cell5's server** (the program that owns cell5's devices) to switch
the drying fan on for 5 seconds and off again. Nothing moves, nothing
heats; the only device that changes state is the fan's smart plug.

![cell5's fan switched on for 5 s and off by fan.yaml, seen by lab camera cam2](docs/media/quickstart_fan_20261222.gif)

*The run below, filmed by lab camera cam2 on 2026-12-22 (the fan is on
the right; the robot arm does not move). Full-resolution video:
[`docs/media/quickstart_fan_20261222.mp4`](docs/media/quickstart_fan_20261222.mp4)
(2560x1440, 13.5 s, 4.7 MB).*

**You need:** the bench LAN (`192.168.0.x`); NUC2 with cell5's devices
plugged in, including the fan's Tapo smart plug at `192.168.0.77`; and the
plug account file `external/SmartPlugController/secure.env`, which is not
in git (ask the bench owner).

```bash
# 1. Both NUCs: get the code and its dependencies (Python 3.12)
git clone --recurse-submodules https://github.com/coport-uni/InnoCORESDL_Sungwoo.git
cd InnoCORESDL_Sungwoo
conda activate sdl
pip install -r requirements.txt

# 2. NUC2: start cell5's server (port 17062) and leave it running
cp server/nuc2/cell5.toml.example server/nuc2/cell5.toml   # first time only
python -m server --config server/nuc2/cell5.toml

# 3. NUC1, a new terminal: check that cell5 answers and the fan is off
curl -s http://192.168.0.120:17062/v1/health
curl -s http://192.168.0.120:17062/v1/fan/state

# 4. NUC1: check the scenario without touching anything, then run it
python -m orchestrator validate scenarios/fan.yaml
python -m orchestrator run scenarios/fan.yaml
```

**What you should see:** `validate` prints `fan: ok (8 steps)`, and `run`
prints this (recorded on the bench, 2026-12-22):

```text
run 20261222T090432Z-fan started (8 steps)
  [ok ] fan_state_before  cell5/fan/state  0.182s
  [ok ] fan_on  cell5/fan/switch  0.429s
  [ok ] verify_fan_on  assert/assert  0.0s
  [ok ] fan_hold  wait/wait  5.018s
  [ok ] fan_off  cell5/fan/switch  0.421s
  [ok ] verify_fan_off  assert/assert  0.0s
  [ok ] fan_state_after  cell5/fan/state  0.194s
  [ok ] verify_fan_ended_off  assert/assert  0.0s

run 20261222T090432Z-fan: completed
```

The fan spins up within about a second of `fan_on` and, once switched
off, coasts for several seconds before it stops. The plug saying "on" is
not proof the fan turned, so look at the fan.

Each run leaves a record under `runs/<UTC>-fan/` (not in git). To stop
the server, press `Ctrl-C` in its terminal. The sections below explain
the layers, the other cells, and the scenarios that move hardware; read
"Safety gaps" before running any of those.

---

## Current state (2026-12-28): UR arms on cell6 and cell7

Both Fairino FR5 arms have been replaced by UR7e arms, and the FR5 motions
the full cycle used have UR counterparts
([#76](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/76)):

| Cell | Job | FR5 Lua program | UR program (`/programs/InnoCORE/`) | Run time |
|---|---|---|---|---|
| cell6 | vial onto the balance | `Task1_original` | `synthsis.urp` | 10.8-13.9 s |
| cell7 | vial to the analysis holder | `pick_and_place_vial` | `analysis_move_vial.urp` | 21 s |
| cell7 | head onto the vial | `pick_and_place_head` | `VialHeadHomePick2.urp` | 17 s |
| cell7 | sensor to the hotplate (camera) | `1203zensor` | `DemoZensorPlace3.urp` | 24 s |
| cell7 | sensor wash | `1203ZensorWash` / `1203ZensorWashFast` | `DemoZensorWash.urp` | 47 s |
| cell7 | head back | `init_head` | `VialHeadHomePlace2.urp` | 17 s |

The UR wash is one dip in KOH and one in water. The long FR5 wash (177 s)
was not ported.

| Scenario | What it does | Last bench run (2026-12-28) |
|---|---|---|
| `scenarios/init_1228.yaml` | home cell1-5; run it first | completed, 30/30 steps |
| `scenarios/full_cycle_1228.yaml` | full cycle, cell1-3 dispense | completed, 105/105 steps, 6 min |
| `scenarios/shortcut_cycle_1228.yaml` | full cycle, only cell1 dispenses | completed, 72/72 steps, 5 min |
| `scenarios/shortcut_analysis_1228.yaml` | analysis stage only | completed, 34/34 steps, **but cell5's Z did not move** ([#92](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/92)); not re-run on its own |

Start the arm servers with the `_ur` configs and put both pendants in
Remote first. After a Local to Remote change, restart the arm server.

**Watch every run.** `completed` means the program ended, not that it
picked anything up:

- No program checks its grip, and if the camera finds no sensor the
  program stops itself while the scenario goes on (#88).
- cell5 can answer 200 for a Z move that did not happen (#92). The real
  386 mm descent takes about 8 s.

The controllers' programs are backed up in `scenarios/URRobot/`, and the
FR5 programs and teaching points in `scenarios/FRRobot/`. Older scenarios
are in `scenarios/_old/`; those that move an arm need the FR5.

---

If you have never seen a system like this, start with the picture:

```mermaid
graph TB
    YAML["📄 Scenario file (YAML)<br/><i>'home the axis, heat to 40 C,<br/>hold 2 min, switch off'</i>"]
    ORCH["🧠 L2 Orchestrator (:17100)<br/>reads the scenario, calls cells over HTTP,<br/>pauses for operator confirmation"]
    CELL["🔌 L1 cell servers (one per cell)<br/>a small web API in front of each<br/>group of devices"]
    DRV["⚙️ Drivers (external/ submodules)<br/>speak each device's serial/LAN protocol"]
    HW["🔬 Hardware<br/>pumps, motors, balance,<br/>hotplate, IR lamp"]

    YAML --> ORCH -->|"HTTP /v1"| CELL --> DRV --> HW
```

Each layer only talks to the one below it. The orchestrator (**L2**) never
touches a serial port — it only speaks HTTP to the cell servers (**L1**),
and each cell server is the *single owner* of its devices' ports. That one
rule prevents two programs from fighting over the same cable.

---

## The bench (who runs what, and where)

Two NUCs share this one repository; only their config files differ.
Measured bench addresses (2026-07-28): **NUC1 = 192.168.0.126**,
**NUC2 = 192.168.0.120**.

```mermaid
graph TB
    subgraph NUC1["🖥 NUC1 — synthesis (192.168.0.126)"]
        C1["cell1 · Cell A (:17054)<br/>pump + XZ gantry<br/>(1 X + 2 synced Z motors)<br/>⚠ gantry verified · pump missing"]
        C4["cell4 (:17060)<br/>MINAS A6 linear rail +<br/>the Phase's single balance<br/>✅ bench-verified"]
    end

    subgraph NUC2["🖥 NUC2 — analysis (192.168.0.120)"]
        C2["cell2 · Cell B (:17056)<br/>clone of Cell A"]
        C3["cell3 · Cell C (:17058)<br/>clone of Cell A"]
        C5["cell5 · Cell 5 (:17062)<br/>pump* + single Z motor +<br/>IKA hotplate + IR lamp<br/>⚠ Z/hotplate/lamp verified · pump missing"]
    end

    ORCH["🧠 Orchestrator (:17100)<br/>one process, anywhere on the LAN"]
    ORCH -->|HTTP| C1
    ORCH -->|HTTP| C4
    ORCH -->|HTTP| C2
    ORCH -->|HTTP| C3
    ORCH -->|HTTP| C5
```

\* Cell 5's syringe pump is not on the bench yet — its config simply omits
the `[pump]` table and the cell serves the other three devices, answering
HTTP 409 for pump requests.

### What each cell contains

A **cell** is one server owning one group of devices. Four shapes exist
(`cell/` has one Python class per shape); cells sharing a shape differ
only by config.

| Cell | NUC · port | Shape (class) | Devices inside | Status |
|---|---|---|---|---|
| **cell1** (Cell A) | NUC1 · 17054 | pump + gantry (`PumpGantryCell`) | Runze SY-01B syringe pump (*not on the bench* — optional `[pump]` table) · XZ gantry: 1× X (FTDI `NTAMU6TO`) + 2× **synchronized** Z MKS SERVO57D motors (`A10PUO5V` / `A10PUO5W`, `mks_motor`, FTDI/CAN, paired-Z interlock) | ⚠ **gantry bench-verified; cell incomplete — no pump** |
| **cell2** (Cell B) | NUC2 · 17056 | pump + gantry (`PumpGantryCell`) | identical clone of Cell A — different USB serials only | built, no bench run |
| **cell3** (Cell C) | NUC2 · 17058 | pump + gantry (`PumpGantryCell`) | identical clone of Cell A | built, no bench run |
| **cell4** | NUC1 · 17060 | balance + linear (`BalanceLinearCell`) | MINAS A6 linear rail (`LinearMotorController`, RS-485) · the Phase's **single** Entris-II balance (`entris_ii`, Sartorius CDC) that shuttles under cell1–3 to weigh each dispense | ✅ **bench-verified** |
| **cell5** (Cell 5) | NUC2 · 17062 | pump + Z + thermal (`PumpZThermalCell`) | syringe pump (*not fitted yet* — optional `[pump]` table) · **one** MKS SERVO57D as a standalone Z axis (`mks_motor`, FTDI `NTB3EP5R`) · IKA RCT digital hotplate (`HotplateController`, STM32 VCP, direct USB port) · IR lamp on a Tapo P110M plug (`SmartPlugController`, LAN `192.168.0.237`) | ⚠ **Z + hotplate + lamp bench-verified; cell incomplete — no pump** |
| **cell6** | NUC1 · 17064 | UR arm (`UrArmCell`) | UR7e, **synthesis stage**, controller at `192.168.0.143` (PolyScope 5.26.4). Runs a `.urp` program **stored on the controller**, picked from an allow-list | ✅ **bench-verified** — in `full_cycle_1228.yaml`, 2026-12-28 |
| **cell7** | NUC1 · 17066 | UR arm (`UrArmCell`) | UR7e, **analysis stage**, controller at `192.168.0.144` (PolyScope 5.26.4). Runs a `.urp` program **stored on the controller**, picked from an allow-list; Robotiq Hand-E + wrist camera | ✅ **bench-verified** — five programs in `full_cycle_1228.yaml`, 2026-12-28 |

Special properties per cell worth remembering:

- **cell1–3**: the two Z motors always move together through the
  driver's paired-Z desync interlock — the highest-stakes subsystem.
- **cell4**: holds the *only* balance in the Phase, and its `stop()` is
  currently a no-op (GAP-1).
- **cell6/cell7**: the only cells with **no serial device** — the arm is
  reached over the LAN. Their action set is not a pose interface: a
  request names a program the controller already holds (`.urp` on the
  UR arms, `.lua` on the FR5 arms they replaced), and
  the *controller* executes it. `/v1/arm/program` is the one route the
  server does **not** hold its command lock across, so `/v1/stop` still
  answers while a program runs.

  Two things this path cannot do, and both matter more than they sound.
  It **cannot bound where the arm goes** — the program's first move
  starts from wherever the arm is toward a point taught inside a script
  L1 never reads. And a `200` **does not mean the arm arrived
  anywhere**: with no expected end pose to compare against, it means the
  controller returned to idle unfaulted and the encoder answered. Judge
  `joints_deg` yourself if the end pose matters.

  The **hardware e-stop button is the stop that counts**. On the FR5
  cell6 the SDK's own safety-stop check reads a state stream that controller does
  not serve, so it can never see one (LearnedPatterns #40). Do not put
  cell6 and cell7 in the same scenario `parallel` block until their
  reach overlap has been measured (GAP-8).

  A `lerobot-replay` path lived here until 2026-08-11 and was removed —
  it worked, but it kept this machine inside the arm's real-time loop
  and could only express recorded motions. `LearnedPatterns.md` #47 has
  the reasoning and what it was better at; `docs/SPEC_ARM_REPLAY_CELL.md`
  keeps the design for whoever needs VLA policy rollouts back.
- **cell5**: the only cell that **heats** — uniquely, its `stop()` also
  kills the heater, the stirrer, and the lamp, not just motion.

All hardware drivers are git submodules under `external/` — see
[`external/SUBMODULES.md`](external/SUBMODULES.md).

---

## Status — what is actually proven

**One cell is complete; two more run everything they physically have.**
All three were brought up on 2026-07-28, each completing real scenarios
through the full L1 + L2 stack.

**cell4 and cell1 are finished cells.** cell4's shape has no pump by
design, so nothing is missing from it. cell1 completed its pump
bring-up on 2026-07-29: the SY-01B is back on the bench, its L2 pump
scenario (`demo_pump_cycle.yaml`) ran on hardware with the liquid
transfer confirmed by eye, and ~30 cycles of fresh solution primed the
line (`claude_test/smoke_cell1_pump_20260729.md`) — on top of the XZ
gantry proven the day before. cell5 still defines a syringe pump that
is **not on the bench**; what is proven there is its Z axis, hotplate
and lamp. cell2–3 are built and unrun; they are clones of cell1 and
need only their own adapter serials.

| Layer | State |
|---|---|
| L1 cell5 (Z + hotplate + lamp) | those three devices **bench-verified on NUC2** — see the ladder below. **Pump not fitted: cell incomplete** |
| L1 cell4 (balance + linear rail) | **complete and bench-verified on NUC1** — identity, status, tare, weigh, home, move. The only cell with no missing device |
| L1 cell1 (XZ gantry) | gantry **bench-verified on NUC1** — 4/4 runs, 116 steps, 0 failures. **Pump not fitted: cell incomplete** |
| L1 cell2–3 | code complete, no bench run (clones of cell1) |
| L1 `/v1` server | 26 routes, serving cell1, cell4 and cell5 against real devices |
| L2 orchestrator | registry, client, validator, engine (`wait_s`, `until:`), runlog, `/v1`, CLI — **79 tests**, plus real runs on three cells |
| Deployment | systemd template + Docker Compose, **never deployed as a service** (bench runs used the venv directly) |

### How cell4 was verified

`demo_weigh_at_position.yaml` completed **15/15** (run
`20260728T111725Z`): zero the balance, carry it 50 mm, weigh a vial at
25.7424 g, return. What the run settled:

| Question | Answer |
|---|---|
| Can cell4 weigh somewhere other than where it settles? | **Yes.** Carrying the balance 50 mm and back shifted a 25.7 g reading by **0.0039 g** |
| How fast is a settled weight read? | ~1.2 s (stream 2.6 lines/s, consecutive-3 spread median 0.0005 g) |
| How fast is a 50 mm move? | ~6 s |
| Is the RS485 link reliable? | **No** — see the EMI note under Bench notes. Reads survive it; moves abort on it, deliberately |

Every number there is a bench measurement. The 79 tests touch no
hardware, which is the point: they cannot tell you any of this.

### How cell1's gantry was verified (the gantry only — cell1 has no pump)

The same ladder as Cell 5, with two extra rungs the gantry needed — the
adapters had to be made reachable at all, and each motion *class* was
driven by hand before any scenario was allowed to chain them:

```mermaid
flowchart LR
    A["1 · Make it reachable<br/>udev rule: unbind ftdi_sio,<br/>open /dev/bus/usb"] -->
    B["2 · Identity<br/>preflight: 3/3 adapters,<br/>X = NTAMU6TO"] -->
    C["3 · L1 read-only<br/>diagnose, status,<br/>409 on pump + linear"] -->
    D["4 · One move at a time<br/>by hand over curl:<br/>home, X out/back, Z down/up"] -->
    E["5 · Dry run<br/>validate: zero<br/>devices touched"] -->
    F["6 · L2 step-mode<br/>operator confirms<br/>each step"]
```

Rung 4 mattered most. Homing was commanded before anything else, then a
single 50 mm X move — that one move was the test of whether X's
`coord_invert` was right, because the wrong sign drives the axis into its
own limit switch instead of away from it. Only after each motion class had
been watched individually was L2 allowed to run them in sequence.

Two scenarios, **four runs, 116 steps, zero failures** — the stair run
three times on purpose, because one run cannot calibrate a tolerance.

| Run | Scenario | Steps | Result |
|---|---|---|---|
| `20260728T115546Z` | `demo_gantry_step` — X out/back 50 mm, then Z | 23 | ✅ |
| `20260728T115738Z` | `demo_gantry_stair` — origin → (50,50) → (100,100) → (150,150) → origin | 31 | ✅ |
| `20260728T120806Z` | `demo_gantry_stair` (repeat) | 31 | ✅ |
| `20260728T120935Z` | `demo_gantry_stair` (repeat) | 31 | ✅ |

| Question | Answer |
|---|---|
| Does a commanded 50 mm actually travel 50 mm? | **Yes** — worst increment error **0.094 mm** over 20 waypoints |
| How close does an axis land? | worst residual **0.145 mm** immediately after the move; `/v1/status` reads the same waypoint within **0.001 mm** once the servo settles |
| Do the paired Z motors stay together? | **Yes** — worst spread **0.020 mm**, including at 150 mm depth |
| How repeatable is homing? | X lands on **0.0006 mm every time**, identical across all three runs |
| How long? | home 5.7 s; the three stair waypoints 3.4 / 5.2 / 7.1 s (duration scales with travel, since Z fully retracts before each X traverse) |

**The gantry path is never diagonal.** `move_gantry` runs up → X → down
whenever the X target changes, so Z retracts fully between waypoints and
the head never traverses X while lowered.

**A `200 OK` from `gantry/move` means the encoder was read**, not that a
command was accepted — the cell confirms every move by reading the axis
back and raises if it did not arrive, could not be read, or if the Z pair
ended apart. That check exists because the opposite was true earlier the
same day: the cell returned the position it had been *asked* for, so an
unpowered gantry would have answered `200 OK` with `x_mm: 50.0`
(LearnedPatterns #24).

**What the scenarios assert is the distance travelled, not the endpoint.**
Each check subtracts the previous waypoint's encoder reading from the
current one and requires the difference to be 50 mm. An axis that was
already at the target — or one that never moved at all — passes an
endpoint check and fails this one. It is also the more stable measurement:
one run carried a persistent +0.145 mm X offset between waypoints while
its step-to-step increment stayed within 0.001 mm of 50, because a
constant offset cancels under subtraction (LearnedPatterns #33).

Every waypoint is read **twice** — once from `gantry/move`'s response,
once from a separate `GET /v1/status` — and the two differ by up to
0.145 mm as the servo settles between them. That disagreement is the
point: under the bug above, both would have returned the same cached
number and agreed to every decimal. Exact agreement between two supposedly
independent reads is the thing to distrust (LearnedPatterns #34).

Four defects surfaced during this bring-up, none of them from a failed
run: a documented adapter serial that was not on the bench (#22), a
pre-flight that reported a permission error as a missing device (#23), the
fabricated position above (#24), and a schema bound that rejected the
acceleration value both upstream reference scripts use — which also
exposed that the dry run never checked numeric bounds at all (#25). The
full account is [issue #14](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/14).

### How Cell 5's three fitted devices were verified (no pump)

Verification climbed a ladder — each rung earns the next. Nothing moves
until a human at the bench says so:

```mermaid
flowchart LR
    A["1 · Identity<br/>lsusb / udevadm:<br/>which device is which"] -->
    B["2 · L1 probes<br/>read-only GETs:<br/>diagnose, state ×10, lamp"] -->
    C["3 · Dry run<br/>orchestrator validate:<br/>zero devices touched"] -->
    D["4 · Gated real run<br/>operator confirms, then<br/>the scenario executes"]
```

1. **Device identity** — Z motor = NTREX USB2CAN FTDI serial `NTB3EP5R`;
   hotplate = STM32 VCP `0483:5740` (auto-detected); IR lamp = Tapo P110M
   at `192.168.0.237` (a bare IP the cell resolves by itself).
2. **L1 probes** — `GET /v1/diagnose` (pump correctly reported absent),
   `hotplate/state` ×10 = **10/10** after the USB fix (see bench rules),
   `lamp/state` over the LAN.
3. **L2 dry run** — `python -m orchestrator validate` on every scenario:
   0 issues. The validator checks each step against the live cell's own
   OpenAPI, so typos die here, not mid-run.
4. **Gated real runs** — submitted through the orchestrator API; the
   first hazardous step of each run waited for explicit operator
   confirmation. Every run ended with the cell safe (heater off, lamp
   off, Z parked at home) and wrote a full runlog under `runs/`:

| Run | Result | What it proved |
|---|---|---|
| `cell5_lamp_heat_40c` | ✅ 13/13 steps | lamp switching, 40 °C setpoint, poll-until-temperature, verified shutdown; an abort mid-poll killed heater+lamp immediately |
| `cell5_z_cycles` (50 mm) | ✅ 17/17 steps | homing (15.5 s), three 0↔50 mm strokes (~3.6 s each), re-home |
| `cell5_final` | ✅ 21/21 steps | home → 400 mm → home, then lamp+heater to 40 °C, **2-minute dwell at temperature**, verified all-off |

What one of those runs looks like on the wire:

```mermaid
sequenceDiagram
    actor Op as Operator
    participant O as Orchestrator (:17100)
    participant C as cell5 (:17062)
    participant HW as Hardware

    Op->>O: POST /v1/runs (scenario)
    O->>C: GET /openapi.json  (dry-run check)
    O-->>Op: paused — "next step energizes hardware"
    Op->>O: confirm
    O->>C: POST /v1/lamp/switch {enabled: true}
    C->>HW: Tapo plug ON (LAN)
    O->>C: POST /v1/hotplate/temperature {celsius: 40}
    O->>C: POST /v1/hotplate/heater {enabled: true}
    loop until plate ≥ 39 °C (poll every 5 s)
        O->>C: GET /v1/hotplate/state
    end
    Note over O: wait_s 120 — dwell at temperature
    O->>C: POST /v1/hotplate/heater {enabled: false}
    O->>C: POST /v1/lamp/switch {enabled: false}
    O-->>Op: completed — runlog written
```

### Safety gaps you must know before touching hardware

| | |
|---|---|
| **GAP-9** | `POST /v1/stop` **cannot interrupt a command already in flight** — on any cell. It waits for the same lock the move holds; measured 4.2 s late on a 5 s move. L2's abort inherits this. (`until:` polls are the exception — they re-acquire the lock per read, so an abort cuts them off immediately, as the bench confirmed.) |
| **GAP-1** | cell4's `stop()` is a no-op even when it does run. |
| **No alarm visibility** | the MINAS driver cannot read or clear an amp alarm, so `diagnose()` reports `stage.ok: true` on an amp that has tripped and de-energised its servo. The front panel is the only alarm indicator ([#15](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/15)). |

**Consequence: the physical e-stop is the only stop.** Both gaps, with
their measurements and proposed fixes, are in
[`docs/L1_AUDIT.md`](docs/L1_AUDIT.md).

### Two known faults deliberately left open

Both are understood, reproduced and documented; neither is being fixed
yet, and running the bench with them open is a decision rather than an
oversight.

**[#13](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/13) — the
amp jams its own RS485 link.** Deferred to a later bench session, because
the fix is electrical (grounding and termination, see the note below) and
not something software can close. Meanwhile the link is *usable*, not
fixed: reads are absorbed by the driver's reconnect, and a move that
straddles a drop is stopped and failed rather than resumed. So a run can
still abort partway on a link drop. Re-run it; that is the abort rule
working.

**[#15](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/15) — the
driver cannot read an amp alarm.** Left open on purpose: developing the
alarm read means *reproducing* an alarm, and the only alarm this bench
knows how to raise is Err16.0 — driving the rail into its mechanical stop
until the motor overloads. That is not a thing to do repeatedly to a servo
for the sake of a nicer error message.

The operator carries this one instead. **If moves stop having any effect
while the amp still answers `/v1/diagnose` normally, read the amp's front
panel** — that combination means an alarm, and software will keep
reporting `stage.ok: true` throughout. Recovery is in the bench note
below. If the alarm read is implemented later, decode the response against
the manual rather than by provoking the amp.

---

## Repository state (2026-09-17)

Everything below is on `main` as of PR
[#34](https://github.com/coport-uni/InnoCORESDL_Sungwoo/pull/34)
(merge `86425c8`). The branch it came from, `test/cell1-pump-bench`, is
deleted; `main` is the only line of work.

### What landed since the 2026-07 bring-up

| Area | State | Evidence |
|---|---|---|
| **cell1 pump** (SY-01B, 125 µL syringe) | ✅ re-verified on the bench 2026-08-27; `demo_pump_cycle.yaml` runs 20 cycles (`remaining_cycles: 19`) | ToDo.md "cell1 pump re-verified", `claude_test/smoke_cell1_pump_*.md` |
| **cell2 / cell3 pumps** | pump support in the NUC2 launcher; each cell refuses a pump whose `?202` serial is not its own (cell2 = 50487, cell3 = 30308) | commits `870a279`, `ef68eec`, `56d7c9f`; `demo_pump2_cycle.yaml` / `demo_pump3_cycle.yaml` (21 / 22 cycles after the 2026-09 retune) |
| **cell6 / cell7 arms** (FR5) | `ArmCell` with `arm/enable`, `arm/jog_joint`, `arm/program`; replay + jog bench-verified 2026-08-11; the `.lua` **program path is NOT bench-verified** ([#31](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/31)) | `claude_test/smoke_arm_*.md`, `claude_test/probe_arm_lua_*.md`, `docs/SPEC_ARM_LUA_PROGRAM.md` |
| **Taught positions** | rail station + gantry X/Z for the vials under cell1/2/3, re-taught 2026-09-13 and 2026-09-15 (cell3 Z interference fixed) | `claude_test/taught_positions_shinyeong.md` |
| **Synthesis chain scenarios** | the multi-cell sequences (rail → gantry → pump, with and without the arm) lived under `scenarios/shinyeong_test/` (what remains is in `scenarios/_old/shinyeong_test/`); `test_synthesis_noarm` and `test_synthesis_to_analysis` are **dry-run only** | `scenarios/_old/shinyeong_test/` |
| **cell4 one-step move** | alternative launcher that runs a whole station move as one PID step instead of stopping every ~250 mm; **NOT bench-verified** | `claude_test/test_cell4_server_shinyeong.py` |
| **Gravimetric CV check** | designed, not run: tare once, N dispenses onto the balance, statistics from `run.jsonl` | ToDo.md "NEXT: gravimetric check" |
| Tests | `pytest claude_test`: **162 passed**; `ruff check` clean (2026-09-17) | PR #34 `## Testing` |

Still open, unchanged: GAP-9 / GAP-1 (software stop cannot preempt),
[#13](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/13)
RS485 EMI, [#15](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/15)
amp alarm read, GAP-8 (cell6 + cell7 reach overlap unmeasured). A
sibling branch `feat/pump-single-cycle-scenario` still exists on origin
with two commits whose text differs from what `main` took; it was never
opened as a PR.

---

## Controlling the system over HTTP (curl, a website, a script)

Both layers are plain HTTP + JSON, so anything that can send a request
can drive the bench: `curl`, a browser page, a Node/Python script. A
remote run of one YAML file has four parts, and this section walks
them in order:

1. **start the cell servers** the YAML names (the one step that is not
   HTTP — a server is a process on the NUC that owns the USB ports);
2. **read each cell server's state** to know the hardware is there;
3. **run the YAML remotely** through the orchestrator and confirm the
   first motion;
4. **read the run's state** while it executes, and pause / abort it.

Two rules do not change however you connect. **Go through the
orchestrator (`:17100`) for anything that moves**: it validates the
scenario against each cell's live OpenAPI, holds one run at a time (a
second `POST /v1/runs` is a **409**), writes the runlog, and pauses
before the first motion step until you confirm. **The physical e-stop
is the only stop**: `abort` ends the run and broadcasts `/v1/stop`, but
a command already in flight completes first (GAP-9), and cell4's stop
is a no-op (GAP-1).

Addresses in the examples: NUC1 = `192.168.0.126` (cell1 `:17054`,
cell4 `:17060`, cell7 `:17066`), NUC2 = `192.168.0.120` (cell2 `:17056`,
cell3 `:17058`, cell5 `:17062`, cell6 `:17064`), orchestrator `:17100`
on NUC1. Use `127.0.0.1` when you are on the same machine.

### 1. Start the cell servers the YAML needs

The header comment of every file in `scenarios/` lists its cells. A
cell server is one process per cell, started **on the NUC that owns the
USB ports**, so from elsewhere it is started over `ssh`. Two ways:

```bash
# (a) as the systemd template unit -- the instance name is the config
#     path with '/' written as '-' (deploy/systemd/cell@.service)
ssh sdl@192.168.0.126 'sudo systemctl start cell@nuc1-cell4'       # cell4 -> server/nuc1/cell4.toml
ssh sdl@192.168.0.126 'sudo systemctl start cell@nuc1-cell1'       # cell1
ssh sdl@192.168.0.120 'sudo systemctl start cell@nuc2-cell5'       # cell5

ssh sdl@192.168.0.126 "systemctl status 'cell@*' --no-pager"      # which are up
ssh sdl@192.168.0.126 'journalctl -u cell@nuc1-cell4 -n 50 --no-pager'   # its log
ssh sdl@192.168.0.126 'sudo systemctl stop cell@nuc1-cell4'        # stop (SIGINT, 30 s grace)

# (b) by hand, in a terminal on the NUC (or `ssh -t`), while bringing up
ssh -t sdl@192.168.0.126 'cd ~/workspace/InnoCOREServer/InnoCORESDL_Sungwoo && \
    .venv/bin/python -m server --config server/nuc1/cell4.toml'
```

One process per port: never start a unit and a hand-run server for the
same cell at once (CLAUDE.md folder rule 2). A cell whose `.toml` does
not exist yet needs `cp server/<nuc>/cellN.toml.example
server/<nuc>/cellN.toml` on that NUC first.

### 2. Read each cell server's state

Every `GET` under `/v1` is read-only and never gated. Three probes,
increasingly deep:

```bash
C4=http://192.168.0.126:17060      # cell4: rail + balance

curl -s $C4/v1/health              # process is up (no device touched, no lock)
curl -s $C4/v1/diagnose | python3 -m json.tool
#   per-device: {"ok": true/false, ...} -- the last gate that catches a
#   device which answers reads but will not move (arm: `ready` vs `fault`)
curl -s $C4/v1/status | python3 -m json.tool
#   {"weight_g": ..., "stage_x_mm": ..., "busy": false, "error": null,
#    "hotplate_c": null, "lamp_on": null, "joints_deg": null, ...}
#   fields a cell lacks are null; stage_x_mm carries cell4's rail
```

`diagnose` and `status` take the cell's device lock, so they queue
behind a move in flight — `health` never does.

The orchestrator does this for every registered cell in one call:

```bash
ORCH=http://192.168.0.126:17100

curl -s $ORCH/v1/health                     # {"ok":true,"version":"0.1.0","cells":7,"active_run":null}
curl -s $ORCH/v1/cells | python3 -m json.tool
#   [{"name":"cell4","nuc":"nuc1","base_url":"...:17060","reachable":true,"health":{...}}, ...]
#   a down server shows reachable:false + the connect error
curl -s "$ORCH/v1/cells?with_status=true"   # also each cell's /v1/status
```

A cell registered in `orchestrator/config.toml` but not started costs a
connect timeout on every probe and on every `stop` broadcast, so
comment it out there while its bench is powered down.

### 3. Run the YAML remotely

First the dry run: it checks every step against each cell's live
`/openapi.json` and touches no device. The scenario can be a **path on
the orchestrator's machine** or the **YAML text itself**, and `params`
overrides the file's `params:` block.

```bash
# by path (relative to the orchestrator's working directory)
curl -s -X POST $ORCH/v1/scenarios/validate \
  -H 'Content-Type: application/json' \
  -d '{"scenario_path": "scenarios/_old/demo_linear_move.yaml"}'
# -> {"ok": true, "scenario": "demo_linear_move", "issues": []}
# -> a cell that is not up: {"ok": false, "issues": [{"code": "cell_unreachable", ...}]}

# by inline YAML from YOUR machine, with a parameter override
curl -s -X POST $ORCH/v1/scenarios/validate \
  -H 'Content-Type: application/json' \
  -d "$(python3 -c '
import json, pathlib
print(json.dumps({
    "scenario_yaml": pathlib.Path("scenarios/demo_pump_cycle.yaml").read_text(),
    "params": {"volume_uL": 100.0},
}))')"
```

Then submit. The response is a **202** with the run id; the run starts
in the background and stops at the first hardware-acting step until
the operator confirms.

```bash
RUN=$(curl -s -X POST $ORCH/v1/runs \
  -H 'Content-Type: application/json' \
  -d '{"scenario_path": "scenarios/_old/demo_linear_move.yaml"}' \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["run_id"])')
echo $RUN                                   # e.g. 20260917T081200Z-demo_linear_move

# the same request with the YAML inline, every step gated (debugging)
curl -s -X POST $ORCH/v1/runs -H 'Content-Type: application/json' \
  -d "$(python3 -c '
import json, pathlib
print(json.dumps({
    "scenario_yaml": pathlib.Path("scenarios/_old/demo_linear_move.yaml").read_text(),
    "step_mode": True,
}))')"

# the operator is at the bench and the frame is clear -> confirm.
# Confirmation IS the resume call; there is no separate route.
curl -s -X POST $ORCH/v1/runs/$RUN/resume >/dev/null
```

`step_mode: true` pauses after **every** step (`resume` each time). A
`pause:` step inside the scenario ("load the vial") also parks the run
and is released with the same `resume`.

### 4. Read the run's state

`GET /v1/runs/{id}` is the whole picture: state, the step it is on,
what it is waiting for, every variable saved with `save_as`, and one
record per finished step.

```bash
curl -s $ORCH/v1/runs/$RUN | python3 -c '
import json,sys; r=json.load(sys.stdin)
print(r["state"], "|", r["step_index"], "/", r["total_steps"], "|", r["current_step"])
print("waiting for confirm:", r["pending_confirmation"])   # step id, or null
print("waiting for operator:", r["pending_pause"])         # the scenario text, or null
print("vars:", r["vars"])                                  # e.g. {"w1": {"weight_g": 25.7424, ...}}
for st in r["steps"]: print(" ", st)'
#   paused | 1 / 9 | home
#   waiting for confirm: home

# poll until it ends
while :; do
  S=$(curl -s $ORCH/v1/runs/$RUN | python3 -c '
import json,sys; r=json.load(sys.stdin); print(r["state"], r["current_step"])')
  echo "$S"; case "$S" in completed*|failed*|aborted*) break;; esac; sleep 2
done

# controls while it runs
curl -s -X POST $ORCH/v1/runs/$RUN/pause     # after the current step finishes, never mid-motion
curl -s -X POST $ORCH/v1/runs/$RUN/resume -H 'Content-Type: application/json' \
     -d '{"from_step": "move_out"}'          # optional rewind to a step id
curl -s -X POST $ORCH/v1/runs/$RUN/abort     # ends the run + broadcasts /v1/stop (GAP-9)

# history: live runs plus what is under runs/ on the orchestrator's disk
curl -s $ORCH/v1/runs | python3 -m json.tool
```

States: `validating` → `ready` → `running` ⇄ `paused` → `completed` /
`failed` / `aborted`. The `steps` records are the same lines the
orchestrator writes to `runs/<id>/run.jsonl`, so the measured numbers a
bench note needs are already in this response.

### A single device action, directly on a cell (commissioning only)

A cell server answers the same routes the scenarios use. There is no
operator gate and no runlog here, so keep it to single, watched
commands — the sort of thing rung 4 of the gantry ladder was.

```bash
C1=http://192.168.0.126:17054     # cell1: pump + XZ gantry
C5=http://192.168.0.120:17062     # cell5: Z + hotplate + lamp
C6=http://192.168.0.126:17064     # cell6: UR arm

curl -s -X POST $C4/v1/balance/tare
curl -s -X POST $C4/v1/linear/home
curl -s -X POST $C4/v1/linear/move -H 'Content-Type: application/json' -d '{"y_mm": 470.772}'

curl -s -X POST $C1/v1/gantry/home
curl -s -X POST $C1/v1/gantry/move -H 'Content-Type: application/json' \
     -d '{"x_mm": 260.0, "z_mm": 3.0, "speed_pct": 20, "accel_pct": 0}'
curl -s -X POST $C1/v1/pump/initialize -H 'Content-Type: application/json' -d '{"force": 2}'
curl -s -X POST $C1/v1/pump/cycle -H 'Content-Type: application/json' \
     -d '{"cycles": 1, "volume_uL": 125.0, "source_port": 1, "dispense_port": 2}'

curl -s -X POST $C5/v1/hotplate/temperature -H 'Content-Type: application/json' -d '{"celsius": 40.0}'
curl -s -X POST $C5/v1/hotplate/heater -H 'Content-Type: application/json' -d '{"enabled": true}'
curl -s -X POST $C5/v1/lamp/switch      -H 'Content-Type: application/json' -d '{"enabled": false}'

curl -s -X POST $C6/v1/arm/enable
curl -s -X POST $C6/v1/arm/jog_joint -H 'Content-Type: application/json' -d '{"joint": 1, "delta_deg": 10.0}'
curl -s -X POST $C6/v1/arm/program   -H 'Content-Type: application/json' -d '{"name": "Test1.lua"}'

curl -s -X POST $C1/v1/stop           # queues behind an in-flight command (GAP-9)
```

Every route, its body and its response schema is in each server's
`GET /openapi.json` (Swagger UI at `/docs`), which is also what the
orchestrator's dry run reads.

### The same four parts from a web page

A status panel with **Confirm** and **Abort** buttons is the four parts
above in `fetch`. Neither server sends CORS headers, so a page served
from another origin must sit behind a reverse proxy (nginx, Caddy) that
forwards `/orch` to the orchestrator and `/cell4` etc. to the cells —
or be served by that proxy from the same origin.

```html
<script>
const ORCH = "/orch";                       // -> http://192.168.0.126:17100

// 2. cell state: one call, every registered cell
const cells = async () => (await fetch(`${ORCH}/v1/cells`)).json();

// 3. run the YAML
async function submit(path) {
  const r = await fetch(`${ORCH}/v1/runs`, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({scenario_path: path}),
  });
  if (r.status === 409) throw new Error("a run is already active");
  return (await r.json()).run_id;
}
const confirm = id => fetch(`${ORCH}/v1/runs/${id}/resume`, {method: "POST"});
const abort   = id => fetch(`${ORCH}/v1/runs/${id}/abort`,  {method: "POST"});

// 4. run state
async function poll(runId, onUpdate) {
  for (;;) {
    const run = await (await fetch(`${ORCH}/v1/runs/${runId}`)).json();
    onUpdate(run);                    // run.state, run.current_step,
                                      // run.pending_confirmation, run.steps
    if (["completed", "failed", "aborted"].includes(run.state)) return run;
    await new Promise(res => setTimeout(res, 1000));
  }
}
</script>
```

Enable **Confirm** only while `run.pending_confirmation` (or
`run.pending_pause`) is non-null, and label **Abort** honestly — it
ends the run, it does not stop a move already under way. Part 1
(starting a server) stays outside the page: it is `ssh` + `systemctl`
on the NUC, not an HTTP call.

Python is one import away from the same thing:

```python
import httpx

orch = httpx.Client(base_url="http://192.168.0.126:17100/v1", timeout=10)
print([c["name"] for c in orch.get("/cells").json()["cells"] if c["reachable"]])
run = orch.post("/runs", json={"scenario_path": "scenarios/_old/demo_linear_move.yaml"}).json()
orch.post(f"/runs/{run['run_id']}/resume")          # operator confirmation
print(orch.get(f"/runs/{run['run_id']}").json()["state"])
```

---

## Writing a scenario

A scenario is plain YAML — data, never code. Steps run top to bottom;
each step is either a cell call, a check, a hold, or a poll:

```yaml
name: my_first_scenario
params:
  hot_c: 40.0

steps:
  - id: lamp_on                    # call a cell action
    cell: cell5
    action: lamp/switch
    body: {enabled: true}
    save_as: lamp                  # keep the response as a variable

  - id: check_lamp                 # assert — no device is touched
    assert: "${lamp.is_on} == True"

  - id: wait_hot                   # poll a read-only GET until true
    cell: cell5
    action: hotplate/state
    method: GET
    until: "${result.plate_c} >= ${params.hot_c} - 1.0"
    poll_s: 5.0
    timeout_s: 900.0

  - id: hold                       # local timed hold (abort cuts it short)
    wait_s: 120.0
```

Things worth knowing before your first scenario:

- **`validate` first, always**: `python -m orchestrator validate my.yaml`
  checks every action and body field against the cell's live OpenAPI
  without sending a single device command.
- **`until:` is GET-only** — a command that moves or heats something must
  never sit inside a retry loop.
- **Temperature conditions need tolerance** (`>= target - 1.0`): the IKA
  hotplate reports whole degrees and regulates just *under* its setpoint,
  so an exact `>= 40.0` may never come true even when the panel shows 40.
- **Never name a field `on`** — YAML 1.1 turns a bare `on:` into a
  boolean before the orchestrator ever sees it. Heater and lamp take
  `enabled` instead.
- The first step that moves, heats, or energizes anything **pauses the
  run until the operator confirms**. There is no flag to skip this.
- **`demo_pump_cycle`'s `remaining_cycles` is the total minus one** —
  cycle 1 is unrolled into asserted steps, the rest run in one
  `pump/cycle` call. For N total cycles set `remaining_cycles: N - 1`
  (29 → 30); setting it to N runs N + 1.
- **`init_force` is the pump's `Z<force>` homing code**, matched to the
  syringe size: `0` = full force (≥ 1 mL syringes), `1` = half
  (250/500 µL), `2` = one-third (50–125 µL), `10`–`40` = an S-code
  speed (higher = slower). This bench's 125 µL glass syringe takes
  **2** — at full force the plunger would slam the small barrel's top
  stop during homing. Set it in the cell config (`[pump] init_force`)
  and keep the scenario's `init_force` param in agreement.

### The `/v1` action sets

A cell implements the sets its hardware has and answers 409 for the rest,
so a misdirected call is legible instead of a crash.

| Set | Routes | Cells |
|---|---|---|
| Discovery | `health`, `diagnose`, `status` | all |
| Balance | `balance/tare`, `balance/calibrate`, `balance/weight`, `balance/ambient` | cell4 |
| Pump | `pump/initialize`, `pump/valve`, `pump/aspirate`, `pump/dispense`, `pump/cycle` | cell1–3, cell5 |
| Gantry | `gantry/home`, `gantry/move` | cell1–3 |
| Linear | `linear/home`, `linear/move` | cell4 |
| ZStage | `zstage/home`, `zstage/move` | cell5 |
| Hotplate | `hotplate/state`, `hotplate/temperature`, `hotplate/heater`, `hotplate/speed`, `hotplate/stirrer` | cell5 |
| Lamp | `lamp/state`, `lamp/switch` | cell5 |
| Fan | `fan/state`, `fan/switch` | cell5 (optional `[fan]` table; **not bench-verified**, issue #39) |
| Safety | `stop` | all (see GAP-9) |

L2 never hardcodes these — it reads each cell's `GET /openapi.json`,
which is why adding Cell 5's nine routes needed **zero** orchestrator
changes.

---

## Quick start (all cells)

The one-fan version is at the [top of this file](#quick-start--switch-a-fan-on-and-off-from-a-scenario-file).

```bash
conda activate sdl                      # Python >= 3.12; on NUC2 use
                                        # the repo-local .venv instead
git submodule update --init --recursive
pip install -r requirements.txt

# L1 — one cell server (real hardware; shape auto-detected from the config)
cp server/nuc2/cell5.toml.example server/nuc2/cell5.toml
python -m server --config server/nuc2/cell5.toml         # :17062

# L2 — the orchestrator
cp orchestrator/config.toml.example orchestrator/config.toml
python -m orchestrator serve                             # :17100
python -m orchestrator validate scenarios/demo_weigh_at_position.yaml  # no devices
python -m orchestrator run      scenarios/demo_weigh_at_position.yaml  # cell4
python -m orchestrator run      scenarios/demo_cell5_final.yaml        # cell5

# checks that need no hardware
pytest claude_test
ruff check cell/ server/ orchestrator/ claude_test/
```

Runs stop where a human is needed and nowhere else: once before the first
motion step (`confirm_first_motion`, CLAUDE.md folder rule #3) and once at
any step carrying a `pause:` — `demo_weigh_at_position.yaml` uses one to
have the vial loaded. `--step-mode` still exists and stops after *every*
step; prefer it only when debugging, since thirteen prompts of which one
matters is how an operator stops reading them.

Ports are per cell (SDLClaude `ARCHITECTURE.md`): cell1=17054,
cell2=17056, cell3=17058, cell4=17060, cell5=17062, **cell6=17064,
cell7=17066**, orchestrator=17100.

### Running a scenario, server first

The same five steps are repeated as a comment block at the top of every
file in `scenarios/`, naming that scenario's own cells and ports — so the
file you are about to run tells you how to run it.

**1. Start one cell server per cell the scenario names.** Each is its own
process and owns its devices, so they go in separate terminals (or as
`deploy/systemd/cell@.service` units) and stay up. `--cell` is never
needed — the shape comes from the config's device tables.

```bash
conda activate sdl
cd ~/workspace/InnoCOREServer/InnoCORESDL_Sungwoo
python -m server --config server/nuc2/cell6_ur.toml # :17064  UR arm, synthesis
python -m server --config server/nuc1/cell7_ur.toml # :17066  UR arm, analysis
```

A cell whose real `.toml` does not exist yet needs
`cp server/<nuc>/cellN.toml.example server/<nuc>/cellN.toml` first; the
real files are tracked in git (since 2026-11-16) — commit them after
editing.

**2. Check every server before any motion.** `diagnose` is the last gate
that can catch a device which answers reads but will not move — an arm
reports `ready` and `fault` separately for exactly that reason
(`LearnedPatterns.md` #42, #44).

```bash
curl -s localhost:17064/v1/health
curl -s localhost:17064/v1/diagnose | python3 -m json.tool
```

**3. Register those cells in `orchestrator/config.toml`, uncommented.**
Some ship commented out on purpose, with the reason beside them: a
registered-but-down cell costs a connect timeout on every `/v1/cells`
probe and every `stop_on_failure` broadcast, because the engine POSTs
`/v1/stop` to every *registered* cell, not only the ones a run touched.
Uncomment a cell together with its server; comment it back out when that
bench powers down.

**4. Dry run.** Validates every action and body field against each cell's
live OpenAPI, and moves nothing. It cannot catch everything — an
`assert:` is only parsed once real values are interpolated
(`LearnedPatterns.md` #25) — but it catches wrong routes and wrong fields.

```bash
python -m orchestrator validate scenarios/test_arm_jog10.yaml
```

**5. Run it.** The first hardware-touching step waits for an operator
confirmation.

```bash
python -m orchestrator run scenarios/test_arm_jog10.yaml --step-mode   # debugging
python -m orchestrator run scenarios/test_arm_jog10.yaml               # normal
```

Each run writes `runs/<UTC>-<name>/` (gitignored): `meta.json`,
`run.jsonl`, `scenario.yaml`, `vars.json`. `run.jsonl` is where the
measured numbers live, so bench evidence gets copied out of it into
`claude_test/smoke_*.md`.

To stop a server: `Ctrl-C` in its terminal, or `pgrep -af 'm server
--config'` then `kill <pid>`. **Not** `pkill -f 'server --config'` — that
pattern also matches the shell you typed it in.

---

## Layout

| Path | What |
|---|---|
| [`cell/`](cell/) | the cell layer: [`cell_protocol.py`](cell/cell_protocol.py) (interface + `CellError` hierarchy), [`pump_gantry_cell.py`](cell/pump_gantry_cell.py), [`balance_linear_cell.py`](cell/balance_linear_cell.py), [`pump_z_thermal_cell.py`](cell/pump_z_thermal_cell.py), [`ur_arm_cell.py`](cell/ur_arm_cell.py) (cell6/cell7), [`arm_cell.py`](cell/arm_cell.py) (the retired FR5 arms) |
| [`server/`](server/) | the L1 `/v1` server — `create_app` + routes + schemas + error mapping. `nuc1/`, `nuc2/` hold the per-NUC config examples |
| [`orchestrator/`](orchestrator/) | the L2 orchestrator: registry, cell client, scenario loader + dry-run validator, run engine, runlog, `/v1` API, CLI |
| [`scenarios/`](scenarios/) | scenario files: the current `*_1228.yaml` set, `fan.yaml` / `lamp.yaml`, and `tools/` (rail-only moves). `URRobot/` and `FRRobot/` hold controller backups; `_old/` holds the FR5-era and demo scenarios |
| [`deploy/`](deploy/) | systemd template unit for the cells, Compose for the orchestrator, NUC setup guide |
| [`claude_test/`](claude_test/) | tests + the two bench tools (`preflight.py`, `smoke_l1.py`) |
| [`docs/`](docs/) | the L2 spec, the M0 audit, the bring-up runbook |
| [`external/`](external/) | every driver as a submodule |

---

## Next: connecting the rest of the hardware

**cell4 is done; cell1 and cell5 run every device they have but are
still missing their syringe pumps** (see Status). What remains:
cell2/cell3 on NUC2 — clones of cell1, needing only their own FTDI
adapter serials — and fitting the two pumps, which is the step that would
make cell1 and cell5 complete cells rather than partially-populated ones.
Restore the `[pump]` table when a pump arrives; the pump paths are coded
and unit-tested but have never touched hardware in either cell. Read
adapter serials off the bus, never from a doc (LearnedPatterns #22). The
runbook is
[`docs/L1_BRINGUP.md`](docs/L1_BRINGUP.md). In short:

1. **Collect what is still unknown** — `python claude_test/preflight.py`
   lists exactly which addresses are still `TBD`.
2. **Bring up one cell at a time** — start its server, prove identity
   with `GET /v1/diagnose`, then run the gated smoke test
   (`python claude_test/smoke_l1.py --base-url … --suite …`).
3. **Run the two contract probes** — `--suite concurrency` (A7) and
   `--suite stop` (A4; expected to fail — it measures GAP-9).
4. **Record everything in [`docs/L1_AUDIT.md`](docs/L1_AUDIT.md)** and
   replace guessed `timeout_s` values with measured durations.
5. **Then L2**: dry run → `--step-mode` → automatic.

### Roadmap

| Milestone | State |
|---|---|
| M0 — L1 adequacy audit | code review done; **cell4 complete, cell1 + cell5 checked for every fitted device** (both still pump-less), cell2–3 pending; 9 gaps recorded |
| M1 / M2 — registry + dry-run validator | done |
| M4 / M5 — engine, runlog, failure policies, pause/resume/abort | done; exercised by real cell4 **and cell5** runs |
| M6 — systemd + Docker + real demo scenarios | **cell1's two demos, cell4's two and cell5's four all run on hardware** — none of them exercises a pump, since neither pump-bearing cell has one; systemd/Compose artifacts still never deployed |
| M7 — web scenario tab | not started; `web/` was removed with the other pre-L2 work and lives in git history |

Open questions that shape the next phase, all recorded as gaps:

- **GAP-9 / GAP-1** — make the software stop actually stop something. Needs
  an L1 change plus driver work; user approval required.
- **#13 (RS485/EMI)** — deferred to a later bench session; the fix is
  electrical, and the software already limits the damage (reads reconnect,
  moves abort).
- **#15 (amp alarm read)** — deferred deliberately, because building it
  means repeatedly overloading a servo to reproduce the alarm. Documented
  as an operator check instead.
- **GAP-8** — the L2 lock is per cell, so two cells sharing one physical
  workspace can still collide inside a `parallel` block. This must be solved
  before a robot arm reaches into another cell's frame.
- **Arms** — grip checks and minimum run times are not in the UR programs or
  scenarios yet, so a missed vial or sensor goes unnoticed
  ([#88](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/88)).

Milestone detail is in
[`docs/L2_ORCHESTRATOR_SPEC.md`](docs/L2_ORCHESTRATOR_SPEC.md) §11.

---

## Bench notes

### Valve port gotcha (critical)

The pump's valve is a Runze M05 **Bi-pass** valve with only two fluid
states 90° apart. Firmware ports 1 & 3 land on the *same* state (and
2 & 4 on the other), so source and sink must be **90° apart, not 180°** —
on this bench the reservoir is port 2 and the tip is port 1. Verify with
the eye (which tube moves liquid), not the `?6` digit.
See [`LearnedPatterns.md`](LearnedPatterns.md) #1.

### Balance prerequisites (front panel, menu-only)

`DAT.REC = SBI`, `COM.OUTP = AUTO.W/O`, `STAB.RNG = V.FAST`; USB-C SBI
defaults 9600 / odd / 8 / 1. (`AUTO W/` — *with* stability — only speaks
once the balance calls itself settled, which on this bench it never did:
20 s of listening captured zero lines. `AUTO.W/O` streams unconditionally
and the driver judges settling, as above.) The PC lead is an ordered
accessory, `YCC-USB-C-A`; a charge-only cable produces **no kernel events
at all**, which is its own diagnosis (LearnedPatterns #11). A `0x15` (NAK) reply means the balance is in
xBPI mode — wrong interface menu. The ambient filter comes from the cell
config, not the panel.

### Cell 5 specifics

The hotplate has a cell-level `max_celsius` ceiling in its config,
checked before the driver is called. The IR lamp's plug credentials live
in `external/SmartPlugController/secure.env`, written by the operator —
Claude Code does not read that file. Never run the hotplate driver's own
dashboard (`hotplate_controller/server.py`) while cell5 is up: one owner
per port.

Hard-won bench rules from the 2026-07-28 bring-up (details in
[`LearnedPatterns.md`](LearnedPatterns.md) #11–#14):

- **The hotplate's USB stays on a direct NUC port, never the shared
  hub.** Behind the hub its STM32 CDC interface wedged repeatedly and
  eventually dropped off the bus. Recovery when it wedges: unplug USB →
  hotplate off → wait 20 s → reconnect on the direct port → power on
  (the interface board is USB-powered — cycling the hotplate alone
  never resets it).
- ModemManager is disabled on NUC2 and
  `/etc/udev/rules.d/99-innocore-usb.rules` pins node permissions +
  `ID_MM_DEVICE_IGNORE` for the FTDI and STM32 VCP ids.
- **Temperature conditions need tolerance**: the RCT reports whole
  degrees and regulates just under the setpoint (panel shows 40 while
  serial says 39.0), so scenarios gate on `>= target - 1.0`.
- The `[pump]` table is optional in the cell5 config: without it the
  cell serves Z + hotplate + lamp and answers 409 on pump routes.
- A lamp `target` may be a bare IP unknown to the submodule's
  `device_list.md` — the cell synthesises the entry, so a re-DHCPed
  plug never needs an edit under `external/`.
- **The fan is a second Tapo plug with its own `fan` action set**
  (added 2026-09-30, issue #39; **code and unit tests only — not
  bench-verified**). The `[fan]` table is optional; without it
  `/v1/fan/*` answers 409. On the NUC2 bench it is `plug2` at
  `192.168.0.77` — named by IP, because `device_list.md` still has
  plug2 under a stale address. Three rules: the cell refuses to
  start if the fan target is `"all"` or the lamp's (a `fan/switch`
  must never light the IR lamp); `/v1/stop` switches the fan off
  with the heater, stirrer and lamp; and `fan/` is deliberately
  **not** a hazard prefix, so a fan switch does not wait for the
  first-motion confirmation. `scenarios/demo_cell5_fan_blink.yaml`
  is the bench run for it.

### The XZ gantry needs a udev rule before it will open at all

`mks_motor` drives the USB2CAN adapters through **pyftdi/libusb**, but the
kernel auto-binds `ftdi_sio` to every FTDI chip on plug and `/dev/bus/usb`
nodes are root-only. Until the rule is installed, enumeration fails with
*"The device has no langid (permission issue…)"* and the cell cannot open
the gantry. The driver's `release_ftdi_sio()` cannot fix it from an
unprivileged process — unbinding needs root. Once per NUC
(`external/ESP32S3BOX3MotorController/SETUP_UBUNTU.md` §1):

```bash
sudo tee /etc/udev/rules.d/99-ftdi-usb2can.rules >/dev/null <<'EOF'
SUBSYSTEM=="usb", ATTRS{idVendor}=="0403", ATTRS{idProduct}=="6001", \
    MODE="0666", \
    RUN+="/bin/sh -c 'echo $kernel > /sys/bus/usb/drivers/ftdi_sio/unbind 2>/dev/null'"
EOF
sudo udevadm control --reload-rules && sudo udevadm trigger
```

**`preflight.py` reports these adapters as "not attached" while
`ftdi_sio` still holds them** — that is the same permission failure, not a
missing adapter, and it is why the pump and balance resolve in the same
run while the gantry does not (they go through pyserial, which only needs
`dialout`). See [`LearnedPatterns.md`](LearnedPatterns.md) #23.

Adapter serials must be read off the bus, not copied from documentation:
this bench's X was documented as `NTAM63XD` and is actually `NTAMU6TO`,
while both Z serials in the docs were correct — which is exactly what one
swapped adapter looks like. `open_xz` raises on a serial it cannot find,
so the server dies at startup. Read them with
`external/ESP32S3BOX3MotorController/CAN2USBAdapterDeviceRecognition.py`.
See [`LearnedPatterns.md`](LearnedPatterns.md) #22.

### The rail must not park on 0 mm (critical)

cell4's 0 mm encoder origin sits **on the mechanical end stop**, and the
closed loop coasts 1.5–1.8 mm past its target. Homing to 0 therefore
drives the carriage into the stop and holds it there until the amp trips
**Err16.0** (motor overload) and de-energises the servo — after which every
move displaces 0 mm while the amp still answers serial normally.

This is the alarm referred to under "known faults left open": while it is
latched, `/v1/diagnose` keeps answering `stage.ok: true` and every move
reports a stall, so the front panel is the only place the truth appears.

The rail parks at `home_mm` (default **5.0 mm**) in the cell config, and
both scenarios use a matching `home_mm` param. Keep the two in step, and
keep the clearance well above the coast distance. Recovery is: pull the
rail clear of the stop **by hand first** (the servo is off, so it moves
freely), *then* clear the alarm — clearing while still pressed re-trips it.
See [`LearnedPatterns.md`](LearnedPatterns.md) #27 and issue
[#15](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/15).

### The servo amp jams its own RS485 link

The MINAS amp couples conducted noise back through the RS485 pair, which
knocks the Moxa UPort off USB every few seconds. Measured: amp off → 0
re-enumerations per 40 s; amp on → 15; amp on with the RS485 cable
unplugged → 0. It is **conducted, not radiated**, so a shielded USB cable
and ferrites on the USB side are the wrong purchase — the fix is on the
RS485 side (SG run between the ends, 120 Ω termination once per end,
shield grounded at one end only), and only then an isolated adapter.
The full case — the A/B/A switch tests, the per-device comparison, the
failure ledger and the purchase request for an isolated adapter (UPort
1150I) — is compiled in `docs/RS485_EMI_evidence_20260729.xlsx`.

The driver absorbs this for **reads** — it reopens the port and 959/959
position reads landed across 18 re-enumerations. It deliberately does
**not** absorb it for moves: a move that straddles a reconnect is stopped
and failed, because the alternative is a rail travelling on stale position
data with no software stop. So while the link is bad, moves keep aborting;
that is the design, not a regression.
See [`LearnedPatterns.md`](LearnedPatterns.md) #20, #26 and issue
[#13](https://github.com/coport-uni/InnoCORESDL_Sungwoo/issues/13).

**Operator workaround while the noise stands** (bench-confirmed
2026-07-29): a `home` from far away is a long sequence of speed writes
and position polls that cannot fit between two link drops, so it aborts
every time even while `diagnose`/`status` answer perfectly — four
consecutive runs did exactly that. **Physically push the carriage to
near the home position before starting the run**; the homing travel
then completes inside one quiet window, and the scenario's remaining
moves are short. Do not raise retry counts on long moves instead — a
move that cannot fit the window just re-runs the abort
(`LearnedPatterns.md` #39).

### Balance settling is judged in software

The bench runs `COM.OUTP = AUTO.W/O` — the balance streams whether or not
it calls itself stable — and the driver accepts a value once three
consecutive readings agree within 0.002 g. That tolerance is measured, not
guessed: consecutive-3 spread runs median 0.0005 g, p90 0.0009 g. A
healthy settle costs ~1.2 s against a 60 s budget, so **hitting the
timeout means the stream went silent, not that the balance was slow.**

### Field names must survive YAML

L2 scenarios are YAML, and YAML 1.1 resolves a bare `on:` **key** to a
boolean — so a field named `on` is unreachable from a scenario. The
heater/lamp routes take `enabled` instead.
See [`LearnedPatterns.md`](LearnedPatterns.md) #8.

---

## Dependencies

Python ≥ 3.12. The documented shared conda env **`sdl`** does not exist
on NUC2 — the bench runs there use a repo-local **`.venv`** instead
(created with `python3.12 -m venv --without-pip .venv` + get-pip.py,
because `python3-venv` is not installed and conda is blocked on a ToS
prompt; LearnedPatterns #28). The drivers come from the `external/`
submodules as editable installs, so a fresh checkout needs both:

```bash
git submodule update --init --recursive
pip install -r requirements.txt
```

The four packaged drivers import under their *package* names, not their
repo names: `sy01b`, `entris_ii`, `mks_motor`, `LinearMotorController`.
The hotplate and smart plug are still path-imported from `external/`.

## See also

- **SDLClaude `ARCHITECTURE.md`** — the SDL-wide architecture (Levels,
  Phases, the cell boundary rule, the port table). This repo is one Phase
  within it.
- [`docs/L2_ORCHESTRATOR_SPEC.md`](docs/L2_ORCHESTRATOR_SPEC.md) — the L2 design.
- [`docs/L1_AUDIT.md`](docs/L1_AUDIT.md) — the M0 audit, gap list, smoke-test record.
- [`docs/L1_BRINGUP.md`](docs/L1_BRINGUP.md) — the bench runbook.
- [`ADDING_A_CELL.md`](ADDING_A_CELL.md) — how to add hardware as a cell.
- [`LearnedPatterns.md`](LearnedPatterns.md) — every non-obvious problem
  hit here, with the rule it produced. Read it before debugging.
- [`CLAUDE.md`](CLAUDE.md) — conventions and environment for working here.
