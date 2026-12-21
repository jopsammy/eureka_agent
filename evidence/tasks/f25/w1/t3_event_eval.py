"""T3 continuation v2: offline evaluators for EV-PLAN-LANDED.

Covered offline:
  C1 write-set scope, C2 five anchors, C3 structural proxies, C5 fingerprint dedup,
  DG-A declaration parser, DG-B ledger parser,
  C4 evidence-packet gate, DG-C visibility-marker parser, DG-D pull-record parser.

NOT covered offline (must stay 当前不可判定):
  whether the runtime observer really saw the write (C4 occurrence),
  whether the DG-C marker is really visible to a human,
  whether GN-004 was really pulled (DG-D), and the live channel-B end-to-end run.

Two-run discipline:
  --mode green : every positive assertion must PASS.
  --mode red   : every counterfactual mutation must be REJECTED ("AssertionError").
  --mode both  : runs both and aggregates (default).

RED semantics: a counterfactual case passes only when its judgement *fails*,
i.e. the expected AssertionError is observed. A mutation that is still accepted
means the check is tautological and the red case fails.

No product code, no .eureka writes: fixtures live in a temp directory.
v1 evidence (t3_event_eval.json) is left untouched; this script writes *_v2*.json.
"""

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ANCHORS = ["spec.md", "topology.md", "tasks.md", "checklist.md", "note.md"]
THREE_VALUES = ["已闭合", "未闭合", "当前不可判定"]
DGD_SIX_FIELDS = ["审查对象", "读取实体", "核心证据", "结论等级", "未独立验证项", "后续动作"]
DGD_CONCLUSIONS = ["通过", "警示放行", "阻断"]

