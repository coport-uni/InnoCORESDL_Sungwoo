# Phase-0 Lua probe — fr5_b (192.168.0.59)

- UTC: 2026-11-20 10:00:09Z
- Read-only: no `Mode()`, no `ProgramLoad`, no `ProgramRun`, no motion.
- **7/7 probes answered.**

## Probes

### raw GetLuaList()

*which Lua programs exist, and in what return shape*

```
[0, 11, 'test0403.lua;Cell7Test1.lua;pick_and_place_vial.lua;zensor.lua;demoA.lua;demob.lua;ZensorWash.lua;pick_and_place_head.lua;init_head.lua;Gripper_test.lua;ZensorWashFinveMin.lua;']
```

### raw GetLoadedProgram()

*the program the controller currently has loaded, if any*

```
[0, '/fruser/ZensorWashFinveMin.lua']
```

### raw GetProgramState()

*the state code a polling loop would read (1/2/3)*

```
[0, 1]
```

### wrapper GetProgramState()

*expected to fail or to return the dead 20004 struct (LearnedPatterns #40); recorded as the counter-evidence*

```
(0, <Field type=c_ubyte, ofs=6, size=1>)
```

### raw GetCurrentLine()

*the progress channel — the only feedback a running Lua program offers*

```
[0, 0]
```

### raw GetRobotErrorCode()

*main/sub fault codes; a latched fault blocks everything*

```
[0, 0, 0]
```

### raw GetActualJointPosDegree(1)

*proves the session is live and the encoder answers*

```
[0, -65.11846863397275, -78.24288849783416, 105.6005859375, -119.1259523901609, -92.15680112933168, -108.5081557472153]
```

## Lua programs on this controller

- `/fruser/test0403.lua`
- `/fruser/Cell7Test1.lua`
- `/fruser/pick_and_place_vial.lua`
- `/fruser/zensor.lua`
- `/fruser/demoA.lua`
- `/fruser/demob.lua`
- `/fruser/ZensorWash.lua`
- `/fruser/pick_and_place_head.lua`
- `/fruser/init_head.lua`
- `/fruser/Gripper_test.lua`
- `/fruser/ZensorWashFinveMin.lua`

## Program-state encoding (for reference)

- `1` — stopped / no program
- `2` — running
- `3` — paused
