#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
f38 external oracle registry（W2-D3 接线叶）

职责：把 runner 中 `check: external` 的 `(case_id, assertion_id)` 解析为**可重入
callable**，并执行 evidence-contract 求值。仅标准库；不连生产会话 / 共享核 / 桥，
不 spawn 可见窗，不 kill，不跑 live。

接线契约（承 s_d1_package §3.2）：
  oracle(case, assertion, ctx) -> {
    "passed": bool, "detail": str, "evidence": object,
    "selfcheck": object,
    "red":   {"passed": bool, "detail": str},
    "green": {"passed": bool, "detail": str},
    // W2-D3 扩展：
    "status": "pass" | "fail" | "undecidable",
    "pair_ok": bool | None,
    "reason": str,
  }

判据：
  pair_ok = GREEN.passed and not RED.passed
  全 pass + pair_ok + 自检成立 -> status=pass
  断言失败 / red 恒真 -> status=fail
  缺 fixture / 未接线 / 自检不成立 / 超时 -> status=undecidable（reason 必带）

未接线一律 `UNDECIDABLE(external_not_wired)`，不得降级为 PASS/FAIL。
本模块只做 dispatch / 求值，不生产任何产品证据；证据必须由 future WP13 执行侧写入
`evidence_root/<case_id>/<assertion_id>.json`（或其 `result.json`）。

CLI：
  python registry.py --validate
  python registry.py --list [--json]
  python registry.py --summary [--json]
  python registry.py --check-runner <scenarios_dir>
  python registry.py --self-test
