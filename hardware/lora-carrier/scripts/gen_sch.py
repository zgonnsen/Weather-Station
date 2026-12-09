import uuid, math, sys
from symlib import raw_symbol, pins
from design import PARTS, POWER
PROJ='lora-carrier'
NS=uuid.UUID('6f1c1a52-6a0e-4c43-9a0b-6e1e2a3b4c5d')
def U(*k): return str(uuid.uuid5(NS,'/'.join(map(str,k))))
ROOT=U('root')
POS={'J1':(63.5,88.9),'J2':(162.56,86.36),'C8':(185.42,76.2),
 'J3':(35.56,172.72),'D1':(63.5,172.72),'C1':(81.28,172.72),'L1':(96.52,172.72),'C2':(111.76,172.72),
 'FL1':(139.7,172.72),'R1':(139.7,203.2),'C3':(165.1,172.72),'U1':(190.5,172.72),'C4':(215.9,172.72),
 'R2':(190.5,203.2),'J4':(243.84,172.72),
 'R3':(139.7,241.3),'C7':(157.48,241.3),'FB1':(175.26,241.3),'C6':(193.04,241.3),'C5':(210.82,241.3),'L2':(228.6,241.3),
 'H1':(30.48,274.32),'H2':(45.72,274.32),'H3':(60.96,274.32),'H4':(76.2,274.32)}
out=[]; libs=set(); pwr_i=[0]
def eff(hide=False,just=None):
    j=' (justify %s)'%just if just else ''
    return '(effects (font (size 1.27 1.27))%s%s)'%(j,' (hide yes)' if hide else '')
def prop(name,val,x,y,hide=False,rot=0,just=None):
    v=val.replace('"','\\"')
    return '(property "%s" "%s" (at %.2f %.2f %d) %s)'%(name,v,x,y,rot,eff(hide,just))
FIELD={}
def symbol(libid,ref,val,fp,x,y,rot=0,dnp=False,desc='',pinnums=(),inbom=True,onboard=True,refhide=False,extra=()):
    libs.add(libid)
    s=['(symbol (lib_id "%s") (at %.2f %.2f %d) (unit 1) (exclude_from_sim no) (in_bom %s) (on_board %s) (dnp %s) (uuid "%s")'
       %(libid,x,y,rot,'yes' if inbom else 'no','yes' if onboard else 'no','yes' if dnp else 'no',U('sym',ref))]
    if refhide:
        s.append(prop('Reference',ref,x,y-3,hide=True)); s.append(prop('Value',val,x,y+3.5))
    else:
        (rx,ry,rj),(vx,vy,vj)=FIELD.get(ref,((2.54,-1.27,'left'),(2.54,1.27,'left')))
        s.append(prop('Reference',ref,x+rx,y+ry,just=rj)); s.append(prop('Value',val,x+vx,y+vy,just=vj))
    s.append(prop('Footprint',fp,x,y,hide=True)); s.append(prop('Datasheet','',x,y,hide=True))
    s.append(prop('Description',desc,x,y,hide=True))
    for k,v in extra: s.append(prop(k,v,x,y,hide=True))
    for p in pinnums: s.append('(pin "%s" (uuid "%s"))'%(p,U('pin',ref,p)))
    s.append('(instances (project "%s" (path "/%s" (reference "%s") (unit 1))))'%(PROJ,ROOT,ref))
    s.append(')'); out.append('\n'.join(s))
def wire(x1,y1,x2,y2,k):
    out.append('(wire (pts (xy %.2f %.2f) (xy %.2f %.2f)) (stroke (width 0) (type default)) (uuid "%s"))'%(x1,y1,x2,y2,U('w',k)))
def label(name,x,y,d,k):
    ang={(1,0):(0,'left'),(-1,0):(180,'right'),(0,-1):(90,'left'),(0,1):(270,'right')}[d]
    out.append('(label "%s" (at %.2f %.2f %d) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify %s bottom)) (uuid "%s"))'%(name,x,y,ang[0],ang[1],U('l',k)))
