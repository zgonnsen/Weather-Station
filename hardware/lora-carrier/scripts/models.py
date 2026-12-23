import cadquery as cq
out='../3dmodels/'
def col(r,g,b): return cq.Color(r/255,g/255,b/255)
# --- SAW filter, EPCOS/TDK DCC6C 3.0 x 3.0 x ~1.1 mm ceramic SMD package (simplified)
a=cq.Assembly(name='SAW_DCC6C')
a.add(cq.Workplane('XY').box(3.0,3.0,0.75,centered=(True,True,False)),name='body',color=col(200,170,120))
a.add(cq.Workplane('XY').workplane(offset=0.75).box(2.6,2.6,0.35,centered=(True,True,False)),name='lid',color=col(190,190,195))
a.save(out+'Filter_SAW_Epcos_DCC6C_3x3mm.step')
# --- Adafruit RFM95W breakout on a 1x9 male header (simplified), origin = pin 1, model frame (y up)
b=cq.Assembly(name='RFM95W_breakout')
z0=8.5            # top of the 8.5 mm female socket J2
hz=2.5            # male header plastic
pcb_z=z0+hz
bx0,bx1,by0,by1=-4.34,24.66,-1.3,23.7
b.add(cq.Workplane('XY').box(bx1-bx0,by1-by0,1.6,centered=False).translate((bx0,by0,pcb_z)),name='pcb',color=col(25,25,30))
# RFM95W module (16 x 16 mm, shielded can)
mx,my=10.16-8,7.0
b.add(cq.Workplane('XY').box(16,16,1.0,centered=False).translate((mx,my,pcb_z+1.6)),name='mod_pcb',color=col(20,110,60))
b.add(cq.Workplane('XY').box(15,15,1.2,centered=False).translate((mx+0.5,my+0.5,pcb_z+2.6)),name='mod_can',color=col(200,200,205))
# regulator and u.FL on the breakout
b.add(cq.Workplane('XY').box(3,1.6,1.1,centered=False).translate((-2.5,3,pcb_z+1.6)),name='ldo',color=col(30,30,30))
b.add(cq.Workplane('XY').box(2.6,2.6,1.25,centered=False).translate((bx1-4,by1-5,pcb_z+1.6)),name='ufl',color=col(215,190,110))
# male header: plastic strip + pins
b.add(cq.Workplane('XY').box(22.86,2.54,hz,centered=False).translate((-1.27,-1.27,z0)),name='hdr',color=col(20,20,20))
for i in range(9):
    b.add(cq.Workplane('XY').box(0.64,0.64,3.0+hz+1.6+1.0,centered=(True,True,False)).translate((i*2.54,0,z0-3.0)),name='pin%d'%i,color=col(220,190,90))
b.save(out+'Adafruit_RFM95W_breakout.step')
print('ok')
