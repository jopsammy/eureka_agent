# -*- coding: utf-8 -*-
"""
Q3 定稿合并器（Phase-1 注册表 107 + Wave2 8 分片 288 -> 唯一决策总库）
规则：
  1) 显式链接：already_in_registry ∈ {true(配相似度), "Q3-xxx", "existing:Q3-xxx"} -> 与对应注册表条目同簇；
     "partial:Q3-xxx" -> 不合并（独立决策，记录部分重叠）；
  2) 相似度：日期差 ≤4 天 且 summary 字符二元组 Jaccard ≥0.50 -> 同簇；或 source basename 相同且日期差 ≤4；
  3) 人工合并组：early↔202608 等已判明同决策；
  4) 噪声/重述排除：注册表支线 low 噪声、S4.5 '冷藏收纳/折叠冻结' 重述、draft/产出物/代码级墙 等；
  5) 每簇保留信息最丰富的高置信条目为 canonical；被排除簇不计入唯一决策。
输出：out/merge_result.json（含 clusters）、MERGE_AUDIT.md、decisions_final.json
"""
import json, io, os, glob, re, collections

BASE = r"D:\eureka_agent\test_reports\promo_research\q3_decisions"
W2 = os.path.join(BASE, "wave2")
OUT = os.path.join(BASE, "out")
os.makedirs(OUT, exist_ok=True)

# ---------- load ----------
raw = []  # (shard, entry)
reg = json.load(io.open(os.path.join(BASE, "decisions_draft.json"), encoding="utf-8"))
for e in reg["entries"]:
    e2 = dict(e); e2["_shard"] = "REGISTRY"; raw.append(e2)
for fp in sorted(glob.glob(W2 + r"\**\decisions_*.json", recursive=True)):
    sh = os.path.basename(os.path.dirname(fp))
    d = json.load(io.open(fp, encoding="utf-8"))
    ents = None
    for k in ("decisions", "entries", "events", "items"):
        if isinstance(d, dict) and k in d and isinstance(d[k], list):
            ents = d[k]; break
    if ents is None and isinstance(d, list): ents = d
    for e in ents:
        e2 = dict(e); e2["_shard"] = sh; raw.append(e2)

def gid(e): return e.get("id")
def summary(e): return e.get("summary") or ""
def date(e): return e.get("date") or ""
def tier(e): return e.get("tier") or "待定"
def conf(e): return e.get("confidence") or ("verified" if e.get("_shard")=="REGISTRY" else "medium")
def src_path(e):
    sm = e.get("source_main")
    if isinstance(sm, dict): return sm.get("path") or ""
    return str(sm or "")
def already(e): return e.get("already_in_registry")

# ---------- similarity ----------
STOP = "支线模块人类裁决批准授权2026年月日的了与及或和等一二三四五六七八九十"
def toks(s):
    s = re.sub(r"[0-9A-Za-z_\-\./\\|:：（）()\[\]【】《》<>,，。；;、\s]+", "", s)
    s = "".join(ch for ch in s if ch not in STOP)
    return set(s[i:i+2] for i in range(max(0, len(s)-1)))
TOK = {gid(e): toks(summary(e)) for e in raw}
def jac(a, b):
    if not a or not b: return 0.0
    return len(a & b) / len(a | b)

def days_diff(d1, d2):
    import datetime
    def parse(x):
        m = re.match(r"(2026)-(\d{2})-(\d{2})", x or "")
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None
    a, b = parse(d1), parse(d2)
    if not a or not b: return 999
    return abs((a-b).days)

# ---------- explicit registry map ----------
reg_ids = set(gid(e) for e in raw if e.get("_shard") == "REGISTRY")
def explicit_target(e):
    a = already(e)
    if isinstance(a, str):
        m = re.search(r"(Q3-\d{3})", a)
        if m: return m.group(1), ("partial" if a.startswith("partial") else "dup")
    if a is True:
        return "__TRUE__", "dup"
    return None, None

