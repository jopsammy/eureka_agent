import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = os.path.dirname(os.path.abspath(__file__))
RES59 = os.path.join(ROOT, "test_reports", "f31", "cp6_residual_20261112", "res59.json")
DISPOSITION = os.path.join(ROOT, "test_reports", "s5_parallel_20261113", "f31_closeout", "disposition.json")
DEADLINE_S = 60.0
T0 = time.monotonic()


def guard():
    if time.monotonic() - T0 > DEADLINE_S:
        raise SystemExit(3)


def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_fingerprint(p):
    rows = []
    files = 0
    total = 0
    for dp, dn, fn in os.walk(p):
        dn.sort()
        for name in sorted(fn):
            fp = os.path.join(dp, name)
            try:
                st = os.stat(fp)
            except OSError:
                continue
            rows.append("%s|%d|%d" % (os.path.relpath(fp, p).replace("\\", "/"), st.st_size, st.st_mtime_ns))
            files += 1
            total += st.st_size
    return {"files": files, "bytes": total, "fingerprint": hashlib.sha1("\n".join(rows).encode("utf-8")).hexdigest()}


def snapshot(items):
    snap = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "root": ROOT, "items": {}}
    for it in items:
        guard()
        p = it["abs_path"]
        entry = {"path": rel(p), "kind": it["kind"]}
        if not os.path.exists(p):
            entry["present"] = False
            snap["items"][it["id"]] = entry
            continue
        entry["present"] = True
        st = os.stat(p)
        entry["mtime_ns"] = st.st_mtime_ns
        if it["kind"] == "dir":
            entry["recursive"] = dir_fingerprint(p)
        else:
            entry["size"] = st.st_size
            entry["sha256"] = sha256_file(p)
        snap["items"][it["id"]] = entry
    git = {}
    for name, cwd in (("root", ROOT), ("opencode", os.path.join(ROOT, "opencode"))):
        try:
            r = subprocess.run(["git", "--no-optional-locks", "-C", cwd, "status", "--porcelain"],
                               capture_output=True, timeout=20)
            lines = r.stdout.decode("utf-8", "replace").splitlines()
            git[name] = {"status_sha1": hashlib.sha1("\n".join(sorted(lines)).encode("utf-8")).hexdigest(),
                         "status_lines": len(lines), "returncode": r.returncode}
        except Exception as exc:
            git[name] = {"error": type(exc).__name__}
    snap["git"] = git
    return snap


def static_entry(it):
    return {
        "id": it["id"],
        "path": rel(it["path"]),
        "class": "candidate_static",
        "disposition": "register_no_action",
        "options": [
            {"key": "ACCEPT_BATCH", "label": "G2 聚合接受（保留 / 无动作 / 不可删）",
             "impact": "CP6 材料标记人类已接受；不构成对 opencode/** 的删除授权",
             "preconditions": ["人类一次性确认（G2）"], "risk": "无写面风险"},
        ],
        "impact": "opencode/** 禁写面（AGENTS §4.2 基线零改动）；技术可关=保留/无动作，非已关",
        "fallback": "不做清理（保留现状，f31 I2）；§4.2 若重开则本项须重评",
        "evidence": [
            "test_reports/f31/cp6_residual_20261112/res59.json#items[%s]" % it["id"],
            "test_reports/s5_global_20261113/f31_cp6_static_candidates/candidates.json#items[%s]" % it["id"],
            "test_reports/s5_parallel_20261113/f31_closeout/disposition.json#items[%s]" % it["id"],
        ],
        "authorization_class": "permanently_forbidden",
        "ledger_class": it.get("ledger_class"),
        "static_basis": it.get("basis"),
    }


