
function Lin2(pName,speed,blend,bSearch,bOffset,dx,dy,dz,drx,dry,drz)
	local speed  = speed or 30
	local blend  = blend or -1
	local bSearch= bSearch or 0
	local bOffset= bOffset or 0
	local dx  = dx or 0
	local dy  = dy or 0
	local dz  = dz or 0
	local drx = drx or 0
	local dry = dry or 0
	local drz = drz or 0
	local pt = GetRobotTeachingPoint(pName)
	local j1,j2,j3,j4,j5,j6 = pt[7],pt[8],pt[9],pt[10],pt[11],pt[12]	
	local x,y,z,rx,ry,rz    = GetForwardKin(j1,j2,j3,j4,j5,j6)
	local tool = GetActualTCPNum()
	local user = GetActualWObjNum()

	MoveL(j1,j2,j3,j4,j5,j6,x,y,z,rx,ry,rz,
		  tool,user,speed,180,100,blend,0,0,0,0, 
		  bSearch,bOffset, dx,dy,dz,drx,dry,drz)
end

function PTP2(pName,speed,blend,bOffset,dx,dy,dz,drx,dry,drz)
	local speed  = speed or 30
	local blend  = blend or -1
	local bOffset= bOffset or 0
	local dx  = dx or 0
	local dy  = dy or 0
	local dz  = dz or 0
	local drx = drx or 0
	local dry = dry or 0
	local drz = drz or 0
	local pt = GetRobotTeachingPoint(pName)
	local j1,j2,j3,j4,j5,j6 = pt[7],pt[8],pt[9],pt[10],pt[11],pt[12]	
	local x,y,z,rx,ry,rz    = GetForwardKin(j1,j2,j3,j4,j5,j6)
	local tool = GetActualTCPNum()
	local user = GetActualWObjNum()
	MoveJ(j1,j2,j3,j4,j5,j6,x,y,z,rx,ry,rz,
		  tool,user,speed,180,100,blend,0,0,0,0, 
		  bOffset, dx,dy,dz,drx,dry,drz)
end
while (1) do 
PTP(p1,100,-1,0)
PTP(p2,100,300,0)
PTP(p3,100,300,0)
Lin(p4,100,30,0,0)
Lin(p5,100,30,0,0)
Lin(p6,100,30,0,0)
Lin(p3,100,-1,0,0)
end



