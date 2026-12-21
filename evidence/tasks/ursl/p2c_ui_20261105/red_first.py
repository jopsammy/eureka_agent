# -*- coding: utf-8 -*-
"""URSL P2c red-first runner (RED = counterfactual assertion, GREEN = positive).

Runs the browser-mode test twice:
  RED   = a temp copy with reversed expectations; must fail (AssertionError)
  GREEN = the real file; must pass

No product files are modified. The temp test/config are deleted before exit.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"
EVIDENCE = ROOT / "test_reports" / "ursl" / "p2c_ui_20261105"
TEST = EVIDENCE / "MessageMenubar.ursl.p2c.test.tsx"
RED_TEST = TEST.with_name("MessageMenubar.ursl.p2c.red.tmp.test.tsx")
BASE_CONFIG = EVIDENCE / "vitest.p2c.config.ts"
RED_CONFIG = EVIDENCE / "vitest.p2c.red.tmp.config.ts"

MUTATIONS = [
    ("expect(view?.outOfScope).toHaveLength(1)", "expect(view?.outOfScope).toHaveLength(0)"),
    (
        "expect(container.querySelector('[data-eureka-undo-out-of-scope=\"1\"]')).not.toBeNull()",
        "expect(container.querySelector('[data-eureka-undo-out-of-scope=\"1\"]')).toBeNull()",
    ),
    ("expect(result.ok).toBe(true)", "expect(result.ok).toBe(false)"),
    (
        "expect(url).toBe('http://127.0.0.1:23333/api/session/ses_ui/undo')",
        "expect(url).toBe('http://127.0.0.1:23333/api/session/ses_ui/recovery')",
    ),
    (
        "expect(body.scope).toEqual({ kind: 'turn', ref: null, paths: null })",
        "expect(body.scope).toEqual({ kind: 'action', ref: null, paths: null })",
    ),
    (
        "expect(url).toBe('http://127.0.0.1:23333/api/session/ses_ui/recovery')",
        "expect(url).toBe('http://127.0.0.1:23333/api/session/ses_ui/undo')",
    ),
]


def run_vitest(config: Path) -> tuple[int, str]:
    cmd = ["pnpm.cmd", "exec", "vitest", "run", "--config", str(config)]
    proc = subprocess.run(
        cmd,
        cwd=str(CHERRY),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=280,
    )
    return proc.returncode, (proc.stdout or "") + "\nERR\n" + (proc.stderr or "")


def write_red_config() -> None:
    source = BASE_CONFIG.read_text(encoding="utf-8")
    anchor = "`${evidenceRoot}/MessageMenubar.ursl.p2c.test.tsx`"
    source = source.replace(anchor, "'" + str(RED_TEST).replace("\\", "/") + "'")
    RED_CONFIG.write_text(source, encoding="utf-8")


def main() -> int:
    source = TEST.read_text(encoding="utf-8")
    mutated = source
    applied = []
    for old, new in MUTATIONS:
        if old in mutated:
            mutated = mutated.replace(old, new)
            applied.append({"old": old, "new": new})
    if not applied:
        print("RED mutation anchors missing", file=sys.stderr)
        return 2

    RED_TEST.write_text(mutated, encoding="utf-8")
    write_red_config()
    try:
        red_rc, red_out = run_vitest(RED_CONFIG)
        green_rc, green_out = run_vitest(BASE_CONFIG)
    finally:
        RED_TEST.unlink(missing_ok=True)
        RED_CONFIG.unlink(missing_ok=True)
        screenshot_dir = TEST.parent / "__screenshots__" / RED_TEST.name
        if screenshot_dir.exists():
            for child in sorted(screenshot_dir.glob("*"), reverse=True):
                child.unlink()
            screenshot_dir.rmdir()

    (EVIDENCE / "red_output.txt").write_text(red_out, encoding="utf-8")
    (EVIDENCE / "green.txt").write_text(green_out, encoding="utf-8")
    result = {
        "red": {
            "rc": red_rc,
            "expected": "non-zero (counterfactual assertions must fail)",
            "mutations": applied,
        },
        "green": {"rc": green_rc, "expected": "zero (positive assertions must pass)"},
        "red_first_ok": red_rc != 0 and green_rc == 0,
    }
    (EVIDENCE / "red_first.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["red_first_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
