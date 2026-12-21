# -*- coding: utf-8 -*-
"""Scratch: test alternative loss aggregation (cap at d) and qhat local-reset variant,
compare to main table. Read-only reasoning; writes only under this dir."""
import json, math, os, time
import numpy as np

T0=time.time()
MU=0.068; H_HI=0.131; H_LO=0.005; KAPPA=13.6; D=19; M0=20.0; A0=MU*M0; B0=M0; S_STRUCT=20.0
SEED=20261201; NS=10
SCALES=[100,1000,10000,100000,1000000,10000000]
STRATS=["S-stride","qhat-DP","oracle"]

def nreg(L): return max(4,min(64,L//10))
def bounds(L,R,ell):
    b=[int(round(r*ell)) for r in range(R+1)]; b[0]=0; b[-1]=L; return b

def cvar(losses,q=0.9):
    if len(losses)==0: return float('nan')
    k=max(1,int(math.ceil((1-q)*len(losses))))
    a=np.sort(losses); return float(a[-k:].mean())

def sim(L,strat,seed,cap=False):
    R=nreg(L); ell=L/R; b=bounds(L,R,ell); rng=np.random.default_rng(seed)
    hot=rng.random(R)<0.5; acc=[]
    for r in range(R):
        s0,e0=b[r],b[r+1]; N=e0-s0
        if N<=0: continue
        h=H_HI if hot[r] else H_LO
        offs=np.flatnonzero(rng.random(N)<h).astype(np.float64)
        if len(offs)==0: continue
        if strat=="S-stride":
            Ls=offs%S_STRUCT
        elif strat=="oracle":
            sc=math.sqrt(2*KAPPA/h); Ls=offs-np.floor(offs/sc)*sc
        elif strat=="qhat-DP":
            sc=math.sqrt(2*KAPPA/MU); last=0.0; out=np.empty(len(offs)); k=0
            for i in range(len(offs)):
                x=offs[i]; j=math.floor((x-last)/sc)
                if j>0: last+=j*sc
                out[i]=x-last; k+=1; hh=(A0+k)/(B0+x); sc=math.sqrt(2*KAPPA/hh)
            Ls=out
        if cap: Ls=np.minimum(Ls,D)
        acc.append(Ls)
    a=np.concatenate(acc) if acc else np.empty(0)
    return a

def agg(L,strat,cap):
    expec=[]; cov=[]; cv=[]
    for si in range(NS):
        a=sim(L,strat,SEED+si,cap)
        if len(a)==0: continue
        expec.append(a.mean()); cov.append((a<=D).mean()); cv.append(cvar(a))
    return float(np.mean(expec)),float(np.mean(cov)),float(np.mean(cv))

mainT=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","f38b_w72a_scale","20261201T064551Z","table.json"),encoding="utf-8"))["table"]

print("=== O_exp comparison: (raw | capped@d) vs main ===")
print(f"{'N':>9} {'strat':>10} {'raw':>8} {'cap':>8} {'main':>8} {'raw-main':>9} {'cap-main':>9}")
for L in SCALES:
    for st in STRATS:
        er,_,_=agg(L,st,False); ec,_,_=agg(L,st,True)
        m=mainT[str(L)][st]["O_exp"]
        print(f"{L:>9} {st:>10} {er:8.3f} {ec:8.3f} {m:8.3f} {er-m:9.3f} {ec-m:9.3f}")
print("elapsed",round(time.time()-T0,1))
