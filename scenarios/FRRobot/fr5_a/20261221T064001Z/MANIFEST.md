# FR5 backup — fr5_a (192.168.0.58)

- UTC: 20261221T064001Z
- Read-only: getters and file downloads; no mode change, no program load or run, no motion, no upload, no delete.
- Lua programs: **10/10 saved**.
- Teaching points resolved: **14** (16 argument names were not points).

## raw GetLuaList()

```
[0, 10, 'test.lua;example.lua;new_pr.lua;SimpleLoadIdentify.lua;Test0902.lua;Test1.lua;test2.lua;demo1.lua;Task1.lua;Task1_original.lua;']
```

## Lua programs

| file | bytes | sha256 | result |
|---|---|---|---|
| `test.lua` | 317 | `1a56a05177bf338731b2eb8e3aabf1b43ef47074d74afec54d7e8fd07d3b4232` | ok |
| `example.lua` | 154 | `b21322b196bf269279f45b123c1083dcf7b96ee0abfa93dbf36e0f76e013c97f` | ok |
| `new_pr.lua` | 258 | `4a8d1fba761e34dd8962f1eca5b7a2b62e646c498f6955048ae31ccb99bc17f1` | ok |
| `SimpleLoadIdentify.lua` | 1388 | `07d3a00e3e48c8ed95ea29f04d7518580ce31f0e6d8164b4f89ca4fc0da8b3f8` | ok |
| `Test0902.lua` | 133 | `61c94be22cbdadeee224432b1005e74f350ebb05d6deda0682430bc06e683b17` | ok |
| `Test1.lua` | 303 | `1f8531a9f39df20205446364f94ec82c6a14905c96c0e5039b156b3010dda9ba` | ok |
| `test2.lua` | - | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | ok |
| `demo1.lua` | 106 | `14f67919de077fdf3ae2917d3066d11891044d9d465a197f2d20f446dd01cccd` | ok |
| `Task1.lua` | 572 | `42c1cab19ad8f0ed91f83ed960a96bb038e5b7ab5910f7ca2203d714b6983ba2` | ok |
| `Task1_original.lua` | 489 | `a60dc841a9fc6d0ee5e01fbf376021e6fdc3b6e49e5ee3bb4a654aa539eac827` | ok |

## Teaching points

| name | used by |
|---|---|
| `Grasp_pose` | Task1.lua |
| `HomePos` | Task1_original.lua |
| `Home_Pos` | Task1.lua |
| `ScalePos` | Task1_original.lua |
| `ZigPos` | Task1_original.lua |
| `aim` | demo1.lua |
| `check_point_1` | Task1.lua |
| `check_point_2` | Task1.lua |
| `check_point_3` | Task1.lua |
| `check_point_4` | Task1.lua |
| `check_point_5` | Task1.lua |
| `final_point2` | Task1.lua |
| `hold_out` | Task1.lua |
| `test7` | new_pr.lua |
