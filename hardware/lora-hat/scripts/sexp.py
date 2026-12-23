import re
def tokenize(s):
    return re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', s)
def parse(s):
    toks=tokenize(s); pos=0
    def rd():
        nonlocal pos
        t=toks[pos]; pos+=1
        if t=='(':
            l=[]
            while toks[pos]!=')': l.append(rd())
            pos+=1; return l
        return t
    return rd()
def find_raw(txt, name):
    i=txt.find('(symbol "%s"'%name)
    if i<0: raise KeyError(name)
    d=0
    for j in range(i,len(txt)):
        c=txt[j]
        if c=='"':
            # skip string
            k=j+1
            while txt[k]!='"':
                if txt[k]=='\\':k+=1
                k+=1
            continue
        if c=='(':d+=1
        elif c==')':
            d-=1
            if d==0: return txt[i:j+1]
