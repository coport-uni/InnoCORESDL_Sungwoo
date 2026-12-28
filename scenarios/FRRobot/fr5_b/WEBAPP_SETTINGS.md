# fr5_b (cell7, 192.168.0.59) — settings read off the WebApp

Values that the SDK backup (`20261221T063932Z/`) does not contain.
Source: the operator's screenshot of the controller WebApp,
2026-12-21 (KST). Nothing here was read over the SDK.

## Mounting position (초기 설정 → 베이스 → 설치위치)

| Setting | Value |
|---|---|
| Base rotation (기본 회전) | 135° |
| Base tilt (베이스 틸트) | 0° |

- The page's step buttons are ±45° and ±1, so the unit is degrees.
- These are the values the page displayed when it was opened. `적용`
  (Apply) was not pressed and nothing was changed.
- Meaning: how the arm's base is mounted (floor / wall / ceiling and
  its rotation). It sets the gravity-compensation reference. It is not
  an arm pose, and changing it does not move the arm.
- Why it is kept: it records which way the base faced on this bench,
  which is needed to relate the FR5 base-frame coordinates in
  `teach_points.csv` and `1221_backup.db` to the bench when the UR7e
  is taught.

## Also visible on the same screen

| Item | Value |
|---|---|
| WebApp version | V3.9.3.1 |
| Robot model | FR5 V6.0 |
| Loaded program | `init_head.lua` |
| Program state | Stopped |
| Speed override | 16 % |
| Error codes shown | 0 0 / 0 0 |

The WebApp version and loaded program agree with `frames.json`
(`GetSoftwareVersion` → `v3.9.3.1`, `GetLoadedProgram` →
`/fruser/init_head.lua`).