# ---------- manual merge groups (same decision) ----------
MANUAL = [
 ["W2-202608-01","EARLY-01"],
 ["W2-202608-27","EARLY-02","Q3-097"],
 ["W2-202608-02","EARLY-11"],
 ["W2-202608-24","Q3-001"],
 ["W2-202608-28","Q3-098"],
 ["W2-202608-04","EARLY-03"],
 ["W2-202608-03","EARLY-04"],
 ["EARLY-05","Q3-099"],
 ["W2-202608-06","EARLY-08"],
 ["W2-202608-07","EARLY-07"],
 ["W2-202608-25","Q3-002","EARLY-06"],
 ["W2-202608-11","EARLY-09","Q3-101"],
 # S4.5 支线冷藏收纳重述（注册表）+ REG-CS/REG-008 → 归入 Q3-008（S4.5 正式闭合伞）
 ["Q3-008","Q3-053","Q3-058","Q3-059","Q3-060","Q3-061","Q3-062","Q3-063","Q3-064","Q3-065","REG-CS","REG-008"],
 # 注册表↔Wave2 同决策（语义同、措辞异导致相似度未过阈）
 ["Q3-004","Q3-S09-02"],
 ["Q3-006","REG-006"],
 ["Q3-007","REG-007"],
 ["Q3-009","Q3W2-202610b-02"],
 ["Q3-010","Q3W2-202610b-03"],
 ["Q3-073","Q3W2-202610b-11"],
 ["Q3-012","Q3W2-202610b-16"],
 ["Q3-077","Q3W2-202610b-32"],
]

# ---------- noise / restatement drop (not a distinct human decision) ----------
NOISE_IDS = {
 "Q3-052",  # spec 复选框口径注（噪声）
 "Q3-054",  # f10 闭合判据达成（非决策/未做人工闭合审查）
 "Q3-071",  # f30 GN-004 T3 未执行（噪声）
 "Q3-082",  # f38-rc 代码级墙（非决策）
 "Q3-087",  # f42 draft 待授权（噪声）
 "Q3-090",  # f9 口径更正登记（状态重述，非决策）
 "Q3-091",  # ide-panel 设计分叉说明（非决策）
 "Q3-092",  # popper-sword 状态重述（T1-T6闭合T7待裁，非决策本身）
 "Q3-107",  # w5p1 产出物路径（非决策）
}

# ---------- union-find ----------
ids = [gid(e) for e in raw]
assert len(ids) == len(set(ids)), "duplicate ids!"
parent = {i: i for i in ids}
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a, b):
    if a in parent and b in parent:
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb

by_id = {gid(e): e for e in raw}

# manual groups
merge_log = []
for grp in MANUAL:
    present = [x for x in grp if x in parent]
    for x in present[1:]:
        union(present[0], x)
    if len(present) > 1:
        merge_log.append({"reason": "manual_same_decision", "members": present})

# explicit links
unresolved_true = []
for e in raw:
    tgt, kind = explicit_target(e)
    if not tgt: continue
    if kind == "partial":
        continue  # 保持独立
    if tgt == "__TRUE__":
        # 找注册表相似条目（同日期邻近 + jaccard）
        best, bs = None, 0
        for r in raw:
            if r.get("_shard") != "REGISTRY": continue
            if days_diff(date(e), date(r)) > 4: continue
            s = jac(TOK[gid(e)], TOK[gid(r)])
            if s > bs: bs, best = s, gid(r)
        if best and bs >= 0.30:
            union(gid(e), best); merge_log.append({"reason": f"true->registry({best},sim={bs:.2f})", "members": [gid(e), best]})
        else:
            unresolved_true.append(gid(e))
    else:
        if tgt in parent:
            union(gid(e), tgt); merge_log.append({"reason": f"explicit->{tgt}", "members": [gid(e), tgt]})
        else:
            unresolved_true.append(gid(e))

# similarity clustering
entries = raw
N = len(entries)
for i in range(N):
    for j in range(i+1, N):
        a, b = entries[i], entries[j]
        if find(gid(a)) == find(gid(b)): continue
        dd = days_diff(date(a), date(b))
        if dd > 4: continue
        samefile = os.path.basename(src_path(a).replace("\\","/")) == os.path.basename(src_path(b).replace("\\","/")) and src_path(a)
        s = jac(TOK[gid(a)], TOK[gid(b)])
        if (samefile and dd <= 4 and s >= 0.20) or (dd <= 2 and s >= 0.50) or (dd <= 4 and s >= 0.62):
            union(gid(a), gid(b))

