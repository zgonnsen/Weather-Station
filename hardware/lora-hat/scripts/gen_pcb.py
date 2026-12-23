import pcbnew, uuid, math, sys, json
from design import PARTS
NS=uuid.UUID('3c9e2f10-8d4b-4b7e-9a51-2f6d7c8e9a01')
def U(*k): return str(uuid.uuid5(NS,'/'.join(map(str,k))))
OUT=sys.argv[1]
OX,OY=100.0,44.0
mm=pcbnew.FromMM
def P(x,y): return pcbnew.VECTOR2I(mm(OX+x),mm(OY+y))
FPL='/usr/share/kicad/footprints/'
b=pcbnew.BOARD()
b.SetCopperLayerCount(2)
ds=b.GetDesignSettings()
ds.SetBoardThickness(mm(1.6))
# ---- nets
nets={}
def net(name):
    if name is None: return None
    if name not in nets:
        n=pcbnew.NETINFO_ITEM(b,name); b.Add(n); nets[name]=n
    return nets[name]
def full(n):
    if n in ('GND','+5V') : return n
    return '/'+n
# ---- outline: copied from KiCad's Raspberry Pi HAT template (65 x 56 mm, display notch, camera slot)
_t=pcbnew.LoadBoard('/usr/share/kicad/template/RaspberryPi-HAT/RaspberryPi-HAT.kicad_pcb')
for d in _t.GetDrawings():
    if d.GetLayer()==pcbnew.Edge_Cuts:
        c=d.Duplicate(); c.SetParent(b); b.Add(c)