HUMAN = {
    "P1-A-020": {
        "options": [
            {"key": "H1-A", "label": "保留现状",
             "impact": "备份目录继续占盘；零写面风险；不产生任何代码/构建变更",
             "preconditions": ["人类确认接受为 opencode 基线内备份"], "risk": "低"},
            {"key": "H1-B", "label": "授权删除 opencode/dist_backup_20260925/",
             "impact": "触 AGENTS §4.2 基线零改动红线；需 G-f31-1 改前快照 + 删除后构建/回归核验",
             "preconditions": ["G-f31-1 快照", "§4.2 人类显式授权（G-f31-4）", "如需：G-f31-3"],
             "risk": "中—不可逆（快照兜底）"},
        ],
        "impact": "写面 opencode/**（永久禁触类）；跨支线无直接写面；§4.2 若重开会牵连 53 项同类重评",
        "fallback": "不做清理=保留现状；删除失败从 test_reports/f31/snapshots/ 恢复",
        "authorization_class": "permanently_forbidden",
        "evidence": [
            "test_reports/f31/cp6_residual_20261112/res59.json#items[P1-A-020]",
            "test_reports/s5_parallel_20261113/f31_closeout/human_items.md#二",
            ".trae/specs/f31-architecture-audit/ledger/w3g_p1_67_triage.md#2",
        ],
    },
    "P1-B-086": {
        "options": [
            {"key": "H2-A", "label": "保留（接受死组件）",
             "impact": "仓库留死文件；零写面风险；无运行期可达路径",
             "preconditions": ["人类确认"], "risk": "低"},
            {"key": "H2-B", "label": "授权删除 PermissionModeDisplay.tsx",
             "impact": "cherry 渲染层单文件删除；需 typecheck 回归；跨支线 f30/f26/f25 协调",
             "preconditions": ["G-f31-1 快照", "cherry 逐文件列名写面授权（§4.2.1）", "G-f31-3", "typecheck"],
             "risk": "中"},
        ],
        "impact": "写面 cherry-studio-v1.9 未列名文件（需逐文件授权）；不触 run() L950 / opencode/**",
        "fallback": "不做清理=保留现状；删除失败从改前快照恢复",
        "authorization_class": "needs_per_file_auth",
        "evidence": [
            "test_reports/f31/cp6_residual_20261112/res59.json#items[P1-B-086]",
            "test_reports/s5_parallel_20261113/f31_closeout/human_items.md#三",
            ".trae/specs/f31-architecture-audit/ledger/w3g_p1_67_triage.md#65",
        ],
    },
    "P1-B-089": {
        "options": [
            {"key": "H3-A", "label": "保留（接受死 stub）",
             "impact": "仓库留死 stub；零写面风险；TabContainer 挂载点已为 0",
             "preconditions": ["人类确认"], "risk": "低"},
            {"key": "H3-B", "label": "授权删除 EurekaQuickStartButton.tsx",
             "impact": "cherry 渲染层单文件删除；f25（TabContainer 挂点）/f26 协调；typecheck 回归",
             "preconditions": ["G-f31-1 快照", "cherry 逐文件列名写面授权", "G-f31-3", "typecheck"],
             "risk": "中"},
        ],
        "impact": "写面 cherry-studio-v1.9 未列名文件（需逐文件授权）；TabContainer.tsx:367 归 f25 不得外推",
        "fallback": "不做清理=保留现状；删除失败从改前快照恢复",
        "authorization_class": "needs_per_file_auth",
        "evidence": [
            "test_reports/f31/cp6_residual_20261112/res59.json#items[P1-B-089]",
            "test_reports/s5_parallel_20261113/f31_closeout/human_items.md#四",
            ".trae/specs/f31-architecture-audit/ledger/w3g_p1_67_triage.md#66",
        ],
    },
    "P1-B-098": {
        "options": [
            {"key": "H4-A", "label": "保留（接受死组件）",
             "impact": "仓库留死文件；零写面风险；挂载 0",
             "preconditions": ["人类确认"], "risk": "低"},
            {"key": "H4-B", "label": "授权删除 UpdateAppButton.tsx",
             "impact": "cherry 渲染层单文件删除；f30 协调；typecheck 回归",
             "preconditions": ["G-f31-1 快照", "cherry 逐文件列名写面授权", "G-f31-3", "typecheck"],
             "risk": "中"},
        ],
        "impact": "写面 cherry-studio-v1.9 未列名文件（需逐文件授权）；owner f30",
        "fallback": "不做清理=保留现状；删除失败从改前快照恢复",
        "authorization_class": "needs_per_file_auth",
        "evidence": [
            "test_reports/f31/cp6_residual_20261112/res59.json#items[P1-B-098]",
            "test_reports/s5_parallel_20261113/f31_closeout/human_items.md#五",
            ".trae/specs/f31-architecture-audit/ledger/w3g_p1_67_triage.md#67",
        ],
    },
    "P1-B-091": {
        "options": [
            {"key": "H5-A", "label": "A 继续退役（注销 IPC / 收窄 preload / 删孤儿服务 / 清死映射）",
             "impact": "彻底收敛安全面；但删 CodeToolsService 文件等于删除 run() → 须先解 §4.2 红线；多数文件未列 cherry 写面",
             "preconditions": ["人类裁决（含是否解红线）", "逐文件写面授权", "G-f31-1", "G-f31-3"],
             "risk": "高（触永久红线 + 跨支线回归）"},
            {"key": "H5-B", "label": "B 显式接受为架构残余（SD-2 推荐，非已裁）",
             "impact": "不改代码；IPC/preload/main 引用已为 0/0/0；入口 0 可达；登记为人类接受的残余",
             "preconditions": ["人类确认接受"], "risk": "低（未来若复活调用须重开裁决）"},
            {"key": "H5-C", "label": "C 分阶段（先清 R5–R7 非服务死映射，服务接受残余）",
             "impact": "降低死映射误接风险；不触 run()；仍需逐文件授权；TabContainer/Sidebar 归他支线",
             "preconditions": ["人类裁决", "逐文件写面授权", "G-f31-3", "G-f31-1", "typecheck"],
             "risk": "中"},
            {"key": "H5-D", "label": "D 解 run() 红线后彻底删除（不建议现在）",
             "impact": "推翻既有最高优先级裁决；不可逆性最高；需重审 claudecode 铲除链",
             "preconditions": ["重开 §4.2 红线裁决", "全量证据", "独立审查"],
             "risk": "最高"},
        ],
        "impact": "写面 cherry 主进程 + 未列名渲染文件；永久红线段 CodeToolsService.run() L950；跨支线 f30/f26/f25",
        "fallback": "选 B = 不做清理（保留现状）；选 A/C/D 须改前快照 + 失败回滚",
        "authorization_class": "permanently_forbidden",
        "evidence": [
            "test_reports/f31/cp6_residual_20261112/res59.json#items[P1-B-091]",
            "test_reports/f31/cp6_residual_20261112/res59.json#b091",
            ".trae/specs/f31-architecture-audit/ledger/second_decision_f31_rem.md",
            "test_reports/s5_parallel_20261113/f31_closeout/human_items.md#六",
        ],
    },
}