# ---------- build clusters ----------
clusters = collections.defaultdict(list)
for e in raw:
    clusters[find(gid(e))].append(e)

# canonical selection
def authority(e):
    sh = e.get("_shard")
    c = conf(e)
    sc = 0
    if sh == "REGISTRY":
        sc += 2 if e.get("type") != "branch_decision" else 1
    else:
        sc += 3
    sc += {"high":2,"medium":1,"low":0,"verified":2}.get(c,0)
    # info richness
    if src_path(e): sc += 1
    sm = e.get("source_main")
    if isinstance(sm, dict) and sm.get("quote"): sc += 1
    if len(summary(e)) > 30: sc += 1
    # 惩罚 stub（tier 非三档，如 "—" 的已在注册表标记）
    if tier(e) not in ("关键", "重要", "常规"):
        sc -= 5
    return sc

TIER_ORDER = {"关键":3, "重要":2, "常规":1, "待定":0}
def canon_of(members):
    return sorted(members, key=lambda e: (authority(e), len(summary(e))), reverse=True)[0]

final = []
merged_from = []
excluded = []
for root, members in clusters.items():
    mids = [gid(e) for e in members]
    # noise-only cluster?
    real = [e for e in members if gid(e) not in NOISE_IDS]
    if not real:
        excluded.append({"ids": mids, "reason": "noise/restatement (no decision)"})
        continue
    c = canon_of(real)
    # tier reconcile（忽略 stub 的 "—"/"待定"，仅在三档内取 canonical/mode）
    VALID = ("关键", "重要", "常规")
    tiers = [tier(e) for e in real if tier(e) in VALID]
    tcount = collections.Counter(tiers)
    ct = tier(c)
    if ct in tcount:
        ftier = ct
    elif tcount:
        ftier = sorted(tcount.items(), key=lambda kv: (TIER_ORDER.get(kv[0], 0), kv[1]), reverse=True)[0][0]
    else:
        ftier = "待定"
    sd = sorted({e.get("_shard") for e in members})
    # confidence = best across members (verified > high > medium > low)
    CONF_ORD = {"verified": 4, "high": 3, "medium": 2, "low": 1}
    best_conf = max((conf(e) for e in real), key=lambda x: CONF_ORD.get(x, 0))
    # normalize source_main to {path,line,quote}
    sm = c.get("source_main")
    if not isinstance(sm, dict):
        sm = {"path": str(sm or ""), "line": None, "quote": None}
    final.append({
        "id": gid(c),
        "date": date(c),
        "source_main": {"path": sm.get("path"), "line": sm.get("line"), "quote": sm.get("quote")},
        "source_aux": c.get("source_aux") or [],
        "summary": summary(c),
        "type": c.get("type"),
        "tier": ftier,
        "tier_posthoc": None,  # filled later
        "rationale": c.get("rationale"),
        "confidence": best_conf,
        "shards": sd,
        "merged_from": [m for m in mids if m != gid(c)],
        "sub_options": c.get("sub_options", 0),
    })
    if len(mids) > 1:
        merged_from.append({"canonical": gid(c), "members": mids, "tier": ftier})

# ---------- posthoc tier (provisional; 待人类二次过目) ----------
# 事后降级信号：决策后被认为「被吸收 / 暂缓 / 搁置 / 放弃 / 不可穷尽」→ 记录时关键但事后未必关键
DOWN_SIGNALS = [
    ("不可穷尽", "研究主线事后判定不可穷尽/未成产品前提"),
    ("暂缓", "事后暂缓，未成主前提"),
    ("搁置", "事后搁置"),
    ("未启动", "立项后未启动"),
    ("不做", "事后未采纳"),
    ("不投入", "评估后不投入"),
    ("放弃", "事后放弃"),
    ("被吸收", "被后续统一闭合吸收"),
    ("转籍", "转籍并入其他主线"),
]
# 不自动降级（关键词误伤：如「放弃 Cherry2.0」实为仍关键的否决决策）。
# tier_posthoc 默认 = tier；仅另列「降级候选」供人类二次过目。
posthoc_downgrades = []
for e in final:
    e["tier_posthoc"] = e["tier"]
    e["tier_posthoc_reason"] = "" if e["tier"] != "关键" else "事后回看仍成立（初判，待人类校正）"
