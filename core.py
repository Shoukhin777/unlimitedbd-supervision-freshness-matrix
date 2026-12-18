from __future__ import annotations
import json, hashlib, re

def obj(value, required, optional=()):
    if not isinstance(value,dict) or not required.issubset(value) or set(value)-set(required)-set(optional):
        raise ValueError("invalid object fields")

def label(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,119}",value):
        raise ValueError("invalid identifier")
    return value

def labels(value):
    if not isinstance(value,list) or len(value)>10000: raise ValueError("invalid identifiers")
    result=[label(x) for x in value]
    if len(set(result))!=len(result): raise ValueError("duplicate identifier")
    return sorted(result)

def integer(value, lo, hi):
    if type(value) is not int or not lo<=value<=hi: raise ValueError("integer out of range")
    return value

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def evaluate(d):
    obj(d,{'now','policies','snapshots'},{'future_tolerance'})
    now=integer(d['now'],0,10**12); tolerance=integer(d.get('future_tolerance',30),0,300)
    if not isinstance(d['policies'],dict) or not d['policies'] or not isinstance(d['snapshots'],dict): raise ValueError("invalid maps")
    states={}
    for name,ttl in sorted(d['policies'].items()):
        label(name); integer(ttl,1,10**9)
        s=d['snapshots'].get(name)
        if s is None: states[name]='missing'; continue
        obj(s,{'checked','healthy'}); age=now-integer(s['checked'],0,10**12)
        if s['healthy'] not in (True,False,None) or type(s['healthy']) not in (bool,type(None)): raise ValueError("invalid health")
        states[name]='future' if age < -tolerance else 'stale' if age>=ttl else 'unknown' if s['healthy'] is None else 'healthy' if s['healthy'] else 'unhealthy'
    return {'states':states,'ready':all(v=='healthy' for v in states.values()),'attention':[k for k,v in states.items() if v!='healthy']}