VOID = {
    "P1-B-082": {
        "options": [
            {"key": "V-1", "label": "记 void（对象已不在盘，无剩余技术含义）",
             "impact": "59 分类计数保持 53+5+1；归因标注『未留痕』",
             "preconditions": ["主线程确认"], "risk": "低"},
            {"key": "V-2", "label": "记已消解（视同他批删除已发生）",
             "impact": "需说明由哪批/哪次删除消解；无留痕则不得写成『已消解』",
             "preconditions": ["指出消解批与证据；否则不可采纳"], "risk": "中（可能造成假消解）"},
            {"key": "V-3", "label": "继续挂起（保持待归因）",
             "impact": "CP6 材料保留 1 项未归因记录；不影响 53/5 处置",
             "preconditions": ["主线程确认"], "risk": "低（但 CP6 存在 1 项开放记录）"},
        ],
        "impact": "记录项，非裁决；不产生写动作",
        "fallback": "保持挂起；不改变计数口径",
        "authorization_class": "no_action_void",
        "evidence": [
            "test_reports/f31/cp6_residual_20261112/res59.json#missing",
            "test_reports/f31/cp6_residual_20261112/REPORT.md#3.4",
            "test_reports/s5_parallel_20261113/f31_closeout/human_items.md#七",
            ".trae/specs/f31-architecture-audit/ledger/w3g_p1_67_triage.md#64",
        ],
    }
}