def power(net,x,y,d,k,flag=False):
    # rotation so that symbol body points along outward dir d (screen coords, y down)
    if net=='GND': base=(0,1)
    else: base=(0,-1)
    # CCW visual rotation: screen vector (x,y) -> rotate visually CCW by 90: (y,-x)
    rot=0;v=base
    while v!=d:
        v=(v[1],-v[0]); rot+=90
    pwr_i[0]+=1
    libid=POWER[net]
    ref='#PWR%02d'%pwr_i[0]
    # value text offset
    off={(0,1):(0,5.5),(0,-1):(0,-4.5),(1,0):(4,0),(-1,0):(-4,0)}[d]
    symbol(libid,ref,net,'',x,y,rot,pinnums=('1',),inbom=False,onboard=False,refhide=True)
    # fix value position
    out[-1]=out[-1].replace(prop('Value',net,x,y+3.5),prop('Value',net,x+off[0],y+off[1]))
def pwrflag(x,y,k):
    pwr_i[0]+=1
    symbol('power:PWR_FLAG','#FLG%02d'%pwr_i[0],'PWR_FLAG','',x,y,0,pinnums=('1',),inbom=False,onboard=False,refhide=True)
    out[-1]=out[-1].replace(prop('Value','PWR_FLAG',x,y+3.5),prop('Value','PWR_FLAG',x,y-4.5))
def noconn(x,y,k):
    out.append('(no_connect (at %.2f %.2f) (uuid "%s"))'%(x,y,U('nc',k)))
def text(t,x,y,k,size=1.27):
    t=t.replace('"','\\"').replace('\n','\\n')
    out.append('(text "%s" (exclude_from_sim no) (at %.2f %.2f 0) (effects (font (size %s %s)) (justify left top)) (uuid "%s"))'%(t,x,y,size,size,U('t',k)))

FIELD.update({'J1':((1.27,-29.21,None),(1.27,-26.67,None)),'J2':((3.81,-1.27,'left'),(3.81,1.27,'left')),
 'J3':((0,-6.35,None),(0,-8.89,None)),'J4':((0,-6.35,None),(0,-8.89,None)),'D1':((0,-3.81,None),(0,-6.35,None)),
 'FL1':((0,-8.89,None),(0,-11.43,None)),'U1':((0,-6.35,None),(0,-8.89,None))})
for h in ('H1','H2','H3','H4'): FIELD[h]=((0,-5.08,None),(0,-2.54,None))
SPECIAL={'J1','J2'}
flag_done=set()
special=[]
for ref,libid,val,fp,nets,dnp,desc in PARTS:
    X,Y=POS[ref]
    P=pins(libid)
    extra=[]
    symbol(libid,ref,val,fp,X,Y,0,dnp,desc,pinnums=sorted(P.keys(),key=lambda s:int(s)) ,extra=extra,inbom=not ref.startswith('H'))
    done=set()
    for num,(px,py,a,name,typ,hidden) in P.items():
        sx,sy=X+px,Y-py
        if (sx,sy) in done: continue   # stacked hidden pins
        done.add((sx,sy))
        net=nets.get(num)
        if net is None:
            noconn(sx,sy,ref+num); continue
        if ref in SPECIAL:
            special.append((ref,num,sx,sy,a,net)); continue
        oa=math.radians(a+180); d=(round(math.cos(oa)),-round(math.sin(oa)))
        L=2.54 if ref!='J1' else 2.54
        ex,ey=sx+d[0]*L,sy+d[1]*L
        wire(sx,sy,ex,ey,ref+num)
        if net in POWER:
            power(net,ex,ey,d,ref+num)
            if net not in flag_done and ref in ('J1',):
                flag_done.add(net); pwrflag(ex,ey,'flag'+net)
        else:
            label(net,ex,ey,d,ref+num)