W,H,R=65.0,56.0,3.0
NOTCH=(0,19.5,5.0,36.5)    # display ribbon notch (x0,y0,x1,y1)
SLOT=(44.0,37.0,46.0,52.0) # camera ribbon slot
# ---- footprints
FP={}
import re
NETLIST={}
_t=open(sys.argv[2] if len(sys.argv)>2 else 'lora-hat.net').read(); _t=_t[_t.find('(nets'):]
for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)(?=\(net \(code|\Z)',_t,re.S):
    for r,pnum in re.findall(r'\(ref "([^"]+)"\) \(pin "([^"]+)"',m.group(2)): NETLIST[(r,pnum)]=m.group(1)

def load(fpid):
    lib,name=fpid.split(':')
    return pcbnew.FootprintLoad(FPL+lib+'.pretty',name)
for ref,libid,val,fpid,pn,dnp,desc in PARTS:
    f=load(fpid); f.SetReference(ref); f.SetValue(val)
    f.SetPath(pcbnew.KIID_PATH('/'+U('sym',ref)))
    try: f.SetDNP(dnp)
    except Exception: pass
    b.Add(f); FP[ref]=f
    for p in f.Pads():
        n=NETLIST.get((ref,p.GetNumber()))
        if n: p.SetNet(net(n))
    f.SetFPID(pcbnew.LIB_ID(*fpid.split(':')))
    import os
    for m in f.Models():
        m.m_Filename='${KIPRJMOD}/3dmodels/'+os.path.splitext(os.path.basename(m.m_Filename))[0]+'.step'
def pad(ref,num):
    for p in FP[ref].Pads():
        if p.GetNumber()==num: 
            v=p.GetPosition(); return (pcbnew.ToMM(v.x)-OX,pcbnew.ToMM(v.y)-OY)
    raise KeyError(ref+num)
def place(ref,x,y,rot=0,back=False,anchor=None):
    f=FP[ref]
    if back: f.Flip(f.GetPosition(),False)
    f.SetOrientationDegrees(rot)
    f.SetPosition(P(x,y))
    if anchor:
        num,tx,ty=anchor; px,py=pad(ref,num)
        f.SetPosition(P(x+tx-px,y+ty-py))
# Pi header: bottom side, same placement as KiCad's Raspberry Pi uHAT template
place('J1',8.37,4.77,-90,back=True)
for h,(x,y) in zip(('H1','H2','H3','H4'),((3.5,3.5),(61.5,3.5),(3.5,52.5),(61.5,52.5))): place(h,x,y)
YL=28.0   # antenna line
def place2(ref,p1,d):
    for rot in (0,90,180,-90):
        place(ref,0,0,rot,anchor=('1',p1[0],p1[1]))
        x2,y2=pad(ref,'2')
        if (x2-p1[0])*d[0]+(y2-p1[1])*d[1]>0.5: return
    raise Exception(ref)
UP,DN,LT,RT=(0,-1),(0,1),(-1,0),(1,0)
JX,JY=10.0,47.0   # J2 pin 1
place('J2',0,0,90,anchor=('1',JX,JY))
place('J5',0,0,90,anchor=('1',JX,JY-25.4))   # breakout's second row, 25.4 mm (1.0 in) from the first
place('J3',65-2.1,YL,0)
place('J4',0,0,180,anchor=('1',40.05,YL))
place2('R1',(40.0,10.0),RT)
place2('D1',(56.04,10.0),LT)   # pad 1 = cathode (square) on the right
place2('C1',(4.5,40.25),DN)   # + pad on top, clear of the breakout
# 3D only: the RFM95W breakout sitting in J2 (board-only footprint, not in the BOM)
brk=pcbnew.FOOTPRINT(b); brk.SetReference('BRK1'); brk.SetValue('Adafruit RFM95W breakout (3D only)')
brk.SetFPID(pcbnew.LIB_ID('lora-hat','RFM95W_breakout_3D'))
brk.SetBoardOnly(True); brk.SetExcludedFromBOM(True); brk.SetExcludedFromPosFiles(True)
brk.Reference().SetVisible(False); brk.Value().SetVisible(False)
brk.Reference().SetLayer(pcbnew.F_Fab); brk.Value().SetLayer(pcbnew.F_Fab)
m3=pcbnew.FP_3DMODEL(); m3.m_Filename='${KIPRJMOD}/3dmodels/Adafruit_RFM95W_breakout.step'; brk.Add3DModel(m3)
b.Add(brk); brk.SetPosition(P(*pad('J2','1')))
# sanity: Pi header pin positions
for n,(x,y) in {'1':(8.37,4.77),'2':(8.37,2.23),'3':(10.91,4.77),'40':(56.63,2.23)}.items():
    px,py=pad('J1',n); assert abs(px-x)<1e-3 and abs(py-y)<1e-3,(n,px,py)
print('J2 pads',[pad('J2',str(i)) for i in (1,9)],'J5',[pad('J5',str(i)) for i in (1,5)])
# ---- tracks
def trk(netname,pts,w=0.25,layer=pcbnew.F_Cu):
    for a,c in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net(netname)); b.Add(t)
def via(netname,x,y,d=0.6,dr=0.3):
    v=pcbnew.PCB_VIA(b); v.SetPosition(P(x,y)); v.SetWidth(mm(d)); v.SetDrill(mm(dr)); v.SetNet(net(netname)); b.Add(v); return v
RFW=1.2
B=pcbnew.B_Cu; F=pcbnew.F_Cu
# antenna: SMA -> u.FL, 50 ohm CPWG (1.2 mm / 0.2 mm gap over the bottom ground plane)
trk('/RF_ANT',[pad('J3','1'),(41.6,YL)],RFW); trk('/RF_ANT',[(41.6,YL),pad('J4','1')],0.6)
# RX LED: GPIO27 (pin 13) -> R1 -> D1 anode, D1 cathode -> GND
px,py=pad('J1','13')
trk('/RX_LED',[(px,py),(px,10.0),pad('R1','1')],0.3)
trk('/LED_A',[pad('R1','2'),pad('D1','2')],0.3)
# +5V: Pi pins 2/4 -> left edge -> breakout VIN
trk('+5V',[pad('J1','4'),pad('J1','2'),(6.0,2.23),(6.0,JY-2.0),pad('J2','1')],0.6)
trk('+5V',[(6.0,40.25),pad('C1','1')],0.6)
# SPI / control: verticals on B.Cu, horizontal lanes on F.Cu
sig=[('/LORA_DIO0','15',None,12.5,'4'),('/SPI_MOSI','19',None,13.5,'7'),('/LORA_RST','22',32.5,14.5,'9'),
     ('/SPI_MISO','21',None,15.5,'6'),('/SPI_SCK','23',None,16.5,'5'),('/LORA_CS','26',37.58,17.5,'8')]
for n,pin,esc,lane,dpin in sig:
    sx,sy=pad('J1',pin); dx,dy=pad('J2',dpin)
    if esc is None:
        up=[(sx,sy),(sx,lane)]; vx=sx
    else:
        up=[(sx,sy),(esc,sy+1.27),(esc,lane)]; vx=esc
    trk(n,up,0.25,B); via(n,vx,lane)
    if n in ('/LORA_DIO0','/SPI_SCK'):
        # these drops pass J5's row: go down between its pads, then step back over
        jx=dx-1.27; y5=JY-25.4
        trk(n,[(vx,lane),(jx,lane)],0.25,F); via(n,jx,lane)
        trk(n,[(jx,lane),(jx,y5+2.2),(dx,y5+3.47),(dx,dy)],0.25,B)
    else:
        trk(n,[(vx,lane),(dx,lane)],0.25,F); via(n,dx,lane)
        trk(n,[(dx,lane),(dx,dy)],0.25,B)
# ---- ground pours, both layers
def zone(layer,pri=0):
    z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net('GND'))
    o=z.Outline(); o.NewOutline()
    for x,y in ((0,0),(W,0),(W,H),(0,H)): o.Append(mm(OX+x),mm(OY+y))
    z.SetLocalClearance(mm(0.2)); z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(pri); b.Add(z); return z
