import re,sys
from sexp import parse
LIB='/usr/share/kicad/symbols/'
_cache={}
def raw_symbol(libid):
    lib,name=libid.split(':')
    txt=_cache.setdefault(lib,open(LIB+lib+'.kicad_sym').read())
    # robust paren matching ignoring strings
    i=txt.find('(symbol "%s"'%name)
    assert i>=0,libid
    d=0;j=i;instr=False
    while True:
        c=txt[j]
        if instr:
            if c=='\\': j+=1
            elif c=='"': instr=False
        else:
            if c=='"': instr=True
            elif c=='(': d+=1
            elif c==')':
                d-=1
                if d==0: break
        j+=1
    r=txt[i:j+1]
    m=re.match(r'\(symbol "[^"]+"\s*\(extends "([^"]+)"\)',r)
    if m:
        parent=m.group(1)
        praw=raw_symbol(lib+':'+parent)
        # child properties
        props=re.findall(r'\(property "([^"]+)"',r)
        # replace parent properties with child's by name
        from sexp import parse
        def prop_blocks(t):
            out={};k=0
            for mm in re.finditer(r'\(property "([^"]+)"',t):
                st=mm.start();d=0;q=st;ins=False
                while True:
                    c=t[q]
                    if ins:
                        if c=='\\': q+=1
                        elif c=='"': ins=False
                    else:
                        if c=='"': ins=True
                        elif c=='(': d+=1
                        elif c==')':
                            d-=1
                            if d==0: break
                    q+=1
                out[mm.group(1)]=(st,q+1,t[st:q+1])
            return out
        cp=prop_blocks(r); pp=prop_blocks(praw)
        res=praw
        for k,(st,en,blk) in sorted(pp.items(),key=lambda x:-x[1][0]):
            if k in cp: res=res[:st]+cp[k][2]+res[en:]
        res=res.replace('(symbol "%s:%s"'%(lib,parent),'(symbol "%s"'%libid,1)
        res=re.sub(r'\(symbol "%s_(\d+_\d+)"'%re.escape(parent),lambda mm:'(symbol "%s_%s"'%(name,mm.group(1)),res)
        return res
    return r.replace('(symbol "%s"'%name,'(symbol "%s"'%libid,1)
def pins(libid):
    t=parse(raw_symbol(libid))
    out={}
    def walk(n,unitname=None):
        for c in n:
            if isinstance(c,list) and c and c[0]=='symbol':
                walk(c,c[1].strip('"'))
            elif isinstance(c,list) and c and c[0]=='pin':
                at=[x for x in c if isinstance(x,list) and x[0]=='at'][0]
                num=[x for x in c if isinstance(x,list) and x[0]=='number'][0][1].strip('"')
                name=[x for x in c if isinstance(x,list) and x[0]=='name'][0][1].strip('"')
                hidden='hide' in c
                m=re.search(r'_(\d+)_(\d+)$',unitname or '')
                if m and m.group(2)=='2': continue
                out.setdefault(num,(float(at[1]),float(at[2]),int(float(at[3])) if len(at)>3 else 0,name,c[1],hidden))
    walk(t)
    return out
if __name__=='__main__':
    for l in sys.argv[1:]:
        print(l, pins(l))
