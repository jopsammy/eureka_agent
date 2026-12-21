#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F04-REUSE 静态复算器（通道 A；无 live / 无 dev / 无网络 / 无子进程 / 无 sleep）。

目的：回答「cherry 与 opencode 本身是否已有自动会话命名 / 命名模型路由，能否复用」。
只做静态事实断言（源码符号 / 文件存在性 / 索引基线），不启动任何进程。

覆盖：
  * opencode 核：根会话自动 title（ensureTitle / title agent / title.txt）、子会话早退、
    task 子会话标题、任意会话 PATCH 改名、默认标题前缀。
  * cherry：chat topic 自动命名（autoRenameTopic）、agent session 自动命名
    （renameAgentSessionIfNeeded）、共用 fetchMessagesSummary + getQuickModel 路由、
    enableTopicNaming 默认 true、topicNamingPrompt 默认空（WP9 文件未接线）。
  * 索引：sessions.index.jsonl 是投影（append-only，last-wins），rename 不追加、
    registerChildSession 不追加、基线 parent_session_id 全空。

两跑制：`--mode green` 正向断言；`--mode red` 反事实断言（每条都必须抛
AssertionError，否则判据恒真）。

用法：
  python check_f04_reuse.py --mode green --json-out green.json
  python check_f04_reuse.py --mode red   --json-out red.json
