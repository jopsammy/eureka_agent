#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f29 WP8 静态复算器（通道 A；无 live / 无 dev / 无网络 / 无子进程 / 无 sleep）。

覆盖：
  * WP9 命名提示词限长 / 纪律规则存在性
  * WP7 load-list 与 settings.schema.json 的一致性（只读；不创建 settings.json）
  * 命名纪律机判（长度 4–40 / 硬上限 48 / 泛名黑名单 / 子会话格式 / 降级）
  * WP8 title 链静态契约（file:line 符号存在性；子会话不自动命名；task 描述标题；
    PATCH /session/:id；U0 title.update；索引 append-only / 不整表重建）
  * sessions.index.jsonl 基线（未命名计数 / parent_session_id 现状）

两跑制：`--mode green` 正向断言；`--mode red` 反事实断言（每条都必须抛
AssertionError，否则判据恒真）。

用法：
  python check_wp8_static.py --mode green --json-out green.json
  python check_wp8_static.py --mode red   --json-out red.json
"""

import argparse
import json
import re
import sys
from pathlib import Path

BLACKLIST = {
    "未命名", "untitled", "new session", "新会话", "任务",
    "对话", "chat", "session", "subagent", "todo",
}

SOFT_MAX = 40
HARD_CAP = 48


def find_root(explicit=None):
    if explicit:
        return Path(explicit).resolve()
    here = Path(__file__).resolve()
    for p in here.parents:
        if (p / ".eureka").is_dir() and (p / "AGENTS.md").is_file():
            return p
    return Path.cwd()


def validate_name(name):
    """主会话命名纪律。产品口径 4–40；48 为容差硬上限。"""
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
    if n < 4 or n > HARD_CAP:
        return False
    if n > SOFT_MAX:
        return False
    if s.lower() in BLACKLIST:
        return False
    if re.fullmatch(r"[\W_]+", s):
        return False
    if not re.search(r"[\u4e00-\u9fffA-Za-z]", s):
        return False
    return True


def validate_child_name(name, parent):
    """子会话格式：`父任务(≤12 字) + 冒号 + 本任务`；父任务须为子串前缀。"""
    if not isinstance(name, str) or not isinstance(parent, str):
        return False
    m = re.match(r"^(.{1,12}?)\s*[:：]\s*(.+)$", name)
    if not m:
        return False
    head, tail = m.group(1).strip(), m.group(2).strip()
    if head != parent.strip()[:12]:
        return False
    return validate_name(name) and len(tail) >= 1


def fallback_name(parent, seq):
    p = (parent or "会话").strip()[:12]
    return f"{p}: 子任务 {seq}"


class Checker:
    def __init__(self, root):
        self.root = root
        self.checks = []

    def check(self, cid, ok, detail=""):
        self.checks.append({"id": cid, "ok": bool(ok), "detail": detail})
        if not ok:
            raise AssertionError(f"{cid}: {detail}")

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    # ---------- 契约文件一致性 ----------
    def contracts(self):
        cfg = self.root / ".eureka" / "config"
        self.check("file.settings_schema", (cfg / "settings.schema.json").is_file(), str(cfg / "settings.schema.json"))
        self.check("file.load_list", (cfg / "load-list.json").is_file(), str(cfg / "load-list.json"))
        self.check("file.naming_prompt", (cfg / "naming-prompt.md").is_file(), str(cfg / "naming-prompt.md"))
        self.check("file.settings_json_absent", not (cfg / "settings.json").exists(),
                   "settings.json must stay absent (effective defaults off/compat)")

        schema = json.loads(self.read(".eureka/config/settings.schema.json"))
        props = schema["properties"]
        self.check("schema.required",
                   {"schema_version", "scope", "eureka", "migration", "mask", "anchor_hotload", "naming"}.issubset(
                       set(schema.get("required", []))),
                   json.dumps(schema.get("required"), ensure_ascii=False))
        naming = props["naming"]["properties"]
        self.check("schema.naming_prompt_ref_default",
                   naming["prompt_ref"]["default"] == "config/naming-prompt.md",
                   str(naming["prompt_ref"].get("default")))
        self.check("schema.naming_auto_default_true", naming["auto"]["default"] is True,
                   str(naming["auto"].get("default")))
        ah = props["anchor_hotload"]["properties"]
        self.check("schema.anchor_mode_default_off", ah["mode"]["default"] == "off",
                   str(ah["mode"].get("default")))
        self.check("schema.anchor_mode_enum",
                   set(ah["mode"]["enum"]) == {"off", "conservative", "full"},
                   json.dumps(ah["mode"].get("enum")))

        d = json.loads(self.read(".eureka/config/load-list.json"))
        self.check("load_list.schema_version", d.get("schema_version") == "1.0.0", str(d.get("schema_version")))
        self.check("load_list.mode_in_schema_enum", d.get("mode") in ah["mode"]["enum"], str(d.get("mode")))
        self.check("load_list.mode_conservative", d.get("mode") == "conservative", str(d.get("mode")))
        act = d.get("activation", {})
        self.check("load_list.activation_switch",
                   act.get("switch") == ".eureka/config/settings.json#anchor_hotload",
                   str(act.get("switch")))
        self.check("load_list.not_activated", act.get("current_state") == "not_activated",
                   str(act.get("current_state")))

        anchors = d["anchors"]
        enabled = [a for a in anchors if a.get("enabled")]
        self.check("load_list.enabled_only_core", all(a["tier"] == "core" for a in enabled),
                   json.dumps([a["path"] for a in enabled], ensure_ascii=False))
        self.check("load_list.no_high_risk", all(a.get("risk") != "high" for a in enabled),
                   json.dumps([a["path"] for a in enabled], ensure_ascii=False))
        self.check("load_list.current_note_enabled",
                   any(a["path"] == "current-note.md" and a["enabled"] for a in anchors), "missing current-note.md")
        self.check("load_list.agents_disabled",
                   any(a["path"] == "AGENTS.md" and not a["enabled"] for a in anchors), "AGENTS.md must be disabled")
        est = d.get("estimate", {})
        recomputed = sum(a["token_estimate"] for a in enabled)
        self.check("load_list.tokens_recompute", est.get("enabled_tokens") == recomputed,
                   f"declared={est.get('enabled_tokens')} recomputed={recomputed}")
        self.check("load_list.budget", recomputed <= int(est.get("budget_tokens", 0)),
                   f"{recomputed} <= {est.get('budget_tokens')}")

        ex = json.loads(self.read(".eureka/config/settings.example.json"))
        self.check("example.anchor_anchors_match_enabled",
                   list(ex["anchor_hotload"]["anchors"]) == [a["path"] for a in enabled],
                   json.dumps({"example": ex["anchor_hotload"]["anchors"],
                               "enabled": [a["path"] for a in enabled]}, ensure_ascii=False))
        self.check("example.naming_prompt_ref", ex["naming"]["prompt_ref"] == naming["prompt_ref"]["default"],
                   str(ex["naming"].get("prompt_ref")))

    # ---------- WP9 命名提示词 ----------
    def naming_prompt(self):
        text = self.read(".eureka/config/naming-prompt.md")
        n = len(text)
        self.check("wp9.length_bounded", n <= 1500, f"chars={n}")
        self.check("wp9.length_rule_present", bool(re.search(r"4\s*[–-]\s*40", text)), "missing 4–40")
        self.check("wp9.hard_cap_present", "48" in text, "missing hard cap 48")
        self.check("wp9.blacklist_present", "未命名" in text and "untitled" in text, "missing blacklist")
        self.check("wp9.child_format_present", "父任务" in text and "本任务" in text, "missing child format")
        self.check("wp9.degrade_present", "降级" in text and "不得阻塞" in text, "missing degradation rule")
        self.check("wp9.output_rule_present", "只输出会话名" in text, "missing output rule")

    # ---------- 命名机判语料 ----------
    def naming_corpus(self):
        good = ["f29: 校核 load-list", "修登录超时", "迁移 rules 到 eureka", "审查 f29 四锚"]
        bad = ["未命名", "untitled", "新会话", "任务", "", "a\nb", "f29:" + "x" * 60, "...."]
        for g in good:
            self.check(f"name.accept.{g[:12]}", validate_name(g), repr(g))
        for b in bad:
            self.check(f"name.reject.{b[:10]!r}", not validate_name(b), repr(b))
        self.check("name.child.accept", validate_child_name("f29: 校核 load-list", "f29"), "f29: ...")
        self.check("name.child.accept_truncated_parent",
                   validate_child_name("f29超长父任务名称: 子", "f29超长父任务名称"), "parent truncated to 12")
        self.check("name.child.reject_no_colon", not validate_child_name("校核 load-list", "f29"), "no colon")
        self.check("name.child.reject_parent_mismatch", not validate_child_name("other: 子任务", "f29"), "parent mismatch")
        self.check("name.fallback", validate_name(fallback_name("f29", 2)), fallback_name("f29", 2))

    # ---------- WP8 title 链静态契约 ----------
    def title_chain(self):
        kernel_prompt = self.read("opencode/packages/opencode/src/session/prompt.ts")
        self.check("kernel.ensure_title_present", "SessionPrompt.ensureTitle" in kernel_prompt, "ensureTitle")
        self.check("kernel.ensure_title_skips_child", "if (input.session.parentID) return" in kernel_prompt,
                   "child sessions must not be auto-titled by kernel")
        self.check("kernel.ensure_title_default_guard", "if (!Session.isDefaultTitle(input.session.title)) return" in kernel_prompt,
                   "only default titles are named")

        task_src = self.read("opencode/packages/opencode/src/tool/task.ts")
        self.check("task.title_from_description", "params.description +" in task_src, "task title from description")
        self.check("task.title_subagent_signature", "(@${next.name} subagent)" in task_src, "subagent signature")

        groups_session = self.read(
            "opencode/packages/opencode/src/server/routes/instance/httpapi/groups/session.ts")
        self.check("kernel.patch_session_title", "title: Schema.optional(Schema.String)" in groups_session,
                   "UpdatePayload.title")
        handlers_session = self.read(
            "opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts")
        self.check("kernel.set_title_on_update", "session.setTitle({ sessionID: ctx.params.sessionID" in handlers_session,
                   "PATCH -> setTitle")
        session_src = self.read("opencode/packages/opencode/src/session/session.ts")
        self.check("kernel.set_title_impl", 'const setTitle = Effect.fn("Session.setTitle")' in session_src,
                   "Session.setTitle")
        self.check("kernel.default_title_pattern", "export function isDefaultTitle" in session_src, "isDefaultTitle")

        bridge = self.read("modules/模块0_核适配层/u0_http_bridge.py")
        self.check("u0.title_route", "def _handle_session_title_update" in bridge, "U0 title handler")
        self.check("u0.title_capability_forward", "_forward_capability(\"title.update\"" in bridge,
                   "U0 forwards title.update")
        cap = self.read("modules/模块0_核适配层/u0_session_capability_bridge.py")
        self.check("u0.title_capability_route", '"title.update"' in cap and '"/session/{session_id}"' in cap,
                   "capability route")
        synth = self.read("modules/模块0_核适配层/u0_task_subagent_synthesizer.py")
        self.check("u0.task_signature", "subagent)" in synth and "_TASK_TITLE_SIGNATURE" in synth,
                   "task title signature recognizer")

        use_topic = self.read("cherry-studio-v1.9/src/renderer/src/hooks/useTopic.ts")
        self.check("cherry.auto_rename_topic", "export const autoRenameTopic" in use_topic, "chat topic rename")
        thunk = self.read("cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts")
        self.check("cherry.agent_session_rename", "export const renameAgentSessionIfNeeded" in thunk,
                   "agent session rename")
        self.check("cherry.agent_rename_probe_api_key", "apiServer?.apiKey" in thunk, "apiKey precondition")
        self.check("cherry.agent_rename_nonblocking", "catch (error)" in thunk and "return\n" in thunk,
                   "failure returns (non-blocking)")
        api = self.read("cherry-studio-v1.9/src/renderer/src/services/ApiService.ts")
        self.check("cherry.summary_prompt_setting", "getStoreSetting('topicNamingPrompt')" in api,
                   "summary prompt from store setting")
        ss = self.read("cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts")
        self.check("cherry.update_session_present", "async updateSession(" in ss, "SessionService.updateSession")
        self.check("cherry.index_append_on_workspace_move_only", "if (workspaceMoved) {" in ss,
                   "index append guarded by workspaceMoved")
        self.check("cherry.index_writer_count", ss.count("appendWorkspaceSessionIndex(") == 2,
                   f"appendWorkspaceSessionIndex call count={ss.count('appendWorkspaceSessionIndex(')}")
        idx = self.read("cherry-studio-v1.9/src/main/services/agents/services/workspaceSessionIndex.ts")
        self.check("cherry.index_append_only", "fs.appendFileSync" in idx, "append-only writer")
        self.check("cherry.index_no_full_rebuild", "writeFileSync" not in idx and "truncate" not in idx,
                   "no full rebuild")
        self.check("cherry.index_last_wins", "foldRowInto" in idx and "cache.set(row.id, row)" in idx, "last-wins fold")
        self.check("cherry.index_fail_tolerated", "append failed (projection drift tolerated" in idx,
                   "append failure tolerated")

    # ---------- sessions.index 基线 ----------
    def index_baseline(self):
        p = self.root / ".eureka" / "sessions.index.jsonl"
        self.check("index.exists", p.is_file(), str(p))
        rows = []
        malformed = 0
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                malformed += 1
        self.check("index.nonempty", len(rows) > 0, f"rows={len(rows)}")
        self.check("index.has_name_field", all("name" in r for r in rows), f"malformed={malformed}")
        unnamed = sum(1 for r in rows if r.get("name") == "未命名")
        self.check("index.baseline_unnamed_present", unnamed > 0, f"unnamed={unnamed}")
        self.check("index.baseline_parent_link_absent",
                   sum(1 for r in rows if r.get("parent_session_id")) == 0,
                   "baseline fact: no parent_session_id in index (G-WP8-3)")


def run_green(root):
    c = Checker(root)
    c.contracts()
    c.naming_prompt()
    c.naming_corpus()
    c.title_chain()
    c.index_baseline()
    return c


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def run_red(root):
    """反事实断言：每条都必须抛 AssertionError（判据非恒真）。"""
    c = Checker(root)
    d = json.loads((root / ".eureka" / "config" / "load-list.json").read_text(encoding="utf-8"))
    schema = json.loads((root / ".eureka" / "config" / "settings.schema.json").read_text(encoding="utf-8"))
    kernel_prompt = (root / "opencode/packages/opencode/src/session/prompt.ts").read_text(encoding="utf-8")
    ss = (root / "cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts").read_text(encoding="utf-8")
    bridge = (root / "modules/模块0_核适配层/u0_http_bridge.py").read_text(encoding="utf-8")
    idx = (root / "cherry-studio-v1.9/src/main/services/agents/services/workspaceSessionIndex.ts").read_text(encoding="utf-8")
    p = root / ".eureka" / "sessions.index.jsonl"
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

    counterfactuals = [
        ("red.name_unnamed_accepted", lambda: _assert(validate_name("未命名"), "未命名 accepted")),
        ("red.name_too_long_accepted", lambda: _assert(validate_name("x" * 60), "60-char accepted")),
        ("red.child_no_colon_accepted", lambda: _assert(validate_child_name("校核 load-list", "f29"), "no colon")),
        ("red.prompt_ref_wrong", lambda: _assert(
            schema["properties"]["naming"]["properties"]["prompt_ref"]["default"] != "config/naming-prompt.md",
            "prompt_ref default differs")),
        ("red.agents_enabled", lambda: _assert(
            any(a["path"] == "AGENTS.md" and a["enabled"] for a in d["anchors"]), "AGENTS.md enabled")),
        ("red.tokens_mismatch", lambda: _assert(
            d["estimate"]["enabled_tokens"] != sum(a["token_estimate"] for a in d["anchors"] if a["enabled"]),
            "declared tokens differ from recompute")),
        ("red.kernel_child_guard_missing", lambda: _assert(
            "if (input.session.parentID) return" not in kernel_prompt, "parentID guard missing")),
        ("red.index_append_unconditional", lambda: _assert(
            "if (workspaceMoved) {" not in ss, "index append not guarded")),
        ("red.u0_title_route_missing", lambda: _assert(
            "def _handle_session_title_update" not in bridge, "U0 title handler missing")),
        ("red.index_full_rebuild", lambda: _assert(
            "writeFileSync" in idx or "truncate" in idx, "index fully rebuilt")),
        ("red.index_parent_linked", lambda: _assert(
            sum(1 for r in rows if r.get("parent_session_id")) > 0, "parent linkage present")),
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
            c.contracts()
            c.naming_prompt()
            c.naming_corpus()
            c.title_chain()
            c.index_baseline()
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
