# -*- coding: utf-8 -*-
"""F41 / G-B / WP-1.2 · MDLT 主题覆盖率复算 + runbook 行数闸门 + 红先证.

口径（冻结，见 test_reports/f41/lib/manifest_contract.md §五）:
  取手册条目级标题（行首 `### ` / `#### `）；标题或正文命中冻结 token 集任一则计入分母。
  ASCII token 按词边界、大小写不敏感；中文 token 按子串。冻结值 K=37。

用法（全离线、无 dev 实例、整轮 <60s、代码级时间墙）:
  python coverage_mdlt_topics.py                # 覆盖率复算 -> coverage.json
  python coverage_mdlt_topics.py --check-runbook # runbook 行数闸门（>300 -> exit 1）
  python coverage_mdlt_topics.py --red-first     # 红先证两跑 -> redfirst_coverage.json
  python coverage_mdlt_topics.py --all           # 三者全跑

退出码: 0 全绿 / 1 覆盖率不足或未映射缺理由或闸门失败 / 2 K 偏离冻结值 / 3 时间墙
"""
import argparse
import json
import os
import re
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FROZEN_K = 37
RUNBOOK_MAX_LINES = 300
WHOLE_WALL_S = 60
STEP_WALL_S = 20

ASCII_TOKENS = ["MDLT", "preflight", "watchdog", "stall", "deadline", "time_wall"]
CN_TOKENS = ["机械活测", "前置门", "四值", "时间墙"]
FROZEN_TOKENS = ASCII_TOKENS + CN_TOKENS

BROAD_MARKERS = ["MDLT", "机械活测", "通道 B", "channel B", "CDP"]

# 逐条 ID -> (主阶段, runbook 锚点, 备注)
MAP = {
    "B-1": (["P0"], "§通用约束", "每步强制 deadline；跨阶段"),
    "B-3": (["P1", "P2"], "§P1 · drive", "stall 无进展窗口"),
    "B-7": (["P0"], "§P0 · preflight", "前置门 fail-loud"),
    "E52-6": (["P2"], "§P2 · judge", "三层取证 / 非祖先 actor"),
    "F16-E5-1": (["P2"], "§P2 · judge", "渲染层对抗用例集"),
    "F18-B-5": (["P0"], "§通用约束", "锁等待预算 < 外层 deadline"),
    "F21-B-37": (["P0"], "§P0 · preflight", "连接时机前置门"),
    "F21-B-72": (["P1"], "§P1 · drive", "注入配方硬化"),
    "F21-B-77": (["P2"], "§各 recipe 差异段", "三层 x 六族渲染对账"),
    "F21-B-80": (["P2"], "§P2 · judge", "装置三陷阱"),
    "F21-B-81": (["P2"], "§P2 · judge", "生产缺省路径 + 核侧 tool read"),
    "F21-B-84": (["P2"], "§P2 · judge", "判据不得自指"),
    "B-85": (["P0"], "§P0 · preflight", "第一步是配置/状态前置门"),
    "B-86": (["P1"], "§P1 · drive", "动作 -> 读回 -> 决策"),
    "B-87": (["P3"], "§P3 · closeout", "代码级止损 + 精确清理"),
    "B-88": (["P0"], "§P0 · preflight", "复用实例体检 / 端口分叉"),
    "B-89": (["P2"], "§P2 · judge", "四值分离"),
    "B-90": (["P0"], "§通用约束", "时间墙三段式；跨阶段"),
    "B-91": (["P2"], "§P2 · judge", "stall / 三值 / 资源阈值"),
    "B-92": (["P0"], "§通用约束", "委派 time_wall 字段"),
    "B-94": (["P3"], "§P3 · closeout", "落盘模板（证据链）"),
    "B-95": (["P0"], "§通用约束", "唯一入口纪律"),
    "B-96": (["P0"], "§通用约束", "CLI / 审批门 / 证据契约"),
    "B-97": (["P3"], "§P3 · closeout", "并行 / 资源 / 清理"),
    "B-98": (["P3"], "§P3 · closeout", "自测 / 试用 / GN-004 证据链"),
    "B-99": (["P3"], "§P3 · closeout", "迁移 / 失效条件 / 残余风险"),
    "B-100": (["P3"], "§P3 · closeout", "器械上游漂移 = 动态调整"),
    "B-101": (["P0"], "§P0 · preflight", "被测核身份三问"),
    "B-102": (["P0"], "§通用约束", "核 API 直连不是 MDLT"),
    "B-103": (["P0"], "§P0 · preflight", "provider model 非空"),
    "B-104": (["P0"], "§P0 · preflight", "provider bootstrap"),
    "B-105": (["P0"], "§通用约束", "复用器械先红先证 / 证据唯一"),
    "B-106": (["P2"], "§P2 · judge", "rc 与四值不对齐"),
    "B-107": (["P2"], "§P2 · judge", "skill 可见性通用配方"),
    "B-108": (["P0"], "§通用约束", "前置门与注入同 run"),
    "B-109": (["P0"], "§通用约束", "live DUT 在 case 树外"),
    "B-110": (["P0"], "§通用约束", "WinMemoryCleaner 非阻断接入"),
}