"""

import argparse
import json
import re
import sys
from pathlib import Path

CHERRY = "cherry-studio-v1.9/src"
KERNEL = "opencode/packages/opencode/src"


def find_root(explicit=None):
    if explicit:
        return Path(explicit).resolve()
    here = Path(__file__).resolve()
    for p in here.parents:
        if (p / ".eureka").is_dir() and (p / "AGENTS.md").is_file():
            return p
    return Path.cwd()


def read(root, rel):
    p = root / rel
    if not p.is_file():
        return ""
    return p.read_text(encoding="utf-8", errors="replace")


def register_child_body(svc):
    m = re.search(r"async registerChildSession\([\s\S]*?(?=\n  async |\n  /\*\*|\Z)", svc)
    return m.group(0) if m else ""


class Checker:
    def __init__(self, root):
        self.root = root
        self.checks = []

    def check(self, cid, cond, detail=""):
        self.checks.append({"id": cid, "ok": bool(cond), "detail": detail})
        if not cond:
            raise AssertionError(f"{cid}: {detail}")

    # ---- kernel ----
    def kernel(self):
        prompt = read(self.root, f"{KERNEL}/session/prompt.ts")
        agent = read(self.root, f"{KERNEL}/agent/agent.ts")
        task = read(self.root, f"{KERNEL}/tool/task.ts")
        sess = read(self.root, f"{KERNEL}/session/session.ts")
        handler = read(
            self.root,
            f"{KERNEL}/server/routes/instance/httpapi/handlers/session.ts",
        )
        title_txt = read(self.root, f"{KERNEL}/agent/prompt/title.txt")

        self.check(
            "kernel.root_autoname",
            all(
                k in prompt
                for k in (
                    "ensureTitle",
                    'agents.get("title")',
                    "Session.isDefaultTitle",
                    "setTitle",
                )
            ),
            "prompt.ts ensureTitle + title agent + default-title guard + setTitle",
        )
        self.check(
            "kernel.child_early_return",
            "if (input.session.parentID) return" in prompt,
            "sub-session is NOT auto-titled by kernel (parentID early return)",
        )
        self.check(
            "kernel.root_naming_model_routing",
            "provider.getSmallModel" in prompt and "ag.model" in prompt,
            "title model = agent.model else getSmallModel(provider) (existing routing)",
        )
        self.check(
            "kernel.title_agent_native",
            'name: "title"' in agent and "PROMPT_TITLE" in agent and "native: true" in agent,
            "native hidden title agent defined",
        )
        self.check(
            "kernel.title_prompt_present",
            "title generator" in title_txt.lower(),
            "agent/prompt/title.txt is a title generator prompt",
        )
        self.check(
            "kernel.task_child_title",
            "params.description +" in task and "subagent)" in task,
            "task child title = description + (@agent subagent)",
        )
        self.check(
            "kernel.rename_endpoint",
            "payload.title !== undefined" in handler and "setTitle" in handler,
            "PATCH /session/:id accepts title -> setTitle",
        )
        self.check(
            "kernel.default_title_prefixes",
            'parentTitlePrefix = "New session - "' in sess
            and 'childTitlePrefix = "Child session - "' in sess,
            "default root/child title prefixes exist",
        )

    # ---- cherry naming chain ----
    def cherry_naming(self):
        use_topic = read(self.root, f"{CHERRY}/renderer/src/hooks/useTopic.ts")
        base_cb = read(
            self.root,
            f"{CHERRY}/renderer/src/services/messageStreaming/callbacks/baseCallbacks.ts",
        )
        thunk = read(self.root, f"{CHERRY}/renderer/src/store/thunk/messageThunk.ts")
        api = read(self.root, f"{CHERRY}/renderer/src/services/ApiService.ts")
        assistant_svc = read(self.root, f"{CHERRY}/renderer/src/services/AssistantService.ts")
        settings = read(self.root, f"{CHERRY}/renderer/src/store/settings.ts")
        create_default = read(
            self.root, f"{CHERRY}/renderer/src/hooks/agents/useCreateDefaultSession.ts"
        )

        self.check(
            "cherry.topic_autoname",
            all(k in use_topic for k in ("autoRenameTopic", "enableTopicNaming", "fetchMessagesSummary")),
            "useTopic.ts autoRenameTopic reuses fetchMessagesSummary + enableTopicNaming",
        )
        self.check(
            "cherry.topic_autoname_trigger",
            "autoRenameTopic(" in base_cb,
            "topic naming triggered on stream completion",
        )
        self.check(
            "cherry.agent_session_autoname",
            all(
                k in thunk
                for k in (
                    "renameAgentSessionIfNeeded",
                    "fetchMessagesSummary",
                    "enableTopicNaming",
                    "updateSession",
                )
            ),
            "messageThunk.ts renameAgentSessionIfNeeded exists and reuses summary",
        )
        self.check(
            "cherry.agent_session_autoname_trigger",
            "await renameAgentSessionIfNeeded(" in thunk,
            "agent-session rename triggered after stream end",
        )
        self.check(
            "cherry.enable_topic_naming_default_true",
            "enableTopicNaming: true" in settings,
            "auto naming is ON by default",
        )
        self.check(
            "cherry.quick_model_routing",
            "llm.quickModel" in assistant_svc and "getQuickModel()" in api,
            "single quick-model routing shared by topic + agent-session naming",
        )
        self.check(
            "cherry.prompt_setting_wiring",
            "getStoreSetting('topicNamingPrompt')" in api,
            "naming prompt wired through existing topicNamingPrompt setting",
        )
        self.check(
            "cherry.topic_naming_prompt_default_empty",
            "topicNamingPrompt: ''" in settings,
            "WP9 file is NOT loaded into the prompt setting by default",
        )
        self.check(
            "cherry.default_session_name_unnamed",
            "t('common.unnamed')" in create_default,
            "default session name comes from common.unnamed (source of 未命名)",
        )

    # ---- index projection ----
    def index(self):
        svc = read(self.root, f"{CHERRY}/main/services/agents/services/SessionService.ts")
        idx = read(self.root, f"{CHERRY}/main/services/agents/services/workspaceSessionIndex.ts")

        self.check(
            "index.projection_not_truth",
            "索引是投影不是真相源" in idx and "appendFileSync" in idx and "writeFileSync" not in idx,
            "index is append-only projection; DB is truth",
        )
        self.check(
            "index.schema_has_parent",
            "parent_session_id: string | null" in idx,
            "index row schema carries parent_session_id",
        )
        self.check(
            "index.rename_append_guarded",
            "if (workspaceMoved) {" in svc,
            "updateSession appends index ONLY on workspace move",
        )
        # registerChildSession body must NOT append index
        child_body = register_child_body(svc)
        self.check(
            "index.child_registration_no_append",
            bool(child_body) and "appendWorkspaceSessionIndex" not in child_body,
            "registerChildSession inserts DB row but does NOT append index",
        )

        idx_path = self.root / ".eureka" / "sessions.index.jsonl"
        self.check("index.file_exists", idx_path.is_file(), str(idx_path))
        rows = []
        if idx_path.is_file():
            for line in idx_path.read_text(encoding="utf-8", errors="replace").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except Exception:
                    continue
        folded = {}
        for r in rows:
            rid = r.get("id")
            if not isinstance(rid, str) or not rid:
                continue
            if r.get("deleted") is True:
                folded.pop(rid, None)
            else:
                folded[rid] = r
        unnamed = sum(1 for r in folded.values() if (r.get("name") or "") == "未命名")
        parent = sum(1 for r in folded.values() if r.get("parent_session_id"))
        self.check("index.baseline_rows", len(rows) > 1000, f"raw_rows={len(rows)}")
        self.check("index.baseline_unnamed", unnamed > 0, f"unnamed={unnamed}")
        self.check("index.baseline_parent_absent", parent == 0, f"parent_nonnull={parent}")


def run_green(root):
    c = Checker(root)
    c.kernel()
    c.cherry_naming()
    c.index()
    return c


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def run_red(root):
    """反事实断言：每条都必须抛 AssertionError（判据非恒真）。"""
    prompt = read(root, f"{KERNEL}/session/prompt.ts")
    task = read(root, f"{KERNEL}/tool/task.ts")
    handler = read(root, f"{KERNEL}/server/routes/instance/httpapi/handlers/session.ts")
    use_topic = read(root, f"{CHERRY}/renderer/src/hooks/useTopic.ts")
    thunk = read(root, f"{CHERRY}/renderer/src/store/thunk/messageThunk.ts")
    api = read(root, f"{CHERRY}/renderer/src/services/ApiService.ts")
    settings = read(root, f"{CHERRY}/renderer/src/store/settings.ts")
    svc = read(root, f"{CHERRY}/main/services/agents/services/SessionService.ts")
    idx = read(root, f"{CHERRY}/main/services/agents/services/workspaceSessionIndex.ts")
    idx_path = root / ".eureka" / "sessions.index.jsonl"
    rows = []
    if idx_path.is_file():
        for line in idx_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass

    counterfactuals = [
        ("red.root_guard_missing", lambda: _assert(
            "if (input.session.parentID) return" not in prompt, "parentID guard missing")),
        ("red.task_child_title_missing", lambda: _assert(
            "params.description +" not in task, "task child title source missing")),
        ("red.rename_endpoint_missing", lambda: _assert(
            "payload.title !== undefined" not in handler, "kernel title rename endpoint missing")),
        ("red.topic_autoname_missing", lambda: _assert(
            "autoRenameTopic" not in use_topic, "topic auto naming missing")),
        ("red.agent_autoname_missing", lambda: _assert(
            "renameAgentSessionIfNeeded" not in thunk, "agent-session auto naming missing")),
        ("red.enable_default_false", lambda: _assert(
            "enableTopicNaming: true" not in settings, "auto naming default is not true")),
        ("red.quickmodel_missing", lambda: _assert(
            "getQuickModel()" not in api, "quick-model routing missing")),
        ("red.prompt_setting_missing", lambda: _assert(
            "getStoreSetting('topicNamingPrompt')" not in api, "prompt setting wiring missing")),
        ("red.rename_append_unconditional", lambda: _assert(
            "if (workspaceMoved) {" not in svc, "index append is not guarded by workspaceMoved")),
        ("red.child_registration_appends_index", lambda: _assert(
            "appendWorkspaceSessionIndex" in register_child_body(svc),
            "registerChildSession appends index")),
        ("red.index_is_truth_source", lambda: _assert(
            "索引是投影不是真相源" not in idx, "index claims to be truth source")),
        ("red.index_parent_present", lambda: _assert(
            sum(1 for r in rows if r.get("parent_session_id")) > 0, "parent linkage present in index")),
        ("red.naming_prompt_file_absent", lambda: _assert(
            not (root / ".eureka" / "config" / "naming-prompt.md").is_file(), "naming-prompt.md absent")),
    ]
    results = []
    for cid, fn in counterfactuals:
        try:
            fn()
            results.append({"id": cid, "raised": False})
        except AssertionError as e:
            results.append({"id": cid, "raised": True, "detail": str(e)})
    not_raised = [r["id"] for r in results if not r["raised"]]
    return results, not_raised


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
            c.kernel()
            c.cherry_naming()
            c.index()
            summary.update(
                {
                    "verdict": "PASS",
                    "total": len(c.checks),
                    "passed": sum(1 for x in c.checks if x["ok"]),
                }
            )
        except AssertionError as e:
            summary.update(
                {
                    "verdict": "FAIL",
                    "reason": str(e),
                    "total": len(c.checks),
                    "passed": sum(1 for x in c.checks if x["ok"]),
                }
            )
            rc = 1
        summary["checks"] = c.checks
    else:
        results, not_raised = run_red(root)
        all_raised = not not_raised
        summary.update(
            {
                "verdict": "PASS" if all_raised else "FAIL",
                "counterfactuals": results,
                "total": len(results),
                "raised": len(results) - len(not_raised),
                "not_raised": not_raised,
            }
        )
        rc = 0 if all_raised else 1

    text = json.dumps(summary, ensure_ascii=False, indent=1)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    print(text)
    return rc


if __name__ == "__main__":
    sys.exit(main())
