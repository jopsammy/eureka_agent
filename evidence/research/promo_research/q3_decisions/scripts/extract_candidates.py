# -*- coding: utf-8 -*-
"""
Q3 决策候选抽取器（Phase-1）
------------------------------------------------
目的：从全量项目记录中抽取「人类决策候选」行/记录，形成候选池，供后续语义判读与去重。

来源（全量候选抽取）：
  1. current-note.md                      （近全量，高价值）
  2. ANCHORSHISTORY.md                    （近全量，高价值）
  3. .trae/documents/**/*.md              （全量候选行）
  4. .eureka/documents/**/*.md
  5. .eureka/specs/**/*.md 、 .eureka/.anchors/specs/**/*.md
  6. .trae/specs/**/*.md                  （note/spec/checklist/tasks）
  7. .anchors/*.json 、 .eureka/.anchors/**/*.json
  8. test_reports/**/*.md                 （人类签收/验收）
  9. modules/模块3_控制面闸门/data/submission_events.jsonl（治理台账 human_approved/rejected）

输出：
  out/candidates.jsonl  每行 {src, path, line, date, markers, snippet}
  out/stats.json        各来源命中统计

判定原则：
  - 只做「候选抽取」（召回优先），不做最终语义裁决；语义判读与去重由 DEEP 阶段完成。
  - 人类决策标记优先，避免把纯 LLM 自述当候选（但仍会带出，交给语义层过滤）。
"""
import os, io, re, json, glob, collections, datetime

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "promo_research", "q3_decisions", "out")
os.makedirs(OUT, exist_ok=True)

# ---------- 判定标记 ----------
# 强：显式指向人类主体 + 决策动作
STRONG = re.compile(
    r"(人类|用户|使用者|甲方|owner|人类方)[^。\n]{0,12}"
    r"(裁决|批准|授权|指令|指示|拍板|否决|驳回|签收|确认|决定|要求|过目|裁定|"
    r"终裁|终审|认可|同意|选择|定档|放行|重定向|要求修正|指示|授意)"
    r"|\[V\d?\]|\[V\]"
    r"|人类指令|人类授权|人类裁决|人类批准|人类签收|人类终审|人类确认|人类拍板|人类否决|人类定"
)
# 弱：决策动作词（需人工/语义复核是否为人类决策，避免 LLM 自述）
WEAK = re.compile(
    r"(裁决|拍板|批准闭合|批准继续|批准执行|正式闭合|授权实施|否决|重定向|final.?decision|"
    r"human.?approv|user.?decision|Approved by)"
)
DATE_RE = re.compile(r"(2026)-?(\d{2})-?(\d{2})")

# 排除明显非决策噪声（自述/描述性），但仅用于降噪标记，不硬删
NOISE = re.compile(r"(subagent_type|task_id|actual_agent_id|expected_version|checklist\.md|topology\.md|spec\.md)")

def norm_date(s):
    m = DATE_RE.search(s or "")
    if not m: return None
    y, mo, d = m.group(1), m.group(2), m.group(3)
    if not (1 <= int(mo) <= 12 and 1 <= int(d) <= 31):
        return None
    return f"{y}-{mo}-{d}"

def file_date(path):
    name = os.path.basename(path)
    if len(name) >= 8 and name[:8].isdigit():
        return f"{name[:4]}-{name[4:6]}-{name[6:8]}"
    return None

def iter_md(paths):
    for base in paths:
        for x in glob.glob(base + r"\**\*.md", recursive=True):
            yield x

def scan_text(path, src, strong_only=False):
    hits = []
    fdate = file_date(path)
    try:
        with io.open(path, encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f, 1):
                line = line.rstrip("\n")
                if len(line) < 4: continue
                if len(line) > 1500: continue  # 跳过 dump 巨型单行
                m = STRONG.search(line)
                w = WEAK.search(line)
                if not m and (strong_only or not w):
                    continue
                if NOISE.search(line) and not m:
                    continue
                date = norm_date(line) or fdate
                markers = []
                if m: markers.append(m.group(0)[:40])
                elif w: markers.append(w.group(0)[:40])
                hits.append({
                    "src": src, "path": path, "line": i, "date": date,
                    "markers": markers,
                    "snippet": line.strip()[:400],
                    "strength": "strong" if m else "weak",
                })
    except Exception as e:
        print("ERR", path, e)
    return hits

