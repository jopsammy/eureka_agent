# -*- coding: utf-8 -*-
"""
W72-A independent (blind) recompute. Implements ONLY from the written model spec;
does NOT read/import scale_model.py.

Two O_exp interpretations are emitted from the SAME simulated losses:
  RAW   : O_exp = E[loss]            (literal spec; loss may exceed d for oracle/qhat cold regions)
  CAPPED: O_exp = E[min(loss, d)]     (diagnostic: does main's MC use a capped loss?)

Everything else per spec:
  L in {1e2..1e7}; R=max(4,min(64,L//10)); ell=L/R equal regions (integer boundaries round(r*ell)).
  hazard two-point hot 0.131 / cold 0.005 (p=0.5), mu=0.068.
  faults per-step Bernoulli(h_r); positions = faulted integer offsets within region.
  loss (inclusive) = distance to most-recent earlier-or-equal checkpoint (region-local grid offsets 0,s,2s,...).
  spacing s=sqrt(2*kappa/hazard_est), kappa=13.6 => struct s=20=d+1.
  S-stride / S-DP : s=20.  oracle : s_r=sqrt(2*kappa/h_r).  qhat-DP : per-region online Gamma-Poisson,
  cold start hhat=mu(s=20); after j-th fault at offset n, k=j-1 prior: hhat=(a0+k)/(b0+n), a0=mu*m0,b0=m0,m0=20.
  O_cov=P(loss<=d=19). O_cvar=CVaR_0.9 (mean of worst 10%, UNCAPPED).
Internal code-level watchdog <=115s. Four-value status. Not closure.
"""
import json, math, os, time
import numpy as np

T0 = time.time(); DEADLINE_S = 115.0
def over(): return (time.time() - T0) > DEADLINE_S

MU=0.068; H_HI=0.131; H_LO=0.005; KAPPA=13.6; D=19; M0=20.0; A0=MU*M0; B0=M0; S_STRUCT=20.0
SEED=20261201; NS=10
SCALES=[100,1000,10000,100000,1000000,10000000]
STRATS=["S-stride","S-DP","qhat-DP","oracle"]
HERE=os.path.dirname(os.path.abspath(__file__))
MAIN_TABLE=os.path.join(HERE,"..","f38b_w72a_scale","20261201T064551Z","table.json")

