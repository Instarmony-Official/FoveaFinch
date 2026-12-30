"""Bounded, data-only operation grammar. No executable code or file/network actions."""
import math,re,copy,json
class ContractError(ValueError): pass
OPS={'rename':{'newLabel'},'addEdge':{'targetLabel'},'removeEdge':{'targetLabel'},'fill':{'color'},'bold':{'bold'},'move':{'targetDocumentCenter'}}
MAX_BLOCK=8

def require(v,msg):
    if not v:raise ContractError(msg)

def label(v):
    require(isinstance(v,str) and 1<=len(v)<=80 and v==v.strip() and not any(ord(c)<32 for c in v),'Use a nonempty exact visible label of at most 80 characters')
    return v

def validate_operations(operations):
    require(isinstance(operations,list) and 1<=len(operations)<=MAX_BLOCK,'A contract must contain 1 to 8 typed operations')
    result=[];seen=set()
    for x in operations:
        require(type(x)==dict,'Each operation must be an object')
        op=x.get('op');require(isinstance(op,str) and op in OPS,'Unsupported operation')
        require(set(x)=={'op','sourceLabel'}|OPS[op],'Unexpected or missing operation fields')
        y=copy.deepcopy(x);y['sourceLabel']=label(x['sourceLabel'])
        if op in ('addEdge','removeEdge'):
            y['targetLabel']=label(x['targetLabel']);require(y['targetLabel'].casefold()!=y['sourceLabel'].casefold(),'Self-loop is not supported')
        elif op=='rename':
            require(isinstance(x['newLabel'],str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _./&()+'-]{0,35}",x['newLabel']),'New label must be a short supported plain ASCII label')
            require(x['newLabel'].casefold()!=y['sourceLabel'].casefold(),'No-op rename')
        elif op=='fill':
            require(isinstance(x['color'],str) and re.fullmatch('#[0-9a-fA-F]{6}',x['color']),'Fill needs an exact #RRGGBB color')
            rgb=list(bytes.fromhex(x['color'][1:]));require(min(rgb)>=152 and max(rgb)>=210 and max(rgb)-min(rgb)>=13,'Only light detectable colored rectangular cards are supported')
            y['color']=x['color'].upper()
        elif op=='bold':require(x['bold'] is True,'Only set-bold=true is supported')
        elif op=='move':
            p=x['targetDocumentCenter'];require(isinstance(p,list) and len(p)==2 and all(type(z) in (int,float) and math.isfinite(z) for z in p),'Move needs a finite document center')
            require(0<=p[0]<=900 and 0<=p[1]<=550,'Document center out of bounds');y['targetDocumentCenter']=[float(p[0]),float(p[1])]
        key=canonical(y);require(key not in seen,'Duplicate exact operation');seen.add(key);result.append(y)
    return result

def canonical(op):
    return json.dumps(op,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)

def safe_goal(text):
    require(isinstance(text,str) and 1<=len(text.strip())<=4000 and not any(ord(c)<32 and c not in '\r\n\t' for c in text),'Goal must be 1 to 4000 visible text characters')
    return text.strip()
