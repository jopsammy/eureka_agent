#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lane C · 只读统计脚本（不改任何输入文件，仅输出到 stdout）
输入：field_archive/field_20261229_github_500/blackbox_20261229_163446/*
输出：事件时序表、静默窗口表、e35 频率统计、会话/回合时间表、交叉评估

约定：所有时间戳换算为 UTC+8（北京时间）与 UTC 双标。
"""
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ROOT, "..", ".."))
PKG = os.path.join(REPO, "field_archive", "field_20261229_github_500", "blackbox_20261229_163446")

CST = timezone(timedelta(hours=8))
UTC = timezone.utc


def ts(ms):
    if ms is None:
        return ("—", "—")
    d = datetime.fromtimestamp(ms / 1000.0, CST)
    u = datetime.fromtimestamp(ms / 1000.0, UTC)
    return (d.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3], u.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3])


def hms(ms):
    if ms is None:
        return "—"
    return datetime.fromtimestamp(ms / 1000.0, CST).strftime("%H:%M:%S.%f")[:-3]


def load(name):
    p = os.path.join(PKG, name)
    if not os.path.exists(p):
        return None
    with open(p, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def load_json(name):
    t = load(name)
    if t is None:
        return None
    try:
        return json.loads(t)
    except Exception as e:
        print(f"[WARN] {name} JSON 解析失败: {e}", file=sys.stderr)
        return None


def load_timeline():
    t = load("timeline.jsonl")
    ev, cursor = [], None
    for ln in t.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        o = json.loads(ln)
        if o.get("kind") == "cursor":
            cursor = o
        else:
            ev.append(o)
    return ev, cursor


def print_timeline(ev, cursor):
    print("=" * 100)
    print("§1 事件时序表（timeline.jsonl / snapshot.eventTail.events）")
    print("=" * 100)
    print(f"{'seq':>4} | {'UTC+8':<12} {'UTC':<12} | {'src':<2} | {'type':<30} | summary")
    print("-" * 100)
    last = None
    for e in ev:
        c, u = ts(e.get("atMs"))
        gap = ""
        if last is not None:
            d = e["atMs"] - last
            gap = f"   [+{d/1000:.3f}s]" if d > 0 else (f"   [{d}ms 逆序]" if d < 0 else "")
        print(f"{e.get('seq'):>4} | {c[11:]} {u[11:]} | {e.get('source',''):<2} | {e.get('type',''):<30} | {e.get('summary','')}{gap}")
        last = e["atMs"]
    if cursor:
        print("-" * 100)
        c, u = ts(cursor.get("capturedAtMs"))
        print(f"cursor: seqCursor={cursor.get('seqCursor')} channelAlive={cursor.get('channelAlive')} capturedAt={c} (UTC {u})")


def silence_windows(evs):
    s = sorted([e for e in evs if e.get("atMs") is not None], key=lambda x: (x["atMs"], x.get("seq", 0)))
    wins = []
    for a, b in zip(s, s[1:]):
        d = b["atMs"] - a["atMs"]
        if d > 0:
            wins.append((d, a, b))
    return wins


def print_silence(ev):
    print()
    print("=" * 100)
    print("§2 静默窗口（所有 >1s 的相邻事件间隔；标 >15s）")
    print("=" * 100)
    wins = silence_windows(ev)
    print(f"{'Δ(s)':>8} | {'from UTC+8 (seq)':<28} | {'to UTC+8 (seq)':<28} | >15s | note")
    print("-" * 100)
    for d, a, b in wins:
        ds = d / 1000.0
        if ds < 1.0:
            continue
        flag = "YES" if ds >= 15.0 else ""
        note = ""
        if ds >= 15.0:
            note = f"from={a.get('type')}({a.get('summary','')}) -> to={b.get('type')}({b.get('summary','')})"
        print(f"{ds:>8.3f} | {hms(a['atMs'])} (seq {a.get('seq')}) | {hms(b['atMs'])} (seq {b.get('seq')}) | {flag:<4} | {note}")
    print()
    big = [w for w in wins if w[0] >= 15000]
    print(f">15s 静默窗口数 = {len(big)}")
    for d, a, b in big:
        print(f"  · {d/1000:.3f}s  {hms(a['atMs'])} → {hms(b['atMs'])}  ({ts(a['atMs'])[0]} → {ts(b['atMs'])[0]} CST)")
    return wins


def print_state_timeline(st):
    print()
    print("=" * 100)
    print("§3 kernel 状态迁移（state-timeline.json transitions）")
    print("=" * 100)
    tr = st.get("transitions", [])
    print(f"transitions={len(tr)} dropped={st.get('droppedTransitions')} asOf={ts(st.get('asOfMs'))[0]}")
    print(f"{'session':<34} {'scope':<8} {'from':<5} {'to':<5} | UTC+8        | UTC          | evidence")
    for t in tr:
        c, u = ts(t["asOfMs"])
        print(f"{t['sessionId']:<34} {t['scope']:<8} {str(t['from']):<5} {str(t['to']):<5} | {c[11:]} | {u[11:]} | {t.get('evidence')}")
    return tr


def kernel_busy_intervals(tr, session=None):
    out, cur = [], None
    for t in tr:
        if t.get("scope") != "kernel":
            continue
        if session and t["sessionId"] != session:
            continue
        if t["to"] == "busy" and t["from"] in (None, "idle"):
            if cur is None:
                cur = t["asOfMs"]
        elif t["to"] == "idle" and cur is not None:
            out.append((cur, t["asOfMs"]))
            cur = None
    if cur is not None:
        out.append((cur, None))
    return out


def print_busy(tr, export_ms):
    print()
    print("=" * 100)
    print("§4 kernel busy 区间（按 session）")
    print("=" * 100)
    sessions = sorted(set(t["sessionId"] for t in tr if t.get("scope") == "kernel"))
    for s in sessions:
        print(f"\n-- {s}")
        for a, b in kernel_busy_intervals(tr, s):
            b2 = b if b is not None else export_ms
            print(f"   busy {hms(a)} → {hms(b) if b else '(至导出 08:34:46.258)'}  时长 {(b2-a)/1000:.3f}s")


def print_turn_trace(snap):
    print()
    print("=" * 100)
    print("§5 turnTrace（snapshot.json）")
    print("=" * 100)
    for t in snap.get("turnTrace", {}).get("turns", []):
        pm = t.get("promptModelVisibleAtMs")
        ft = t.get("firstToolAtMs")
        en = t.get("endedAtMs")
        print(f"\n{t.get('turnId')}")
        print(f"  promptModelVisible(送模型)  {ts(pm)[0]}  (UTC {ts(pm)[1]})  [{pm}]")
        if ft is not None:
            print(f"  firstTool(首工具)          {ts(ft)[0]}  (UTC {ts(ft)[1]})  [{ft}]   Δ送模型→首工具={(ft-pm)/1000:.3f}s")
        if en is not None:
            print(f"  endedAt(结束)              {ts(en)[0]}  (UTC {ts(en)[1]})  [{en}]   Δ送模型→结束={(en-pm)/1000:.3f}s  endReason={t.get('endReason')}")
        print(f"  admitted                 {t.get('admitted', '字段缺失')}")
        print(f"  step                     {t.get('step', '字段缺失')}")


def print_tree(d):
    print()
    print("=" * 100)
    print("§6 tree.json（5 节点）")
    print("=" * 100)
    print(f"totalCount={d.get('totalCount')} truncatedCount={d.get('truncatedCount')} asOf={ts(d.get('asOfMs'))[0]}")
    for n in d.get("nodes", []):
        print(f"- id={n['id']}  kernel={n['kernelSessionId'] or '(空)'}  agentName={n['agentName']!r}  status={n['status']}  "
              f"origin={n['origin']}  updatedAt={ts(n['updatedAtMs'])[0]} (UTC {ts(n['updatedAtMs'])[1]})")


def print_envelope(env):
    print()
    print("=" * 100)
    print("§7 envelope-metrics 摘要")
    print("=" * 100)
    bm = env.get("byteMetric", {})
    print(f"measurement={bm.get('measurement')} totalEvents={bm.get('totalEvents')} spawnLatency={env.get('spawnLatency')} otherTypesCount={bm.get('otherTypesCount')}")
    for x in bm.get("byType", []):
        print(f"  {x['type']:<32} n={x['count']:<5} min={x['minBytes']} p50={x['p50Bytes']} p99={x['p99Bytes']} max={x['maxBytes']}")


def hms_of_sec(sec):
    h = int(sec // 3600)
    m = int((sec - h * 3600) // 60)
    s = sec - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def to_sec(s):
    h, m, rest = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(rest)


def e35_stats(text):
    print()
    print("=" * 100)
    print("§8 e35-errsem-invalid 探针风暴统计（app_log_tail.txt）")
    print("=" * 100)
    if text is None:
        print("app_log_tail.txt 缺失")
        return
    lines = text.splitlines()
    inner_ts = re.compile(r'"timestamp":"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})"')
    inner_line_ts = re.compile(r'"line":"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),(\d{3}) ')
    counts = Counter()
    bad_enc = 0
    post_secs = []
    adopt_secs = []
    get_secs = []
    for ln in lines:
        if 'e35-errsem-invalid' in ln:
            counts['e35'] += 1
        if 'F701a-adopt' in ln and 'e35-errsem-invalid' in ln:
            counts['adopt'] += 1
        if 'POST interrupt' in ln:
            counts['post'] += 1
        if 'GET message' in ln:
            counts['get'] += 1
        if '\ufffd' in ln and ('e35' in ln or 'POST interrupt' in ln):
            bad_enc += 1
        m = inner_line_ts.search(ln)
        if m:
            sec = to_sec(m.group(1).split(" ")[1] + "." + m.group(2))
            if 'POST interrupt' in ln:
                post_secs.append(sec)
            if 'F701a-adopt' in ln:
                adopt_secs.append(sec)
            if 'GET message' in ln:
                get_secs.append(sec)
    print(f"总行数={len(lines)}  counts={dict(counts)}  (U+FFFD 行={bad_enc})")
    for name, arr in (('POST interrupt', post_secs), ('F701a-adopt', adopt_secs), ('GET message', get_secs)):
        if len(arr) >= 2:
            gaps = sorted(b - a for a, b in zip(arr, arr[1:]) if b >= a)
            print(f"[{name}] n={len(arr)} 首={hms_of_sec(arr[0])} 末={hms_of_sec(arr[-1])} 跨度={arr[-1]-arr[0]:.1f}s")
            print(f"   相邻间隔 mean={sum(gaps)/len(gaps):.3f}s p50={gaps[len(gaps)//2]:.3f}s min={gaps[0]:.3f}s max={gaps[-1]:.3f}s  "
                  f"→ 频率≈{len(arr)/(arr[-1]-arr[0]):.2f}/s ({len(arr)/(arr[-1]-arr[0])*60:.1f}/min)")
        elif len(arr) == 1:
            print(f"[{name}] n=1 首={hms_of_sec(arr[0])}")


def digest_stats(d):
    print()
    print("=" * 100)
    print("§9 app-error-digest.json 指纹组")
    print("=" * 100)
    print(f"readBytes={d.get('readBytes')} totalErrorLines={d.get('totalErrorLines')} noiseFiltered={d.get('noiseFiltered')} groups={len(d.get('items', []))}")
    items = sorted(d.get("items", []), key=lambda x: -x.get("count", 0))
    print(f"{'count':>6} | {'cat':<7} | {'level':<5} | {'firstSeen(UTC)':<22} | {'lastSeen(UTC)':<22} | fingerprint")
    for it in items:
        fp = it.get("fingerprint", "")
        print(f"{it.get('count'):>6} | {it.get('category',''):<7} | {it.get('level',''):<5} | {it.get('firstSeen',''):<22} | {it.get('lastSeen',''):<22} | {fp[:110]}")
    return items


def renderer_probe(snap):
    print()
    print("=" * 100)
    print("§10 rendererProbe / chainLine / processBus（snapshot.json）")
    print("=" * 100)
    print(json.dumps(snap.get("rendererProbe", {}), ensure_ascii=False, indent=1))
    print("\n--- chainLine")
    print(json.dumps(snap.get("chainLine"), ensure_ascii=False))
    print("\n--- processBus")
    for m in snap.get("processBus", []):
        det = m.get("detail") or {}
        print(f"- {m['member']} state={m.get('state')} latencyMs={m.get('latencyMs')} asOf={ts(m.get('asOfMs'))[0]}")
        if m["member"] == "APP":
            print(f"    detail={det}")
        if m["member"] == "KRL":
            print(f"    healthy={det.get('healthy')} counters={det.get('counters')}")
        if m["member"] == "BRG" and "data" in det:
            bd = det["data"]
            print(f"    kernelChannel={bd.get('kernelChannel')} readiness.ready={bd.get('readiness',{}).get('ready')} "
                  f"readyReasons={bd.get('readiness',{}).get('reasons')} loopLagP95={bd.get('queueProfile',{}).get('loopLagP95Ms')} "
                  f"bridgeCounters={ {k: v for k, v in bd.get('bridgeCounters', {}).items() if k in ('accepted','rejected','queueDepth','workerBusy','sseWriteFailures','sseWriteDrops','sseDeltaDrops','sseClientChecks','sseClientCheckSkipped','sseRejected','connectionsBusy','connectionsCapacity','keepaliveRequests','keepaliveIdleClosed','readCoalesceFreshBypasses')} }")
            print(f"    b7={bd.get('b7')}")
            print(f"    kernel_timing.count={bd.get('kernel_timing',{}).get('count')} confirmed={bd.get('kernel_timing',{}).get('confirmed_count')}")
            print(f"    f34_guard={bd.get('f34_guard')}")
        if m["member"] == "RND":
            print(f"    detail={det}")
        if m["member"] == "WCH":
            print(f"    detail={det}")


def main():
    snap = load_json("snapshot.json")
    tl, cursor = load_timeline()
    st = load_json("state-timeline.json")
    tree = load_json("tree.json")
    env = load_json("envelope-metrics.json")
    dig = load_json("app-error-digest.json")
    logt = load("app_log_tail.txt")

    if snap:
        et = snap.get("eventTail", {}).get("events", [])
        a = [(e.get("seq"), e.get("atMs"), e.get("type")) for e in tl]
        b = [(e.get("seq"), e.get("atMs"), e.get("type")) for e in et]
        print(f"[check] timeline.jsonl events={len(a)} vs snapshot.eventTail.events={len(b)} equal={a == b}")
        if a != b:
            print(f"  only in timeline: {sorted(set(a) - set(b))[:10]}")
            print(f"  only in snapshot: {sorted(set(b) - set(a))[:10]}")

    export_ms = snap["meta"]["capturedAtMs"] if snap else (cursor or {}).get("capturedAtMs")
    print(f"[meta] snapshot.capturedAtMs={export_ms} → UTC+8 {ts(export_ms)[0]} / UTC {ts(export_ms)[1]}")

    print_timeline(tl, cursor)
    wins = print_silence(tl)
    tr = None
    if st:
        tr = print_state_timeline(st)
        print_busy(tr, export_ms)
    if snap:
        print_turn_trace(snap)
    if tree:
        print_tree(tree)
    if env:
        print_envelope(env)
    e35_stats(logt)
    if dig:
        digest_stats(dig)
    if snap:
        renderer_probe(snap)

    if st and tl:
        print()
        print("=" * 100)
        print("§11 >15s 静默窗口 × kernel busy 交叉（D_div 前置评估）")
        print("=" * 100)
        tr = st.get("transitions", [])
        sessions = sorted(set(t["sessionId"] for t in tr if t.get("scope") == "kernel"))
        for d, a, b in wins:
            if d < 15000:
                continue
            print(f"\n窗口 {hms(a['atMs'])} → {hms(b['atMs'])}  Δ={d/1000:.3f}s  (seq {a.get('seq')}→{b.get('seq')})")
            print(f"  from={a.get('type')}[{a.get('summary','')}]  to={b.get('type')}[{b.get('summary','')}]")
            for s in sessions:
                ivs = kernel_busy_intervals(tr, s)
                rel = []
                for st0, en0 in ivs:
                    en1 = en0 if en0 is not None else export_ms
                    if st0 <= b["atMs"] and en1 >= a["atMs"]:
                        rel.append((hms(st0), hms(en0) if en0 else "(至导出)"))
                if rel:
                    print(f"  kernel[{s}] busy 区间与窗口相交: {rel}")
            start_busy = [s for s in sessions for st0, en0 in kernel_busy_intervals(tr, s)
                          if st0 <= a["atMs"] < (en0 if en0 is not None else export_ms)]
            end_busy = [s for s in sessions for st0, en0 in kernel_busy_intervals(tr, s)
                        if st0 <= b["atMs"] < (en0 if en0 is not None else export_ms)]
            print(f"  窗口起点 busy: {start_busy or '无'}  窗口末尾 busy: {end_busy or '无'}")


if __name__ == "__main__":
    main()
