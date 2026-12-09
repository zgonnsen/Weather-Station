import json,sys
p=sys.argv[1]; d=json.load(open(p))
ns=d['net_settings']; base=ns['classes'][0]
base['track_width']=0.25
rf=dict(base,name='RF',track_width=1.2,clearance=0.2,pcb_color='rgba(255, 128, 0, 0.000)')
pw=dict(base,name='Power',track_width=0.5,clearance=0.2)
ns['classes']=[base,rf,pw]
ns['netclass_patterns']=[{'netclass':'RF','pattern':'/RF_*'},{'netclass':'RF','pattern':'/LNA_IN'},{'netclass':'RF','pattern':'/LNA_OUT'},
  {'netclass':'Power','pattern':'+5V'},{'netclass':'Power','pattern':'/LNA_5V'},{'netclass':'Power','pattern':'/LNA_VCC'}]
dsr=d['board']['design_settings']
dsr['rules']['min_track_width']=0.2; dsr['rules']['min_clearance']=0.2
dsr['track_widths']=[0.0,0.25,0.5,1.2]; dsr['via_dimensions']=[{'diameter':0.0,'drill':0.0},{'diameter':0.6,'drill':0.3}]
d['meta']['filename']='lora-carrier.kicad_pro'
json.dump(d,open(p,'w'),indent=2)
