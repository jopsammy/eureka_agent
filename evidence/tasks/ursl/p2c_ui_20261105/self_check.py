# -*- coding: utf-8 -*-
"""URSL P2c mechanical self-check (observation actually happened)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
EVIDENCE = ROOT / "test_reports" / "ursl" / "p2c_ui_20261105"
TEST = EVIDENCE / "MessageMenubar.ursl.p2c.test.tsx"
CHERRY_TEST = ROOT / "cherry-studio-v1.9/src/renderer/src/pages/home/Messages/__tests__/MessageMenubar.ursl.p2c.test.tsx"
PRODUCT = ROOT / "cherry-studio-v1.9/src/renderer/src/pages/home/Messages/MessageMenubar.tsx"
RED_TMP = TEST.with_name("MessageMenubar.ursl.p2c.red.tmp.test.tsx")
RED_CFG = EVIDENCE / "vitest.p2c.red.tmp.config.ts"
GREEN = EVIDENCE / "green.txt"
RED = EVIDENCE / "red_output.txt"
RED_FIRST = EVIDENCE / "red_first.json"


ANSI = re.compile(r"\x1b\[[0-9;]*m")


def strip_ansi(text: str) -> str:
    return ANSI.sub("", text)


def count(pattern: str, text: str, default: int = 0) -> int:
    match = re.search(pattern, strip_ansi(text))
    return int(match.group(1)) if match else default


def md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def main() -> int:
    green_text = GREEN.read_text(encoding="utf-8", errors="replace") if GREEN.exists() else ""
    red_text = RED.read_text(encoding="utf-8", errors="replace") if RED.exists() else ""
    source = PRODUCT.read_text(encoding="utf-8") if PRODUCT.exists() else ""
    red_first = json.loads(RED_FIRST.read_text(encoding="utf-8")) if RED_FIRST.exists() else {}

    anchors = {
        "menu": "data-eureka-undo=\"menu\"" in source,
        "scope": 'data-eureka-undo-scope' in source,
        "priority": 'data-eureka-undo-priority' in source,
        "receipt": 'data-eureka-undo-receipt="1"' in source,
        "out_of_scope": 'data-eureka-undo-out-of-scope="1"' in source,
        "residuals": 'data-eureka-undo-residuals="1"' in source,
        "redo": 'data-eureka-undo-redo="1"' in source,
        "recovery": 'data-eureka-recovery="1"' in source,
    }

    public_manifest = {
        str(path.relative_to(ROOT)): md5(path)
        for path in sorted((ROOT / "public" / "schema" / "undo").glob("*"))
        if path.is_file()
    }

    test_source = TEST.read_text(encoding="utf-8") if TEST.exists() else ""
    checks = {
        "test_file_exists": TEST.exists(),
        "cherry_copy_absent": not CHERRY_TEST.exists(),
        "collect_count_12": count(r"\((\d+) tests", green_text) == 12,
        "green_12_passed": count(r"Tests\s+(\d+) passed", green_text) == 12,
        "real_menu_behavior_test_present": "real MessageMenubar menu behavior" in test_source,
        "menu_fetch_path_assertions_present": "/api/session/ses_ui/undo" in test_source
        and "/api/session/ses_ui/recovery" in test_source,
        "modal_confirm_asserted": "Modal.confirm" in test_source or "ant-modal-confirm" in test_source,
        "red_has_failures": count(r"Tests\s+(\d+) failed", red_text) > 0,
        "red_first_ok": bool(red_first.get("red_first_ok")),
        "temp_test_cleaned": not RED_TMP.exists(),
        "temp_config_cleaned": not RED_CFG.exists(),
        "anchors_present": all(anchors.values()),
        "public_manifest_present": len(public_manifest) >= 10,
    }
    result = {
        "checks": checks,
        "anchors": anchors,
        "green_counts": {
            "tests": count(r"\((\d+) tests", green_text),
            "passed": count(r"Tests\s+(\d+) passed", green_text),
        },
        "red_counts": {
            "tests": count(r"\((\d+) tests", red_text),
            "failed": count(r"Tests\s+(\d+) failed", red_text),
        },
        "public_manifest": public_manifest,
        "pass": all(checks.values()),
    }
    (EVIDENCE / "self_check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