def main():
    res59 = json.load(open(RES59, encoding="utf-8"))
    disposition = json.load(open(DISPOSITION, encoding="utf-8"))
    items = []
    for it in res59["items"]:
        guard()
        rid = it["id"]
        base = {
            "id": rid,
            "ledger_class": it.get("ledger_class"),
            "repo_path": rel(it["path"]),
            "kind": it["kind"],
            "on_disk": bool(it.get("on_disk")),
            "_abs": it["path"],
        }
        if it["category"] == "static":
            entry = static_entry(it)
        elif rid in HUMAN:
            entry = {
                "id": rid,
                "path": rel(it["path"]),
                "class": "needs_human",
                "disposition": "pending_human_decision",
                "options": HUMAN[rid]["options"],
                "impact": HUMAN[rid]["impact"],
                "fallback": HUMAN[rid]["fallback"],
                "evidence": HUMAN[rid]["evidence"],
                "authorization_class": HUMAN[rid]["authorization_class"],
                "ledger_class": it.get("ledger_class"),
                "static_basis": it.get("basis"),
            }
        elif rid in VOID:
            entry = {
                "id": rid,
                "path": rel(it["path"]),
                "class": "void",
                "disposition": "pending_attribution",
                "options": VOID[rid]["options"],
                "impact": VOID[rid]["impact"],
                "fallback": VOID[rid]["fallback"],
                "evidence": VOID[rid]["evidence"],
                "authorization_class": VOID[rid]["authorization_class"],
                "ledger_class": it.get("ledger_class"),
                "static_basis": it.get("basis"),
            }
        else:
            raise SystemExit("unclassified ledger item: %s" % rid)
        entry.update(base)
        entry.pop("_abs")
        items.append(entry)

    counts = {}
    for e in items:
        counts[e["class"]] = counts.get(e["class"], 0) + 1
    auth = {}
    for e in items:
        auth[e["authorization_class"]] = auth.get(e["authorization_class"], 0) + 1

    matrix = {
        "schema_version": "1.0.0",
        "kind": "f31_cp6_closeout_matrix",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "generated_by": "f31 CP6 残余收口决策包叶（test_reports/f31/cp6_closeout_20261116/build_package.py）",
        "scope": "CP6 残余 59 = 53 candidate_static + 5 needs_human + 1 void；batch2 live 冒烟不属 59",
        "semantics": "register_no_action=登记无动作（非已关/非删除授权）；技术可关≠CP6 已关；接受≠闭合",
        "counts": counts,
        "authorization_counts": auth,
        "items": items,
    }
    with open(os.path.join(OUT, "matrix.json"), "w", encoding="utf-8") as f:
        json.dump(matrix, f, ensure_ascii=False, indent=1)

    snap_items = [{"id": it["id"], "abs_path": it["path"], "kind": it["kind"]} for it in res59["items"]
                  if it["category"] == "static"]
    snap = snapshot(snap_items)
    with open(os.path.join(OUT, "snapshot_t0.json"), "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)

    print(json.dumps({"matrix_items": len(items), "counts": counts,
                      "authorization_counts": auth,
                      "t0_items": len(snap["items"]),
                      "wall_s": round(time.monotonic() - T0, 3)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