zone(F); zone(B)
# keep-out: nothing but ground on B.Cu under the RF path (keeps the CPWG reference plane solid)
ko=pcbnew.ZONE(b); ko.SetIsRuleArea(True); ko.SetLayer(B)
ko.SetDoNotAllowTracks(True); ko.SetDoNotAllowVias(False); ko.SetDoNotAllowCopperPour(False); ko.SetDoNotAllowPads(False); ko.SetDoNotAllowFootprints(False)
o=ko.Outline(); o.NewOutline()
for x,y in ((37.0,24.0),(65,24.0),(65,32.0),(37.0,32.0)): o.Append(mm(OX+x),mm(OY+y))
ko.SetZoneName('RF_B.Cu_keepout'); b.Add(ko)
# ---- ground vias: fences along the RF line, pad vias, then a stitching grid
obst=[]  # (kind, data)
def collect():
    obst.clear()
    for f in b.GetFootprints():
        for p in f.Pads():
            bb=p.GetBoundingBox(); n=p.GetNetname()
            obst.append(('box',pcbnew.ToMM(bb.GetLeft())-OX,pcbnew.ToMM(bb.GetTop())-OY,pcbnew.ToMM(bb.GetRight())-OX,pcbnew.ToMM(bb.GetBottom())-OY,n,p.GetDrillSize().x>0 and p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH))
        for z in f.Zones():
            bb=z.GetBoundingBox(); obst.append(('box',pcbnew.ToMM(bb.GetLeft())-OX,pcbnew.ToMM(bb.GetTop())-OY,pcbnew.ToMM(bb.GetRight())-OX,pcbnew.ToMM(bb.GetBottom())-OY,'KEEPOUT',False))
    for t in b.GetTracks():
        if t.GetClass()=='PCB_VIA':
            q=t.GetPosition(); obst.append(('circ',pcbnew.ToMM(q.x)-OX,pcbnew.ToMM(q.y)-OY,0.3,t.GetNetname()))
        else:
            s=t.GetStart(); e=t.GetEnd()
            obst.append(('seg',pcbnew.ToMM(s.x)-OX,pcbnew.ToMM(s.y)-OY,pcbnew.ToMM(e.x)-OX,pcbnew.ToMM(e.y)-OY,pcbnew.ToMM(t.GetWidth())/2,t.GetNetname()))
def dseg(px,py,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L))
    return math.hypot(px-ax-t*dx,py-ay-t*dy)
def ok(x,y,r=0.3,cl=0.3,gnd_ok=False):
    # inside board with margin, away from rounded corners
    if x<r+0.6 or y<r+0.6 or x>W-r-0.6 or y>H-r-0.6: return False
    for cx,cy in ((R,R),(W-R,R),(R,H-R),(W-R,H-R)):
        if (x<R and y<R or x>W-R and y<R or x<R and y>H-R or x>W-R and y>H-R) and math.hypot(x-cx,y-cy)>R-r-0.6: return False
    for (x0,y0,x1,y1) in (NOTCH,SLOT):
        if x0-r-0.6<x<x1+r+0.6 and y0-r-0.6<y<y1+r+0.6: return False
    for o in obst:
        if o[0]=='box':
            _,l,t,rr,bt,n,npth=o
            m=r+cl+(0.5 if npth else 0)
            if gnd_ok and n=='GND' and not npth: continue
            if l-m<x<rr+m and t-m<y<bt+m: return False
        elif o[0]=='circ':
            _,cx,cy,cr,n=o
            if math.hypot(x-cx,y-cy)<cr+r+(0.35 if n=='GND' else cl): return False
        else:
            _,ax,ay,bx,by,hw,n=o
            if dseg(x,y,ax,ay,bx,by)<hw+r+cl: return False
    return True