"""

import argparse
import importlib.util
import json
import os
import sys
import tempfile
import time

REGISTRY_VERSION = "1.0.0"

REQUIRED_ENTRY_FIELDS = (
    "case_id", "assertion_id", "phase", "kind", "oracle_ref",
    "red", "green", "selfcheck",
)


# ----------------------------------------------------------------- entries ----

def _entry(case_id, assertion_id, phase, kind, red, green, selfcheck):
    return {
        "case_id": case_id,
        "assertion_id": assertion_id,
        "phase": phase,
        "kind": kind,
        "oracle_ref": "oracle.%s" % assertion_id,
        "red": red,
        "green": green,
        "selfcheck": selfcheck,
    }


# O-1：A 八类本体 19 核心（W2-D2 §1.2；assertion_id 以 runner 实测为准）
_O1 = [
    ("A-CON-01", "A-CON-01-a5", "static", "version/error-code/namespace 等值+集合"),
    ("A-CON-02", "A-CON-02-a3", "process", "ref 幂等+capability 单次+healthz 版本"),
    ("A-PROP-01", "A-PROP-01-a2", "process", "r_upper(wrapped)>=r_upper(bare) 反例计数"),
    ("A-PROP-02", "A-PROP-02-a2", "tmpfs", "二次回滚 noop+状态不变"),
    ("A-PROP-03", "A-PROP-03-a2", "process", "三值序/keep 子集/SA 单调"),
    ("A-INT-01", "A-INT-01-a3", "tmpfs", "回滚波及面 applied==affected+邻域 MD5"),
    ("A-INT-02", "A-INT-02-a3", "process", "跨会话 checkpoint_ref 一致"),
    ("A-PERF-01", "A-PERF-01-a2", "benchmark", "O(Δ) 退化门+benchmark 自检"),
    ("A-PERF-02", "A-PERF-02-a2", "benchmark", "RTO/550k/GC 门+停手规则"),
    ("A-FI-01", "A-FI-01-a2", "tmpfs", "崩溃恢复停在已验证 seq"),
    ("A-FI-02", "A-FI-02-a2", "tmpfs", "半写/静默丢/盘满不冒充 complete"),
    ("A-FI-03", "A-FI-03-a2", "process", "权限/时钟/多写者/服务不可用不 fail-open"),
    ("A-CONC-01", "A-CONC-01-a2", "process", "多写者无静默覆写+锁/lease 计数"),
    ("A-CONC-02", "A-CONC-02-a2", "process", "并发 checkpoint/rollback/GC 一致"),
    ("A-SEC-01", "A-SEC-01-a7", "tmpfs", "traversal/盘符/UNC/ADS/symlink 逃逸被拒"),
    ("A-SEC-02", "A-SEC-02-a2", "process", "自报字段不参与安全判定/θ 拒绝/OID 位长"),
    ("A-SEC-03", "A-SEC-03-a5", "tmpfs", "恶意 YAML/命令注入不逃出 temp"),
    ("A-CAL-01", "A-CAL-01-a2", "benchmark", "泄漏=0/null AUROC/recode/A8′/bound"),
    ("A-CAL-02", "A-CAL-02-a2", "benchmark", "35 格 ECE/迁移差/DE corrected"),
]

# O-2：红队 29（H0 4 / H1 6 / H2 10 / H3 4 / NEW 5）
_O2 = []
for _cid in ["RT-H0-%02d" % i for i in range(1, 5)]:
    _O2.append((_cid, _cid + "-a2", "process", "H0 硬缺陷回归"))
for _cid in ["RT-H1-%02d" % i for i in range(1, 7)]:
    _O2.append((_cid, _cid + "-a2", "process", "H1 不可识别 abstain/区间"))
for _cid in ["RT-H2-%02d" % i for i in range(1, 11)]:
    _O2.append((_cid, _cid + "-a2", "process", "H2 假绿/常数策略/退化"))
for _cid in ["RT-H3-%02d" % i for i in range(1, 5)]:
    _O2.append((_cid, _cid + "-a2", "process", "H3 I/O 预算/median·p95/ARL0"))
for _cid in ["RT-NEW-%02d" % i for i in range(1, 5)]:
    _O2.append((_cid, _cid + "-a2", "process", "NEW 预测错误/跳变/watcher/路径"))
_O2.append(("RT-NEW-05", "RT-NEW-05-a4", "process", "NEW 自报+θ/路径逃逸+并发"))

# O-2b：扩展 6（RT-U-15..20；单独账，不计入 O-2 29）
_O2B = []
for _i in range(15, 21):
    _cid = "RT-U-%02d" % _i
    _O2B.append((_cid, _cid + "-a2", "process", "U 扩展红队"))

# O-3：B live 30（B-DES 15 / B-SCN 7 / B-U 8）
_O3 = []
for _i in range(1, 16):
    _cid = "B-DES-%02d" % _i
    _aid = _cid + ("-a4" if _i == 15 else "-a2")
    _O3.append((_cid, _aid, "live", "B-DES 破坏性注入"))
for _i in range(1, 8):
    _cid = "B-SCN-%02d" % _i
    _O3.append((_cid, _cid + "-a2", "live", "B-SCN 场景注入"))
for _i in range(1, 9):
    _cid = "B-U-%02d" % _i
    _O3.append((_cid, _cid + "-a3", "live", "B-U 统一底座注入"))


def _build_entries():
    entries = []
    for phase, rows in (("O-1", _O1), ("O-2", _O2), ("O-2b", _O2B), ("O-3", _O3)):
        for case_id, assertion_id, kind, desc in rows:
            entries.append(_entry(
                case_id=case_id,
                assertion_id=assertion_id,
                phase=phase,
                kind=kind,
                red="反事实断言必 AssertionError（见 W2-D2 §1.2/§1.3 RED 列）",
                green=desc,
                selfcheck="按观测类型：静态/进程/文件MD5/benchmark/注入/DOM",
            ))
    return entries


RAW_ENTRIES = _build_entries()


# -------------------------------------------------------------- registry ------

class RegistryError(Exception):
    pass


def _valid_selfcheck(sc):
    if not isinstance(sc, dict) or not sc:
        return False
    if sc.get("invalid") is True:
        return False
    if sc.get("observation_occurred") is False:
        return False
    return True


class Registry(object):
    """(case_id, assertion_id) -> callable 的静态注册表。"""

    def __init__(self, entries=None, evidence_root=None):
        self._entries = list(entries if entries is not None else RAW_ENTRIES)
        self.evidence_root = evidence_root
        self._index = {}
        self._build()

    def _build(self):
        for e in self._entries:
            missing = [f for f in REQUIRED_ENTRY_FIELDS if not e.get(f)]
            if missing:
                raise RegistryError("entry %s/%s missing fields: %s"
                                    % (e.get("case_id"), e.get("assertion_id"), ",".join(missing)))
            key = (e["case_id"], e["assertion_id"])
            if key in self._index:
                raise RegistryError("duplicate oracle id: %s/%s" % key)
            self._index[key] = e

    def entries(self):
        return list(self._entries)

    def resolve(self, case_id, assertion_id):
        return self._index.get((case_id, assertion_id))

    def __len__(self):
        return len(self._entries)

    def phases(self):
        out = {}
        for e in self._entries:
            out[e["phase"]] = out.get(e["phase"], 0) + 1
        return out

    def _fixture_candidates(self, case_id, assertion_id):
        root = self.evidence_root
        if not root:
            return []
        return [
            os.path.join(root, case_id, assertion_id + ".json"),
            os.path.join(root, case_id, "result.json"),
        ]

    def fixture_ready(self, entry):
        for p in self._fixture_candidates(entry["case_id"], entry["assertion_id"]):
            if os.path.isfile(p):
                return True, p
        return False, ""

    def evaluate(self, case, assertion, ctx=None):
        """执行单个 external oracle。返回 oracle 结果契约（含 status/reason）。"""
        ctx = ctx or {}
        case_id = (case or {}).get("case_id")
        assertion_id = (assertion or {}).get("id")
        entry = self.resolve(case_id, assertion_id)

        base = {
            "case_id": case_id,
            "assertion_id": assertion_id,
            "oracle_ref": (entry or {}).get("oracle_ref"),
            "phase": (entry or {}).get("phase"),
            "kind": (entry or {}).get("kind"),
            "passed": None,
            "pair_ok": None,
            "evidence": {},
            "selfcheck": {},
            "red": {"passed": None, "detail": ""},
            "green": {"passed": None, "detail": ""},
        }

        if entry is None:
            base.update(status="undecidable", reason="external_not_wired:no_registry_entry")
            return base

        deadline_at = ctx.get("deadline_at")
        if deadline_at is not None and time.monotonic() > deadline_at:
            base.update(status="undecidable", reason="oracle_timeout:deadline_before_start")
            return base

        if entry["kind"] == "live" and not ctx.get("live"):
            # 本叶不接 live 注入执行器；即使有旧 evidence 也不得冒充 live 通过。
            base.update(status="undecidable",
                        reason="live_injection_executor_not_wired",
                        selfcheck={"live_executor": False})
            return base

        ready, path = self.fixture_ready(entry)
        if not ready:
            base.update(status="undecidable",
                        reason="external_not_wired:missing_fixture",
                        evidence={"expected": self._fixture_candidates(case_id, assertion_id)})
            return base

        try:
            with open(path, "r", encoding="utf-8") as fh:
                obj = json.load(fh)
        except Exception as exc:  # noqa: BLE001
            base.update(status="undecidable",
                        reason="evidence_unparseable:%s:%s" % (exc.__class__.__name__, exc),
                        evidence={"path": path})
            return base

        if not isinstance(obj, dict):
            base.update(status="undecidable", reason="evidence_not_object", evidence={"path": path})
            return base

        if obj.get("case_id") not in (None, case_id):
            base.update(status="undecidable", reason="evidence_case_mismatch", evidence={"path": path})
            return base
        if obj.get("assertion_id") not in (None, assertion_id):
            base.update(status="undecidable", reason="evidence_assertion_mismatch", evidence={"path": path})
            return base

        red = obj.get("red") or {"passed": obj.get("red_passed")}
        green = obj.get("green") or {"passed": obj.get("passed")}
        green_passed = bool(green.get("passed"))
        red_passed = bool(red.get("passed"))
        pair_ok = bool(green_passed and not red_passed)
        selfcheck = obj.get("selfcheck")
        detail = obj.get("detail") or ""

        base.update({
            "evidence": {"path": path},
            "selfcheck": selfcheck if isinstance(selfcheck, dict) else {},
            "red": {"passed": red_passed, "detail": red.get("detail", "")},
            "green": {"passed": green_passed, "detail": green.get("detail", "")},
            "passed": bool(green_passed and pair_ok),
            "pair_ok": pair_ok,
        })

        if not _valid_selfcheck(selfcheck):
            base.update(status="undecidable", reason="selfcheck_failed")
            return base
        if not green_passed:
            base.update(status="fail", reason="external_failed")
            return base
        if red_passed:
            base.update(status="fail", reason="red_not_falsified")
            return base
        base.update(status="pass", reason="all_external_pass", detail=detail)
        return base

    def validate(self):
        problems = []
        seen = set()
        for e in self._entries:
            key = (e["case_id"], e["assertion_id"])
            if key in seen:
                problems.append("duplicate:%s/%s" % key)
            seen.add(key)
        for phase in ("O-1", "O-2", "O-2b", "O-3"):
            if not any(e["phase"] == phase for e in self._entries):
                problems.append("empty_phase:%s" % phase)
        return {"ok": not problems, "problems": problems,
                "total": len(self._entries), "phases": self.phases()}

    def summary(self):
        by_phase = self.phases()
        by_kind = {}
        fixture_ready = 0
        fixture_ready_ids = []
        for e in self._entries:
            by_kind[e["kind"]] = by_kind.get(e["kind"], 0) + 1
            ready, _ = self.fixture_ready(e)
            if ready:
                fixture_ready += 1
                fixture_ready_ids.append("%s/%s" % (e["case_id"], e["assertion_id"]))
        return {
            "registry_version": REGISTRY_VERSION,
            "registered_total": len(self._entries),
            "by_phase": by_phase,
            "by_kind": by_kind,
            "structural_wired": len(self._entries),
            "fixture_ready": fixture_ready,
            "fixture_ready_ids": fixture_ready_ids,
            "evidence_root": self.evidence_root,
            "runtime_default": ("UNDECIDABLE(external_not_wired)"
                                if fixture_ready == 0 else
                                "per-case fixture present"),
        }


# ---------------------------------------------------------------- loader ------

def load_registry(evidence_root=None):
    return Registry(evidence_root=evidence_root)


def load_registry_from_path(path, evidence_root=None):
    """供 runner 用：从文件路径加载 registry 模块并建 Registry。"""
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        raise RegistryError("registry_not_found:%s" % path)
    spec = importlib.util.spec_from_file_location("f38_oracle_registry", path)
    if spec is None or spec.loader is None:
        raise RegistryError("registry_spec_invalid:%s" % path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    factory = getattr(mod, "load_registry", None)
    if factory is None:
        raise RegistryError("registry_missing_load_registry")
    return factory(evidence_root=evidence_root)


# ------------------------------------------------------------- static check ---

def check_runner(registry, scenarios_dir):
    """静态对齐：runner 外部断言 vs registry（不执行任何 case）。"""
    runner_path = os.path.join(scenarios_dir, "runner.py")
    if not os.path.isfile(runner_path):
        return {"ok": False, "problem": "runner_not_found:%s" % runner_path}
    spec = importlib.util.spec_from_file_location("f38_runner_for_check", runner_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cases, errors = mod.load_cases(scenarios_dir)
    ext = []
    for case in cases:
        for a in case.get("assertions") or []:
            if a.get("check") == "external":
                ext.append((case.get("case_id"), a.get("id")))
    reg_keys = set((e["case_id"], e["assertion_id"]) for e in registry.entries())
    ext_set = set(ext)
    missing_from_registry = sorted(ext_set - reg_keys)
    missing_from_runner = sorted(reg_keys - ext_set)
    return {
        "ok": not errors and not missing_from_runner,
        "cases_total": len(cases),
        "load_errors": errors,
        "runner_external_total": len(ext),
        "registry_total": len(registry.entries()),
        "registered_in_runner": len(ext_set & reg_keys),
        "unregistered_out_of_scope": len(missing_from_registry),
        "unregistered_ids": ["%s/%s" % k for k in missing_from_registry],
        "missing_from_runner": ["%s/%s" % k for k in missing_from_runner],
    }


# --------------------------------------------------------------- self-test ----

def _selftest():
    """器械自检：验证 evaluator 的红/绿/pair_ok/未接线/自检失败分支（非产品）。"""
    tmp = tempfile.mkdtemp(prefix="f38-oracle-selftest-")
    checks = []

    def write(case_id, assertion_id, obj):
        d = os.path.join(tmp, case_id)
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, assertion_id + ".json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=False)
        return p

    reg = Registry(evidence_root=tmp)
    case = {"case_id": "A-CON-01"}
    assertion = {"id": "A-CON-01-a5", "check": "external"}

    # S1 缺 fixture -> undecidable external_not_wired
    r = reg.evaluate(case, assertion, {"evidence_dir": tmp})
    checks.append(("S1_missing_fixture", r["status"] == "undecidable"
                   and r["reason"].startswith("external_not_wired")))

    # S2 green pass + red not passed -> pass + pair_ok
    write("A-CON-01", "A-CON-01-a5", {
        "case_id": "A-CON-01", "assertion_id": "A-CON-01-a5",
        "passed": True, "selfcheck": {"observation_occurred": True, "witness": "grep"},
        "red": {"passed": False}, "green": {"passed": True},
    })
    reg2 = Registry(evidence_root=tmp)
    r = reg2.evaluate(case, assertion, {"evidence_dir": tmp})
    checks.append(("S2_pair_ok_pass", r["status"] == "pass" and r["pair_ok"] is True))

    # S3 green fail -> fail
    write("A-CON-01", "A-CON-01-a5", {
        "case_id": "A-CON-01", "assertion_id": "A-CON-01-a5",
        "passed": False, "selfcheck": {"observation_occurred": True},
        "red": {"passed": False}, "green": {"passed": False},
    })
    r = Registry(evidence_root=tmp).evaluate(case, assertion, {"evidence_dir": tmp})
    checks.append(("S3_green_fail", r["status"] == "fail"))

    # S4 red 恒真 -> fail（pair_ok false）
    write("A-CON-01", "A-CON-01-a5", {
        "case_id": "A-CON-01", "assertion_id": "A-CON-01-a5",
        "passed": True, "selfcheck": {"observation_occurred": True},
        "red": {"passed": True}, "green": {"passed": True},
    })
    r = Registry(evidence_root=tmp).evaluate(case, assertion, {"evidence_dir": tmp})
    checks.append(("S4_red_not_falsified", r["status"] == "fail" and r["pair_ok"] is False))

    # S5 自检不成立 -> undecidable
    write("A-CON-01", "A-CON-01-a5", {
        "case_id": "A-CON-01", "assertion_id": "A-CON-01-a5",
        "passed": True, "selfcheck": {"observation_occurred": False},
        "red": {"passed": False}, "green": {"passed": True},
    })
    r = Registry(evidence_root=tmp).evaluate(case, assertion, {"evidence_dir": tmp})
    checks.append(("S5_selfcheck_failed", r["status"] == "undecidable"
                   and r["reason"] == "selfcheck_failed"))

    # S6 live kind 无 live -> undecidable live executor
    lcase = {"case_id": "B-DES-01"}
    lassert = {"id": "B-DES-01-a2", "check": "external"}
    r = Registry(evidence_root=tmp).evaluate(lcase, lassert, {"live": False})
    checks.append(("S6_live_not_wired", r["status"] == "undecidable"
                   and r["reason"] == "live_injection_executor_not_wired"))

    # S7 registry 校验 + 重复拒绝
    checks.append(("S7_validate_ok", reg.validate()["ok"] is True))
    try:
        Registry(entries=RAW_ENTRIES + [RAW_ENTRIES[0]])
        dup = False
    except RegistryError:
        dup = True
    checks.append(("S7b_duplicate_rejected", dup))

    # S8 timeout -> undecidable
    r = Registry(evidence_root=tmp).evaluate(case, assertion,
                                             {"deadline_at": time.monotonic() - 1})
    checks.append(("S8_timeout", r["status"] == "undecidable"
                   and r["reason"].startswith("oracle_timeout")))

    failed = [n for n, ok in checks if not ok]
    out = {
        "selftest_total": len(checks),
        "selftest_pass": len(checks) - len(failed),
        "selftest_failed": failed,
        "ok": not failed,
        "temp_root": tmp,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if not failed else 1


# ------------------------------------------------------------------ cli -------

def _default_evidence_root():
    here = os.path.dirname(os.path.abspath(__file__))
    # scenarios/oracles -> scenarios -> f38-cui-panguan-system -> specs -> .trae -> eureka_agent
    project_root = os.path.abspath(os.path.join(here, "..", "..", "..", "..", ".."))
    return os.path.join(project_root, "modules", "模块14_崔判官系统", "evidence", "oracle")


def _registry_from_args(args):
    return load_registry(evidence_root=args.evidence_root)


def main(argv=None):
    parser = argparse.ArgumentParser(description="f38 external oracle registry (stdlib only)")
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--check-runner", default=None, metavar="SCENARIOS_DIR")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--evidence-root", default=None)
    args = parser.parse_args(argv)

    if args.self_test:
        return _selftest()

    if args.validate:
        reg = load_registry(evidence_root=args.evidence_root)
        out = reg.validate()
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if out["ok"] else 1

    if args.summary:
        root = args.evidence_root if args.evidence_root is not None else _default_evidence_root()
        reg = load_registry(evidence_root=root)
        print(json.dumps(reg.summary(), ensure_ascii=False, indent=2))
        return 0

    if args.check_runner:
        root = args.evidence_root if args.evidence_root is not None else _default_evidence_root()
        reg = load_registry(evidence_root=root)
        out = check_runner(reg, os.path.abspath(args.check_runner))
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if out.get("ok") else 1

    if args.list:
        reg = load_registry(evidence_root=args.evidence_root)
        rows = reg.entries()
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        else:
            for e in rows:
                print("%-8s %-11s %-14s %-14s %s" % (
                    e["phase"], e["case_id"], e["assertion_id"], e["kind"], e["oracle_ref"]))
        return 0

    # default: summary
    root = args.evidence_root if args.evidence_root is not None else _default_evidence_root()
    reg = load_registry(evidence_root=root)
    print(json.dumps(reg.summary(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
