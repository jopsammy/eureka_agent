import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
SPEC = ROOT / ".trae" / "specs" / "ursl-undo-semantics"
CONTRACT = SPEC / "contract"
PUBLIC_UNDO = ROOT / "public" / "schema" / "undo"
REPORTS = ROOT / "test_reports" / "ursl"
START = time.monotonic()
DEADLINE_S = 110.0


def guard():
    if time.monotonic() - START > DEADLINE_S:
        raise TimeoutError("static_inventory hard deadline exceeded")


def read_text(path):
    guard()
    return path.read_text(encoding="utf-8", errors="replace")


def count_lines(path):
    return len(read_text(path).splitlines())


def file_manifest(path):
    guard()
    if not path.exists():
        return {"exists": False, "files": [], "count": 0}
    files = sorted(p for p in path.iterdir() if p.is_file())
    return {
        "exists": True,
        "count": len(files),
        "files": [{"name": p.name, "bytes": p.stat().st_size} for p in files],
    }


def main():
    result = {"mode": "static-read-only", "executes_product_or_test_code": False}

    anchors = {}
    for name in ("spec.md", "topology.md", "tasks.md", "checklist.md", "note.md"):
        p = SPEC / name
        anchors[name] = {"exists": p.exists(), "lines": count_lines(p) if p.exists() else None}
    result["anchors"] = anchors

    schemas = sorted(CONTRACT.glob("*.schema.json"))
    fixtures = sorted((CONTRACT / "fixtures").glob("*.json")) if (CONTRACT / "fixtures").exists() else []
    result["contract"] = {
        "schema_count": len(schemas),
        "schema_names": [p.name for p in schemas],
        "fixture_count": len(fixtures),
        "valid_count": sum(1 for p in fixtures if ".valid" in p.name),
        "invalid_count": sum(1 for p in fixtures if ".invalid" in p.name),
    }

    validate_path = REPORTS / "p2b_20261105" / "validate_result.json"
    if validate_path.exists():
        v = json.loads(read_text(validate_path))
        result["contract"]["current_baseline"] = {
            "source": str(validate_path),
            "schema_meta_ok": v.get("schema_meta", {}).get("ok"),
            "positive_total": v.get("positive", {}).get("total"),
            "positive_passed": v.get("positive", {}).get("passed"),
            "negative_total": v.get("negative", {}).get("total"),
            "negative_passed": v.get("negative", {}).get("passed"),
            "red_harness_can_red": v.get("red_first", {}).get("harness_can_red"),
            "overall": v.get("overall"),
        }
    else:
        result["contract"]["current_baseline"] = {"source": str(validate_path), "exists": False}

    result["public_undo"] = file_manifest(PUBLIC_UNDO)
    changelog = PUBLIC_UNDO / "CHANGELOG.md"
    public_flags = {
        "changelog_exists": changelog.exists(),
        "changelog_mentions_20261105": False,
        "changelog_mentions_s0601": False,
        "sa_description_legacy_0_1": False,
    }
    if changelog.exists():
        text = read_text(changelog)
        public_flags["changelog_mentions_20261105"] = "2026-11-05" in text
        public_flags["changelog_mentions_s0601"] = "s0601" in text
    sa_schema = PUBLIC_UNDO / "recovery_receipt.schema.json"
    if sa_schema.exists():
        public_flags["sa_description_legacy_0_1"] = "0.0/1.0" in read_text(sa_schema)
    result["public_undo"]["flags"] = public_flags

    expected_dirs = [
        "p0_repair_20261104",
        "p2a_compiler_20261104",
        "p2b_20261105",
        "p2c_ui_20261105",
        "p3_2_dr_20261105",
        "p4_1_contracts_20261104",
        "w4_20261108",
        "gn004_fix_20261105",
        "gn004_fix2_20261105",
        "p1a-1",
        "p1a-2",
        "p1a-3",
        "p1a-4",
        "p1a-5",
        "p1b-1",
        "p1b-2",
        "p2a-2",
        "p2c-2",
        "p4.2",
        "p4.3",
        "p5.1",
        "p5.2",
        "p5.3",
    ]
    result["evidence_dirs"] = {name: (REPORTS / name).exists() for name in expected_dirs}

    f38_contract = ROOT / ".trae" / "specs" / "f38-cui-panguan-system" / "_contract.md"
    f38 = {"path": str(f38_contract), "exists": f38_contract.exists()}
    if f38_contract.exists():
        text = read_text(f38_contract)
        f38["cui_control_1_1_0_hits"] = len(re.findall(r"cui\.control/1\.1\.0|CONTROL_VERSION_1_1", text))
        f38["cui_control_1_0_0_hits"] = len(re.findall(r"cui\.control/1\.0\.0", text))
        f38["cui_undo_1_0_0_hits"] = len(re.findall(r"cui\.undo/1\.0\.0", text))
    result["f38_contract"] = f38

    constants = ROOT / "modules" / "模块14_崔判官系统" / "cui" / "constants.py"
    cflags = {"path": str(constants), "exists": constants.exists()}
    if constants.exists():
        text = read_text(constants)
        cflags["CONTROL_VERSION_1_1"] = "cui.control/1.1.0" in text
        cflags["UNDO_VERSION"] = "cui.undo/1.0.0" in text
    result["f38_constants"] = cflags

    bridge = ROOT / "modules" / "模块0_核适配层" / "u0_http_bridge.py"
    bflags = {"path": str(bridge), "exists": bridge.exists()}
    if bridge.exists():
        text = read_text(bridge)
        bflags["undo_route_hits"] = len(re.findall(r"/undo\b", text))
        bflags["recovery_route_hits"] = len(re.findall(r"/recovery\b", text))
    result["module0_bridge"] = bflags

    scripts = {
        "contract_validator": str(CONTRACT / "validate_contracts.py"),
        "w4_static_checks": str(REPORTS / "w4_20261108" / "w4_static_checks.py"),
        "gn004_verify_edits": str(REPORTS / "gn004_fix_20261105" / "verify_edits.py"),
        "p4_1_alignment_check": str(REPORTS / "p4_1_contracts_20261104" / "alignment_check.py"),
        "p3_2_self_check": str(REPORTS / "p3_2_dr_20261105" / "self_check.py"),
    }
    result["static_scripts"] = {k: {"path": v, "exists": Path(v).exists()} for k, v in scripts.items()}

    result["status_conflicts"] = [
        {
            "id": "C-PUBLIC",
            "anchors_say": "tasks.md P4.2=未开始; checklist/summary public 暴露=未触发; V-URSL-2 未批准",
            "observed": "public/schema/undo/ 存在 11 文件 (10 schema + CHANGELOG); CHANGELOG 自述 2026-11-05 人类批准全部 10 落位 + s0601 + Geass",
            "verdict": "当前不可判定; 不宣称 P4.2 闭合",
        },
        {
            "id": "C-V1",
            "anchors_say": "checklist §6.1 V-URSL-1=待呈递; 四锚顶部 H 项=待裁",
            "observed": "note.md S-D2b/W4 记录 V-URSL-1=已批准(2026-11-04), H-1~H-6=采用",
            "verdict": "当前不可判定; 需主线程/G2 归一",
        },
        {
            "id": "C-V3",
            "anchors_say": "tasks.md P4.3=未开始; P2b 台账=已实现 transport.py (C 混合)",
            "observed": "undo_semantics/transport.py 与 p2b 证据存在; V-URSL-3 已裁 C (2026-11-05); 无 test_reports/ursl/p4.3/ 证据目录",
            "verdict": "当前不可判定(P4.3 定案与证据包未归一)",
        },
        {
            "id": "C-P4.1-COUNT",
            "anchors_say": "P4.1 SUMMARY 曾写 36/65/66 fixtures",
            "observed": "contract/fixtures 实际 70 (valid 25 / invalid 45); 当前 validator 基线 positive 25 / negative 45",
            "verdict": "以磁盘实测 70 为准; 历史计数为快照",
        },
        {
            "id": "C-F38-1.1.0",
            "anchors_say": "spec §5.4/§6.2 要求 cui.control/1.1.0",
            "observed": "F38 _contract.md 0 处 1.1.0; cui/constants.py 有 CONTROL_VERSION_1_1",
            "verdict": "代码在盘、契约文档缺登记 (G-U-01/W4-O1)",
        },
    ]

    result["verdict"] = "STATIC_INVENTORY_ONLY"
    result["wall_actual_s"] = round(time.monotonic() - START, 3)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"error": type(exc).__name__, "message": str(exc)}, ensure_ascii=False))
        sys.exit(1)
