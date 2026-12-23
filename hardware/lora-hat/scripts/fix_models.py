import re,sys
p=sys.argv[1]; t=open(p).read()
t=re.sub(r'\(model "\$\{KICAD\d_3DMODEL_DIR\}/[^"/]+\.3dshapes/([^"]+)\.wrl"',lambda m:'(model "${KIPRJMOD}/3dmodels/%s.step"'%m.group(1),t)
open(p,'w').write(t)