# connectors: power pins joined on a short bus, signal pins on longer stubs with labels
def side(items,sgn,kind):
    # items: (num,sx,sy,net); sgn=+1 right side, -1 left side
    pw={}
    for num,sx,sy,net in items:
        if net in POWER: pw.setdefault(net,[]).append((sx,sy,num))
        else:
            ex=sx+sgn*10.16; wire(sx,sy,ex,sy,kind+num); label(net,ex,sy,(sgn,0),kind+num)
    for net,lst in pw.items():
        off=2.54 if net=='+5V' else 5.08
        ys=[p[1] for p in lst]; bx=lst[0][0]+sgn*off
        for sx,sy,num in lst:
            wire(sx,sy,bx,sy,kind+num)
            out.append('(junction (at %.2f %.2f) (diameter 0) (color 0 0 0 0) (uuid "%s"))'%(bx,sy,U('j',kind,num)))
        if net=='+5V':
            top=min(ys)-2.54; pts=sorted(set(ys+[top]))
            for i in range(len(pts)-1): wire(bx,pts[i],bx,pts[i+1],kind+'b5%d'%i)
            power('+5V',bx,top,(0,-1),kind+'p5')
            if '+5V' not in flag_done:
                flag_done.add('+5V'); wire(bx,top,bx+sgn*12.7,top,kind+'f5'); pwrflag(bx+sgn*12.7,top,kind+'flg5')
        else:
            bot=max(ys)+5.08; pts=sorted(set(ys+[bot]))
            for i in range(len(pts)-1): wire(bx,pts[i],bx,pts[i+1],kind+'bg%d'%i)
            power('GND',bx,bot,(0,1),kind+'pg')
            if 'GND' not in flag_done:
                flag_done.add('GND'); wire(bx,bot,bx+sgn*10.16,bot,kind+'fg'); pwrflag(bx+sgn*10.16,bot,kind+'flgg')
for ref in ('J1','J2'):
    it=[(n,sx,sy,net) for r,n,sx,sy,a,net in special if r==ref]
    left=[(n,sx,sy,net) for (n,sx,sy,net),(r,_,_,_,a,_) in zip(it,[q for q in special if q[0]==ref]) if a==0]
    right=[(n,sx,sy,net) for (n,sx,sy,net),(r,_,_,_,a,_) in zip(it,[q for q in special if q[0]==ref]) if a==180]
    side(left,-1,ref+'L'); side(right,1,ref+'R')
# pin function labels next to the Pi header
text('Pi pin functions:\n'+'\n'.join('%2d %s'%(i,__import__('design').PI_GPIO[i]) for i in range(1,41,2)),12.7,40.64,'pif1',1.0)
text('\n'+'\n'.join('%2d %s'%(i,__import__('design').PI_GPIO[i]) for i in range(2,41,2)),27.94,40.64,'pif2',1.0)
NOTES="""Pi Zero W v1.1 LoRa carrier, 915 MHz, rev A
Radio: Adafruit RFM95W breakout (SX1276) on J2, powered from 5 V (it has its own 3.3 V regulator and level shifting).
Pins match receiver/receiver_service.py: CS = CE1 (GPIO7, pin 26), RESET = GPIO25 (pin 22).
DIO0 (G0) goes to GPIO22 (pin 15), the same pin Adafruit's RFM9x bonnet uses; the CircuitPython driver polls and does not need it.

RF receive chain: SMA J3 -> ESD D1 -> pi match C1/L1/C2 -> SAW FL1 -> LNA U1 -> u.FL J4 -> short u.FL jumper -> breakout u.FL.
All RF nets (RF_*, LNA_IN, LNA_OUT) are 50 ohm grounded coplanar waveguide: 1.2 mm track, 0.2 mm gap, 1.6 mm 2-layer FR4.
Build options: no SAW -> leave out FL1, fit R1. No LNA -> leave out U1, L2, R3, fit R2. DNP parts are marked DNP.
RECEIVE ONLY with U1 fitted: never transmit from the RFM95W or the LNA can be damaged."""
text(NOTES,215.9,40.64,'notes')
text('Antenna input and 50 ohm RF front end',30.48,152.4,'rfhdr',2.0)
text('LNA supply (5 V, about 97 mA)',129.54,223.52,'bhdr',1.5)
text('Raspberry Pi Zero W header',45.72,33.02,'pihdr',2.0)
text('RFM95W breakout',147.32,60.96,'rfmhdr',2.0)
lib_txt='\n'.join(raw_symbol(l) for l in sorted(libs))
doc='''(kicad_sch (version 20231120) (generator "eeschema") (generator_version "8.0")
(uuid "%s")
(paper "A3")
(title_block (title "Pi Zero W LoRa carrier (RFM95W, 915 MHz)") (date "2026-12-09") (rev "A") (company "Weather Station") (comment 1 "Receiver for the Rainman FT020T station at 915.8 MHz"))
(lib_symbols
%s
)
%s
(sheet_instances (path "/" (page "1")))
)
'''%(ROOT,lib_txt,'\n'.join(out))
open(sys.argv[1],'w').write(doc)
print('written',len(doc))
