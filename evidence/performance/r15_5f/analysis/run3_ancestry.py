# -*- coding: utf-8 -*-
"""R15.5f RUN3 raw-profile ancestry analysis (offline, read-only).

End-anchor mapping: page_ms = js1 + (ts_us - prof_end_us)/1000.
For every sample inside [t_commit, t_ui] accumulate:
  * self time by node
  * self time by "driver chain" = the nearest ancestor frame whose function is a
    React scheduler/commit boundary (performWorkOnRoot / renderRootSync /
    flushPassiveEffects / commitRoot / flushSyncCallbacks / ...), plus the first
    product frame below it.
Then print the top drivers and every beginWork/commit chain with time.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

CASES = Path(r"D:\eureka_agent\test_reports\r15_5f\arms\clean\cases")
DRIVERS = {
    "performWorkOnRoot", "performSyncWorkOnRoot", "performConcurrentWorkOnRoot",
    "renderRootSync", "renderRootConcurrent", "commitRoot", "commitRootImpl",
    "flushPassiveEffects", "flushPassiveEffectsImpl", "flushSyncCallbacks",
    "flushSyncWorkAcrossRoots_impl", "flushSyncWorkOnAllRoots",
    "scheduleUpdateOnFiber", "dispatchSetState", "dispatchSetStateInternal",
    "ensureRootIsScheduled", "processRootScheduleInMicrotask",
    "flushSync", "flushSyncWork", "runWithFiberInDEV",
}
INTERESTING = {"beginWork", "commitRoot", "commitRootImpl", "commitMutationEffects",
               "commitLayoutEffects", "performWorkOnRoot", "renderWithHooks",
               "reconcileChildren", "reconcileChildrenArray", "flushPassiveEffects",
               "flushSyncCallbacks", "performSyncWorkOnRoot", "scheduleUpdateOnFiber",
               "dispatchSetState", "processRootScheduleInMicrotask"}


def load(case):
    summ = json.loads((CASES / case / "r155f_prof.json").read_text(encoding="utf-8"))
    raw = json.loads((CASES / case / "r155f_prof_raw.json").read_text(encoding="utf-8"))
    prof = raw.get("s00") or raw
    return summ, prof


def analyze(case):
    summ, prof = load(case)
    t_commit = summ.get("t_commit")
    t_ui = summ.get("t_ui")
    js1 = (summ.get("prof") or {}).get("js1")
    prof_end = (summ.get("prof") or {}).get("prof_end_us")
    if not (t_commit and t_ui and js1 and prof_end):
        return {"case": case, "error": "missing anchors"}
    nodes = prof.get("nodes") or []
    samples = prof.get("samples") or []
    deltas = prof.get("timeDeltas") or []
    id2 = {n.get("id"): n for n in nodes if isinstance(n, dict)}
    parent_of = {}
    for n in nodes:
        if not isinstance(n, dict):
            continue
        for ch in (n.get("children") or []):
            parent_of[ch] = n.get("id")
    start = float(prof.get("startTime"))

    def chain(nid, limit=40):
        out = []
        seen = set()
        cur = id2.get(nid)
        while cur is not None and len(out) < limit:
            cf = cur.get("callFrame") or {}
            fn = cf.get("functionName") or ""
            url = cf.get("url") or ""
            out.append((fn, url, cf.get("lineNumber")))
            p = parent_of.get(cur.get("id"))
            if p is None or p in seen:
                break
            seen.add(p)
            cur = id2.get(p)
        return out

    cum = start
    self_ms = defaultdict(float)
    driver_ms = defaultdict(float)
    driver_chain = {}
    driver_product = {}
    interesting = defaultdict(float)
    interesting_chain = {}
    n_in = 0
    total_in = 0.0
    for i, nid in enumerate(samples):
        d = float(deltas[i]) if i < len(deltas) else 0.0
        ts = cum
        cum += d
        page = float(js1) + (ts - float(prof_end)) / 1000.0
        if not (float(t_commit) <= page <= float(t_ui)):
            continue
        n_in += 1
        ms = d / 1000.0
        total_in += ms
        ch = chain(nid)
        leaf = ch[0] if ch else ("", "", None)
        self_ms[leaf] += ms
        # nearest driver ancestor (or the leaf itself if it is one)
        drv = None
        drv_idx = None
        for idx, (fn, url, line) in enumerate(ch):
            if fn in DRIVERS:
                drv = (fn, url, line)
                drv_idx = idx
                break
        if drv is None:
            drv = ("(no-driver)", ch[-1][1] if ch else "", None)
            drv_idx = len(ch) - 1
        driver_ms[drv] += ms
        if drv not in driver_chain:
            driver_chain[drv] = [f"{fn}@{url.rsplit('/', 1)[-1]}:{line}" for fn, url, line in ch[:min(len(ch), 18)]]
        # first product frame below driver
        prod = None
        for fn, url, line in ch[drv_idx:]:
            if "eureka_agent" in (url or "") and "/node_modules/" not in (url or ""):
                prod = (fn or "(anon)", url, line)
                break
        if prod:
            key = (drv, prod)
            driver_product[key] += ms
        if leaf[0] in INTERESTING:
            interesting[leaf] += ms
            if leaf not in interesting_chain:
                interesting_chain[leaf] = [f"{fn}@{url.rsplit('/', 1)[-1]}:{line}" for fn, url, line in ch[:min(len(ch), 18)]]
    return {
        "case": case, "window_ms": round(float(t_ui) - float(t_commit), 1),
        "profiled_in_window_ms": round(total_in, 2), "n_samples_in_window": n_in,
        "self_top": sorted(((round(v, 2), k) for k, v in self_ms.items()), reverse=True)[:15],
        "drivers": sorted(((round(v, 2), list(k), round(100 * v / total_in, 1) if total_in else None)
                           for k, v in driver_ms.items()), reverse=True)[:12],
        "driver_chains": {f"{k[0]}@{k[1].rsplit('/',1)[-1]}:{k[2]}": v for k, v in
                          sorted(driver_chain.items(), key=lambda kv: -driver_ms[kv[0]])[:8]},
        "driver_product": sorted(((round(v, 2), k[0][0], (k[1][1] or '').replace('http://127.0.0.1:5239', ''),
                                   k[1][2], round(100 * v / total_in, 1) if total_in else None)
                                  for k, v in driver_product.items()), reverse=True)[:15],
        "interesting": sorted(((round(v, 2), k) for k, v in interesting.items()), reverse=True)[:12],
        "interesting_chains": [{"fn": k[0], "ms": round(interesting[k], 2),
                                "chain": interesting_chain[k]}
                               for k in sorted(interesting, key=lambda x: -interesting[x])[:8]],
    }


def main():
    cases = sys.argv[1:] or ["c01", "c02", "c03", "c07", "c15"]
    out = []
    for c in cases:
        try:
            out.append(analyze(c))
        except Exception as exc:  # noqa: BLE001
            out.append({"case": c, "error": f"{type(exc).__name__}:{exc}"})
    p = Path(__file__).resolve().parent / "run3_ancestry.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = ["# RUN3 raw-profile ancestry (in-window, end-anchor)", ""]
    for r in out:
        lines.append(f"## {r['case']}")
        if r.get("error"):
            lines.append(f"- ERROR: {r['error']}")
            continue
        lines.append(f"- window_ms={r['window_ms']} profiled_in_window_ms={r['profiled_in_window_ms']} samples={r['n_samples_in_window']}")
        lines.append("- drivers (ms, chain, pct):")
        for ms, key, pct in r["drivers"]:
            lines.append(f"  - {ms} ms ({pct}%) :: {key[0]} @ {key[1].rsplit('/',1)[-1]}:{key[2]}")
        lines.append("- driver product frames (ms, driver, product, line, pct):")
        for row in r["driver_product"]:
            lines.append(f"  - {row}")
        lines.append("- interesting leaves (ms, fn):")
        for ms, fn in r["interesting"]:
            lines.append(f"  - {ms} :: {fn}")
        lines.append("")
        lines.append("### deepest chains for interesting leaves")
        for it in r["interesting_chains"]:
            lines.append(f"- **{it['fn']}** {it['ms']}ms")
            for f in it["chain"]:
                lines.append(f"  - {f}")
        lines.append("")
    md = Path(__file__).resolve().parent / "run3_ancestry.md"
    md.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
