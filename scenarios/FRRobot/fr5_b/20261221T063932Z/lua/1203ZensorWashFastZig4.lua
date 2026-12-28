-- Initialize 
AccSmoothStart()
ActGripper(1,1)
PTP(init,100,500,0)
DelayTime = 3000
-- Move to ZensorPlateInput and grap ZensorFrame
Lin(1203ZensorHotPlateMid,100,500,0,1,0,0,45,0,0,0,1,0,100,200)
PTP(1203ZensorHotPlateMid,100,500,0)
MoveGripper(1,0,25,100,5000,0,0,0,0,0)
Lin(1203ZensorHotPlateMid,100,500,0,1,0,0,45,0,0,0,1,0,100,200)
Lin(1203ZensorHotPlateMid,100,500,0,1,0,-90,45,0,0,0,1,0,100,200)
-- Wash with KOH (Damgugi)
PTP(ZensorWashKOHMid,100,500,0)
Lin(ZensorWashKOHMid,100,500,0,1,0,0,30,0,0,0,1,0,100,200)
PTP(ZensorWashKOHNew,100,500,0)
WaitMs(DelayTime)
-- 1minute = WaitMs(DelayTime * 20)
Lin(ZensorWashKOHDip,100,500,0,1,0,0,30,0,0,0,1,0,100,200)
PTP(ZensorWashKOHMid,100,500,0)
--ExternalDry
PTP(ZensorWashKOHDry,100,500,0)
WaitMs(DelayTime)
PTP(ZensorWashKOHMid,100,500,0)
-- Wash with KOH (SSigi)
PTP(ZensorWashWaterMid,100,500,0)
Lin(ZensorWashWaterMid,100,500,0,1,0,0,30,0,0,0,1,0,100,200)
PTP(ZensorWashWaterDip,100,500,0)
Lin(ZensorWashWaterDip,100,500,0,1,0,0,-40,0,0,0,1,0,100,200)
WaitMs(DelayTime)
Lin(ZensorWashWaterDip,100,500,0,1,0,0,40,0,0,0,1,0,100,200)
WaitMs(DelayTime)
-- Drying
PTP(ZensorWashWaterDry,100,500,0)
WaitMs(DelayTime)
PTP(ZensorWashWaterMid,100,500,0)
-- Put ZensorFrame to ZensorPlateOut
Lin(ZensorPlateOutputMidZig4,100,500,0,1,0,0,45,0,0,0,1,0,100,200)
PTP(ZensorPlateOutputMidZig4,100,500,0)
MoveGripper(1,100,20,50,5000,0,0,0,0,0)
WaitMs(DelayTime)
Lin(ZensorPlateOutputMidZig4,100,500,0,1,0,0,45,0,0,0,1,0,100,200)
-- Return to HomePosition
PTP(init,100,0,0)
AccSmoothEnd()


