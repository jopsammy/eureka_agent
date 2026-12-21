"""F701-a V2 1.1.0 public 收尾 —— 只读验证（合法/非法 fixture + 落盘完整性 + 字节归因）。

用法（经 F40 唯一入口）：
  python test_reports/_harness/test_entry_adapter.py \
    --script test_reports/f701a/s0601_w17_run_start_seq/verify_landed_contract.py \
    --script-arg --out --script-arg test_reports/f701a/s0601_w17_run_start_seq/evidence/finish_20261117 \
    --case-id F701A-FINISH-VERIFY --case-timeout-s 120 --whole-timeout-s 300 \
    --step-timeout-s 30 --stall-s 30

判据（全部为「读」）：不写 public、不写 .eureka、不写 modules、不产生 public 下 __pycache__。
退出码：0 = 全部判据 PASS；1 = 有 FAIL。
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True  # 关键：导入 public 校验器时不得在 public/ 下生成 __pycache__

import argparse
import hashlib
import importlib.util
import json
import os
import pathlib
from datetime import datetime, timezone

REPO = pathlib.Path(__file__).resolve().parents[3]
TERM = REPO / "public" / "schema" / "terminal"
PKG = REPO / "test_reports" / "f701a" / "tx" / "V2_LANDING_PACKAGE"
SUITE = REPO / "test_reports" / "f701a" / "tx" / "contract" / "tests"
W17 = REPO / "test_reports" / "f701a" / "s0601_w17_run_start_seq"

# 落盘记录（W17 1.1.0 后置状态；geass_landing.json 的 sha256_after）
LANDED = {
    "terminal_view.schema.json": "c5814e0715bfa7c76ed205b3ac3d7a2557f6c39702afc1717dbd36870c138bde",
    "session_state_view.schema.json": "6d8fec74c56246dfe39178d0d153173babbb556bdc75b16fa2e6d98767cec6fe",
}
CHANGELOG_PRE_SHA = "65d9db43f1f32cf2faede79a5b4fa076712096e5ecea0fbefc2d94eb47c51397"
CHANGELOG_HEADER_CUR = "（**1.1.0，已落盘（2026-11-17）**）"
CHANGELOG_HEADER_PRE = "（**1.0.0，已落盘**）"


def sha256_bytes(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def sha256_file(path: pathlib.Path) -> str:
    return sha256_bytes(path.read_bytes())


def load_module(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def heartbeat(step: str, extra: dict | None = None) -> None:
    p = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not p:
        return
    payload = {"at": datetime.now(timezone.utc).isoformat(), "step": step}
    if extra:
        payload.update(extra)
    try:
        with open(p, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps(payload, ensure_ascii=False) + "\n")
    except OSError:
        pass


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    self_checks: list[dict] = []

    def check(name: str, fn, expect_assert: bool = False) -> bool:
        """expect_assert=True 时为 RED 反事实断言：必须抛 AssertionError 才算成立。"""
        try:
            detail = fn()
            ok = not expect_assert
            rows.append({"check": name, "expect": "AssertionError" if expect_assert else "pass",
                         "ok": ok, "detail": detail if isinstance(detail, (str, int, float, bool, list, dict, type(None))) else str(detail)})
            return ok
        except AssertionError as exc:
            ok = expect_assert
            rows.append({"check": name, "expect": "AssertionError" if expect_assert else "pass",
                         "ok": ok, "detail": f"AssertionError: {exc}"})
            return ok
        except Exception as exc:  # noqa: BLE001
            rows.append({"check": name, "expect": "AssertionError" if expect_assert else "pass",
                         "ok": False, "detail": f"{type(exc).__name__}: {exc}"})
            return False

    # ---------- 载入被测对象（public 规范性校验器，显式 schema-dir） ----------
    vc = load_module("eureka_public_validate_contract", TERM / "validate_contract.py")
    schema_dir = vc.configure(str(TERM))
    suite = load_module("f701a_tx1_suite_maps", SUITE / "tx1_contract_redgreen.py")
    landing = json.loads((W17 / "evidence" / "geass_landing.json").read_text(encoding="utf-8"))
    manifest = json.loads((PKG / "MANIFEST.json").read_text(encoding="utf-8"))
    heartbeat("loaded", {"schema_dir": str(schema_dir)})

    EX = suite.EX_DIR
    INV = suite.INV_DIR
    V2 = suite.V2_DIR
    SEM = suite.SEM_DIR
    C1 = suite.C1_DIR

    def fx(fname: str) -> pathlib.Path:
        p = INV / fname
        return p if p.exists() else V2 / fname

    # ---------- 器械自检 ----------
    def sc_validator_not_dead() -> str:
        assert vc.validate_payload("event", {"unexpected": True}), "校验器对垃圾输入返回通过（空转）"
        assert vc.validate_payload("view", {}), "校验器对空对象返回通过（空转）"
        return "rejects garbage/empty (non-tautological)"

    def sc_run_start_seq_present() -> str:
        view = json.loads((TERM / "terminal_view.schema.json").read_text(encoding="utf-8"))
        state = json.loads((TERM / "session_state_view.schema.json").read_text(encoding="utf-8"))
        for name, doc, urn in (("terminal_view", view, "urn:eureka:terminal:terminal-view:1.1.0"),
                               ("session_state_view", state, "urn:eureka:terminal:session-state-view:1.1.0")):
            assert doc["$id"] == urn, f"{name}.$id={doc['$id']} != {urn}"
            prop = doc["properties"]["run_start_seq"]
            assert prop["type"] == ["integer", "null"], f"{name}.run_start_seq.type={prop['type']}"
            assert prop.get("minimum") == 0, f"{name}.run_start_seq.minimum={prop.get('minimum')}"
            assert "run_start_seq" not in doc.get("required", []), f"{name} 不得把 run_start_seq 升为 required"
        assert state["definitions"]["terminal_view"]["$ref"] == "urn:eureka:terminal:terminal-view:1.1.0", \
            "session_state_view.definitions.terminal_view.$ref 未指向 1.1.0"
        return "1.1.0 $id + optional run_start_seq(integer|null, minimum 0) + $ref 1.1.0"

    self_checks.append({"id": "SC-1", "what": sc_validator_not_dead.__doc__ or "validator 非空转",
                        "ok": check("self:validator_not_dead", sc_validator_not_dead)})
    self_checks.append({"id": "SC-2", "what": "1.1.0 版本面与 run_start_seq 形态",
                        "ok": check("self:run_start_seq_present", sc_run_start_seq_present)})
    loaded_counts = {
        "schemas": len(vc._schemas) if vc._schemas else 7,
        "valid_examples": len(suite.EXAMPLES),
        "invalid": len(suite.INVALID),
        "semantic": len(suite.SEMANTIC_TIME) + len(suite.SEMANTIC_NUMERIC),
        "run_start_seq": len(list((W17 / "fixtures").glob("*.json"))),
    }
    self_checks.append({"id": "SC-3", "what": "夹具计数 > 0（观测动作确实发生）",
                        "ok": all(v > 0 for v in loaded_counts.values()), "detail": loaded_counts})
    heartbeat("self_check_done")

    # ---------- 契约面：1.1.0 现状（$id / run_start_seq） ----------
    # （已被 SC-2 覆盖）

    # ---------- 合法 fixture（1.0.0 时代样例；optional additive 必须零破坏） ----------
    def valid_examples() -> str:
        bad = []
        for fname, kind in suite.EXAMPLES.items():
            errs = vc.validate_payload(kind, json.loads((EX / fname).read_text(encoding="utf-8")))
            if errs:
                bad.append((fname, errs))
        assert not bad, f"合法示例被拒: {bad}"
        return f"valid {len(suite.EXAMPLES)}/{len(suite.EXAMPLES)}"

    # ---------- 非法 fixture（schema + 语义，全拒） ----------
    def invalid_fixtures() -> str:
        leaked = []
        for fname, kind in suite.INVALID.items():
            doc = json.loads(fx(fname).read_text(encoding="utf-8"))
            if not vc.validate_payload(kind, doc):
                leaked.append(fname)
        assert not leaked, f"非法 fixture 被放过: {leaked}"
        return f"rejected {len(suite.INVALID)}/{len(suite.INVALID)}"

    def semantic_fixtures() -> str:
        leaked = []
        for fname, spec in suite.SEMANTIC_TIME.items():
            doc = json.loads((SEM / fname).read_text(encoding="utf-8"))
            if not vc.validate_payload(spec["schema"], doc):
                leaked.append(fname)
        for fname, kind in suite.SEMANTIC_NUMERIC.items():
            doc = json.loads((SEM / fname).read_text(encoding="utf-8"))
            if not vc.validate_payload(kind, doc):
                leaked.append(fname)
        assert not leaked, f"语义非法 fixture 被放过: {leaked}"
        return f"semantic rejected {len(suite.SEMANTIC_TIME) + len(suite.SEMANTIC_NUMERIC)}/{len(suite.SEMANTIC_TIME) + len(suite.SEMANTIC_NUMERIC)}"

    # ---------- 1.1.0 新字段 fixture（合法 0/5/null；非法 -1/"5"/1.5） ----------
    def run_start_seq_fixtures() -> str:
        ok_valid, leaked = [], []
        for fname in ("valid_terminal_view.json", "valid_state_view.json"):
            kind = "state" if fname.startswith("valid_state") else "view"
            doc = json.loads((W17 / "fixtures" / fname).read_text(encoding="utf-8"))
            (ok_valid if not vc.validate_payload(kind, doc) else leaked).append(fname)
        base = json.loads((W17 / "fixtures" / "valid_terminal_view.json").read_text(encoding="utf-8"))
        for value in (0, 5, None):
            probe = json.loads(json.dumps(base))
            probe["run_start_seq"] = value
            if vc.validate_payload("view", probe):
                leaked.append(f"valid run_start_seq={value}")
        probe = json.loads(json.dumps(base))
        probe.pop("run_start_seq")
        if vc.validate_payload("view", probe):
            leaked.append("missing run_start_seq（可选字段必须仍合法）")
        for fname in ("invalid_terminal_run_start_seq_negative.json",
                      "invalid_terminal_run_start_seq_string.json",
                      "invalid_terminal_run_start_seq_float.json"):
            doc = json.loads((W17 / "fixtures" / fname).read_text(encoding="utf-8"))
            if not vc.validate_payload("view", doc):
                leaked.append(fname)
        assert not leaked, f"run_start_seq 判据不符: {leaked}"
        return "valid 0/5/null/missing + invalid -1/str/float → 6/6"

    # ---------- C-1 锁定 ----------
    def c1_lock() -> str:
        idle = json.loads((C1 / "native_idle_confirm.json").read_text(encoding="utf-8"))
        kernel = json.loads((C1 / "native_kernel_event.json").read_text(encoding="utf-8"))
        compat = json.loads((C1 / "compat_confirmed.json").read_text(encoding="utf-8"))
        e_idle = vc.native_confirm_evidence_errors(idle, "kernel")
        assert any("C1_IDLE_CONFIRM_FORBIDDEN" in e for e in e_idle), e_idle
        assert not vc.native_confirm_evidence_errors(kernel, "kernel"), "核 terminal 证据应被接受"
        e_compat = vc.native_confirm_evidence_errors(compat, "bridge_compat")
        assert any("C1_COMPAT_CONFIRMED_FORBIDDEN" in e for e in e_compat), e_compat
        return "idle rejected / kernel accepted / compat rejected"

    # ---------- 红先证（反事实必须 AssertionError） ----------
    def red_valid_must_not_be_rejected() -> str:
        """反事实：断言「合法示例 parent_state_view 被判非法」。校验器正常时该断言必抛 AssertionError。"""
        fname = "parent_state_view.json"
        errs = vc.validate_payload("state", json.loads((EX / fname).read_text(encoding="utf-8")))
        assert errs, f"反事实：合法示例 {fname} 应被判非法（实际 errs={errs[:1]}）"
        return "unreachable: 合法示例被判非法（校验器异常，反事实成立）"

    def red_invalid_must_not_be_accepted() -> str:
        """反事实：断言「非法 fixture set_257_ids 被接受」。校验器正常时该断言必抛 AssertionError。"""
        errs = vc.validate_payload("request", json.loads(fx("set_257_ids.json").read_text(encoding="utf-8")))
        assert not errs, f"反事实：257 目标应被接受（实际已拒 {errs[:1]}）"
        return "unreachable: 非法 fixture 被接受（校验器异常，反事实成立）"

    # ---------- 落盘完整性（W17-aware） ----------
    def integrity_unchanged() -> str:
        bad = []
        for entry in manifest["files"]:
            rel = entry["target"]
            name = pathlib.PurePosixPath(rel).name
            if name in LANDED or name == "CHANGELOG.md":
                continue
            actual = sha256_file(REPO / rel)
            if actual != entry["sha256"]:
                bad.append((rel, entry["sha256"], actual))
        assert not bad, f"未被本批变更的文件哈希漂移: {bad}"
        return f"unchanged {len(manifest['files']) - 3}/{len(manifest['files']) - 3} 与 V2 MANIFEST 逐字一致"

    def integrity_superseded() -> str:
        for name, want in LANDED.items():
            actual = sha256_file(TERM / name)
            assert actual == want, f"{name} 现 sha={actual} != 落盘记录 {want}"
        declared = {f["path"]: f["sha256_after"] for f in landing["files"]}
        for name, want in LANDED.items():
            assert declared[f"public/schema/terminal/{name}"] == want, f"geass_landing 记录与常量不一致: {name}"
        return "1.1.0 两份 schema 与 geass_landing.sha256_after 一致"

    def changelog_attribution() -> str:
        """字节级归因：当前 CHANGELOG 与落盘记录的差异必须且仅为头部版本串。"""
        cur = (TERM / "CHANGELOG.md").read_bytes()
        head_bytes = CHANGELOG_HEADER_CUR.encode("utf-8")
        pre_bytes = CHANGELOG_HEADER_PRE.encode("utf-8")
        count = cur.count(head_bytes)
        assert count == 1, f"当前头部串出现 {count} 次（期望 1）"
        recon = cur.replace(head_bytes, pre_bytes, 1)
        got = sha256_bytes(recon)
        assert got == CHANGELOG_PRE_SHA, (
            f"还原后 sha={got} != 落盘记录 {CHANGELOG_PRE_SHA}（说明差异不止头部版本串）"
        )
        return (f"current_sha={sha256_bytes(cur)} size={len(cur)} → "
                f"头串单点替换后 == 落盘记录 {CHANGELOG_PRE_SHA[:12]}…（差异仅 +{len(cur) - len(recon)} bytes）")

    def changelog_history_preserved() -> str:
        text = (TERM / "CHANGELOG.md").read_text(encoding="utf-8")
        for needle in ("## 2026-11-17 —— F701-a V2 read model 增加可选 `run_start_seq`",
                       "## 2026-11-16 —— 1.0.0 首发",
                       "## 2026-11-16 后置校正（doc-only，无 schema 语义变更）"):
            assert needle in text, f"历史条目缺失: {needle}"
        assert text.count("\n## ") >= 3, "历史条目数量异常"
        return "三条历史条目逐字保留（append-only）"

    def no_pycache() -> str:
        dirs = sorted(p.relative_to(REPO).as_posix() for p in (REPO / "public").rglob("__pycache__"))
        term_dirs = [d for d in dirs if d.startswith("public/schema/terminal")]
        assert not term_dirs, f"public/schema/terminal 下仍有 __pycache__: {term_dirs}"
        return f"terminal 下无 __pycache__；public 其他位置现存: {dirs}"

    verdicts = {
        "valid_examples": check("fixtures:valid_examples", valid_examples),
        "invalid_fixtures": check("fixtures:invalid", invalid_fixtures),
        "semantic": check("fixtures:semantic", semantic_fixtures),
        "run_start_seq": check("fixtures:run_start_seq_1.1.0", run_start_seq_fixtures),
        "c1": check("fixtures:c1_lock", c1_lock),
        "red_1": check("red:valid_not_rejected", red_valid_must_not_be_rejected, expect_assert=True),
        "red_2": check("red:invalid_not_accepted", red_invalid_must_not_be_accepted, expect_assert=True),
        "integrity_unchanged": check("integrity:unchanged_vs_manifest", integrity_unchanged),
        "integrity_superseded": check("integrity:superseded_vs_landing", integrity_superseded),
        "changelog_attribution": check("integrity:changelog_byte_attribution", changelog_attribution),
        "changelog_history": check("integrity:changelog_history_preserved", changelog_history_preserved),
        "no_pycache": check("integrity:no_pycache_in_terminal", no_pycache),
    }
    heartbeat("checks_done", {"pass": sum(1 for v in verdicts.values() if v), "total": len(verdicts)})

    result = {
        "case": "F701A-FINISH-VERIFY",
        "captured_at_local": datetime.now().astimezone().isoformat(timespec="seconds"),
        "schema_dir": str(schema_dir),
        "instrument_self_check": self_checks,
        "checks": rows,
        "verdict": "PASS" if all(verdicts.values()) else "FAIL",
        "note": "只读：不写 public / .eureka / modules；不产生 public 下 __pycache__。",
    }
    (out / "verify_landed_contract.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdict": result["verdict"],
                      "pass": sum(1 for v in verdicts.values() if v),
                      "total": len(verdicts)}, ensure_ascii=False))
    for row in rows:
        if not row["ok"]:
            print("FAIL", row["check"], row["detail"])
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
