# 1221_backup.db — fr5_b (cell7, 192.168.0.59) teaching-point table

- Exported by the operator from the controller WebApp, 2026-12-21 15:45 KST.
- SQLite, one table `points`, 46 rows. All values are stored as text.
- Columns: name, speed, elbow_speed, acc, elbow_acc, toolnum,
  workpiecenum, j1..j6 (deg), E1..E4, x y z (mm), rx ry rz (deg).
- SHA-256: `677192670b24e67cf02636d395c09b9dbdfe6d9aa7ab3bbaf03e939bb5c903d8`

## Cross-check against the SDK backup (`20261221T063932Z/`)

- All 29 points the SDK resolved are in this table. The largest
  difference over x y z rx ry rz j1..j6 is 0.000027 (float text
  rounding). Tool and wobj numbers match.
- 17 points are only here: no Lua program names them.
  - 3 all-zero system placeholders: `seamPos`, `cvrCatchPoint`,
    `cvrRaisePoint`.
  - 14 with real coordinates: `blcok_grasp_ready`,
    `block_grasp_ready_2`, `check_3`, `check_4`, `check_5`,
    `grasp_zensor`, `grasp_zensor_2`, `grasp_zensor_3`, `grasp_zensor_4`,
    `heating_bed`, `hold_out_vial`, `test3`, `test_point`, `test_point2`.
- `ZensorPlateOutputMid` is not in this table either, so it is gone
  from the controller.
- Every point uses tool 0 and wobj 0.