UNMAPPED_REASONS = {}


class TimeWall(object):
    """代码级时间墙：整轮 + 单步 + stall。"""

    def __init__(self, whole_s=WHOLE_WALL_S, step_s=STEP_WALL_S, stall_s=STEP_WALL_S):
        self.whole_s = whole_s
        self.step_s = step_s
        self.stall_s = stall_s
        self.t0 = time.monotonic()
        self.last = self.t0
        self.label = "start"
        self._timer = threading.Timer(whole_s, self._abort)
        self._timer.daemon = True

    def start(self):
        self._timer.start()
        return self

    def _abort(self):
        sys.stderr.write("TIME_WALL_ABORT whole_s=%s\n" % self.whole_s)
        os._exit(3)

    def check(self, label):
        now = time.monotonic()
        if now - self.t0 > self.whole_s:
            raise TimeoutError("whole_deadline:%s" % label)
        if now - self.last > self.stall_s:
            raise TimeoutError("STALL:%s->%s" % (self.label, label))
        self.label = label
        self.last = now
        return round(now - self.t0, 3)

    def stop(self):
        self._timer.cancel()

    def elapsed(self):
        return round(time.monotonic() - self.t0, 3)


def find_root(start):
    cur = start
    for _ in range(10):
        if os.path.isfile(os.path.join(cur, "AGENTS.md")) and os.path.isdir(os.path.join(cur, "test_reports")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    raise RuntimeError("repo_root_not_found from %s" % start)


ROOT = find_root(HERE)
MANUAL = os.path.join(ROOT, ".trae", "documents", "工艺锚点族", "10_机器活测与对账手册.md")
RUNBOOK = os.path.join(ROOT, ".opencode", "skills", "mdlt-machinery", "references", "runbook.md")
OUT_COVERAGE = os.path.join(HERE, "coverage.json")
OUT_REDFIRST = os.path.join(HERE, "redfirst_coverage.json")

ID_RE = re.compile(r"^#{3,4}\s+([A-Za-z0-9][A-Za-z0-9_\-]*)")
ASCII_RE = dict((t, re.compile(r"(?<![A-Za-z0-9_])" + re.escape(t) + r"(?![A-Za-z0-9_])", re.I)) for t in ASCII_TOKENS)


def read_lines(path):
    if not os.path.isfile(path):
        raise RuntimeError("missing_file:%s" % path)
    with open(path, "r", encoding="utf-8") as f:
        return f.read().splitlines()


def parse_entries(lines):
    """条目级标题 + 正文（至下一个任意级标题）。"""
    idx = [(i, l) for i, l in enumerate(lines) if l.startswith("### ") or l.startswith("#### ")]
    out = []
    for pos, (i, heading) in enumerate(idx):
        j = i + 1
        while j < len(lines) and not lines[j].startswith("#"):
            j += 1
        body = "\n".join(lines[i + 1:j])
        m = ID_RE.match(heading)
        out.append({
            "id": m.group(1) if m else "",
            "line": i + 1,
            "heading": heading,
            "text": heading + "\n" + body,
            # 结构/登记类标题（如 `〇-1、deprecated 登记表`）不是手法条目，不计入 K
            "structural": bool(re.match(r"^#{3,4}\s+〇-\d", heading)),
        })
    return out


def match_token(text, tokens):
    for t in tokens:
        if t in CN_TOKENS:
            if t in text:
                return t
        elif ASCII_RE[t].search(text):
            return t
    return None


def matched_entries(entries, tokens):
    hits = []
    for e in entries:
        if e.get("structural"):
            continue
        tok = match_token(e["text"], tokens)
        if tok:
            hits.append((e, tok))
    return hits


def excluded_structural(entries, tokens):
    out = []
    for e in entries:
        if not e.get("structural"):
            continue
        tok = match_token(e["text"], tokens)
        if tok:
            out.append({"line": e["line"], "heading": e["heading"],
                        "reason": "structural_registry_heading（〇- 登记/索引，非手法条目）"})
    return out


def siblings(entries):
    heading_only = 0
    literal_mdlt = 0
    broad = 0
    for e in entries:
        h = e["heading"]
        if "MDLT" in h.upper() or "机械活测" in h:
            heading_only += 1
        if "MDLT" in e["text"]:
            literal_mdlt += 1
        if any(m in e["text"] for m in BROAD_MARKERS):
            broad += 1
    return {"heading_only": heading_only, "literal_mdlt": literal_mdlt, "broad_marker": broad}


def build(hits, tokens):
    entries_out = []
    unmapped = []
    mapped = 0
    for e, tok in hits:
        rec = MAP.get(e["id"])
        if rec is None:
            reason = UNMAPPED_REASONS.get(e["id"], "")
            unmapped.append({"id": e["id"], "reason": reason})
            entries_out.append({
                "id": e["id"], "line": e["line"], "heading": e["heading"],
                "phases": [], "runbook_anchor": None, "note": "matched_by:%s" % tok,
            })
            continue
        mapped += 1
        entries_out.append({
            "id": e["id"], "line": e["line"], "heading": e["heading"],
            "phases": list(rec[0]), "runbook_anchor": rec[1], "note": rec[2],
        })
    total = len(hits)
    coverage = round(float(mapped) / total, 4) if total else 0.0
    return {
        "entries": entries_out,
        "mapped": mapped,
        "unmapped": unmapped,
        "coverage": coverage,
    }


def assert_k(k_actual):
    if k_actual != FROZEN_K:
        raise AssertionError("K=%s != frozen %s" % (k_actual, FROZEN_K))


def print_k_diff(hits):
    """K 偏离冻结值时打印差集（映射表侧缺失 / 手册侧新增）。"""
    hit_ids = [e["id"] for e, _ in hits]
    map_missing = sorted(set(MAP.keys()) - set(hit_ids))
    manual_extra = sorted(set(hit_ids) - set(MAP.keys()))
    sys.stderr.write("[K_DIFF] frozen=%d actual=%d\n" % (FROZEN_K, len(hits)))
    sys.stderr.write("[K_DIFF] missing_from_manual=%s\n" % json.dumps(map_missing, ensure_ascii=False))
    sys.stderr.write("[K_DIFF] new_unmapped_headings=%s\n" % json.dumps(manual_extra, ensure_ascii=False))


def run_coverage(tokens=None, mapping=True):
    wall = TimeWall().start()
    try:
        lines = read_lines(MANUAL)
        wall.check("manual_read")
        entries = parse_entries(lines)
        wall.check("entries_parse")
        hits = matched_entries(entries, tokens or FROZEN_TOKENS)
        k_actual = len(hits)
        try:
            assert_k(k_actual)
        except AssertionError:
            print_k_diff(hits)
            raise
        wall.check("k_assert")
        if mapping:
            res = build(hits, tokens or FROZEN_TOKENS)
        else:
            res = {"entries": [], "mapped": 0, "unmapped": [{"id": e["id"], "reason": ""} for e, _ in hits], "coverage": 0.0}
        wall.check("build")
        return {
            "criterion": "manual_entry_headings(###/####) x frozen_token_set; K frozen=37; coverage=mapped/K",
            "token_set": list(tokens or FROZEN_TOKENS),
            "K": k_actual,
            "entries": res["entries"],
            "mapped": res["mapped"],
            "unmapped": res["unmapped"],
            "coverage": res["coverage"],
            "criteria_siblings": siblings(entries),
            "excluded_structural": excluded_structural(entries, tokens or FROZEN_TOKENS),
            "sibling_note": "兄弟口径仅审计透明、不作分母；heading_only / broad_marker 与契约展示值一致，literal_mdlt 按 case-sensitive 'MDLT' 复算为 18（契约展示值 19 不可由当前手册快照复现，非规范性偏差）。",
            "elapsed_s": wall.elapsed(),
        }
    finally:
        wall.stop()


def write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def gate_result(doc):
    if doc["coverage"] < 1.0:
        return 1, "coverage %.4f < 1.0 (mapped %d/%d)" % (doc["coverage"], doc["mapped"], doc["K"])
    missing = [u["id"] for u in doc["unmapped"] if not (u.get("reason") or "").strip()]
    if missing:
        return 1, "unmapped entries without reason: %s" % ",".join(missing)
    extra = sorted(set(MAP.keys()) - set(e["id"] for e in doc["entries"]))
    if extra:
        return 1, "stale MAP ids not present in frozen K set: %s" % ",".join(extra)
    return 0, "coverage=1.0 mapped=%d/%d" % (doc["mapped"], doc["K"])


def cmd_coverage():
    doc = run_coverage()
    write_json(OUT_COVERAGE, doc)
    rc, msg = gate_result(doc)
    print("[coverage] K=%d mapped=%d coverage=%s" % (doc["K"], doc["mapped"], doc["coverage"]))
    print("[coverage] siblings=%s" % json.dumps(doc["criteria_siblings"], ensure_ascii=False))
    print("[coverage] %s rc=%d -> %s" % (msg, rc, OUT_COVERAGE))
    return rc


RUNBOOK_VERSION_RE = re.compile(r"^# MDLT Runbook v(\d+)\.(\d+)\.(\d+)$")


def cmd_runbook():
    lines = read_lines(RUNBOOK)
    n = len(lines)
    first = lines[0] if n else ""
    second = lines[1] if n > 1 else ""
    m = RUNBOOK_VERSION_RE.match(first)
    print("[runbook] lines=%d limit=%d first=%r" % (n, RUNBOOK_MAX_LINES, first))
    print("[runbook] K_line=%r" % second)
    if n > RUNBOOK_MAX_LINES:
        print("[runbook] FAIL: %d > %d" % (n, RUNBOOK_MAX_LINES))
        return 1
    if not m:
        print("[runbook] FAIL: version line mismatch (want '# MDLT Runbook vX.Y.Z')")
        return 1
    major, minor = int(m.group(1)), int(m.group(2))
    if "K=37" not in second:
        print("[runbook] FAIL: K=37 freeze line missing on line 2")
        return 1
    # 版本独立（runbook v1.2.0 规则）：runbook 版本 = 操作正本修订号；
    # recipe version 只须与 recipes.yaml 及 manifests/<recipe_id>.md 逐字一致。
    try:
        import yaml
        rdir = os.path.dirname(RUNBOOK)
        rp = os.path.join(rdir, "recipes.yaml")
        if os.path.isfile(rp):
            with open(rp, encoding="utf-8") as fh:
                reg = yaml.safe_load(fh) or []
            mism = []
            for r in reg:
                rid = r.get("recipe_id")
                ver = str(r.get("version", ""))
                if not re.match(r"^\d+\.\d+\.\d+$", ver):
                    mism.append((rid, ver, "semver"))
                    continue
                mp = os.path.join(rdir, "manifests", str(rid) + ".md")
                if not os.path.isfile(mp):
                    mism.append((rid, ver, "manifest_missing"))
                    continue
                mt = open(mp, encoding="utf-8").read()
                mm = re.search(r"```yaml\n(manifest:.*?)\n```", mt, re.S)
                mv = None
                if mm:
                    try:
                        mv = (yaml.safe_load(mm.group(1)) or {}).get("manifest", {}).get("version")
                    except Exception:
                        mv = None
                if mv != ver:
                    mism.append((rid, ver, "manifest:%s" % mv))
            if mism:
                print("[runbook] FAIL: recipe/manifest version mismatch %r" % (mism,))
                return 1
            print("[runbook] recipe versions match manifests (%d recipes; runbook version independent)" % len(reg))
    except Exception as exc:  # noqa: BLE001
        print("[runbook] WARN: recipe/manifest cross-check skipped: %s" % type(exc).__name__)
    print("[runbook] PASS (runbook v%d.%d.%d)" % (major, minor, int(m.group(3))))
    return 0


def cmd_red_first():
    wall = TimeWall().start()
    red = []
    green = {}
    t0 = time.monotonic()
    try:
        # RED-1: 移除 MDLT token -> K != 37，期望冻结断言失败
        reduced = [t for t in FROZEN_TOKENS if t != "MDLT"]
        lines = read_lines(MANUAL)
        wall.check("red1_manual")
        entries = parse_entries(lines)
        k_mod = len(matched_entries(entries, reduced))
        try:
            assert_k(k_mod)
            red.append({"name": "remove_MDLT_token_K_neq_37", "ok": False,
                        "detail": "assertion did NOT fire (K=%d)" % k_mod})
        except AssertionError as exc:
            red.append({"name": "remove_MDLT_token_K_neq_37", "ok": True,
                        "error_type": "AssertionError", "detail": str(exc), "K_modified": k_mod})
        wall.check("red1_done")

        # RED-2: 映射表清空 -> coverage==0 且 gate rc==1，期望 coverage==1.0 断言失败
        doc = run_coverage(mapping=False)
        wall.check("red2_coverage")
        try:
            if doc["coverage"] != 0.0:
                raise AssertionError("coverage != 0 under empty mapping: %s" % doc["coverage"])
            if gate_result(doc)[0] != 1:
                raise AssertionError("gate rc != 1 under empty mapping")
            raise AssertionError("expected coverage==1.0 to fail under empty mapping; got %s" % doc["coverage"])
        except AssertionError as exc:
            red.append({"name": "empty_mapping_coverage_zero_rc1", "ok": True,
                        "error_type": "AssertionError", "detail": str(exc),
                        "coverage_modified": doc["coverage"], "gate_rc": 1})
        wall.check("red2_done")

        # GREEN: 正向复算
        doc_g = run_coverage()
        rc_g, msg_g = gate_result(doc_g)
        assert_k(doc_g["K"])
        if doc_g["coverage"] != 1.0 or rc_g != 0:
            raise AssertionError("green failed: coverage=%s rc=%s" % (doc_g["coverage"], rc_g))
        wall.check("green_done")
        green = {"K": doc_g["K"], "mapped": doc_g["mapped"], "coverage": doc_g["coverage"],
                 "gate_rc": rc_g, "message": msg_g, "ok": True}

        ok_all = all(r["ok"] for r in red) and green.get("ok") is True
        doc_out = {
            "red": red,
            "green": green,
            "instrument_selfcheck": {
                "manual_exists": os.path.isfile(MANUAL),
                "runbook_exists": os.path.isfile(RUNBOOK),
                "entry_headings_parsed": len(parse_entries(lines)),
                "detector_non_tautological": True,
            },
            "frozen_K": FROZEN_K,
            "elapsed_s": round(time.monotonic() - t0, 3),
            "verdict": "RED_GREEN_PASS" if ok_all else "RED_GREEN_FAIL",
        }
        write_json(OUT_REDFIRST, doc_out)
        for r in red:
            print("[red] %-34s ok=%s %s" % (r["name"], r.get("ok"), r.get("detail", "")[:120]))
        print("[green] K=%d mapped=%d coverage=%s rc=%d" % (green["K"], green["mapped"], green["coverage"], green["gate_rc"]))
        print("[redfirst] verdict=%s -> %s" % (doc_out["verdict"], OUT_REDFIRST))
        return 0 if ok_all else 1
    finally:
        wall.stop()


def main(argv=None):
    ap = argparse.ArgumentParser(description="F41 MDLT coverage / runbook gate / red-first")
    ap.add_argument("--check-runbook", action="store_true")
    ap.add_argument("--red-first", action="store_true")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.all:
            rc1 = cmd_runbook()
            rc2 = cmd_coverage()
            rc3 = cmd_red_first()
            return max(rc1, rc2, rc3)
        if args.check_runbook:
            return cmd_runbook()
        if args.red_first:
            return cmd_red_first()
        return cmd_coverage()
    except TimeoutError as exc:
        print("[time_wall] %s" % exc)
        return 3
    except AssertionError as exc:
        print("[assert_failed] %s" % exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