def nreg(L): return max(4,min(64,L//10))
def bounds(L,R,ell):
    b=[int(round(r*ell)) for r in range(R+1)]; b[0]=0; b[-1]=L; return b
def cvar_worst(a,q=0.9):
    if len(a)==0: return float('nan')
    k=max(1,int(math.ceil((1-q)*len(a)))); return float(np.sort(a)[-k:].mean())

def losses_region(offs, strat, h, budget):
    if strat in ("S-stride","S-DP"):
        return offs % S_STRUCT
    if strat=="oracle":
        s=math.sqrt(2*KAPPA/h); return offs - np.floor(offs/s)*s
    # qhat-DP event-driven causal online
    m=len(offs); out=np.empty(m); last=0.0; s=math.sqrt(2*KAPPA/MU); k=0
    for i in range(m):
        if (i & 4095)==0 and budget(): raise TimeoutError("deadline")
        x=offs[i]; j=math.floor((x-last)/s)
        if j>0: last+=j*s
        out[i]=x-last; k+=1; hh=(A0+k)/(B0+x); s=math.sqrt(2*KAPPA/hh)
    return out

def simulate(L,strat,seed):
    R=nreg(L); ell=L/R; b=bounds(L,R,ell); rng=np.random.default_rng(seed)
    hot=rng.random(R)<0.5; acc=[]
    for r in range(R):
        s0,e0=b[r],b[r+1]; N=e0-s0
        if N<=0: continue
        h=H_HI if hot[r] else H_LO
        offs=np.flatnonzero(rng.random(N)<h).astype(float)
        if len(offs)==0: continue
        acc.append(losses_region(offs,strat,h,over))
    a=np.concatenate(acc) if acc else np.empty(0)
    if len(a)==0:
        return dict(raw=dict(O_cov=float('nan'),O_exp=float('nan'),O_cvar=float('nan')),
                    cap=dict(O_cov=float('nan'),O_exp=float('nan'),O_cvar=float('nan')))
    raw=dict(O_cov=float(np.mean(a<=D)),O_exp=float(a.mean()),O_cvar=cvar_worst(a))
    ac=np.minimum(a,D)
    cap=dict(O_cov=float(np.mean(a<=D)),O_exp=float(ac.mean()),O_cvar=cvar_worst(a))  # cvar uncapped
    return dict(raw=raw,cap=cap)

def spearman(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    def rank(v):
        o=np.argsort(v,kind="mergesort"); r=np.empty(len(v)); sv=v[o]; i=0
        while i<len(v):
            j=i
            while j+1<len(v) and sv[j+1]==sv[i]: j+=1
            for k in range(i,j+1): r[o[k]]=(i+j)/2+1
            i=j+1
        return r
    rx=rank(x)-rank(x).mean(); ry=rank(y)-rank(y).mean()
    den=math.sqrt((rx*rx).sum()*(ry*ry).sum()); return float((rx*ry).sum()/den) if den>0 else float('nan')

def persistent_cross(vals, tau):
    n=len(vals); ci=None
    for i in range(n):
        if all(vals[j]>=tau for j in range(i,n)): ci=i; break
    if ci is None: return None
    if ci==0: return float(SCALES[0])
    x0,x1=SCALES[ci-1],SCALES[ci]; y0,y1=vals[ci-1],vals[ci]
    if y1==y0: return float(x0)
    return float(x0+(tau-y0)/(y1-y0)*(x1-x0))

def compare(mine, mainT):
    per={}; exp_ok=True; sort_ok=True
    for L in SCALES:
        per[str(L)]={}
        for st in STRATS:
            m=mine[str(L)][st]; g=mainT[str(L)][st]
            de=m["O_exp"]-g["O_exp"]; dc=m["O_cov"]-g["O_cov"]; dv=m["O_cvar"]-g["O_cvar"]
            ok=abs(de)<=0.5; exp_ok&=ok
            per[str(L)][st]={"d_O_exp":round(de,4),"d_O_cov":round(dc,4),"d_O_cvar":round(dv,4),"oexp_ok":bool(ok)}
        mo=sorted(STRATS,key=lambda s:mine[str(L)][s]["O_exp"])
        go=sorted(STRATS,key=lambda s:mainT[str(L)][s]["O_exp"])
        per[str(L)]["_sort"]= "match" if mo==go else f"DIFF mine={mo} main={go}"
        if mo!=go: sort_ok=False
    return {"per_cell":per,"oexp_within_0.5_all":exp_ok,"sort_match_all":sort_ok,
            "all_consistent":bool(exp_ok and sort_ok)}

def table_of(tables,key):
    return {str(L):{st:{k:float(np.nanmean([tables[str(L)][st]["__seeds"][si][key][k] for si in range(len(tables[str(L)][st]["__seeds"]))]))
                        for k in ("O_cov","O_exp","O_cvar")} for st in STRATS} for L in SCALES}

def main():
    result={"label":"W72-A independent blind recompute (self-implemented from spec; NOT closure)",
            "claim_level":"model-conditional","independent":True,"did_not_read_scale_model":True,
            "config":{"mu":MU,"h_hi":H_HI,"h_lo":H_LO,"kappa":KAPPA,"d":D,"m0":M0,"a0":A0,"b0":B0,
                      "seed_base":SEED,"n_seeds":NS},"scales":SCALES,"strategies":STRATS,
            "interpretations":{"RAW":"O_exp=E[loss] (spec literal)",
                               "CAPPED":"O_exp=E[min(loss,d)] (diagnostic for main MC)"}}
    # gather per-seed
    store={}
    try:
        for L in SCALES:
            store[str(L)]={}
            for st in STRATS:
                store[str(L)][st]={"__seeds":[simulate(L,st,SEED+s) for s in range(NS)]}
            print(f"[done] L={L} {time.time()-T0:.1f}s",flush=True)
    except TimeoutError:
        result["status"]="BLOCKED"; result["reason"]="internal_deadline"
        _w("indep_table_PARTIAL.json",result); print("[BLOCKED]",flush=True); return
    table_raw=table_of(store,"raw"); table_cap=table_of(store,"cap")
    result["table_raw"]=table_raw; result["table_capped"]=table_cap

    def answers(tab):
        rel=[(tab[str(L)]["S-stride"]["O_exp"]-tab[str(L)]["qhat-DP"]["O_exp"])/tab[str(L)]["S-stride"]["O_exp"] for L in SCALES]
        nstar=persistent_cross(rel,0.05)
        cov_q=[tab[str(L)]["qhat-DP"]["O_cov"] for L in SCALES]
        cov_s=[tab[str(L)]["S-stride"]["O_cov"] for L in SCALES]
        q_cov_better=any(q>s+1e-9 for q,s in zip(cov_q,cov_s))
        cv=[(tab[str(L)]["S-stride"]["O_cvar"]-tab[str(L)]["qhat-DP"]["O_cvar"])/tab[str(L)]["S-stride"]["O_cvar"] for L in SCALES]
        stable_cv=None
        for i in range(len(SCALES)):
            if all(cv[j]>0 for j in range(i,len(SCALES))): stable_cv=i; break
        # q approaches oracle on O_exp? gap q-oracle at last scale
        gap_last=tab[str(SCALES[-1])]["qhat-DP"]["O_exp"]-tab[str(SCALES[-1])]["oracle"]["O_exp"]
        return dict(N_star_O_exp=nstar, spearman=spearman([math.log10(L) for L in SCALES],rel),
                    reladv_by_scale={str(L):rel[k] for k,L in enumerate(SCALES)},
                    q_cov_ever_beats_struct=bool(q_cov_better),
                    q_cov_by_scale={str(L):cov_q[k] for k,L in enumerate(SCALES)},
                    cvar_adv_by_scale={str(L):cv[k] for k,L in enumerate(SCALES)},
                    cvar_stable_favorable_flip=bool(stable_cv is not None),
                    q_minus_oracle_Oexp_last_scale=float(gap_last),
                    q_at_oracle_last=(abs(gap_last)<=0.15))
    result["answers_raw"]=answers(table_raw)
    result["answers_capped"]=answers(table_cap)

    try:
        mainT=json.load(open(os.path.join(HERE,MAIN_TABLE),encoding="utf-8"))["table"]
        result["compare_vs_main_raw"]=compare(table_raw,mainT)
        result["compare_vs_main_capped"]=compare(table_cap,mainT)
    except Exception as e:
        result["compare_error"]=repr(e)

    # N* comparison
    mainN=json.load(open(os.path.join(HERE,MAIN_TABLE),encoding="utf-8")).get("crossover",{}).get("O_exp",{}).get("N_star")
    myN_r=result["answers_raw"]["N_star_O_exp"]; myN_c=result["answers_capped"]["N_star_O_exp"]
    result["N_star_compare"]={"main":mainN,"indep_raw":myN_r,"indep_capped":myN_c,
        "raw_within_1.5x": (myN_r is not None and mainN and 1/1.5<=myN_r/mainN<=1.5),
        "capped_within_1.5x": (myN_c is not None and mainN and 1/1.5<=myN_c/mainN<=1.5)}

    result["status"]="PASS"  # apparatus ran; see compare flags for consistency (not a closure)
    result["duration_s"]=round(time.time()-T0,2)
    _w("indep_table.json",result); _summary(result)
    print(f"[done] {result['duration_s']}s status={result['status']}",flush=True)

def _w(name,obj):
    p=os.path.join(HERE,name)
    with open(p,"w",encoding="utf-8") as f: json.dump(obj,f,ensure_ascii=False,indent=2)
    print("wrote",p,flush=True)

def _summary(r):
    L=[]
    L.append("# W72-A 独立盲复算（self-implemented from spec · NOT closure）\n")
    L.append(f"- 独立性: 未读/未import `scale_model.py`; 自建模拟. seeds/cell={NS}, duration={r.get('duration_s')}s")
    L.append("- O_exp 双解读: RAW=E[loss]（规格字面）; CAPPED=E[min(loss,d)]（诊断 main 的 MC）\n")
    for tag,key in (("RAW","table_raw"),("CAPPED","table_capped")):
        L.append(f"## 表（{tag}）三目标×六规模×四策略\n")
        L.append("| N | strategy | O_cov | O_exp | O_cvar |")
        L.append("|---|---|---|---|---|")
        for Lx in SCALES:
            for st in STRATS:
                c=r[key][str(Lx)][st]
                L.append(f"| {Lx:g} | {st} | {c['O_cov']:.4f} | {c['O_exp']:.3f} | {c['O_cvar']:.3f} |")
        L.append("")
    cr=r.get("compare_vs_main_capped",{})
    rr=r.get("compare_vs_main_raw",{})
    L.append("## 与 table.json 对照\n")
    L.append(f"- RAW: O_exp all within 0.5 = {rr.get('oexp_within_0.5_all')}; sort all match = {rr.get('sort_match_all')}; all_consistent={rr.get('all_consistent')}")
    L.append(f"- CAPPED: O_exp all within 0.5 = {cr.get('oexp_within_0.5_all')}; sort all match = {cr.get('sort_match_all')}; all_consistent={cr.get('all_consistent')}")
    nc=r.get("N_star_compare",{})
    L.append(f"- N*: main={nc.get('main')} raw={nc.get('indep_raw')} capped={nc.get('indep_capped')} raw_within1.5x={nc.get('raw_within_1.5x')} capped_within1.5x={nc.get('capped_within_1.5x')}")
    L.append("\n## 三问（RAW / CAPPED）\n")
    for tag,a in (("RAW",r['answers_raw']),("CAPPED",r['answers_capped'])):
        L.append(f"- [{tag}] ① q O_cov 恒不优于struct={not a['q_cov_ever_beats_struct']} | "
                 f"② q 末规模≈oracle={a['q_at_oracle_last']}(gap={a['q_minus_oracle_Oexp_last_scale']:.3f}) | "
                 f"③ cvar 稳定翻转={a['cvar_stable_favorable_flip']} | Spearman={a['spearman']:.3f}")
    L.append("\n_disclaimer: 独立盲复算，非产品结论、非闭合。_")
    p=os.path.join(HERE,"SUMMARY.md")
    open(p,"w",encoding="utf-8").write("\n".join(L)+"\n"); print("wrote",p,flush=True)

if __name__=="__main__": main()
