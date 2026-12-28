# FR5 backup — fr5_b (192.168.0.59)

- UTC: 20261221T063932Z
- Read-only: getters and file downloads; no mode change, no program load or run, no motion, no upload, no delete.
- Lua programs: **21/21 saved**.
- Teaching points resolved: **29** (35 argument names were not points).

## raw GetLuaList()

```
[0, 21, 'test0403.lua;Cell7Test1.lua;pick_and_place_vial.lua;zensor.lua;demoA.lua;demob.lua;ZensorWash.lua;pick_and_place_head.lua;init_head.lua;Gripper_test.lua;ZensorWashFinveMin.lua;1203zensor.lua;1203ZensorWash.lua;1203ZensorWashOld.lua;1203ZensorWashFast.lua;1203zensorZig2.lua;1203ZensorZig3.lua;1203zensorZig4.lua;1203ZensorWashFastZig2.lua;1203ZensorWashFastZig3.lua;1203ZensorWashFastZig4.lua;']
```

## Lua programs

| file | bytes | sha256 | result |
|---|---|---|---|
| `test0403.lua` | 1464 | `904595cf4ec2c77add5edb4eb35e8e6988ddd405d09bfaf97f433885303eb49a` | ok |
| `Cell7Test1.lua` | 345 | `b21a540e8f01b87b23c8bb3dd83af5f7e0717de8b189ac52c00a362d7860dbe8` | ok |
| `pick_and_place_vial.lua` | 552 | `26718528c2136624327ae16e124f3577ad1835163e1a99f0a5fc689e90dccd62` | ok |
| `zensor.lua` | 603 | `eaa886843017e6ca38e14f875928b3a07ff078db310196c1b1039bdafa7991b7` | ok |
| `demoA.lua` | - | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | ok |
| `demob.lua` | 176 | `c613035b5350bd071a54fca93632fd4119ee2081d0565112e84e6450ae7d69ea` | ok |
| `ZensorWash.lua` | 2260 | `f0a95ea9bd215d553e73b2b2820c5cdece659c74fd150be298bb2600f1799dcd` | ok |
| `pick_and_place_head.lua` | 466 | `927c7fb0350f599c28d5bd5a4997c7a99a5f07563f6d64c75e2de100fe567f40` | ok |
| `init_head.lua` | 420 | `2edbc64c811d554a67c799bdef293a4ff8d322dad1cefd03619e562fc5dd1b0d` | ok |
| `Gripper_test.lua` | 71 | `559bc2cf06dfccb9df957845dde67cee37d8a0cba6abc1c1358492867fe63c07` | ok |
| `ZensorWashFinveMin.lua` | 2265 | `a516ad6402029388455bb1f886b7aa44d1bd44d25bdee7f7431a7b499d46bd07` | ok |
| `1203zensor.lua` | 492 | `7a948c94aec7de40366267c14356fa9a5d60456b2273878a14f444638b19cf81` | ok |
| `1203ZensorWash.lua` | 2226 | `40fea75521a386fe7b60581290ea6f6ac5e3b7a9b5dea5ffacacd18811e4470e` | ok |
| `1203ZensorWashOld.lua` | 2141 | `dc57028d95b6a4f54e6326f6d44b485947c9be0a9f3b883037810c18e3826e28` | ok |
| `1203ZensorWashFast.lua` | 1618 | `7df58a16bf0e802b36d173050fd4513f55bc7b2dd0eea032a1881f1ee98524df` | ok |
| `1203zensorZig2.lua` | 619 | `74f0db4f39d0196c12c7966c49c91ec9665a511dd802719eb8b0d5ca528936d9` | ok |
| `1203ZensorZig3.lua` | 617 | `47d555c13060f2e34dc4ab56f1e5959df59c9592085ce587e2e75ffa5e5d34af` | ok |
| `1203zensorZig4.lua` | 617 | `55b09c6551d6482f97e4a8aeb733f755ebf33e8ef39c6c15b34e1e643b7cc602` | ok |
| `1203ZensorWashFastZig2.lua` | 1598 | `81517b62125815f600a1f88434310fe04c9de1b913086e672337e59bdf7062bc` | ok |
| `1203ZensorWashFastZig3.lua` | 1601 | `aeb37eef67abe519857ec72ff8ee9b3a0869483f9e6a7e41f917e37a840a7903` | ok |
| `1203ZensorWashFastZig4.lua` | 1534 | `bc497de7cceef9328d0f5e2694bea1adc1a2a8aa295263636fc60fb81f4d1c63` | ok |

## Teaching points

