AccSmoothStart()
status_open = 100
status_close = 0
ActGripper(1,1)
MoveGripper(1,100,50,50,5000,0,0,0,0,0)
PTP(HomePos,100,0,0)
-- MoveToZig
Lin(ZigPos,100,1000,0,1,0,0,50,0,0,0)
PTP(ZigPos,100,0,0)
MoveGripper(1,0,50,50,5000,0,0,0,0,0)
Lin(ZigPos,100,1000,0,1,0,0,50,0,0,0)
PTP(HomePos,100,0,0)
-- MoveToScale
Lin(ScalePos,100,1000,0,1,0,0,50,0,0,0)
PTP(ScalePos,100,0,0)
MoveGripper(1,100,50,50,5000,0,0,0,0,0)
Lin(ScalePos,100,1000,0,1,0,0,50,0,0,0)
PTP(HomePos,100,0,0)
AccSmoothEnd()