DG_A_RE = re.compile(
    r"^计划落盘完成：\s*(?P<task>\S+)\s*/\s*文件清单=(?P<count>\d+)\s*/\s*指纹=sha256:(?P<fp>[0-9a-fA-F]{64})\s*/\s*档位=(?P<level>L[12])\s*$"
)
DG_C_RE = re.compile(
    r"^本轮为自觉触发，非机械触发\s*/\s*通道=(?P<channel>notify_user|human_visible_marker)\s*/\s*引用=(?P<ref>\S+)\s*$"
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fingerprint(files: dict[str, bytes]) -> str:
    """sha256 over sorted '<relpath>:<sha256(bytes)>' lines."""
    lines = [f"{name}:{sha256_bytes(files[name])}" for name in sorted(files)]
    return sha256_bytes("\n".join(lines).encode("utf-8"))


def strip_dg_a(note_text: str) -> str:
    """Remove the DG-A declaration line so the fingerprint is not self-referential."""
    kept = [line for line in note_text.splitlines() if not line.startswith("计划落盘完成：")]
    joined = "\n".join(kept)
    if note_text.endswith("\n"):
        joined += "\n"
    return joined


def check_c1(write_set: list[str], task_dir: Path) -> tuple[bool, str]:
    if not write_set:
        return False, "write_set empty"
    base = os.path.normcase(os.path.realpath(str(task_dir)))
    bad = []
    for p in write_set:
        rp = os.path.normcase(os.path.realpath(str((task_dir / p) if not os.path.isabs(p) else p)))
        inside = rp == base or rp.startswith(base + os.sep)
        if not inside or "_template" in Path(rp).parts:
            bad.append(p)
    if bad:
        return False, f"out-of-scope: {bad}"
    return True, f"all {len(write_set)} paths inside task_dir"


def check_c2(files: dict[str, bytes]) -> tuple[bool, str]:
    missing = [n for n in ANCHORS if n not in files or len(files[n]) == 0]
    if missing:
        return False, f"missing/empty: {missing}"
    return True, "five anchors present and non-empty"


def check_c3(files: dict[str, bytes]) -> tuple[bool, list[dict]]:
    text = {n: files.get(n, b"").decode("utf-8", "replace") for n in ANCHORS}
    sub = []

    def add(cid: str, ok: bool, detail: str = "") -> None:
        sub.append({"id": cid, "ok": ok, "detail": detail})

    for n in ANCHORS:
        add(f"SV-三值-{n}", any(v in text[n] for v in THREE_VALUES))
    for n in ["note.md", "tasks.md", "checklist.md"]:
        add(
            f"SV-三段-{n}",
            all(k in text[n] for k in ["工程过程", "交接状态", "最终结果"]),
        )
    add("SV-判据证据-checklist", "判据" in text["checklist.md"] and "证据" in text["checklist.md"])
    add(
        "SV-拓扑结构-topology",
        all(k in text["topology.md"] for k in ["矩阵", "冲突图", "独立集", "调度"]),
    )
    add("SV-判据编号-spec", bool(re.search(r"FC\d+", text["spec.md"])))
    ok = all(s["ok"] for s in sub)
    return ok, sub


def check_c5(fp: str, iteration: str, seen: set[tuple[str, str]]) -> tuple[str, str]:
    key = (iteration, fp)
    if key in seen:
        return "duplicate", f"same iteration+fingerprint: {iteration}"
    return "new", f"new fingerprint for iteration {iteration}"


def parse_dg_a(note_text: str, files: dict[str, bytes]) -> tuple[bool, str]:
    lines = [l for l in note_text.splitlines() if l.startswith("计划落盘完成：")]
    if len(lines) != 1:
        return False, f"expected exactly 1 DG-A line, got {len(lines)}"
    m = DG_A_RE.match(lines[0].strip())
    if not m:
        return False, "DG-A line format mismatch"
    if int(m.group("count")) != len(ANCHORS):
        return False, f"file count {m.group('count')} != {len(ANCHORS)}"
    recomputed = fingerprint(
        {n: (strip_dg_a(v.decode("utf-8", "replace")).encode("utf-8") if n == "note.md" else v)
         for n, v in files.items()}
    )
    if m.group("fp").lower() != recomputed:
        return False, "fingerprint mismatch"
    return True, f"DG-A parsed: task={m.group('task')} level={m.group('level')}"


def parse_dg_b(tasks_text: str) -> tuple[bool, str]:
    rows = [l for l in tasks_text.splitlines() if l.startswith("|") and "自觉降级" in l]
    if not rows:
        return False, "no DG-B ledger row"
    row = rows[0]
    ok = "触发类型=自觉降级" in row and "原因" in row
    return ok, "DG-B row found" if ok else "DG-B row missing required fields"


def check_c4_evidence(evidence: dict | None) -> tuple[str, str]:
    """C4 evidence-packet gate (fail-closed).

    Offline this can only validate that the packet is *acceptable*: it must
    assert occurrence, name a known observer, and carry at least one
    independently checkable reference. It can never prove the observation
    happened, so the runtime verdict stays 当前不可判定.

    Returns one of: "accepted" | "rejected" | "undetermined".
    """
    if evidence is None:
        return "undetermined", "no evidence packet (runtime observer absent)"
    if not isinstance(evidence, dict):
        return "rejected", "evidence packet is not an object"
    if evidence.get("observation_action_occurred") is not True:
        return "rejected", "observation_action_occurred != true"
    observer = evidence.get("observer")
    if observer not in ("runtime", "degraded(DG-A)"):
        return "rejected", f"unknown observer: {observer!r}"
    refs = evidence.get("evidence_refs")
    if not isinstance(refs, list) or not refs:
        return "rejected", "evidence_refs empty"
    for r in refs:
        if not isinstance(r, dict) or not r.get("kind") or not r.get("ref"):
            return "rejected", f"invalid evidence ref: {r!r}"
    if "C4" in evidence.get("conditions_passed", []) and observer != "runtime":
        return "rejected", "C4 cannot be claimed passed by degraded observer"
    return "accepted", f"{len(refs)} verifiable refs, observer={observer}"


def parse_dg_c(marker_text: str) -> tuple[bool, str]:
    """DG-C visibility marker: format only. Actual human visibility needs live."""
    lines = [l for l in marker_text.splitlines() if l.strip()]
    if len(lines) != 1:
        return False, f"expected exactly 1 DG-C marker line, got {len(lines)}"
    m = DG_C_RE.match(lines[0].strip())
    if not m:
        return False, "DG-C marker format mismatch"
    return True, f"DG-C parsed: channel={m.group('channel')} ref={m.group('ref')}"


def parse_dg_d(record: dict | None) -> tuple[bool, str]:
    """DG-D pull record: format/self-consistency only. Actual pull needs authorization."""
    if not isinstance(record, dict):
        return False, "DG-D record missing or not an object"
    if record.get("trigger_type") not in ("TR-T1-FULL", "TR-T1-LITE"):
        return False, f"bad trigger_type: {record.get('trigger_type')!r}"
    for field in ("session_id", "reviewer", "authorization_ref"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            return False, f"missing/empty {field}"
    if record.get("instrument_loaded") not in ("skill", "read"):
        return False, f"instrument not loaded: {record.get('instrument_loaded')!r}"
    fields = record.get("output_fields")
    if not isinstance(fields, dict):
        return False, "output_fields missing"
    missing = [f for f in DGD_SIX_FIELDS if f not in fields]
    if missing:
        return False, f"six-field output missing: {missing}"
    if not fields.get("读取实体"):
        return False, "读取实体 empty (LC-5: review invalid)"
    if record.get("conclusion") not in DGD_CONCLUSIONS:
        return False, f"bad conclusion: {record.get('conclusion')!r}"
    if fields.get("结论等级") != record.get("conclusion"):
        return False, "结论等级 inconsistent with conclusion"
    return True, f"DG-D parsed: conclusion={record.get('conclusion')} reviewer={record.get('reviewer')}"


def build_fixture(root: Path) -> dict:
    task = root / "probe_task"
    task.mkdir(parents=True, exist_ok=True)
    files = {
        "spec.md": "# spec\n三值：未闭合\nFC1 FC2\n",
        "topology.md": "# topology\n点级矩阵 / 冲突图 / 独立集 / 调度\n三值：未闭合\n",
        "tasks.md": (
            "# tasks\n工程过程\n交接状态\n最终结果\n三值：未闭合\n\n"
            "| 阶段标签 | [P]组 | subagent_type | 任务包内容 | 状态 |\n"
            "|---|---|---|---|---|\n"
            "| T9 | B1 | general | trigger probe | 触发类型=自觉降级 原因=no runtime observer |\n"
        ),
        "checklist.md": "# checklist\n判据 证据\n工程过程\n交接状态\n最终结果\n三值：当前不可判定\n",
        "note.md": "# note\n工程过程\n交接状态\n最终结果\n三值：未闭合\n",
    }
    fp = fingerprint({n: v.encode("utf-8") for n, v in files.items()})
    files["note.md"] += f"计划落盘完成：probe_task / 文件清单=5 / 指纹=sha256:{fp} / 档位=L2\n"
    for n, v in files.items():
        (task / n).write_bytes(v.encode("utf-8"))

    c4_evidence = {
        "event": "EV-PLAN-LANDED",
        "task": "probe_task",
        "trigger_type": "TR-T1-FULL",
        "observer": "degraded(DG-A)",
        "observation_action_occurred": True,
        "evidence_refs": [
            {"kind": "note_dg_a_line", "ref": "note.md#计划落盘完成"},
            {"kind": "file_fingerprint", "ref": f"sha256:{fp}"},
        ],
    }
    dg_c_marker = (
        "本轮为自觉触发，非机械触发 / 通道=notify_user / 引用=msg_probe_001\n"
    )
    dg_d_record = {
        "trigger_type": "TR-T1-FULL",
        "session_id": "ses_probe_gn004",
        "reviewer": "GN-004",
        "instrument_loaded": "read",
        "authorization_ref": "human-approval-probe-001",
        "output_fields": {
            "审查对象": "probe_task 四锚 + note",
            "读取实体": ["spec.md", "topology.md", "tasks.md", "checklist.md", "note.md"],
            "核心证据": ["DG-A line", "fingerprint"],
            "结论等级": "警示放行",
            "未独立验证项": ["runtime observer absence"],
            "后续动作": ["hand over to human gate"],
        },
        "conclusion": "警示放行",
    }
    return {
        "task": task,
        "write_set": list(files.keys()),
        "fp": fp,
        "note_text": files["note.md"],
        "files": {n: (task / n).read_bytes() for n in ANCHORS},
        "c4_evidence": c4_evidence,
        "dg_c_marker": dg_c_marker,
        "dg_d_record": dg_d_record,
    }


def run_green(fx: dict) -> list[dict]:
    checks: list[dict] = []

    def add(cid: str, ok: bool, detail: str = "") -> None:
        checks.append({"id": cid, "desc": detail, "result": "PASS" if ok else "FAIL"})

    c1_ok, c1_detail = check_c1(fx["write_set"], fx["task"])
    add("C1-write-set", c1_ok, c1_detail)

    c2_ok, c2_detail = check_c2(fx["files"])
    add("C2-anchors", c2_ok, c2_detail)

    c3_ok, c3_sub = check_c3(fx["files"])
    add("C3-structure", c3_ok, f"{sum(1 for s in c3_sub if s['ok'])}/{len(c3_sub)} sub-checks")
    for s in c3_sub:
        add(f"C3-{s['id']}", s["ok"], s["detail"])

    seen: set[tuple[str, str]] = set()
    c5_state, c5_detail = check_c5(fx["fp"], "iter-1", seen)
    add("C5-first-trigger", c5_state == "new", c5_detail)
    seen.add(("iter-1", fx["fp"]))
    c5_dup, c5_dup_detail = check_c5(fx["fp"], "iter-1", seen)
    add("C5-duplicate-dedup", c5_dup == "duplicate", c5_dup_detail)

    dg_a_ok, dg_a_detail = parse_dg_a(fx["note_text"], fx["files"])
    add("DGA-parse", dg_a_ok, dg_a_detail)

    dg_b_ok, dg_b_detail = parse_dg_b(fx["files"]["tasks.md"].decode("utf-8"))
    add("DGB-parse", dg_b_ok, dg_b_detail)

    c4_verdict, c4_detail = check_c4_evidence(fx["c4_evidence"])
    add("C4-evidence-accept", c4_verdict == "accepted", f"{c4_verdict}: {c4_detail}")

    c4_none, c4_none_detail = check_c4_evidence(None)
    add("C4-fail-closed-no-packet", c4_none == "undetermined", f"{c4_none}: {c4_none_detail}")

    dg_c_ok, dg_c_detail = parse_dg_c(fx["dg_c_marker"])
    add("DGC-parse", dg_c_ok, dg_c_detail)

    dg_d_ok, dg_d_detail = parse_dg_d(fx["dg_d_record"])
    add("DGD-parse", dg_d_ok, dg_d_detail)

    checks.append({
        "id": "C4-occurrence",
        "desc": "runtime observation occurrence cannot be proven offline",
        "result": "当前不可判定",
    })
    checks.append({
        "id": "DGC-visibility",
        "desc": "human visibility cannot be proven offline",
        "result": "当前不可判定",
    })
    checks.append({
        "id": "DGD-actual-pull",
        "desc": "GN-004 pull needs authorization + live session",
        "result": "当前不可判定",
    })
    return checks


def _red_false(cid: str, fn) -> dict:
    """Counterfactual on a boolean judgement: it must be False."""
    ok, detail = fn()
    passed = not ok
    return {
        "id": cid,
        "expected": "AssertionError",
        "observed": "AssertionError" if passed else "checks still passed",
        "passed": passed,
        "detail": detail,
    }


def _red_reject(cid: str, fn) -> dict:
    """Counterfactual on an evidence-gate judgement: it must be rejected."""
    verdict, detail = fn()
    passed = verdict == "rejected"
    return {
        "id": cid,
        "expected": "AssertionError",
        "observed": "AssertionError" if passed else f"gate returned {verdict}",
        "passed": passed,
        "detail": detail,
    }


def run_red(fx: dict) -> list[dict]:
    files = fx["files"]
    note_text = fx["note_text"]
    fp = fx["fp"]

    red: list[dict] = []
    red.append(_red_false("RED-C1", lambda: check_c1(fx["write_set"] + ["../../escape.md"], fx["task"])))
    red.append(_red_false("RED-C2", lambda: check_c2({k: v for k, v in files.items() if k != "checklist.md"})))

    bad_c3 = dict(files)
    bad_c3["topology.md"] = b"# topology\npoint matrix / conflict graph / scheduling\n"
    red.append(_red_false("RED-C3", lambda: check_c3(bad_c3)))

    red.append(_red_false(
        "RED-C5",
        lambda: (check_c5(fp, "iter-1", {("iter-1", fp)})[0] == "new",
                 "expected duplicate"),
    ))

    tampered_note = note_text.replace(fp, "0" * 64)
    red.append(_red_false("RED-DGA", lambda: parse_dg_a(tampered_note, files)))
    red.append(_red_false("RED-DGB", lambda: parse_dg_b(files["spec.md"].decode("utf-8"))))

    ev_false = dict(fx["c4_evidence"])
    ev_false["observation_action_occurred"] = False
    red.append(_red_reject("RED-C4-false", lambda: check_c4_evidence(ev_false)))

    ev_no_refs = dict(fx["c4_evidence"])
    ev_no_refs["evidence_refs"] = []
    red.append(_red_reject("RED-C4-no-refs", lambda: check_c4_evidence(ev_no_refs)))

    ev_bad_observer = dict(fx["c4_evidence"])
    ev_bad_observer["observer"] = "self-reported"
    red.append(_red_reject("RED-C4-bad-observer", lambda: check_c4_evidence(ev_bad_observer)))

    ev_overclaim = dict(fx["c4_evidence"])
    ev_overclaim["conditions_passed"] = ["C1", "C2", "C3", "C4", "C5"]
    red.append(_red_reject("RED-C4-overclaim", lambda: check_c4_evidence(ev_overclaim)))

    bad_dg_c = fx["dg_c_marker"].replace("本轮为自觉触发，非机械触发", "已完成")
    red.append(_red_false("RED-DGC", lambda: parse_dg_c(bad_dg_c)))

    no_read = json.loads(json.dumps(fx["dg_d_record"]))
    no_read["output_fields"].pop("读取实体")
    red.append(_red_false("RED-DGD-no-read", lambda: parse_dg_d(no_read)))

    no_auth = json.loads(json.dumps(fx["dg_d_record"]))
    no_auth.pop("authorization_ref")
    red.append(_red_false("RED-DGD-no-auth", lambda: parse_dg_d(no_auth)))

    return red


def summarize(checks: list[dict], red: list[dict]) -> dict:
    counted = [c for c in checks if c["result"] != "当前不可判定"]
    green_pass = all(c["result"] == "PASS" for c in counted) if counted else None
    red_ok = all(r["passed"] for r in red) if red else None
    overall = "PASS" if (green_pass is not False and red_ok is not False) else "FAIL"
    return {
        "total": len(counted),
        "pass": sum(1 for c in counted if c["result"] == "PASS"),
        "fail": sum(1 for c in counted if c["result"] == "FAIL"),
        "undetermined": sum(1 for c in checks if c["result"] == "当前不可判定"),
        "overall": overall,
        "green_ok": green_pass,
        "red_ok": red_ok,
    }


def write_doc(path: Path, mode: str, checks: list[dict] | None, red: list[dict] | None) -> dict:
    checks = checks or []
    red = red or []
    agg = summarize(checks, red)
    doc = {
        "work_package": "T3-v2",
        "criterion": "FC7",
        "channel": "offline machine-check (C1/C2/C3/C5 + DG-A/B/C/D + C4 evidence gate)",
        "mode": mode,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        **agg,
        "three_value": (
            "离线判定器 已闭合；C4 观测动作发生 当前不可判定；DG-C 可见性 当前不可判定；"
            "DG-D 实际拉起 当前不可判定；通道 B 当前不可判定；FC7 整体 未闭合"
        ),
        "boundary": {
            "C4": "离线只校验证据包是否可接受（fail-closed）；观测动作是否真的发生不可离线证明",
            "DG-C": "仅校验标记格式；是否真的对人类可见需 live/人类确认",
            "DG-D": "仅校验拉起记录模板与自洽；是否真拉起需授权 + 会话证据",
            "C3": "结构代理断言，不替代语义审查",
            "C5": "仅验证比对逻辑；跨断面持久化归 runtime/DG",
            "channel_b": "当前不可判定：无 live 窗口",
        },
        "red_evidence": {
            "cases": red,
            "red_ok": agg["red_ok"],
            "note": (
                "每个反事实变异必须被判据拒绝（observed=AssertionError），"
                "仍被接受则说明判据恒真、该 RED 用例失败。"
            ),
        },
        "checks": checks,
    }
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return doc


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["green", "red", "both"], default="both")
    args = parser.parse_args()

    out_dir = Path(__file__).parent
    rc = 0
    with tempfile.TemporaryDirectory(prefix="f25_t3_eval_") as td:
        fx = build_fixture(Path(td))
        checks = run_green(fx) if args.mode in ("green", "both") else []
        red = run_red(fx) if args.mode in ("red", "both") else []

        if args.mode == "green":
            doc = write_doc(out_dir / "t3_event_eval_v2_green.json", "green", checks, [])
        elif args.mode == "red":
            doc = write_doc(out_dir / "t3_event_eval_v2_red.json", "red", [], red)
        else:
            doc = write_doc(out_dir / "t3_event_eval_v2.json", "both", checks, red)

        # mode-specific exit code: green run must have no FAIL; red run must have no missed RED.
        if args.mode == "green":
            rc = 0 if doc["green_ok"] else 1
        elif args.mode == "red":
            rc = 0 if doc["red_ok"] else 1
        else:
            rc = 0 if doc["overall"] == "PASS" else 1

        print(json.dumps(
            {
                "mode": args.mode,
                "overall": doc["overall"],
                "pass": doc["pass"],
                "fail": doc["fail"],
                "undetermined": doc["undetermined"],
                "green_ok": doc["green_ok"],
                "red_ok": doc["red_ok"],
                "red_cases": len(red),
            },
            ensure_ascii=False,
        ))
    return rc


if __name__ == "__main__":
    sys.exit(main())