| name | used by |
|---|---|
| `1203ZensorHotPlateMid` | 1203ZensorWash.lua, 1203ZensorWashFast.lua, 1203ZensorWashFastZig2.lua, 1203ZensorWashFastZig3.lua, 1203ZensorWashFastZig4.lua, 1203ZensorWashOld.lua, 1203ZensorZig3.lua, 1203zensor.lua, 1203zensorZig2.lua, 1203zensorZig4.lua |
| `CurrentPos` | 1203ZensorZig3.lua, 1203zensor.lua, 1203zensorZig2.lua, 1203zensorZig4.lua, pick_and_place_vial.lua, zensor.lua |
| `DemoScale` | Cell7Test1.lua |
| `DemoVialPlate` | Cell7Test1.lua |
| `Home` | Cell7Test1.lua |
| `MidPoint` | Cell7Test1.lua |
| `ZensorHotPlateMid` | ZensorWash.lua, ZensorWashFinveMin.lua, zensor.lua |
| `ZensorInputZig2` | 1203zensorZig2.lua |
| `ZensorInputZig3` | 1203ZensorZig3.lua |
| `ZensorInputZig4` | 1203zensorZig4.lua |
| `ZensorPlateOutputMidZig1` | 1203ZensorWash.lua, 1203ZensorWashFast.lua |
| `ZensorPlateOutputMidZig2` | 1203ZensorWashFastZig2.lua |
| `ZensorPlateOutputMidZig3` | 1203ZensorWashFastZig3.lua |
| `ZensorPlateOutputMidZig4` | 1203ZensorWashFastZig4.lua |
| `ZensorWashKOHDip` | 1203ZensorWash.lua, 1203ZensorWashFast.lua, 1203ZensorWashFastZig2.lua, 1203ZensorWashFastZig3.lua, 1203ZensorWashFastZig4.lua, 1203ZensorWashOld.lua, ZensorWash.lua, ZensorWashFinveMin.lua |
| `ZensorWashKOHDry` | 1203ZensorWash.lua, 1203ZensorWashFast.lua, 1203ZensorWashFastZig2.lua, 1203ZensorWashFastZig3.lua, 1203ZensorWashFastZig4.lua, 1203ZensorWashOld.lua, ZensorWash.lua, ZensorWashFinveMin.lua |
| `ZensorWashKOHMid` | 1203ZensorWash.lua, 1203ZensorWashFast.lua, 1203ZensorWashFastZig2.lua, 1203ZensorWashFastZig3.lua, 1203ZensorWashFastZig4.lua, 1203ZensorWashOld.lua, ZensorWash.lua, ZensorWashFinveMin.lua |
| `ZensorWashKOHNew` | 1203ZensorWash.lua, 1203ZensorWashFast.lua, 1203ZensorWashFastZig2.lua, 1203ZensorWashFastZig3.lua, 1203ZensorWashFastZig4.lua, 1203ZensorWashOld.lua, ZensorWash.lua, ZensorWashFinveMin.lua |
| `ZensorWashWaterDip` | 1203ZensorWash.lua, 1203ZensorWashFast.lua, 1203ZensorWashFastZig2.lua, 1203ZensorWashFastZig3.lua, 1203ZensorWashFastZig4.lua, 1203ZensorWashOld.lua, ZensorWash.lua, ZensorWashFinveMin.lua |
| `ZensorWashWaterDry` | 1203ZensorWash.lua, 1203ZensorWashFast.lua, 1203ZensorWashFastZig2.lua, 1203ZensorWashFastZig3.lua, 1203ZensorWashFastZig4.lua, 1203ZensorWashOld.lua, ZensorWash.lua, ZensorWashFinveMin.lua |
| `ZensorWashWaterMid` | 1203ZensorWash.lua, 1203ZensorWashFast.lua, 1203ZensorWashFastZig2.lua, 1203ZensorWashFastZig3.lua, 1203ZensorWashFastZig4.lua, 1203ZensorWashOld.lua, ZensorWash.lua, ZensorWashFinveMin.lua |
| `bridge` | pick_and_place_vial.lua |
| `check_1` | pick_and_place_vial.lua |
| `check_2` | pick_and_place_head.lua, pick_and_place_vial.lua |
| `grasp_head` | init_head.lua, pick_and_place_head.lua |
| `init` | 1203ZensorWash.lua, 1203ZensorWashFast.lua, 1203ZensorWashFastZig2.lua, 1203ZensorWashFastZig3.lua, 1203ZensorWashFastZig4.lua, 1203ZensorWashOld.lua, 1203ZensorZig3.lua, 1203zensor.lua, 1203zensorZig2.lua, 1203zensorZig4.lua, ZensorWash.lua, ZensorWashFinveMin.lua, demob.lua, init_head.lua, pick_and_place_head.lua, pick_and_place_vial.lua, zensor.lua |
| `place_head` | init_head.lua, pick_and_place_head.lua |
| `read_grasp` | pick_and_place_vial.lua |
| `zensor` | 1203zensor.lua, demob.lua, zensor.lua |
