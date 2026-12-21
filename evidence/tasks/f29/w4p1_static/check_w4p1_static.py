#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W4-P1 f29 静态复算器（通道 A；无 live / 无 dev / 无网络 / 无子进程 / 无 sleep）。

用途：对 f29 本波静态产物做可复算断言——
  * init 骨架 / 迁移契约 / 热加载两档证据的「存在性」只读核对（不宣称闭合）
  * WP7 `.eureka/config/load-list.json` 结构 + 保守不变式
  * WP9 `.eureka/config/naming-prompt.md` 限长 + 命名纪律机判（含红先证语料）

两跑制：`--mode green` 正向断言（应全过）；`--mode red` 反事实断言（每条都应抛
AssertionError，否则判据恒真）。红侧全部抛错才算红先证成立。

用法：
  python check_w4p1_static.py --mode green --json-out green.json
  python check_w4p1_static.py --mode red   --json-out red.json
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

BLACKLIST = {
    "未命名", "untitled", "new session", "新会话", "任务",
    "对话", "chat", "session", "subagent", "todo",
}


def find_root(explicit=None):
    if explicit:
        return Path(explicit).resolve()
    here = Path(__file__).resolve()
    for p in here.parents:
        if (p / ".eureka").is_dir() and (p / "AGENTS.md").is_file():
            return p
    return Path.cwd()


def validate_name(name):
    """命名纪律机判（与 naming-prompt.md 规则一一对应）。"""
    if not isinstance(name, str):
        return False
    s = name
    if s != s.strip():
        return False
    if "\n" in s or "\r" in s or "\t" in s:
        return False
    if any(ord(c) < 0x20 for c in s):
        return False
    n = len(s)
    if n < 4 or n > 48:
        return False
    if s.lower() in BLACKLIST:
        return False
    if re.fullmatch(r"[\W_]+", s):
        return False
    if not re.search(r"[\u4e00-\u9fffA-Za-z]", s):
        return False
    return True