# 事后降级候选（人工判读；不改计数，供人类二次过目）
POSTHOC_CAND = {
 "Q3-067": "registry 抽取到的是 f25 证据行（ledger 路径），非干净人类决策；建议复核/剔除（剔除则关键 38）",
 "W2A-010": "CP2 的 E4 复合判定/权限主路径后被 f42「permission 语义切除」部分推翻（E5 Blackbox 入口仍有效）",
}
for e in final:
    if e["tier"] == "关键" and e["id"] in POSTHOC_CAND:
        posthoc_downgrades.append({"id": e["id"], "summary": (e["summary"] or "")[:80],
                                   "reason": POSTHOC_CAND[e["id"]]})

# ---------- totals ----------
def cnt(key):
    return dict(collections.Counter(e[key] for e in final))
tier_total = cnt("tier")
tier_post = cnt("tier_posthoc")
conf_total = cnt("confidence")
type_total = cnt("type")
def _subopt(v):
    if isinstance(v, bool): return 0
    if isinstance(v, int): return v
    if isinstance(v, str):
        m = re.match(r"\s*(\d+)", v)
        return int(m.group(1)) if m else 0
    return 0
subopt = sum(_subopt(e.get("sub_options")) for e in final)
# shards contributing new (non-registry canonical)
new_canon = [e for e in final if e["shards"] != ["REGISTRY"]]
reg_canon = [e for e in final if e["shards"] == ["REGISTRY"]]

result = {
    "phase": "Q3 final (Phase-2 consolidated)",
    "as_of": "2026-12-05",
    "unit_definition": "一次人类决策事件 = 一个有记录的人类方向性干预（指令/裁决/授权/批准闭合/否决/重定向/[V]）；同批多选项算一次事件，子选项单列。",
    "inputs": {"registry_phase1": len(reg["entries"]), "wave2_shards_entries": len(raw)-len(reg["entries"]), "total_raw_entries": len(raw)},
    "dedup": {
        "clusters_total": len(clusters),
        "final_unique_decisions": len(final),
        "merged_groups": len(merged_from),
        "merged_member_count": sum(len(m["members"]) for m in merged_from),
        "excluded_noise_groups": len(excluded),
        "excluded_ids": [i for g in excluded for i in g["ids"]],
        "unresolved_true_links": unresolved_true,
    },
    "totals": {
        "by_tier": tier_total,
        "by_tier_posthoc": tier_post,
        "by_confidence": conf_total,
        "by_type": type_total,
        "sub_option_extra": subopt,
        "canonical_from_registry": len(reg_canon),
        "canonical_from_wave2": len(new_canon),
    },
    "merged_groups": merged_from,
    "excluded_groups": excluded,
    "posthoc": {
        "key_recorded": tier_post.get("关键", 0),
        "key_posthoc": sum(1 for e in final if e.get("tier_posthoc") == "关键"),
        "downgrade_candidates": posthoc_downgrades,
        "note": "事后关键性为初判（规则+人工语义），最终需人类二次过目校正。",
    },
    "entries": final,
}
json.dump(result, io.open(os.path.join(OUT, "merge_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(result, io.open(os.path.join(BASE, "decisions_final.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

print("raw", len(raw), "clusters", len(clusters), "final", len(final))
print("by_tier", tier_total, "posthoc", tier_post, "conf", conf_total)
print("merged_groups", len(merged_from), "excluded_noise", len(excluded), "unresolved_true", len(unresolved_true))
print("subopt_extra", subopt, "canon_registry", len(reg_canon), "canon_wave2", len(new_canon))
