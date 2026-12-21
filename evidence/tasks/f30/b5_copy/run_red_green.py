# -*- coding: utf-8 -*-
"""run_red_green.py —— f30 品牌残留扫描器「红先证两跑」证据运行器（red / green 两相）。

依据 AGENTS.md §4.13 红先证全案强制纪律：
- RED（反事实断言）：期望失败的一方必须真的失败——本运行器在合成样本 mixed_case 上
  以 --expect clean 运行，**断言扫描器按预期返回违反（exit=1）**；若返回 0 即判据无区分力 → FAIL。
  另一支反事实：clean_case + --expect hits 同样按预期违反（exit=1）。
- RED（对 cherry 原样能红）：对未改动的 cherry-studio-v1.9 跑 f30 扫描面，
  --expect hits 必须满足（unwhitelisted >= 1 且四个模式均有命中）→ 证明扫描器能抓住真实残留。
- GREEN（正向断言）：合成样本白名单过滤后的结构必须精确等于期望（total=3 / whitelisted=1 /
  unwhitelisted=2、逐条 file:line:pattern）；clean_case 白名单过滤后 --expect clean 必须通过（exit=0）。
- GREEN phase（改后复核用）：对 cherry 跑 --expect clean 必须通过——B1/B5 落地后的门禁调用。

证据落点：本目录 evidence/（summary_<phase>.json / .md + 各步原始报告 JSON）。
本运行器以 CREATE_NO_WINDOW(0x08000000) 拉起 scan_brand.py 子进程（AGENTS.md §4.15 无窗旗标）；
单步超时 240s、扫描器内建 deadline/资源护栏（§4.16）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAN = HERE / "scan_brand.py"
FIXTURES = HERE / "fixtures"
EVIDENCE = HERE / "evidence"
DEFAULT_WHITELIST = HERE / "brand_whitelist.json"
DEFAULT_CHERRY_ROOT = Path(r"D:\eureka_agent\cherry-studio-v1.9")
CREATE_NO_WINDOW = 0x08000000
STEP_TIMEOUT_SEC = 240

MIXED_SAMPLE = FIXTURES / "mixed_case" / "sample.txt"
MIXED_WHITELIST = FIXTURES / "mixed_case" / "whitelist.json"
CLEAN_SAMPLE = FIXTURES / "clean_case" / "sample.txt"
CLEAN_WHITELIST = FIXTURES / "clean_case" / "whitelist.json"


PHASE_NOTES = {
    "red": "红相（红先证）：证明判据能红——反事实期望（clean 对脏样本 / hits 对干净样本）按预期被违反，且 cherry 原样文本命中非零。",
    "green": "绿相（改后门禁）：B1/B5 落地后调用，GREEN-REAL 必须 clean 通过。未落地前本相预期 FAIL——GREEN-REAL 的残留计数即 B1/B5 待清理清单的反向对照（红侧基线），不构成缺陷。",
}


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha256_file(path: Path):
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return "sha256:" + h.hexdigest()


def run_scan(args, timeout=STEP_TIMEOUT_SEC):
    cmd = [sys.executable, "-X", "utf8", str(SCAN)] + list(args)
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=(CREATE_NO_WINDOW if os.name == "nt" else 0),
    )
    return proc


def load_report(path: Path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def make_step(name, args, expected_exits, json_path, check=None):
    record = {
        "name": name,
        "args": args,
        "expected_exit": expected_exits,
        "json": json_path.relative_to(HERE).as_posix(),
        "pass": False,
        "exit_code": None,
        "duration_sec": None,
        "detail": None,
    }
    t0 = time.monotonic()

    def finish(ok, detail):
        record["pass"] = ok
        record["detail"] = detail
        record["duration_sec"] = round(time.monotonic() - t0, 3)
        return record

    try:
        proc = run_scan(list(args) + ["--json-out", str(json_path)])
    except subprocess.TimeoutExpired:
        return finish(False, {"reason": f"timeout>{STEP_TIMEOUT_SEC}s"})
    record["exit_code"] = proc.returncode
    report = load_report(json_path)
    if proc.returncode not in expected_exits:
        detail = {"reason": "unexpected exit", "stderr_tail": proc.stderr[-400:]}
        if report is not None and check is not None:
            _, check_detail = check(report)
            detail["check_detail"] = check_detail
        return finish(False, detail)
    if report is None:
        return finish(False, {"reason": "report json missing"})
    summary = report["summary"]
    if check is not None:
        ok, detail = check(report)
        detail["exit_code"] = proc.returncode
        return finish(ok, detail)
    return finish(True, {"exit_code": proc.returncode})


def check_red_real(report):
    s = report["summary"]
    by_total = {pid: slot["total"] for pid, slot in s["by_pattern"].items()}
    ok = (
        not s["aborted"]
        and s["files_scanned"] >= 100
        and s["unwhitelisted_hits"] >= 1
        and all(v >= 1 for v in by_total.values())
    )
    return ok, {
        "files_scanned": s["files_scanned"],
        "total_hits": s["total_hits"],
        "whitelisted_hits": s["whitelisted_hits"],
        "unwhitelisted_hits": s["unwhitelisted_hits"],
        "by_pattern_total": by_total,
    }


def check_cf_clean(report):
    s = report["summary"]
    ok = report["expectation"]["result"] == "hits" and s["unwhitelisted_hits"] == 2
    return ok, {
        "result": report["expectation"]["result"],
        "unwhitelisted_hits": s["unwhitelisted_hits"],
        "note": "mixed_case 上 --expect clean 按预期被违反",
    }


def check_cf_hits(report):
    s = report["summary"]
    ok = report["expectation"]["result"] == "clean" and s["unwhitelisted_hits"] == 0
    return ok, {
        "result": report["expectation"]["result"],
        "unwhitelisted_hits": s["unwhitelisted_hits"],
        "note": "clean_case 上 --expect hits 按预期被违反",
    }


def mixed_structure(report):
    actual = sorted(
        (h["file"], h["line"], h["pattern_id"], h["whitelisted"]) for h in report["hits"]
    )
    return actual


EXPECTED_MIXED = sorted(
    [
        ("sample.txt", 2, "name", False),
        ("sample.txt", 3, "name", True),
        ("sample.txt", 4, "domain", False),
    ]
)


def check_green_structure(report):
    s = report["summary"]
    actual = mixed_structure(report)
    ok = (
        s["total_hits"] == 3
        and s["whitelisted_hits"] == 1
        and s["unwhitelisted_hits"] == 2
        and actual == EXPECTED_MIXED
    )
    return ok, {
        "total_hits": s["total_hits"],
        "whitelisted_hits": s["whitelisted_hits"],
        "unwhitelisted_hits": s["unwhitelisted_hits"],
        "structure_match": actual == EXPECTED_MIXED,
        "actual": [list(x) for x in actual],
        "expected": [list(x) for x in EXPECTED_MIXED],
    }


def check_green_clean(report):
    s = report["summary"]
    ok = s["total_hits"] == 1 and s["whitelisted_hits"] == 1 and s["unwhitelisted_hits"] == 0
    return ok, {
        "total_hits": s["total_hits"],
        "whitelisted_hits": s["whitelisted_hits"],
        "unwhitelisted_hits": s["unwhitelisted_hits"],
    }


def check_green_real(report):
    s = report["summary"]
    ok = (
        not s["aborted"]
        and s["files_scanned"] >= 100
        and s["unwhitelisted_hits"] == 0
        and s["total_hits"] == s["whitelisted_hits"]
    )
    return ok, {
        "files_scanned": s["files_scanned"],
        "total_hits": s["total_hits"],
        "whitelisted_hits": s["whitelisted_hits"],
        "unwhitelisted_hits": s["unwhitelisted_hits"],
        "residual_by_pattern": {
            pid: slot["unwhitelisted"] for pid, slot in s["by_pattern"].items() if slot["unwhitelisted"]
        },
    }


def instrument_self_check(cherry_root: Path, phase: str):
    items = {
        "scan_script_exists": SCAN.exists(),
        "whitelist_exists": DEFAULT_WHITELIST.exists(),
        "mixed_sample_exists": MIXED_SAMPLE.exists(),
        "mixed_whitelist_exists": MIXED_WHITELIST.exists(),
        "clean_sample_exists": CLEAN_SAMPLE.exists(),
        "clean_whitelist_exists": CLEAN_WHITELIST.exists(),
        "cherry_root_exists": cherry_root.exists(),
        "phase": phase,
    }
    items["passed"] = all(v for k, v in items.items() if k != "phase")
    return items


def write_summary(phase, steps, self_check, hashes, cherry_root):
    overall = "UNJUDGEABLE" if not self_check["passed"] else ("PASS" if all(s["pass"] for s in steps) else "FAIL")
    summary = {
        "phase": phase,
        "phase_note": PHASE_NOTES[phase],
        "generated_at": now_iso(),
        "cherry_root": str(cherry_root),
        "instrument_self_check": self_check,
        "steps": steps,
        "overall": overall,
        "hashes": hashes,
    }
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / f"summary_{phase}.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    lines = [
        f"# f30 b5_copy 红先证两跑证据（phase={phase}）",
        "",
        f"- 生成时间：{summary['generated_at']}",
        f"- cherry 根：`{summary['cherry_root']}`",
        f"- 相位语义：{PHASE_NOTES[phase]}",
        f"- 器械自检：{'通过' if self_check['passed'] else '**不通过（当前不可判定）**'}",
        f"- 总判：**{overall}**",
        "",
        "## 步骤结果",
        "",
        "| 步骤 | 期望 exit | 实际 exit | 判 | 关键指标 |",
        "|---|---|---|---|---|",
    ]
    for s in steps:
        detail = s["detail"] or {}
        key = ", ".join(f"{k}={v}" for k, v in detail.items() if k != "note")[:180]
        lines.append(
            f"| {s['name']} | {s['expected_exit']} | {s['exit_code']} | "
            f"{'PASS' if s['pass'] else '**FAIL**'} | {key} |"
        )
    lines += ["", "## 证据文件哈希", ""]
    for name, digest in hashes.items():
        lines.append(f"- `{name}`：{digest}")
    lines += ["", "## 复算命令", "", "```powershell", f"python run_red_green.py --phase {phase}", "```", ""]
    (EVIDENCE / f"summary_{phase}.md").write_text("\n".join(lines), encoding="utf-8")
    return overall


def collect_hashes(cherry_root: Path):
    hashes = {}
    for name, path in [
        ("scan_brand.py", SCAN),
        ("brand_whitelist.json", DEFAULT_WHITELIST),
        ("fixtures/mixed_case/sample.txt", MIXED_SAMPLE),
        ("fixtures/mixed_case/whitelist.json", MIXED_WHITELIST),
        ("fixtures/clean_case/sample.txt", CLEAN_SAMPLE),
        ("fixtures/clean_case/whitelist.json", CLEAN_WHITELIST),
        ("run_red_green.py", Path(__file__)),
    ]:
        if path.exists():
            hashes[name] = sha256_file(path)
    return hashes


def parse_args(argv=None):
    ap = argparse.ArgumentParser(prog="run_red_green.py")
    ap.add_argument("--phase", default="red", choices=["red", "green"])
    ap.add_argument("--cherry-root", default=str(DEFAULT_CHERRY_ROOT))
    ap.add_argument("--surface", default="f30")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    cherry_root = Path(args.cherry_root).resolve()
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    self_check = instrument_self_check(cherry_root, args.phase)
    hashes = collect_hashes(cherry_root)

    if not self_check["passed"]:
        overall = write_summary(args.phase, [], self_check, hashes, cherry_root)
        print(f"[red-green] phase={args.phase} instrument self-check FAILED -> {overall}")
        return 2

    steps = []
    if args.phase == "red":
        steps.append(
            make_step(
                "RED-REAL(cherry 原样期望命中)",
                ["--root", str(cherry_root), "--surface", args.surface, "--expect", "hits"],
                [0],
                EVIDENCE / "red_real.json",
                check_red_real,
            )
        )
        steps.append(
            make_step(
                "RED-CF(mixed_case + expect clean 期望违反)",
                ["--root", str(MIXED_SAMPLE.parent), "--roots", MIXED_SAMPLE.name,
                 "--whitelist", str(MIXED_WHITELIST), "--expect", "clean"],
                [1],
                EVIDENCE / "red_cf_clean.json",
                check_cf_clean,
            )
        )
        steps.append(
            make_step(
                "RED-CF(clean_case + expect hits 期望违反)",
                ["--root", str(CLEAN_SAMPLE.parent), "--roots", CLEAN_SAMPLE.name,
                 "--whitelist", str(CLEAN_WHITELIST), "--expect", "hits"],
                [1],
                EVIDENCE / "red_cf_hits.json",
                check_cf_hits,
            )
        )
        steps.append(
            make_step(
                "GREEN-STRUCT(mixed_case 白名单过滤后结构精确断言)",
                ["--root", str(MIXED_SAMPLE.parent), "--roots", MIXED_SAMPLE.name,
                 "--whitelist", str(MIXED_WHITELIST), "--expect", "report"],
                [0],
                EVIDENCE / "green_mixed.json",
                check_green_structure,
            )
        )
        steps.append(
            make_step(
                "GREEN-CLEAN(clean_case + expect clean 期望通过)",
                ["--root", str(CLEAN_SAMPLE.parent), "--roots", CLEAN_SAMPLE.name,
                 "--whitelist", str(CLEAN_WHITELIST), "--expect", "clean"],
                [0],
                EVIDENCE / "green_clean.json",
                check_green_clean,
            )
        )
    else:
        steps.append(
            make_step(
                "GREEN-REAL(cherry 改后期望 clean)",
                ["--root", str(cherry_root), "--surface", args.surface, "--expect", "clean"],
                [0],
                EVIDENCE / "green_real.json",
                check_green_real,
            )
        )
        steps.append(
            make_step(
                "GREEN-STRUCT(mixed_case 白名单过滤后结构精确断言)",
                ["--root", str(MIXED_SAMPLE.parent), "--roots", MIXED_SAMPLE.name,
                 "--whitelist", str(MIXED_WHITELIST), "--expect", "report"],
                [0],
                EVIDENCE / "green_mixed.json",
                check_green_structure,
            )
        )
        steps.append(
            make_step(
                "GREEN-CLEAN(clean_case + expect clean 期望通过)",
                ["--root", str(CLEAN_SAMPLE.parent), "--roots", CLEAN_SAMPLE.name,
                 "--whitelist", str(CLEAN_WHITELIST), "--expect", "clean"],
                [0],
                EVIDENCE / "green_clean.json",
                check_green_clean,
            )
        )

    for s in steps:
        print(f"[red-green] {s['name']}: exit={s['exit_code']} expected={s['expected_exit']} -> "
              f"{'PASS' if s['pass'] else 'FAIL'}")
    overall = write_summary(args.phase, steps, self_check, hashes, cherry_root)
    print(f"[red-green] overall={overall} evidence={EVIDENCE}")
    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
