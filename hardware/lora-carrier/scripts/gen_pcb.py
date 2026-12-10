import pcbnew, uuid, math, sys, json
from design import PARTS
NS=uuid.UUID('6f1c1a52-6a0e-4c43-9a0b-6e1e2a3b4c5d')
def U(*k): return str(uuid.uuid5(NS,'/'.join(map(str,k))))
OUT=sys.argv[1]
OX,OY=100.0,70.0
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
# ---- outline (Pi Zero size, 3 mm corners, same as KiCad uHAT template)
def seg(a,bb):
    s=pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(*a)); s.SetEnd(P(*bb)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.05)); b.Add(s)
def arc(st,mid,en):
    s=pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetArcGeometry(P(*st),P(*mid),P(*en)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.05)); b.Add(s)
W,H,R=65.0,30.0,3.0
k=R*(1-1/math.sqrt(2))
seg((R,0),(W-R,0)); seg((W,R),(W,H-R)); seg((W-R,H),(R,H)); seg((0,H-R),(0,R))
arc((W-R,0),(W-k,k),(W,R)); arc((W,H-R),(W-k,H-k),(W-R,H)); arc((R,H),(k,H-k),(0,H-R)); arc((0,R),(k,k),(R,0))
# ---- footprints
FP={}
import re
NETLIST={}
_t=open(sys.argv[2] if len(sys.argv)>2 else 'lora-carrier.net').read(); _t=_t[_t.find('(nets'):]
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
for h,(x,y) in zip(('H1','H2','H3','H4'),((3.5,3.5),(61.5,3.5),(3.5,26.5),(61.5,26.5))): place(h,x,y)
YL=17.5   # RF line
def place2(ref,p1,d):
    # put pad 1 on p1 with pad 2 in direction d (unit vector)
    for rot in (0,90,180,-90):
        place(ref,0,0,rot,anchor=('1',p1[0],p1[1]))
        x2,y2=pad(ref,'2')
        if (x2-p1[0])*d[0]+(y2-p1[1])*d[1]>0.5: return
    raise Exception(ref)
place('J2',0,0,90,anchor=('1',8.5,26.5))
place('J3',65-2.1,YL,0)
UP,DN,LT,RT=(0,-1),(0,1),(-1,0),(1,0)
place2('D1',(59.1,YL),DN)
place2('C1',(57.55,YL),UP)
place2('L1',(55.8,YL),LT)
place2('C2',(52.6,YL),UP)
place('FL1',49.0,YL,180)
place2('R1',(50.275-0.5,21.5),LT)
place2('C3',(45.675,YL),LT)
place('U1',0,0,-90,anchor=('1',42.4,YL))
place2('C4',(36.075,YL),LT)
place2('R2',(41.675,24.5),LT)
place2('L2',(37.6,YL),UP)
place('J4',0,0,180,anchor=('1',32.65,YL))
place2('FB1',(37.6,12.9),DN)
place2('C5',(39.125,14.5),RT)
place2('C6',(35.975,14.6),LT)
place2('C7',(39.15,12.75),RT)
place2('R3',(33.825,12.75),RT)
place2('C8',(7.0,21.0),RT)
for r in ('D1','C1','L1','C2','FL1','R1','C3','U1','C4','R2','L2','J4','FB1','C5','C6','C7','R3','C8','J2','J3'):
    print(r,[(p.GetNumber(),)+tuple(round(v,3) for v in pad(r,p.GetNumber())) for p in FP[r].Pads()][:4])
# 3D only: the RFM95W breakout sitting in J2 (board-only footprint, not in the BOM)
brk=pcbnew.FOOTPRINT(b); brk.SetReference('BRK1'); brk.SetValue('Adafruit RFM95W breakout (3D only)')
brk.SetFPID(pcbnew.LIB_ID('lora-carrier','RFM95W_breakout_3D'))
brk.SetBoardOnly(True); brk.SetExcludedFromBOM(True); brk.SetExcludedFromPosFiles(True)
brk.Reference().SetVisible(False); brk.Value().SetVisible(False)
brk.Reference().SetLayer(pcbnew.F_Fab); brk.Value().SetLayer(pcbnew.F_Fab)
m3=pcbnew.FP_3DMODEL(); m3.m_Filename='${KIPRJMOD}/3dmodels/Adafruit_RFM95W_breakout.step'; brk.Add3DModel(m3)
b.Add(brk); brk.SetPosition(P(*pad('J2','1')))
# sanity: Pi header pin positions
for n,(x,y) in {'1':(8.37,4.77),'2':(8.37,2.23),'3':(10.91,4.77),'40':(56.63,2.23)}.items():
    px,py=pad('J1',n); assert abs(px-x)<1e-3 and abs(py-y)<1e-3,(n,px,py)
print('J2 pads',[pad('J2',str(i)) for i in (1,9)])
print('J3 pad1',pad('J3','1'),'FL1',pad('FL1','2'),pad('FL1','5'),'U1',pad('U1','1'),pad('U1','3'))
# ---- tracks
def trk(netname,pts,w=0.25,layer=pcbnew.F_Cu):
    for a,c in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net(netname)); b.Add(t)
def via(netname,x,y,d=0.6,dr=0.3):
    v=pcbnew.PCB_VIA(b); v.SetPosition(P(x,y)); v.SetWidth(mm(d)); v.SetDrill(mm(dr)); v.SetNet(net(netname)); b.Add(v); return v