class Checker:
    def __init__(self, root):
        self.root = root
        self.checks = []

    def check(self, cid, ok, detail=""):
        self.checks.append({"id": cid, "ok": bool(ok), "detail": detail})
        if not ok:
            raise AssertionError(f"{cid}: {detail}")

    # ---------- 只读存在性（不宣称闭合） ----------
    def init_and_contracts(self):
        eu = self.root / ".eureka"
        cfg = eu / "config"
        self.check("init.eureka_dir", eu.is_dir(), str(eu))
        for d in ("rules", "skills", "agents", "specs", "documents", "config"):
            self.check(f"init.catalog.{d}", (eu / d).is_dir(), str(eu / d))
        for f in ("settings.schema.json", "migration.schema.json", "opencode.eureka.json"):
            p = cfg / f
            self.check(f"init.config_file.{f}", p.is_file(), str(p))
        st = json.loads((cfg / "settings.schema.json").read_text(encoding="utf-8"))
        self.check("schema.settings.title", "settings" in st.get("title", "").lower(), st.get("title"))
        mi = json.loads((cfg / "migration.schema.json").read_text(encoding="utf-8"))
        ex = json.loads((cfg / "migration.example.json").read_text(encoding="utf-8"))
        try:
            import jsonschema
            jsonschema.validate(ex, mi)
            self.check("schema.migration.example_valid", True, "jsonschema validate ok")
        except ImportError:
            self.check("schema.migration.example_valid",
                       set(mi["required"]).issubset(ex.keys()), "manual required-key check (no jsonschema)")
        oe = json.loads((cfg / "opencode.eureka.json").read_text(encoding="utf-8"))
        self.check("init.opencode_skills_path",
                   oe.get("skills", {}).get("paths") == [".eureka/skills"],
                   json.dumps(oe.get("skills"), ensure_ascii=False))

    def hot_reload_artifacts(self):
        # 仅登记「产物存在」；FC6a/FC6b 的闭合判据已在 checklist，不在此重判。
        for name in ("test_reports/f29/w1/wp6_two_tier_green.json",
                     "test_reports/f29/w1/wp6_two_tier_red.json"):
            p = self.root / name
            self.check(f"hotreload.artifact.{Path(name).name}", p.is_file(), str(p))

    def naming_baseline(self):
        p = self.root / ".eureka" / "sessions.index.jsonl"
        self.check("naming.index_exists", p.is_file(), str(p))
        first = p.read_text(encoding="utf-8", errors="replace").splitlines()[0]
        rec = json.loads(first)
        self.check("naming.index_has_name_field", "name" in rec, first[:120])
        # 基线：现状恒「未命名」——只作 FC8 起点记录，不是闭合证据。
        self.check("naming.index_baseline_unnamed", rec.get("name") == "未命名",
                   repr(rec.get("name")))

    # ---------- WP7 load-list ----------
    def load_list(self):
        p = self.root / ".eureka" / "config" / "load-list.json"
        self.check("wp7.exists", p.is_file(), str(p))
        d = json.loads(p.read_text(encoding="utf-8"))
        self.check("wp7.schema_version", d.get("schema_version") == "1.0.0", str(d.get("schema_version")))
        self.check("wp7.mode_conservative", d.get("mode") == "conservative", str(d.get("mode")))
        act = d.get("activation", {})
        self.check("wp7.activation_switch",
                   act.get("switch") == ".eureka/config/settings.json#anchor_hotload",
                   str(act.get("switch")))
        self.check("wp7.activation_not_claimed",
                   act.get("current_state") == "not_activated",
                   str(act.get("current_state")))
        anchors = d.get("anchors")
        self.check("wp7.anchors_nonempty", isinstance(anchors, list) and len(anchors) >= 3,
                   f"count={len(anchors) if isinstance(anchors, list) else anchors}")
        req = ("path", "enabled", "tier", "load", "token_estimate", "risk", "rationale")
        for a in anchors:
            self.check(f"wp7.fieldset.{a.get('path')}", all(k in a for k in req), str(a.get("path")))
        enabled = [a for a in anchors if a["enabled"]]
        self.check("wp7.enabled_only_core",
                   all(a["tier"] == "core" for a in enabled),
                   json.dumps([a["path"] for a in enabled], ensure_ascii=False))
        self.check("wp7.no_high_risk_enabled",
                   all(a["risk"] != "high" for a in enabled),
                   json.dumps([a["path"] for a in enabled], ensure_ascii=False))
        self.check("wp7.current_note_enabled",
                   any(a["path"] == "current-note.md" and a["enabled"] for a in anchors),
                   "current-note.md must be enabled (conservative core)")
        self.check("wp7.agents_md_disabled",
                   any(a["path"] == "AGENTS.md" and not a["enabled"] for a in anchors),
                   "AGENTS.md already core-loaded -> disabled")
        est = d.get("estimate", {})
        recomputed = sum(a["token_estimate"] for a in enabled)
        self.check("wp7.enabled_tokens_recompute",
                   est.get("enabled_tokens") == recomputed,
                   f"declared={est.get('enabled_tokens')} recomputed={recomputed}")
        self.check("wp7.budget_respected",
                   recomputed <= int(est.get("budget_tokens", 0)),
                   f"{recomputed} <= {est.get('budget_tokens')}")

    # ---------- WP9 naming prompt ----------
    def naming_prompt(self):
        p = self.root / ".eureka" / "config" / "naming-prompt.md"
        self.check("wp9.exists", p.is_file(), str(p))
        text = p.read_text(encoding="utf-8")
        n = len(text)
        self.check("wp9.length_bounded", n <= 1500, f"chars={n} (limit 1500)")
        self.check("wp9.length_rule_present", bool(re.search(r"4\s*[–-]\s*40", text)), "missing 4–40 rule")
        self.check("wp9.blacklist_present", "未命名" in text and "untitled" in text, "missing blacklist")
        self.check("wp9.output_rule_present", "只输出会话名" in text, "missing output rule")
        good = ["f29: 校核 load-list", "修登录超时", "迁移 rules 到 eureka", "审查 f29 四锚"]
        bad = ["未命名", "untitled", "新会话", "任务", "", "a\nb", "f29:" + "x" * 60, "...."]
        for g in good:
            self.check(f"wp9.name_accept.{g[:12]}", validate_name(g), repr(g))
        for b in bad:
            self.check(f"wp9.name_reject.{b[:12]!r}", not validate_name(b), repr(b))


