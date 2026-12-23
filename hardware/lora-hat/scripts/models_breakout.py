import cadquery as cq
out=''
def col(r,g,b): return cq.Color(r/255,g/255,b/255)
import sys
out=sys.argv[1] if len(sys.argv)>1 else out
# --- Adafruit RFM95W breakout (product 3072), simplified, from Adafruit's Eagle board:
# 25.4 x 29.2 mm, 9-pin row and 5-pin row (G1-G5) 25.4 mm apart, pin 1 of both at the same x.
# Origin = pin 1 of the 9-pin row, model frame (y up = toward the 5-pin row and the antenna edge).
b=cq.Assembly(name='RFM95W_breakout')
z0=8.5            # top of the 8.5 mm female sockets
hz=2.5            # male header plastic
pcb_z=z0+hz
bx0,bx1,by0,by1=-2.29,23.11,-2.54,26.67
b.add(cq.Workplane('XY').box(bx1-bx0,by1-by0,1.6,centered=False).translate((bx0,by0,pcb_z)),name='pcb',color=col(25,25,30))
# RFM95W module (16 x 16 mm, shielded can), centred at (12.19, 12.19)
mx,my=12.19-8,12.19-8
b.add(cq.Workplane('XY').box(16,16,1.0,centered=False).translate((mx,my,pcb_z+1.6)),name='mod_pcb',color=col(20,110,60))
b.add(cq.Workplane('XY').box(15,15,1.2,centered=False).translate((mx+0.5,my+0.5,pcb_z+2.6)),name='mod_can',color=col(200,200,205))
# regulator, level shifter and u.FL on the breakout
b.add(cq.Workplane('XY').box(3,1.6,1.1,centered=True).translate((0,6.48,pcb_z+1.6+0.55)),name='ldo',color=col(30,30,30))
b.add(cq.Workplane('XY').box(3,5,1.0,centered=True).translate((0.76,16.0,pcb_z+1.6+0.5)),name='hc4050',color=col(30,30,30))
b.add(cq.Workplane('XY').box(2.6,2.6,1.25,centered=True).translate((19.05,25.0,pcb_z+1.6+0.62)),name='ufl',color=col(215,190,110))
# male headers: plastic strip + pins
for row,(n,y) in enumerate(((9,0.0),(5,25.4))):
    b.add(cq.Workplane('XY').box(n*2.54,2.54,hz,centered=False).translate((-1.27,y-1.27,z0)),name='hdr%d'%row,color=col(20,20,20))
    for i in range(n):
        b.add(cq.Workplane('XY').box(0.64,0.64,3.0+hz+1.6+1.0,centered=(True,True,False)).translate((i*2.54,y,z0-3.0)),name='pin%d_%d'%(row,i),color=col(220,190,90))
b.save(out+'Adafruit_RFM95W_breakout.step')
print('ok')