RFW=1.2
B=pcbnew.B_Cu; F=pcbnew.F_Cu
# RF chain (50 ohm CPWG: 1.2 mm track / 0.2 mm gap over the bottom ground plane)
j3=pad('J3','1')
trk('/RF_ANT',[j3,pad('L1','1')],RFW)
trk('/RF_MATCH',[pad('L1','2'),(51.3,YL)],RFW); trk('/RF_MATCH',[(51.3,YL),pad('FL1','2')],0.6)
trk('/RF_MATCH',[(51.7,YL),(51.7,21.5),pad('R1','1')],0.4)
trk('/RF_FILT',[pad('FL1','5'),(46.7,YL)],0.6); trk('/RF_FILT',[(46.7,YL),pad('C3','1')],RFW)
trk('/RF_FILT',[(46.4,YL),(46.4,24.5),pad('R2','1')],0.4); trk('/RF_FILT',[(46.4,21.5),pad('R1','2')],0.4)
trk('/LNA_IN',[pad('C3','2'),pad('U1','1')],0.9)
trk('/LNA_OUT',[pad('U1','3'),pad('C4','1')],0.9)
trk('/RF_OUT',[pad('C4','2'),pad('J4','1')],1.0)
trk('/RF_OUT',[(33.6,YL),(33.6,24.5),pad('R2','2')],0.4)
# LNA supply
trk('/LNA_VCC',[pad('L2','2'),pad('FB1','2')],0.4); trk('/LNA_VCC',[pad('FB1','2'),pad('C5','1')],0.4); trk('/LNA_VCC',[pad('FB1','2'),pad('C6','1')],0.4)
trk('/LNA_5V',[pad('R3','2'),(37.1,12.75),pad('FB1','1')],0.5); trk('/LNA_5V',[pad('FB1','1'),(37.6,12.75),pad('C7','1')],0.5)
# +5V: Pi pins 2/4 -> left edge -> breakout VIN, branch to LNA supply
trk('+5V',[pad('J1','4'),pad('J1','2'),(6.0,2.23),(6.0,24.5),pad('J2','1')],0.6)
trk('+5V',[(6.0,21.0),pad('C8','1')],0.6)
trk('+5V',[(6.0,12.75),pad('R3','1')],0.5)
# SPI / control: verticals on B.Cu, horizontal lanes on F.Cu
sig=[('/LORA_DIO0','15',None,6.5,'4'),('/SPI_MOSI','19',None,7.5,'7'),('/LORA_RST','22',32.5,8.5,'9'),
     ('/SPI_MISO','21',None,9.5,'6'),('/SPI_SCK','23',None,10.5,'5'),('/LORA_CS','26',37.58,11.5,'8')]
for n,pin,esc,lane,dpin in sig:
    sx,sy=pad('J1',pin); dx,dy=pad('J2',dpin)
    if esc is None:
        up=[(sx,sy),(sx,lane)]; vx=sx
    else:
        up=[(sx,sy),(esc,sy+1.27),(esc,lane)]; vx=esc
    trk(n,up,0.25,B); via(n,vx,lane)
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
for x,y in ((31,13.8),(65,13.8),(65,25.5),(31,25.5)): o.Append(mm(OX+x),mm(OY+y))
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
collect()
for (tx,ty,tw,th) in [(20.0,21.0,19.0,1.2),(38.0,28.7,25.0,1.0),(52.0,25.6,12.0,1.0),(59.3,22.8,3.0,1.2)]:
    obst.append(('box',tx-tw/2,ty-th/2,tx+tw/2,ty+th/2,'TEXT',False))
added=[0]
def gv(x,y,gnd_ok=False):
    if ok(x,y,gnd_ok=gnd_ok):
        v=via('GND',x,y); added[0]+=1
        c=v.GetPosition(); obst.append(('circ',x,y,0.3,'GND')); return True
    return False
# vias inside the GND pads of the RF parts (SMA, SAW, LNA tab, u.FL, shunt parts)
for ref in ('J3','FL1','U1','J4','D1','C1','C2','C5','C6','C7','C8'):
    for p in FP[ref].Pads():
        if p.GetNetname()!='GND': continue
        x,y=pcbnew.ToMM(p.GetPosition().x)-OX,pcbnew.ToMM(p.GetPosition().y)-OY
        if ref=='U1':
            for dx in (-1.2,0,1.2):
                for dy in (0.3,1.4):
                    gv(40.9+dx,YL+1.95+dy,gnd_ok=True)
        elif ref in ('J3',):
            for dy in (-1.4,0,1.4):
                gv(x-1.0+0.0,y+dy,gnd_ok=True)
        else:
            # just outside the pad, away from the RF line
            for d in ((0,1.0),(0,-1.0),(1.0,0),(-1.0,0),(0.9,0.9),(-0.9,0.9),(0.9,-0.9),(-0.9,-0.9)):
                if gv(x+d[0],y+d[1]): break
# fences along both sides of the RF line
x=63.0
while x>31.0:
    for yy in (YL-1.5,YL+1.5): gv(x,yy)
    x-=1.2
for xx in [i*0.6 for i in range(50,110)]:
    for yy in (13.8,26.0): pass
# stitching grid every 2.5 mm
for i in range(1,26):
    for j in range(1,12):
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
txt('Adafruit RFM95W breakout',20.0,21.0,0.8)
txt('ANT',59.3,22.8,1.0)
txt('u.FL',31.6,14.4,0.8)
txt('RX ONLY with LNA',52.0,25.6,0.8)
txt('Pi Zero W LoRa carrier 915 MHz rev A',38.0,28.7,0.8)
txt('Pi Zero W LoRa carrier rev A - mount J1 here',32.5,15,1.0,pcbnew.B_SilkS)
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