TEXTS_BOX=[(15.08,19.9,12.0,1.0),(20.2,41.3,19.0,1.2),(32.5,54.6,30.0,1.0),(59.3,33.0,3.0,1.2),(40.0,24.6,12,1.0),(54.77,14.2,6,1.2)]
collect()
for (tx,ty,tw,th) in TEXTS_BOX:
    obst.append(('box',tx-tw/2,ty-th/2,tx+tw/2,ty+th/2,'TEXT',False))
added=[0]
def gv(x,y,gnd_ok=False):
    if ok(x,y,gnd_ok=gnd_ok):
        v=via('GND',x,y); added[0]+=1
        c=v.GetPosition(); obst.append(('circ',x,y,0.3,'GND')); return True
    return False
# vias inside the GND pads of the RF parts (SMA, SAW, LNA tab, u.FL, shunt parts)
for ref in ('J3','J4'):
    for p in FP[ref].Pads():
        if p.GetNetname()!='GND': continue
        x,y=pcbnew.ToMM(p.GetPosition().x)-OX,pcbnew.ToMM(p.GetPosition().y)-OY
        if ref in ('J3',):
            for dy in (-1.4,0,1.4):
                gv(x-1.0+0.0,y+dy,gnd_ok=True)
        else:
            # just outside the pad, away from the RF line
            for d in ((0,1.0),(0,-1.0),(1.0,0),(-1.0,0),(0.9,0.9),(-0.9,0.9),(0.9,-0.9),(-0.9,-0.9)):
                if gv(x+d[0],y+d[1]): break
# fences along both sides of the RF line
x=63.0
while x>38.5:
    for yy in (YL-1.5,YL+1.5): gv(x,yy)
    x-=1.2
for xx in [i*0.6 for i in range(50,110)]:
    for yy in (13.8,26.0): pass
# stitching grid every 2.5 mm
for i in range(1,26):
    for j in range(1,23):
        gv(i*2.5,j*2.5)
print('ground vias',added[0])
# ---- silkscreen
def txt(s,x,y,size=1.0,layer=pcbnew.F_SilkS,ang=0,just=None):
    t=pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(P(x,y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size),mm(size))); t.SetTextThickness(mm(size*0.15)); t.SetTextAngleDegrees(ang)
    if layer==pcbnew.B_SilkS: t.SetMirrored(True)
    if just=='left': t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    b.Add(t)
names=['VIN','GND','EN','G0','SCK','MISO','MOSI','CS','RST']
for i,nm in enumerate(names):
    x,y=pad('J2',str(i+1)); txt(nm,x,y-(2.2 if i%2==0 else 3.3),0.8)
for i in range(5):
    x,y=pad('J5',str(i+1)); txt('G%d'%(i+1),x,y-2.0,0.8)
txt('Adafruit RFM95W breakout',20.2,41.3,0.8)
txt('ANT',59.3,33.0,1.0)
txt('u.FL to RFM95W',40.0,24.6,0.8)
txt('RX',54.77,14.2,1.0)
txt('Pi 4B LoRa HAT 915 MHz rev A',32.5,54.6,0.8)
txt('Pi 4B LoRa HAT rev A',30,30,1.2,pcbnew.B_SilkS)
# small parts: reference designators on the Fab layer (no room on silk in the RF section)
for ref,f in FP.items():
    if ref[0] in 'CRLDFUH' :
        f.Reference().SetLayer(pcbnew.F_Fab)
# ---- fill and save
pcbnew.SaveBoard(OUT,b)
b2=pcbnew.LoadBoard(OUT)
b2.BuildConnectivity()
filler=pcbnew.ZONE_FILLER(b2); filler.Fill(b2.Zones())
pcbnew.SaveBoard(OUT,b2)
print('saved')