def scan_gov():
    p = os.path.join(ROOT, r"modules\模块3_控制面闸门\data\submission_events.jsonl")
    hits = []
    if not os.path.exists(p): return hits
    # 收集每个 submission 的 accepted payload + human 决策事件
    sub_payload = {}
    with io.open(p, encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line: continue
            try: o = json.loads(line)
            except Exception: continue
            et = o.get("event_type"); sid = o.get("submission_id")
            when = (o.get("occurred_at") or "")[:10] or None
            if et == "accepted":
                pl = (o.get("payload") or {}).get("payload") or {}
                sub_payload[sid] = pl
            if et in ("human_approved", "human_rejected"):
                pl = sub_payload.get(sid, {})
                hits.append({
                    "src": "gov:" + et, "path": p, "line": 0, "date": when,
                    "markers": [et],
                    "snippet": (f"[{sid}] type={pl.get('submission_type')} target={pl.get('target')} "
                                f"what={str(pl.get('what'))[:180]} why={str(pl.get('why'))[:120]}"),
                    "strength": "strong",
                    "submission_id": sid,
                })
    return hits

def main():
    allhits = []
    stat = {}

    # 1+2 高价值单文件
    for fn, src in [("current-note.md", "current-note"), ("ANCHORSHISTORY.md", "anchorshistory")]:
        p = os.path.join(ROOT, fn)
        if os.path.exists(p):
            h = scan_text(p, src)
            allhits += h; stat[src] = len(h)

    # 3-8 目录扫描
    groups = [
        ("trae-documents", [os.path.join(ROOT, ".trae", "documents")]),
        ("eureka-documents", [os.path.join(ROOT, ".eureka", "documents")]),
        ("eureka-specs", [os.path.join(ROOT, ".eureka", "specs"), os.path.join(ROOT, ".eureka", ".anchors", "specs")]),
        ("trae-specs", [os.path.join(ROOT, ".trae", "specs")]),
        ("test-reports", [os.path.join(ROOT, "test_reports", "promo_research")]),
    ]
    for src, bases in groups:
        cnt = 0
        for x in iter_md(bases):
            # 跳过本任务自身产物，避免自污染
            if "promo_research" in x: continue
            h = scan_text(x, src, strong_only=True)
            cnt += len(h); allhits += h
        stat[src] = cnt

    # test_reports（人类签收面）轻扫：排除仓库快照/基线副本/会话 trace/备份，避免巨量重复
    SNAP_EXCL = ["userData", "baselines", ".snap", "pre_snapshot", "snapshot", "backup",
                 "trace_ses_", "_registry_corrupted", "run_evidence", "\\userData\\"]
    tr = [os.path.join(ROOT, "test_reports")]
    cnt = 0
    for x in iter_md(tr):
        if "promo_research" in x: continue
        if any(s in x for s in SNAP_EXCL): continue
        h = scan_text(x, "test-reports", strong_only=True)
        cnt += len(h); allhits += h
    stat["test-reports"] = cnt

    # 9 治理台账
    gov = scan_gov()
    allhits += gov; stat["gov"] = len(gov)

    # 写 candidates.jsonl
    outp = os.path.join(OUT, "candidates.jsonl")
    by_src = collections.Counter()
    by_date = collections.Counter()
    with io.open(outp, "w", encoding="utf-8") as f:
        for h in allhits:
            by_src[h["src"]] += 1
            if h["date"]: by_date[h["date"][:7]] += 1
            f.write(json.dumps(h, ensure_ascii=False) + "\n")

    stats = {
        "total_candidates": len(allhits),
        "by_src": dict(by_src),
        "by_month": dict(sorted(by_date.items())),
    }
    with io.open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    print(json.dumps(stats, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