def run_green(root):
    c = Checker(root)
    c.init_and_contracts()
    c.hot_reload_artifacts()
    c.naming_baseline()
    c.load_list()
    c.naming_prompt()
    return c


def run_red(root):
    """反事实断言：每条都必须抛 AssertionError（判据非恒真）。"""
    c = Checker(root)
    d = json.loads((root / ".eureka" / "config" / "load-list.json").read_text(encoding="utf-8"))
    prompt = (root / ".eureka" / "config" / "naming-prompt.md").read_text(encoding="utf-8")
    oe = json.loads((root / ".eureka" / "config" / "opencode.eureka.json").read_text(encoding="utf-8"))

    counterfactuals = [
        ("red.agents_md_enabled", lambda: _assert(
            any(a["path"] == "AGENTS.md" and a["enabled"] for a in d["anchors"]),
            "AGENTS.md should be enabled")),
        ("red.zero_budget", lambda: _assert(
            d["estimate"]["enabled_tokens"] == 0, "enabled_tokens == 0")),
        ("red.name_unnamed_accepted", lambda: _assert(
            validate_name("未命名"), "未命名 accepted")),
        ("red.prompt_too_long", lambda: _assert(
            len(prompt) > 5000, f"prompt len > 5000 (actual {len(prompt)})")),
        ("red.mode_full", lambda: _assert(
            d["mode"] == "full", "mode == full")),
        ("red.opencode_wrong_path", lambda: _assert(
            oe.get("skills", {}).get("paths") == [".opencode/skills"], "paths == .opencode/skills")),
        ("red.high_risk_enabled", lambda: _assert(
            any(a["enabled"] and a["risk"] == "high" for a in d["anchors"]), "high-risk enabled")),
    ]
    results = []
    for cid, fn in counterfactuals:
        try:
            fn()
            results.append({"id": cid, "raised": False})
        except AssertionError as e:
            results.append({"id": cid, "raised": True, "detail": str(e)})
    not_raised = [r["id"] for r in results if not r["raised"]]
    return c, results, not_raised


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["green", "red"], default="green")
    ap.add_argument("--root", default=None)
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args(argv)

    root = find_root(args.root)
    summary = {"mode": args.mode, "root": str(root)}

    if args.mode == "green":
        c = Checker(root)
        rc = 0
        try:
            c.init_and_contracts()
            c.hot_reload_artifacts()
            c.naming_baseline()
            c.load_list()
            c.naming_prompt()
            summary.update({"verdict": "PASS", "total": len(c.checks),
                            "passed": sum(1 for x in c.checks if x["ok"])})
        except AssertionError as e:
            summary.update({"verdict": "FAIL", "reason": str(e),
                            "total": len(c.checks),
                            "passed": sum(1 for x in c.checks if x["ok"])})
            rc = 1
        summary["checks"] = c.checks
    else:
        c, results, not_raised = run_red(root)
        all_raised = not not_raised
        summary.update({"verdict": "PASS" if all_raised else "FAIL",
                        "counterfactuals": results,
                        "total": len(results),
                        "raised": len(results) - len(not_raised),
                        "not_raised": not_raised})
        rc = 0 if all_raised else 1

    text = json.dumps(summary, ensure_ascii=False, indent=1)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    print(text)
    return rc


if __name__ == "__main__":
    sys.exit(main())
