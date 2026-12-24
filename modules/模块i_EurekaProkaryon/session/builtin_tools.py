"""A1 内置工具面（echo + task/bash 委派面 + 受控治理文件工具 + 治理上交）。

纪律：
- 只允许白名单**工具名**（``task`` / ``bash`` / ``read`` / ``write`` / ``edit`` /
  ``patch`` / ``question`` / ``governance_submit`` / 搜索与联网工具 / ``attach_file``）；
  ``governance_submit`` 仅定向 POST 本实例治理桥 ``/api/governance/submit``，不是通用
  HTTP 客户端。``f701_echo`` 已移出生产面（``EUREKA_TEST_TOOL_F701=1`` 时仅供测试）。
- ``bash`` 是**完整开放 shell**（F702 面-C / 安全阀基线 ``sv-baseline-v1`` 冻结后）：
  接受任意命令串并交 OS shell 执行；**代码层不设审批门 / 沙箱 / 命令解析式拦截**。
  ``public/`` 保护 = ``write`` 工具层对**非 Geass** 拒绝并引导「经 Geass(s0601)」（人类 2026-11-26 裁决，**非 OS 硬只读**；``bash`` 全开不封堵）。仅保留：
  父会话 halt → typed ``bash_cancelled``、超时 → typed ``bash_timeout``、stdout /
  exit_code 回传、Windows 无窗旗标。**命令进程树**：Windows 以 JobObject 为主
  （suspended spawn → assign → resume，超时/取消 `TerminateJobObject`），非 Windows /
  JobObject 不可用回退 `taskkill /PID <pid> /T /F`（精确 PID，不按名）；typed error
  附加 ``tree_kill`` / ``orphan_count`` / ``kill_method``（additive）。
- ``task`` 允许 ``subagent_type`` ∈ 内置 ``("general","GN-004","Geass","Homura")``
  ∪ registry 中 ``mode ∈ {subagent, all}`` 的自定义 agent id（``task_allowed_subagents``
  单一函数同时生成 tool spec enum 与运行时校验集）。经执行上下文创建 child 会话：
  ``general`` 的 child ``agent="eureka"``，治理三族 / 自定义 subagent child
  ``agent=subagent_type``；自定义 subagent 的 child 使用**自身** prompt/model/variant/tools
  （锁定时取 agent.model/variant，否则继承父），治理三族行为不变。缺上下文 / 创建失败 /
  超时 / child 失败一律 typed error，**不得伪造结果**。
  * **默认异步臂**：创建 child + prompt 后立即返回 ``arm="async"`` / ``status="running"``，
    父 worker 立即释放（支持 fan-out>1，无 ≤600s 同步阻塞）；child 登记进「按父
    会话的在途 child 注册表」，父 ``halt`` 置位时由守护线程逐个中断（孤儿=0）。
  * **同步开关臂**：设 ``EUREKA_TASK_ASYNC_DEFAULT=0``（或 false/no/off）→ 走现状
    同步轮询到终态（``DEFAULT_TASK_TIMEOUT_S``）。
  * **深度契约**：有效 maxDepth = ``EUREKA_TASK_MAX_DEPTH``（若设且为数字）>
    ``public/config_template/subagent_limits.schema.json`` 的 ``defaults.maxDepth``
    （缺省 0）> 无上限；**0 = 不设上限**；超限 fail-loud（``task_depth_exceeded``），
    不静默截断。
- ``read`` / ``write`` / ``edit`` / ``patch`` 是**文件工具**：agent 取自执行上下文
  ``context["session"].agent``，按代码级权限裁决（G-TOOL-1 / 人类 2026-12-07 D4）：

  ========  ==================  ============================================
  agent     read                write / edit / patch
  ========  ==================  ============================================
  Geass     全仓可读            全仓可写（含 ``public/**``）
  Homura    全仓可读            全仓可写（``public/**`` 除外）
  其他      全仓可读            全仓可写（``public/**`` 除外）
  ========  ==================  ============================================

  唯一工具级硬约束：**非 Geass 写 / 编辑 / 打补丁 ``public/**`` 一律拒绝**，返回
  ``path_not_allowed`` 并引导 ``Geass``（``s0601``）。其余路径（``.anchors/**`` /
  ``.eureka/**`` / 根 ``AGENTS.md`` / ``current-note.md`` / ``sandbox`` 等）**不设工具级
  路径限制**，写者归属由规则 / 流程约束。路径必须 ``Path.resolve()`` 到仓库根内（禁止
  ``..`` 逃逸 / symlink 逃逸 / 绝对路径出仓）；``write`` / ``edit`` / ``patch`` 单文件
  ≤2MB、只写文本、不得写目录、原子写（temp + ``os.replace``）。缺失 / 空 / 未知 agent → 拒绝。
- 非白名单调用不抛异常（避免模型行为导致执行面崩溃），返回结构化拒绝
  ``{"ok": False, "error_code": "tool_not_allowed"}``，由执行面写成 ``tool.result``。
- ``f701_echo`` 保留纯函数实现（同输入同输出），仅测试开关下动态进入 spec / dispatch。
- ``websearch`` / ``webfetch`` 是**联网工具**：``websearch`` provider ∈
  ``free|deepseek``（默认 ``free`` = 免费搜索，对齐 OpenCode 的 Exa / Parallel，
  按会话 id 的 FNV-1a 校验和选路、无需 key；``deepseek`` 为可选官方 DeepSeek 搜索，
  key/base_url 经 provider contract（``EUREKA_PROVIDER_CONTRACT`` 或
  ``<EUREKA_USER_DATA_DIR>/eureka/provider/provider_contract.json``）与 key 覆盖文件
  （``EUREKA_PROVIDER_KEYS_PATH`` / ``<EUREKA_USER_DATA_DIR>/eureka/provider/provider_keys.json``
  / 临时目录 ``eureka-provider-keys-<tag>.json``）解析；显式要求 ``deepseek`` 但 key 缺失时
  透明回退到 ``free`` 并在 ``content.fallback`` 标注 ``{"from":"deepseek","reason":"deepseek_api_key_missing"}``；
  ``EUREKA_SEARCH_PROVIDER`` 覆盖，旧值 ``auto|exa|parallel`` 读时规范为 ``free``，
  env 仍保留显式 ``exa|parallel`` 兼容；无可用 provider 一律 fail-loud
  ``search_provider_unavailable``，不静默空返回）。
  ``webfetch`` provider ∈ ``auto|direct|deepseek``；``direct`` 走标准库 ``urllib``（仅
  ``http/https``、≤5 次重定向、大小上限、HTML→文本最小处理，非完整 markdown 转换；
  浏览器 UA + 按 format 的 Accept + Accept-Language，403 时以 UA ``opencode`` 重试一次）。
  DeepSeek 搜索/抓取共用同一 key/base_url 解析与 URL 规范化（尾部 ``/v1`` 不重复拼接）。
  两者均 25s 超时（env 可覆写）、typed error、永不抛；key 不打印、不落盘、错误 detail
  不含 key。网络调用经模块级 ``_http_post_json`` / ``_http_get``（测试可注入）。
- ``grep`` / ``glob`` / ``list`` 是**受控只读代码库搜索**：纯 Python 有界遍历（不依赖本机
  ripgrep）；读面与 ``read`` 同口径（G-TOOL-1：所有 agent 全仓可读，边界仅
  ``_resolve_in_root``）；默认排除 ``.git/node_modules/__pycache__/...``（``EUREKA_SEARCH_EXCLUDE`` 可覆写，
  仅作用于遍历途中遇到的目录）；文件数 / deadline / 单文件大小 / 二进制 / 结果字节均有上限，
  超限返回已收集结果 + ``truncated=True, truncate_reason="budget"``（不抛异常）。
"""

from __future__ import annotations

import base64
import codecs
import contextvars
import ctypes
import fnmatch
import hashlib
import html
import json
import locale
import os
import re
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import encoding_utils

ENV_TEST_TOOL_F701 = "EUREKA_TEST_TOOL_F701"
_F701_TOOL_NAME = "f701_echo"
# 生产工具面（G-TOOL-1 / 人类 2026-12-07 D5）：f701_echo 移出；edit/patch/question 入册。
# 2026-12-10（MCP v2）：+ mcp_status（模型可自检 MCP 状态；只读，无副作用）。
# 2026-12-12（委派可观测）：+ task_status（只读查询 child 的 state/终态/消息数/可续接）。
_PRODUCTION_TOOL_NAMES = ("task", "task_status", "bash", "read", "write", "edit", "patch",
                          "question", "governance_submit", "skill", "grep", "glob", "list",
                          "websearch", "webfetch", "attach_file", "mcp_status")
ALLOWED_TOOL_NAMES = _PRODUCTION_TOOL_NAMES

# 模块17 anyaforger 公开契约适配（K2 2026-12-15）：父接口 task_status / await_child_terminal
# 只经公开入口 anyaforger_public 消费 StateEnvelope / await_child_outcome，传输经注入
# KernelClientPort；不 import 模块17 私有实现（state_envelope 私有面），不反向依赖核内部。
_ANYAFORGER_PUBLIC = None


def _load_anyaforger_public():
    global _ANYAFORGER_PUBLIC
    if _ANYAFORGER_PUBLIC is None:
        here = os.path.dirname(os.path.abspath(__file__))
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(here)))
        m17_dir = os.path.join(repo_root, "modules", "模块17_anyaforger-system")
        if m17_dir not in sys.path:
            sys.path.insert(0, m17_dir)
        import anyaforger_public  # noqa: PLC0415
        _ANYAFORGER_PUBLIC = anyaforger_public
    return _ANYAFORGER_PUBLIC


class _ServiceKernelClientPort:
    """KernelClientPort 注入实现（模块17 传输端口）：只读包装核 ``service.state``。

    单帧覆盖（``frame``）避免同一次轮询二次读面；``None`` 时按需读取 service.state。
    """

    def __init__(self, service: Any, *, frame: dict | None = None) -> None:
        self._service = service
        self.frame = frame

    def fetch_session_state(self, session_id: str):
        frame = self.frame
        if frame is None:
            frame = self._service.state(session_id)
        self.frame = frame
        return frame

    def fetch_child_frame(self, session_id: str):
        return self.fetch_session_state(session_id)


def _frame_has_canonical_axes_keys(frame: Any) -> bool:
    """帧是否带 canonical 四轴/三态显式键（K1a+ 真帧）；缺键的 legacy/合成帧走别名回退。"""
    return (isinstance(frame, dict) and "lifecycle" in frame
            and "terminal_resumable" in frame)


def _module17_state_envelope(service: Any, session_id: str, frame: Any = None):
    """经公开 provider + KernelClientPort 取 module17 ``StateEnvelope``（失败返回 None）。"""
    try:
        pub = _load_anyaforger_public()
        port = _ServiceKernelClientPort(
            service, frame=dict(frame) if isinstance(frame, dict) else None)
        provider = pub.create_provider({"kernel_client": port})
        envelope = pub.get_child_state(provider, session_id)
        return envelope if isinstance(envelope, dict) else None
    except Exception:  # noqa: BLE001 - 旧帧缺 canonical 轴 / provider 不可用 → 调用方回退
        return None


def _new_module17_outcome_probe(service: Any):
    """构造经 KernelClientPort 注入的 provider（供 await_child_terminal 逐轮消费）。"""
    try:
        pub = _load_anyaforger_public()
        port = _ServiceKernelClientPort(service)
        provider = pub.create_provider({"kernel_client": port})
        return pub, provider, port
    except Exception:  # noqa: BLE001
        return None, None, None


def _module17_await_outcome(pub: Any, provider: Any, port: Any,
                            session_id: str, frame: Any):
    """单帧消费 module17 ``await_child_outcome(timeout_ms=0)``（只判当前帧，不阻塞）。"""
    try:
        port.frame = frame if isinstance(frame, dict) else None
        outcome = pub.await_child_outcome(provider, session_id, 0)
        return outcome if isinstance(outcome, dict) else None
    except Exception:  # noqa: BLE001 - 旧帧缺 canonical / provider 不可用 → 回退原路径
        return None


def _f701_test_enabled() -> bool:
    """测试开关：``EUREKA_TEST_TOOL_F701=1`` 时把 f701_echo 动态注入 spec / dispatch 白名单。"""
    raw = (os.environ.get(ENV_TEST_TOOL_F701) or "").strip().lower()
    return raw in ("1", "true", "yes", "on")


# f701_echo 仅测试使用（生产不下发）；保留实现供回归。
_F701_TOOL_SPEC: dict = {
    "type": "function",
    "function": {
        "name": _F701_TOOL_NAME,
        "description": "Echo back the provided text unchanged (test-only tool).",
        "parameters": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "Text to echo."}},
            "required": ["text"],
            "additionalProperties": False,
        },
    },
}


def _bash_tool_description() -> str:
    """平台自适应 bash 工具描述（≤10 行；导入期固定；不泄露 host/user/绝对路径）。"""
    platform = ("Windows" if os.name == "nt"
                else "macOS" if sys.platform == "darwin" else "POSIX")
    default_shell = "cmd" if os.name == "nt" else "sh"
    return "\n".join((
        f"Run a command ({platform}; default shell={default_shell}; cwd defaults to the session workspace root).",
        "Prefer read/write/edit/grep/glob/list for file operations; avoid cat/dir/grep/head in the shell.",
        "FILE DISCOVERY: do NOT use recursive listing (dir /s, Get-ChildItem -Recurse, find, ls -R) - it is bounded by a short 10s wall; use glob / list (paginated, budgeted, completeness-aware). If you must use the shell, do a single-level (non-recursive) listing of the root first.",
        "Provide exactly one of command | argv | script.",
        "argv: direct exec, no shell parsing - best when paths/args contain spaces or quotes.",
        "script: multi-line program text via interpreter (python/node/powershell/pwsh/sh/bash/cmd); avoids command-length limits.",
        "shell: auto|cmd|powershell|pwsh|sh|bash (auto = platform default). cwd/env/stdin/timeout_s/max_output_bytes optional.",
        "Returns stdout + exit_code; capture_stderr=true returns a separate stderr field.",
        "failure_class/diagnosis hints (advisory, never rewrite your command) flag a command with no output but an error; for multi-line programs prefer script + interpreter.",
    ))


_BASH_TOOL_DESCRIPTION = _bash_tool_description()

_BASE_TOOL_SPECS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "task",
            "description": ("Delegate a subtask to a child agent session and wait for its final "
                            "answer. To run multiple INDEPENDENT subtasks in parallel, issue "
                            "them together in the SAME assistant message (multiple task calls "
                            "in one turn) - the kernel starts them concurrently; only chain "
                            "them serially when one depends on another's result. "
                            "subagent_type must be one of 'general', 'GN-004', "
                            "'Geass', 'Homura'. Omit task_id to create a NEW child; pass "
                            "task_id (the child_session_id returned by a previous task call) "
                            "to RESUME that same child and keep its prior messages/tool "
                            "outputs. task_id takes priority; subagent_type only applies when "
                            "creating a new child. A child that is terminal (including "
                            "failed/timeout) can still be resumed via task_id - this opens a "
                            "NEW run on the SAME child and preserves prior messages/tool "
                            "outputs; it is NOT rejected. When a child already produced progress "
                            "before failing, prefer RESUMING it over spawning a new child."),
            "parameters": {
                "type": "object",
                "properties": {
                    "description": {"type": "string",
                                    "description": "Short label for this delegated subtask."},
                    "prompt": {"type": "string",
                               "description": "Full instruction the child agent must execute."},
                    "subagent_type": {"type": "string",
                                      "description": ("'general' for a normal eureka child; "
                                                      "'GN-004'/'Geass'/'Homura' for a "
                                                      "governance-family child. Only used when "
                                                      "creating a new child (no task_id).")},
                    "task_id": {"type": "string",
                                "description": ("Optional. The child_session_id returned by a "
                                                "previous task call. When provided, resume that "
                                                "same child (keeps prior messages/tool outputs) "
                                                "instead of creating a new one. Must belong to "
                                                "the current parent session.")},
                },
                "required": ["prompt"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "task_status",
            "description": ("Read-only query of a delegated child agent session's status: state "
                            "(idle/busy/terminal), terminal_reason/terminal_error_code, "
                            "message_count, whether it produced assistant text, and whether it "
                            "is resumable via task(task_id=...). This is read-only - it never "
                            "changes the session. Prefer this over guessing when a child already "
                            "produced progress before failing; a terminal child can still be "
                            "resumed (opens a new run on the same child)."),
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string",
                                "description": ("The child_session_id returned by a previous "
                                                "task call (must belong to the current parent "
                                                "session).")},
                },
                "required": ["task_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "bash",
            "description": _BASH_TOOL_DESCRIPTION,
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string",
                                "description": ("Shell command string (legacy). Exactly one of "
                                                "command|argv|script.")},
                    "argv": {"type": "array",
                             "items": {"type": "string"},
                             "description": ("Direct exec args, no shell. Preferred for paths/"
                                             "quotes; exactly one of command|argv|script.")},
                    "script": {"type": "string",
                               "description": ("Program text for interpreter (requires "
                                               "interpreter); avoids command-length limits.")},
                    "interpreter": {"type": "string",
                                    "enum": ["python", "node", "powershell", "pwsh",
                                             "sh", "bash", "cmd"],
                                    "description": "Interpreter for script."},
                    "shell": {"type": "string",
                              "enum": ["auto", "cmd", "powershell", "pwsh", "sh", "bash"],
                              "description": ("Shell dialect that parses command. auto = "
                                              "platform default; never silently switched.")},
                    "cwd": {"type": "string",
                            "description": ("Working dir (absolute or relative to session "
                                            "root). Must exist. Default: session workspace.")},
                    "env": {"type": "object",
                            "additionalProperties": {"type": "string"},
                            "description": "Extra env vars merged over inherited env."},
                    "stdin": {"type": "string",
                              "description": "Text piped to child stdin (UTF-8, <=1MiB)."},
                    "timeout_s": {"type": "number",
                                  "description": ("Upper bound; can only LOWER the governed "
                                                  "wall, never raise it.")},
                    "max_output_bytes": {"type": "integer",
                                         "description": ("Cap on captured stdout bytes; overflow "
                                                         "drained. 0 = legacy unbounded.")},
                    "capture_stderr": {"type": "boolean",
                                       "description": ("Keep stderr separate (default false = "
                                                       "merged, legacy).")},
                    "description": {"type": "string",
                                    "description": "Human label for audit only; never executed."},
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read",
            "description": (
                "Read a text file. Path is repo-root relative (or an absolute path "
                "inside the repo). All agents may read anywhere inside the repo root. "
                "FILE DISCOVERY: to locate files prefer glob / list (structural, paginated); "
                "use read for the content of a known path. "
                "Optional offset/limit select a 0-based line range; line_numbers prefixes "
                "1-based numbers. encoding=auto probes UTF-16 / UTF-32 / UTF-8-BOM / GBK / "
                "gb18030 / Big5 (UTF-16 is no longer treated as binary). Returns "
                "encoding_used and confidence: low-confidence or mixed content still returns "
                "the body with confidence=\"low\" plus a warning (non-blocking); only a true "
                "binary file sets binary=true."),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string",
                             "description": "Repo-relative path of the file to read."},
                    "offset": {"type": "integer", "minimum": 0,
                               "description": ("0-based line offset; default 0 (full file "
                                               "unless limit is set).")},
                    "limit": {"type": "integer", "minimum": 1,
                              "description": ("Max lines to return from offset; default all "
                                              "remaining lines.")},
                    "line_numbers": {"type": "boolean",
                                     "description": ("Prefix each returned line with its "
                                                     "1-based number; default false.")},
                    "encoding": {"type": "string",
                                 "enum": ["auto", "utf-8", "native"],
                                 "description": ("auto = utf-8-sig/utf-8/platform/latin-1; "
                                                 "utf-8 or native = strict requested encoding.")},
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write",
            "description": (
                "Atomically write a text file (temp + rename, max 2MB). Path is repo-root "
                "relative. An existing text file preserves its original encoding, original BOM "
                "and dominant EOL (CRLF stays CRLF); new files are UTF-8. A binary target is "
                "refused by default with binary_overwrite_refused — pass force=true or an "
                "explicit encoding= to overwrite. public/ is protected: only the Geass agent "
                "may write under public/; all other agents get a typed rejection guiding them "
                "to Geass (s0601). Returns bytes, encoding and tool_impl_version."),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string",
                             "description": "Repo-relative path of the target file."},
                    "content": {"type": "string",
                                "description": "Full UTF-8 text content to write."},
                    "force": {"type": "boolean",
                              "description": ("Allow overwriting a binary target as UTF-8 "
                                              "(default false = refuse with "
                                              "binary_overwrite_refused).")},
                    "encoding": {"type": "string",
                                 "description": ("Explicit output encoding to normalize/escape "
                                                 "(e.g. utf-8, gbk, gb18030, native, utf-16). "
                                                 "Omit to preserve an existing file's original "
                                                 "encoding and BOM.")},
                },
                "required": ["path", "content"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit",
            "description": (
                "Replace an exact substring in a text file and atomically save it. The file "
                "keeps its original encoding, original BOM and EOL; matching is CRLF-friendly "
                "(a multi-line oldString may use \\n even in a CRLF file) and a failed match "
                "explicitly mentions CRLF. oldString must match exactly once unless replaceAll "
                "is true; zero matches or multiple matches without replaceAll are rejected. "
                "public/ is protected: only Geass may edit under public/. Returns "
                "tool_impl_version."),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string",
                             "description": "Repo-relative path of the target file."},
                    "oldString": {"type": "string",
                                  "description": "Exact existing text to replace."},
                    "newString": {"type": "string",
                                  "description": "Replacement text."},
                    "replaceAll": {"type": "boolean",
                                   "description": "Replace every occurrence (default false)."},
                },
                "required": ["path", "oldString", "newString"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "patch",
            "description": (
                "Apply a unified diff (---/+++ headers and @@ hunks) to a single file and "
                "atomically save it. Each line keeps its original EOL (the file is NOT "
                "normalized end-to-end); the original encoding and BOM are preserved. Provide "
                "path or rely on the diff headers. public/ is protected: only Geass may patch "
                "under public/. Returns tool_impl_version."),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string",
                             "description": "Repo-relative target path (optional if the "
                                            "diff headers carry it)."},
                    "patch": {"type": "string",
                              "description": "Unified diff text (---/+++ and @@ hunks)."},
                },
                "required": ["patch"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "question",
            "description": (
                "Ask the human one or more multiple-choice questions (EC-7). Blocks until "
                "the human replies, rejects, or the request times out. Requires the question "
                "runtime; when unavailable returns error_code question_unavailable."),
            "parameters": {
                "type": "object",
                "properties": {
                    "questions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "question": {"type": "string",
                                             "description": "Full question text."},
                                "header": {"type": "string",
                                           "description": "Short header (<=30 chars)."},
                                "options": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "label": {"type": "string"},
                                            "description": {"type": "string"},
                                        },
                                        "required": ["label"],
                                        "additionalProperties": False,
                                    },
                                },
                                "multiple": {"type": "boolean"},
                            },
                            "required": ["question"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["questions"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "governance_submit",
            "description": (
                "治理上交：向本实例治理桥提交 contract（契约变更）/ anchor（状态锚点）/ "
                "GN-004（独立观察）/ advisory（咨询裁决）/ exemption（时间墙特批）。"
                "直接写受保护资源被拒后必须上交，"
                "不得重试或用 bash 绕过。发起会话 session_id 由执行上下文强制注入，无需也不可"
                "由参数指定。wait 缺省 false（提交后立即返回受理状态，不阻塞治理终态）。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "submission_type": {"type": "string",
                                        "enum": ["contract", "anchor", "GN-004", "advisory",
                                                 "exemption"],
                                        "description": "上交类型（exemption=时间墙特批）。"},
                    "submission_id": {"type": "string",
                                      "description": "本次上交的唯一标识。"},
                    "initiator": {"type": "string",
                                  "description": "发起方标识（发起 agent / 角色）。"},
                    "target": {"type": "string",
                               "description": ("contract=契约文件相对路径；anchor=逻辑 "
                                               "checkpoint_ref；GN-004=待核验产出物路径；"
                                               "advisory=咨询主题；exemption=时间墙标识 "
                                               "bash/shell/hang（须与 exemption.wall 一致）。")},
                    "what": {"type": "string", "description": "本次上交内容。"},
                    "why": {"type": "string", "description": "上交理由。"},
                    "excluded_alternatives": {"type": "array", "items": {"type": "string"},
                                              "description": "已排除的替代方案。"},
                    "evidence_refs": {"type": "array", "items": {"type": "string"},
                                      "description": "独立核验证据引用（GN-004 类使用）。"},
                    "contract": {
                        "type": "object",
                        "properties": {
                            "semver": {"type": "string"},
                            "impact": {"type": "string"},
                            "changelog": {"type": "string"},
                        },
                        "required": ["semver", "impact"],
                        "additionalProperties": False,
                    },
                    "anchor": {
                        "type": "object",
                        "properties": {
                            "handover_status": {"type": "string",
                                                "enum": ["已闭合", "未闭合", "当前不可判定"]},
                            "closed_items": {"type": "array", "items": {"type": "string"}},
                            "open_items": {"type": "array", "items": {"type": "string"}},
                            "undecided_items": {"type": "array", "items": {"type": "string"}},
                            "next_steps": {"type": "string"},
                            "fallback_points": {"type": "array", "items": {"type": "string"}},
                            "closure_criteria": {
                                "type": "object",
                                "properties": {
                                    "file_exists": {"type": "array", "items": {"type": "string"}},
                                    "tests_passed": {"type": "array", "items": {"type": "string"}},
                                    "review_records": {"type": "array", "items": {"type": "string"}},
                                },
                                "required": ["file_exists", "tests_passed", "review_records"],
                                "additionalProperties": False,
                            },
                            "evidence_refs": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["handover_status", "next_steps", "closure_criteria",
                                     "evidence_refs"],
                        "additionalProperties": False,
                    },
                    "advisory": {
                        "type": "object",
                        "properties": {
                            "bind_agent": {"type": "string",
                                           "enum": ["Geass", "Homura", "GN-004"],
                                           "description": "缺省=悬空（仅裁决留痕回传）。"},
                        },
                        "additionalProperties": False,
                    },
                    "exemption": {
                        "type": "object",
                        "properties": {
                            "wall": {"type": "string", "enum": ["bash", "shell", "hang"]},
                            "command": {"type": "string"},
                            "command_digest": {"type": "string"},
                            "timeout_s": {"type": "number"},
                            "ttl_ms": {"type": "integer"},
                            "note": {"type": "string"},
                        },
                        "required": ["wall", "timeout_s"],
                        "additionalProperties": False,
                        "description": ("时间墙特批 payload（仅 submission_type=exemption 时必填）。"
                                        "批准后由 Madoka 发放 grant，执行器凭 grant 放行。"),
                    },
                    "skip_human_review": {"type": "boolean",
                                          "description": ("免裁决通路（anchor/advisory 可用；"
                                                          "exemption/contract 禁用）。")},
                    "wait": {"type": "boolean",
                             "description": "缺省 false；true 阻塞等待治理终态。"},
                },
                "required": ["submission_type", "submission_id", "initiator", "target",
                             "what", "why", "excluded_alternatives"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "skill",
            "description": ("Load a skill from .eureka/skills (fallback .opencode/skills) by name "
                            "and return its SKILL.md content, base directory and a sampled file "
                            "list. Names come from the <available_skills> index in the system "
                            "prompt. Read-only for all agents."),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string",
                             "description": "The skill name from available_skills."},
                },
                "required": ["name"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "grep",
            "description": (
                "Search file contents with a Python regular expression (case-sensitive "
                "unless the pattern carries an inline flag like (?i)). Prefer this over bash "
                "for code search. Recursively walks a repo-relative directory (path, default "
                "'.'), skipping default excluded dirs (.git, node_modules, __pycache__, "
                ".pytest_cache, .venv, venv, target, dist, build, out-offset-*, test_reports, "
                "runtime, cold-archive, .eureka-self-iteration) — unless path itself points inside "
                "one of them. path must be a directory: passing a file returns "
                "path_not_a_directory (use path=<parent dir> + include=<filename>). include filters "
                "by file name glob (e.g. '*.py'). Returns {path,line,text} matches; max_results "
                "default 100 (capped at 500). IMPORTANT: an empty matches list does NOT mean "
                "'not found'. Read content.state: FOUND (a match was witnessed; there may be "
                "more pages), ABSENT (proven no match over a complete scan), INCOMPLETE (scan "
                "was truncated / not proven — use content.resume as the next `cursor` to keep "
                "scanning, or content.next_action='narrow' to narrow scope). content.coverage "
                "reports path_complete/content_complete/skipped. ok=false occurs ONLY for "
                "state=INCOMPLETE with no positive match (error_code=search_incomplete) and is "
                "NOT a tool failure — continue with resume. has_more/truncated describe "
                "pagination/truncation only, never existence. A budget-exhausted scan returns "
                "truncated=true with truncate_reason=\"budget\" and a next_cursor to resume. "
                "NOTE (regex, not glob): grep uses a Python regex; `{...}` is a quantifier/"
                "literal, NOT glob brace expansion - for alternatives use `(a|b)`."),
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string",
                                "description": "Python regular expression to match per line."},
                    "path": {"type": "string",
                             "description": ("Repo-relative directory to search (default '.').")},
                    "include": {"type": "string",
                                "description": "Optional file-name glob filter, e.g. '*.py'."},
                    "max_results": {"type": "integer",
                                    "description": "Alias of page_size; max matches per page; default 100, cap 500."},
                    "page_size": {"type": "integer",
                                  "description": "Matches per page; default 100, cap 500."},
                    "cursor": {"type": "string",
                               "description": "Opaque next_cursor from the previous page; omit for first page."},
                },
                "required": ["pattern"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "glob",
            "description": (
                "Find files by glob pattern; '**' is supported. Prefer this over bash. Path is "
                "repo-relative (default '.'). FILE DISCOVERY: prefer glob / list / read over "
                "recursive shell listing; these are structural tools with pagination, budget, and "
                "completeness coverage (an empty page may be INCOMPLETE, not ABSENT). "
                "Skips the same default excluded dirs as grep "
                "(.git, node_modules, __pycache__, .pytest_cache, .venv, venv, target, dist, "
                "build, out-offset-*, test_reports, runtime, cold-archive, .eureka-self-iteration) unless "
                "path points inside one. path must be a directory: passing a file returns "
                "path_not_a_directory (use path=<parent dir>). "
                "A pattern without '/' matches the file name at any depth (e.g. '*.md'). "
                "Results are DFS-deterministic (per-directory sorted) and PAGINATED: traversal "
                "STOPS at page_size matches and next_cursor resumes the rest (no overlap/gap). "
                "page_size default 200 (capped at 1000); max_results is an alias. When a path "
                "manifest is ready it is used as a structural fast path (never blocks). "
                "IMPORTANT: an empty paths list does NOT mean 'nothing exists'. Read "
                "content.state: FOUND (path witnessed, possibly from a stale manifest snapshot "
                "re-verified by stat; may have more pages), ABSENT (proven over a complete "
                "fresh path universe), INCOMPLETE (not proven — continue with content.resume as "
                "the next `cursor`, or content.next_action='narrow'). ok=false occurs ONLY for "
                "state=INCOMPLETE with no witnessed path (error_code=search_incomplete); it is "
                "NOT a tool failure. has_more/truncated describe pagination/truncation only. A "
                "budget-exhausted scan returns truncated=true with truncate_reason=\"budget\" "
                "and a next_cursor to resume."),
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string",
                                "description": "Glob pattern, e.g. '**/*.py' or '*.md'."},
                    "path": {"type": "string",
                             "description": "Repo-relative base directory (default '.')."},
                    "max_results": {"type": "integer",
                                    "description": "Alias of page_size; max paths per page; default 200, cap 1000."},
                    "page_size": {"type": "integer",
                                  "description": "Paths per page; default 200, cap 1000."},
                    "cursor": {"type": "string",
                               "description": "Opaque next_cursor from the previous page; omit for first page."},
                },
                "required": ["pattern"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list",
            "description": (
                "List directory entries (one level by default). Prefer this over bash. Path is "
                "repo-relative (default '.'). FILE DISCOVERY: prefer list / glob / read over "
                "recursive shell listing; these are structural tools with pagination, budget, and "
                "completeness coverage. path must be a directory: passing a file returns "
                "path_not_a_directory (use path=<parent dir>). Directory entries end with '/'. "
                "depth=1 is single-level (dirs first, then name); depth>1 recurses. summary=true "
                "returns a bounded tree plus per-directory {files,dirs,bytes} counts. Supports "
                "page_size/cursor. max_results is an alias of page_size; default 200, cap 500. "
                "Structural enumeration (not an existence claim): a directory is FOUND by "
                "definition; content.state/coverage are add-only metadata (state=FOUND; "
                "path_complete=false when listing budget truncated). A budget-exhausted listing "
                "returns truncated=true with truncate_reason=\"budget\" and a next_cursor to "
                "resume. An empty listing means an empty directory, not an error."),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string",
                             "description": "Repo-relative directory (default '.')."},
                    "max_results": {"type": "integer",
                                    "description": "Alias of page_size; max entries per page; default 200, cap 500."},
                    "page_size": {"type": "integer",
                                  "description": "Entries per page; default 200, cap 500."},
                    "cursor": {"type": "string",
                               "description": "Opaque next_cursor from the previous page; omit for first page."},
                    "depth": {"type": "integer",
                              "description": "Recursion depth 1..5 (default 1 = single level)."},
                    "summary": {"type": "boolean",
                                "description": "Return a bounded tree + per-directory file/dir/byte counts."},
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "websearch",
            "description": (
                "Search the web via a provider (default 'free' = OpenCode-style Exa / "
                "Parallel with no API key required, selected from the session id; "
                "'deepseek' is an optional official DeepSeek search using the DeepSeek "
                "key resolved from provider contract / key overlay; if 'deepseek' is "
                "selected but its key is missing the call transparently falls back to "
                "free and marks content.fallback). Prefer this over bash "
                "`Invoke-WebRequest` scraping; each call consumes provider search quota. "
                "Provider comes from EUREKA_SEARCH_PROVIDER or "
                ".eureka/config/search_and_files.json search.provider (default 'free'; "
                "legacy auto|exa|parallel normalize to free). Returns results with "
                "title/url/snippet/summary/date/site_name."),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Web search query."},
                    "numResults": {"type": "integer",
                                   "description": "Max results to return (default 8, cap 20)."},
                    "type": {"type": "string", "enum": ["auto", "fast", "deep"],
                             "description": ("Search type; only meaningful for the exa "
                                             "provider (others ignore it).")},
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "webfetch",
            "description": (
                "Fetch a single URL and return its content as markdown, text or raw html. "
                "Prefer this over bash `Invoke-WebRequest`. Only absolute http:// or "
                "https:// URLs are allowed; file:/data:/javascript: are rejected. "
                "Non-text content types are refused. HTML conversion is a minimal "
                "text/markdown extraction, not a full converter."),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string",
                            "description": "Absolute http:// or https:// URL to fetch."},
                    "format": {"type": "string", "enum": ["markdown", "text", "html"],
                               "description": "Output format (default markdown)."},
                },
                "required": ["url"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "attach_file",
            "description": (
                "Upload a local repository document to the model so it can read it. The file "
                "is proxied through the governance bridge (the bridge injects the provider key; "
                "no key is handled here) and becomes a document attachment on the current "
                "turn's user message for subsequent model calls. Use this for PDFs, Word/PPT "
                "docs, text/tables/e-books and images. purpose rules: PDF/Word/PPT accept only "
                "'text_recognition' or 'rich_layout_recognition'; text/tables/e-books/images "
                "use 'user_data'. If omitted, purpose defaults to files.default_purpose in "
                ".eureka/config/search_and_files.json, else 'text_recognition'. Path is "
                "repo-relative and subject to the agent read matrix."),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string",
                             "description": "Repo-relative path of the local file to attach."},
                    "purpose": {"type": "string",
                                "enum": ["text_recognition", "rich_layout_recognition",
                                         "user_data"],
                                "description": ("Provider file purpose; defaults to config "
                                                "files.default_purpose or text_recognition.")},
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mcp_status",
            "description": (
                "Report MCP (Model Context Protocol) status: whether MCP is enabled, the "
                "config path, each configured server's state/tool count/last_error, and the "
                "current MCP/builtin tool counts. Use this to self-check MCP availability "
                "instead of guessing config files via bash. Read-only; no arguments; when MCP "
                "is disabled returns {enabled:false}."),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False,
            },
        },
    },
]

# ------------------------------------------------ 动态 task 子代理清单（f45 P8）
# 单一真相源：``task_allowed_subagents()`` 同时生成 tool spec 的 enum 与运行时校验集
# （避免「schema 允许但运行时拒绝」/「运行时允许但 schema 不可见」的双源漂移）。
BUILTIN_TASK_SUBAGENTS = ("general", "GN-004", "Geass", "Homura")
TASK_SUBAGENT_MODES = frozenset({"subagent", "all"})
_BUILTIN_TASK_LOWER = frozenset(item.lower() for item in BUILTIN_TASK_SUBAGENTS)


def _custom_agent_records(context: Any = None) -> list[dict]:
    """registry 中可运行的自定义 agent 记录；registry 缺失 / 故障 → 空清单（fail-soft）。

    优先复用执行上下文里的 ``service._registry()``（与应用同一真相源 / 同一目录）；
    无 service 时按模块 ``REPO_ROOT`` 现构 ``AgentRegistry``（测试可注入临时根）。
    """
    service = context.get("service") if isinstance(context, dict) else None
    registry: Any = None
    getter = getattr(service, "_registry", None)
    if callable(getter):
        try:
            registry = getter()
        except Exception:  # noqa: BLE001 - registry 不可用 → 回退现构
            registry = None
    if registry is None and isinstance(context, dict):
        candidate = context.get("registry")
        if candidate is not None:
            registry = candidate
    if registry is None:
        try:
            from agent_registry import AgentRegistry  # 延迟导入（避免环 / 可选依赖）
            registry = AgentRegistry(repo_root=REPO_ROOT)
        except Exception:  # noqa: BLE001 - 无 registry 能力 → 仅内置清单
            return []
    try:
        return registry.list_agents()
    except Exception:  # noqa: BLE001 - 扫描失败不得阻断工具面
        return []


def task_allowed_subagents(context: Any = None) -> list[str]:
    """``task`` 可用的 subagent_type 清单：内置四族 ∪ registry 的 subagent/all 自定义。

    内置顺序固定在前（general/GN-004/Geass/Homura），自定义按 id 升序追加；
    去重按大小写不敏感（保留首次出现形态）。
    """
    allowed: list[str] = list(BUILTIN_TASK_SUBAGENTS)
    seen = set(_BUILTIN_TASK_LOWER)
    for record in _custom_agent_records(context):
        if not isinstance(record, dict):
            continue
        agent_id = record.get("id")
        if not isinstance(agent_id, str) or not agent_id:
            continue
        if record.get("mode") not in TASK_SUBAGENT_MODES:
            continue
        key = agent_id.lower()
        if key in seen:
            continue
        seen.add(key)
        allowed.append(agent_id)
    return allowed


def _custom_agent_record(context: Any, agent_id: str) -> dict | None:
    """取单个自定义 agent 记录（registry 未命中 / 不可解析 → None，不伪造）。"""
    if not isinstance(agent_id, str) or not agent_id:
        return None
    for record in _custom_agent_records(context):
        if isinstance(record, dict) and record.get("id") == agent_id:
            return record
    return None


def _split_model_ref(model: Any, fallback_provider: str) -> tuple[str, str]:
    """把 ``provider/model`` 或 ``provider:model`` 拆成 (provider, model_id)。

    无前缀 → 沿用父 provider（锁模型时仍要求 md 声明了 model，不做跨 provider 猜测）。
    """
    text = str(model or "").strip()
    if "/" in text or ":" in text:
        sep = ":" if ":" in text else "/"
        provider, _, model_id = text.partition(sep)
        if provider.strip() and model_id.strip():
            return provider.strip(), model_id.strip()
    return fallback_provider, text


def _task_tool_spec(allowed: list[str]) -> dict:
    """由动态清单生成 task tool spec（enum / description 与运行时同源）。"""
    base = next(spec for spec in _BASE_TOOL_SPECS
                if (spec.get("function") or {}).get("name") == "task")
    function = dict(base["function"])
    parameters = dict(function["parameters"])
    properties = dict(parameters["properties"])
    subagent = dict(properties["subagent_type"])
    subagent["enum"] = list(allowed)
    custom = [item for item in allowed if item.lower() not in _BUILTIN_TASK_LOWER]
    suffix = (f" 自定义 subagent: {custom}（来自 .eureka/agents/<id>.md，mode=subagent|all）。"
              if custom else "")
    subagent["description"] = (
        "'general' for a normal eureka child; 'GN-004'/'Geass'/'Homura' for a "
        "governance-family child. Only used when creating a new child (no task_id)." + suffix)
    properties["subagent_type"] = subagent
    parameters["properties"] = properties
    function["parameters"] = parameters
    function["description"] = (
        "Delegate a subtask to a child agent session. To run multiple INDEPENDENT "
        "subtasks in parallel, issue them together in the SAME assistant message "
        "(multiple task calls in one turn) - the kernel starts them concurrently; "
        "only chain them serially when one depends on another's result. "
        "subagent_type must be one of "
        f"{list(allowed)} (custom ids come from .eureka/agents/<id>.md with "
        "mode=subagent|all). The child uses its own prompt/model/variant/tools. "
        "Omit task_id to create a NEW child; pass task_id (the child_session_id "
        "returned by a previous task call) to RESUME that same child and keep its "
        "prior messages/tool outputs. task_id takes priority; subagent_type only "
        "applies when creating a new child. A child that is terminal (including "
        "failed/timeout) can still be resumed via task_id - this opens a NEW run "
        "on the SAME child and preserves prior messages/tool outputs; it is NOT "
        "rejected. When a child already produced progress before failing, prefer "
        "RESUMING it over spawning a new child.")
    return {"type": base.get("type", "function"), "function": function}


def _active_base_specs() -> list[dict]:
    """当前生效的静态 spec 集：生产面；``EUREKA_TEST_TOOL_F701=1`` 时前置 f701_echo。"""
    specs = list(_BASE_TOOL_SPECS)
    if _f701_test_enabled():
        specs.insert(0, _F701_TOOL_SPEC)
    return specs


def build_tool_specs(context: Any = None,
                     *, task_subagents: list[str] | None = None) -> list[dict]:
    """返回本轮 tool specs；``task`` 的 enum 由 ``task_allowed_subagents()`` 生成。"""
    allowed = (list(task_subagents) if task_subagents is not None
               else task_allowed_subagents(context))
    specs: list[dict] = []
    for spec in _active_base_specs():
        if (spec.get("function") or {}).get("name") == "task":
            specs.append(_task_tool_spec(allowed))
        else:
            specs.append(spec)
    return specs


class _DynamicToolSpecs(list):
    """``TOOL_SPECS`` 视图：每次读取重建 task enum（registry 变化即时可见）。

    保持 ``list`` 语义（可迭代 / 可索引 / 可比较 / 可 json 序列化），使既有
    ``execution`` / ``http_api`` 消费方无需改动即可获得动态 enum。
    """

    def __init__(self) -> None:
        super().__init__(self._static_specs())

    @staticmethod
    def _static_specs() -> list[dict]:
        """导入期静态基线（不读 registry / 不依赖 REPO_ROOT）：仅内置 enum。"""
        allowed = list(BUILTIN_TASK_SUBAGENTS)
        return [
            _task_tool_spec(allowed)
            if (spec.get("function") or {}).get("name") == "task" else spec
            for spec in _active_base_specs()
        ]

    def _materialize(self) -> list[dict]:
        fresh = build_tool_specs()
        list.__setitem__(self, slice(None), fresh)  # 同步底层存储，普通 list 比较一致
        return fresh

    def __iter__(self):
        return iter(self._materialize())

    def __getitem__(self, index):
        return self._materialize()[index]

    def __len__(self) -> int:
        return len(self._materialize())

    def __eq__(self, other: Any) -> bool:
        return self._materialize() == other

    def __ne__(self, other: Any) -> bool:
        return self._materialize() != other

    def __contains__(self, item: Any) -> bool:
        return item in self._materialize()

    def __repr__(self) -> str:
        return repr(self._materialize())

    def __copy__(self) -> list[dict]:
        return list(self._materialize())

    def copy(self) -> list[dict]:
        return list(self._materialize())


TOOL_SPECS = _DynamicToolSpecs()

# ---------------------------------------------------------------- bash 开放 shell
# F702 面-C B2：无命令白名单 / 审批门 / 沙箱（安全阀基线 sv-baseline-v1 已冻结）。
# public/ 保护 = write 工具层拒绝非 Geass 并引导 Geass(s0601)（人类 2026-11-26 裁决，非 OS），代码层不做命令解析式拦截。
DEFAULT_BASH_TIMEOUT_S = 300.0
ENV_BASH_TIMEOUT_S = "EUREKA_BASH_TIMEOUT_S"  # 默认墙覆写（秒），测试用短墙；grant 在其上
# WP-D 预留：可选加载 grant ledger（模块0 time_wall_grant）；缺失 → 默认 300s。
ENV_TIME_WALL_GRANT_MODULE = "EUREKA_TIME_WALL_GRANT_MODULE"
# WP-C 独立杀树审计：显式路径优先；否则按实例 tag 派生；两者都缺失则跳过（不写共享/全局）。
ENV_BASH_KILL_AUDIT_PATH = "EUREKA_BASH_KILL_AUDIT_PATH"
ENV_INSTANCE_TAG = "EUREKA_INSTANCE_TAG"
_MAX_BASH_KILL_AUDIT_BYTES = 4096
_BASH_KILL_AUDIT_LOCK = threading.Lock()
_TAG_SAFE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
# halt/cancel/timeout 快返回预算（核 interrupt_join_ms=500ms）：kill 后 PID 等待 ≤0.3s、
# reader.join ≤0.1s；树 PID 在运行期累积，kill 后不再 BFS（防 PID 复用/整栈误捕）。
_BASH_KILL_REAP_WAIT_S = 0.05
_BASH_KILL_PID_WAIT_S = 0.2
_BASH_TREE_SCAN_INTERVAL_S = 0.1
_BASH_READER_JOIN_S = 0.05
# POSIX 下 subprocess.Popen(creationflags=非 0) 会抛 ValueError
# （creationflags is only supported on Windows platforms），故非 Windows 置 0；
# Windows 行为逐字不变。
_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # AGENTS §4.15：测试/装置子进程不得弹窗
# P0 bash 硬化（2026-12-07）：cwd 默认会话根 / 输出上限 / Windows 命令长度预检。
# cwd：默认 = 会话工作根；=process/0/false/off/no 回退旧行为（不设 cwd，继承父进程）。
ENV_BASH_CWD_DEFAULT = "EUREKA_BASH_CWD_DEFAULT"
# 输出上限（字节）：默认 1MiB；=0 回退旧无界（reader 一次性 read）。
ENV_BASH_MAX_OUTPUT_BYTES = "EUREKA_BASH_MAX_OUTPUT_BYTES"
# 命令长度预检（仅 Windows）：默认 8000（Windows 命令行 ~8191 软墙留余量）。
ENV_BASH_MAX_COMMAND_CHARS = "EUREKA_BASH_MAX_COMMAND_CHARS"
DEFAULT_BASH_MAX_OUTPUT_BYTES = 1024 * 1024
DEFAULT_BASH_MAX_COMMAND_CHARS = 8000
_BASH_READ_CHUNK = 64 * 1024

# ------------------------------------------------------------------ task 面
# 内置基线（运行时全量以 ``task_allowed_subagents(context)`` 为准；此常量保留兼容）。
TASK_ALLOWED_SUBAGENTS = BUILTIN_TASK_SUBAGENTS
TASK_POLL_S = 0.05  # 轮询步进（远小于 30s 单步墙）
# ``timeout_s`` 语义 = child 无进展窗口（不是总时长）；进展 = frame.seq / activity_epoch
# 严格前进。批④ C4 覆盖批③「无条件 600s」，见
# 20261209_模块i_EurekaProkaryon_委派并行语义修复.md §6.3/§2.1。
DEFAULT_TASK_TIMEOUT_S = 600.0
ENV_TASK_TIMEOUT_S = "EUREKA_TASK_TIMEOUT_S"
# 硬顶（总时长，默认 6h=21600s）：防「无限进展」永不超时的最终兜底。
# 2026-12-11 人类裁决：3600s 会误杀真·长推进的中层（如 1h 的 MG 动画组），拉高到 6h；
# 触发时明确提示父 agent——若确认非卡死，可用同一 task_id 续接 child（不视为终态死亡）。
ENV_TASK_TIMEOUT_MAX_S = "EUREKA_TASK_TIMEOUT_MAX_S"
DEFAULT_TASK_TIMEOUT_MAX_S = 21600.0
ENV_TASK_MAX_DEPTH = "EUREKA_TASK_MAX_DEPTH"
# F702 面-C B6：默认臂异步（父 worker 立即释放）；=0/false/no/off 切回同步轮询臂。
ENV_TASK_ASYNC_DEFAULT = "EUREKA_TASK_ASYNC_DEFAULT"
# B（2026-12-11 人类裁决）：child 因**瞬态**模型故障（流截断/超时/网络）终态时，父侧自动
# re-prompt 同一 child 续推（历史保留），而非直接 task_failed；有限次。非瞬态（内容审核 /
# provider 业务错误 / completed）照旧。
_TASK_TRANSIENT_RESUME_CODES = frozenset({
    "model_stream_incomplete", "model_timeout", "model_network_error",
    "model_stream_interrupted", "model_first_byte_timeout", "model_stream_stalled",
    "model_http_429", "model_http_502", "model_http_503", "model_http_504",
    "model_http_529", "model_generation_interrupted",
    # 2026-12-12（委派续接）：内核可用性瞬态（EUREKA_NOT_READY / 分片不可用）同样
    # 可续推——child 被瞬态内核不可用砍断不应直接判死（父据 progress 决定续接）。
    "TX_UNAVAILABLE", "EUREKA_NOT_READY",
})
# 终态事件 data.error_details.source_code ∈ 此集合 ⇒ 视为内核可用性瞬态（可续推）。
_TASK_TRANSIENT_SOURCE_CODES = frozenset({"EUREKA_NOT_READY", "EUREKA_SHARD_DOWN"})
_TASK_TRANSIENT_RESUME_MAX = 3
_TASK_TRANSIENT_RESUME_PROMPT = (
    "（系统自动续推）上一轮生成因瞬态故障被中断，未到终态。"
    "请基于已有进展继续完成原任务，不要从头重做；如已完成请给出最终答复。"
)
# 模块17 §三 P3 / §九 INV-4：child 被标「中断(可续)」时，父侧**续推同一 child**（同 task_id），
# 绝不 kill 后重新 spawn、绝不整任务重来；不重投已完成副作用（prompt 明示）。有限次。
_TASK_INTERRUPTED_RESUME_MAX = 3
_TASK_INTERRUPTED_RESUME_PROMPT = (
    "（系统自动续跑）上一轮因传输/进程中断（中断(可续)）而停止。"
    "请基于已有对话历史与工具结果从断点继续完成原任务，不要重复已完成的步骤与副作用，"
    "不要从头重来；如已完成请给出最终答复。"
)


def _is_transient_terminal(err_code: Any, error_details: Any) -> bool:
    """终态是否属「可自动续推」的瞬态：err_code ∈ 码表 或 error_details.source_code ∈ 内核可用性码。

    add-only：既有 ``err_code in _TASK_TRANSIENT_RESUME_CODES`` 语义保留，新增
    ``error_details.source_code``（``EUREKA_NOT_READY`` / ``EUREKA_SHARD_DOWN``）分支。
    """
    if isinstance(err_code, str) and err_code in _TASK_TRANSIENT_RESUME_CODES:
        return True
    if isinstance(error_details, dict):
        source = error_details.get("source_code")
        if isinstance(source, str) and source in _TASK_TRANSIENT_SOURCE_CODES:
            return True
    return False

# F702 面-C B4：按父会话登记在途 async child；父 halt 时由守护线程遍历中断（孤儿=0）。
_INFLIGHT_LOCK = threading.Lock()
_INFLIGHT_CHILDREN: dict[str, set[str]] = {}
_INFLIGHT_WATCHERS: dict[str, threading.Thread] = {}

# ------------------------------------------------------- 治理上交（governance_submit）
# 按实例桥址寻址（与 tools/governance-tool/governance_submit.ts 同口径）：
# EUREKA_BRIDGE_BASE_URL 优先；否则 host + EUREKA_BRIDGE_PORT（缺省 8770）。
ENV_BRIDGE_BASE_URL = "EUREKA_BRIDGE_BASE_URL"
ENV_BRIDGE_PORT = "EUREKA_BRIDGE_PORT"
ENV_RUNTIME_PORTS_FILE = "EUREKA_RUNTIME_PORTS_FILE"
ENV_TRUTH_DB = "EUREKA_TRUTH_DB"
DEFAULT_BRIDGE_HOST = "127.0.0.1"
DEFAULT_BRIDGE_PORT = "8770"
# 全隔离实例（dev-<N>）核进程 env 被 kernel_guardian.PrepareEnv 剥掉 BASE_URL/PORT，
# 只剩 EUREKA_TRUTH_DB；据其推导实例目录 + runtime_ports_dev-<N>.json 桥口。
_INSTANCE_DEV_RE = re.compile(r"instances[\\/]dev-(\d+)")
_INSTANCE_TAG_RE = re.compile(r"instances[\\/]([^\\/]+)")
GOVERNANCE_BRIDGE_TIMEOUT_S = 10.0
GOVERNANCE_SUBMISSION_TYPES = ("contract", "anchor", "GN-004", "advisory", "exemption")
# 与 TS 侧 KNOWN_STATUSES 对齐：只把治理事务状态当作「已受理」。
GOVERNANCE_KNOWN_STATUSES = (
    "awaiting_human", "decision_approved", "dispatching", "executing",
    "execution_succeeded", "execution_failed", "recovery_required", "rejected",
)

# ------------------------------------------------- 治理文件工具（read / write）
# 仓库根 = 本文件上溯 4 层（session -> 模块i -> modules -> 工程根）。
# 模块级注入点：测试可把它改成临时根，从而在**不污染真实 public/** 的前提下
# 验证权限矩阵与写盘（见 test_reports/f45_file_tools/probe_file_tools.py）。
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
# 会话级工作目录（W6-A，add-only）：turn 内由 execution._run_turn_model 写入当前会话根；
# 未设置时回退到模块级 REPO_ROOT（逐字旧行为）。contextvars 保证并发 turn 隔离。
CURRENT_REPO_ROOT: contextvars.ContextVar = contextvars.ContextVar(
    "eureka_current_repo_root", default=None)
# F702 面-C B5：public 深度契约真相源（defaults.maxDepth；0 = 不设上限）。
SUBAGENT_LIMITS_SCHEMA_PATH = os.path.join(
    REPO_ROOT, "public", "config_template", "subagent_limits.schema.json")
MAX_WRITE_BYTES = 2 * 1024 * 1024
MAX_READ_BYTES = 4 * 1024 * 1024
# os.replace 的模块级间接引用：测试可替换以注入写盘失败（验证原文件不被破坏）。
_os_replace = os.replace
# 写权限（G-TOOL-1 / 人类 2026-12-07 D4）：所有 agent 可写；唯一工具级硬约束 =
# 非 Geass 写 ``public/``（受保护契约目录）一律拒绝并引导 Geass(s0601)。
PUBLIC_WRITE_PREFIX = "public/"
# 工具实现版本（不变量 4：write/edit/patch 返回体 additive 暴露，冻结值）。
TOOL_IMPL_VERSION = "2026-12-08.2"


def _env_float(name: str, default: float) -> float:
    try:
        raw = os.environ.get(name)
        if raw is None or str(raw).strip() == "":
            return float(default)
        return float(str(raw).strip())
    except (TypeError, ValueError):
        return float(default)


def _env_int(name: str, default: int) -> int:
    try:
        raw = os.environ.get(name)
        if raw is None or str(raw).strip() == "":
            return int(default)
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return int(default)


def _parse_arguments(raw: Any) -> tuple[dict | None, str | None]:
    if isinstance(raw, dict):
        return raw, None
    if raw is None:
        return {}, None
    if not isinstance(raw, str):
        return None, "tool_bad_arguments"
    stripped = raw.strip()
    if not stripped:
        return {}, None
    try:
        parsed = json.loads(stripped)
    except Exception:  # noqa: BLE001 - 模型可能给出非 JSON 字符串
        return None, "tool_bad_arguments"
    if not isinstance(parsed, dict):
        return None, "tool_bad_arguments"
    return parsed, None


def _error(name: str, code: str, detail: Any = None) -> dict:
    result: dict = {"ok": False, "error_code": code, "name": name}
    if detail is not None:
        result["content"] = {"detail": str(detail)[:300]}
    return result


def _context_parts(context: Any) -> tuple[Any, Any]:
    if not isinstance(context, dict):
        return None, None
    return context.get("service"), context.get("session")


def _session_id_of(context: Any) -> str | None:
    """从执行上下文取发起会话 id（``context["session"].session_id``）。"""
    if not isinstance(context, dict):
        return None
    session = context.get("session")
    if session is None:
        return None
    session_id = getattr(session, "session_id", None)
    if not isinstance(session_id, str) or not session_id.strip():
        return None
    return session_id.strip()


def _session_is_child(context: Any) -> bool:
    """深防：``context["session"]`` 为子会话（parent_id / metadata.task_depth）。

    用户可见面以「子会话不暴露 question」为准；此处仅兜底伪造调用，不阻塞。
    """
    if not isinstance(context, dict):
        return False
    session = context.get("session")
    if session is None:
        return False
    if str(getattr(session, "parent_id", "") or ""):
        return True
    metadata = getattr(session, "metadata", None)
    if isinstance(metadata, dict):
        try:
            return int(metadata.get("task_depth", 0) or 0) > 0
        except (TypeError, ValueError):
            return False
    return False


def _bridge_base_from_port(port: int) -> str:
    return f"http://{DEFAULT_BRIDGE_HOST}:{int(port)}"


def _coerce_bridge_port(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if 0 < value < 65536 else None
    if isinstance(value, str):
        text = value.strip()
        if text.isdigit():
            port = int(text)
            return port if 0 < port < 65536 else None
    return None


def _extract_bridge_port(payload: Any) -> int | None:
    """兼容三种形态：``bridge: <int>`` / ``bridge: {port}`` / ``ports.bridge: <int>``。"""
    if not isinstance(payload, dict):
        return None
    direct = payload.get("bridge")
    port = _coerce_bridge_port(direct)
    if port is not None:
        return port
    if isinstance(direct, dict):
        port = _coerce_bridge_port(direct.get("port"))
        if port is not None:
            return port
    ports = payload.get("ports")
    if isinstance(ports, dict):
        port = _coerce_bridge_port(ports.get("bridge"))
        if port is not None:
            return port
    return None


def _read_bridge_port_payload(path: Any) -> dict | None:
    try:
        with open(str(path), "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except Exception:  # noqa: BLE001 - 文件缺失/解析失败一律降级到下一级
        return None
    return payload if isinstance(payload, dict) else None


def _read_bridge_port_file(path: Any) -> int | None:
    return _extract_bridge_port(_read_bridge_port_payload(path))


_RUNTIME_PORTS_NAME_RE = re.compile(r"runtime_ports_(.+)\.json$")


def _runtime_ports_file_tag(path: Any) -> str | None:
    """从 runtime_ports 文件推导实例标签：内容 ``instanceTag`` 优先，其次文件名。"""
    payload = _read_bridge_port_payload(path)
    if payload is not None:
        raw = payload.get("instanceTag")
        if isinstance(raw, str) and raw.strip():
            return raw.strip()
    name = os.path.basename(str(path))
    match = _RUNTIME_PORTS_NAME_RE.search(name)
    if match:
        tag = match.group(1).strip()
        if tag and tag not in (".", ".."):
            return tag
    return None


def _truth_instance_tag() -> str | None:
    """从 ``EUREKA_TRUTH_DB`` 推导本实例标签（dev-N / tag）；无可推导返回 None。"""
    truth_db = (os.environ.get(ENV_TRUTH_DB) or "").strip()
    if not truth_db:
        return None
    _, _, tag = _instances_anchor(truth_db)
    return tag


def _runtime_ports_file_ownership(path: Any) -> tuple[bool, str]:
    """校验 ``EUREKA_RUNTIME_PORTS_FILE`` 归属。

    返回 ``(adopt, source)``：两边都有标签且不一致 → ``(False, mismatch)``（忽略、回落下一级）；
    两边都有且一致 → ``(True, runtime_ports_file)``；无法判定（任一侧无标签）→
    ``(True, runtime_ports_file_unverified)``。
    """
    file_tag = _runtime_ports_file_tag(path)
    truth_tag = _truth_instance_tag()
    if file_tag and truth_tag:
        if file_tag != truth_tag:
            return False, "runtime_ports_file_mismatch"
        return True, "runtime_ports_file"
    return True, "runtime_ports_file_unverified"



def _instances_anchor(truth_db: str) -> tuple[Path | None, int | None, str | None]:
    """从 truth db 路径推导 (实例目录, offset N, tag)。"""
    match = _INSTANCE_DEV_RE.search(truth_db)
    if match:
        offset = int(match.group(1))
        return Path(truth_db[:match.end()]), offset, f"dev-{offset}"
    match = _INSTANCE_TAG_RE.search(truth_db)
    if match:
        tag = match.group(1)
        if tag and tag not in (".", ".."):
            return Path(truth_db[:match.end()]), None, tag
    return None, None, None


def _candidate_bridge_dirs(instance_dir: Path) -> list[Path]:
    """实例目录 → 父目录 → 祖父目录（真实布局 runtime_ports 常落 runtime 根）。"""
    dirs: list[Path] = []
    current = instance_dir
    for _ in range(3):
        if current not in dirs:
            dirs.append(current)
        parent = current.parent
        if parent == current:
            break
        current = parent
    return dirs


def _resolve_governance_bridge_base_with_source() -> tuple[str, str]:
    """多级解析桥址，返回 ``(base_url, source)``；任何一级异常都降级到下一级。"""
    try:
        explicit = (os.environ.get(ENV_BRIDGE_BASE_URL) or "").strip()
        if explicit:
            return explicit.rstrip("/"), "env_base_url"
    except Exception:  # noqa: BLE001
        pass
    try:
        port = _coerce_bridge_port((os.environ.get(ENV_BRIDGE_PORT) or "").strip())
        if port is not None:
            return _bridge_base_from_port(port), "env_port"
    except Exception:  # noqa: BLE001
        pass
    try:
        rp_file = (os.environ.get(ENV_RUNTIME_PORTS_FILE) or "").strip()
        if rp_file:
            port = _read_bridge_port_file(rp_file)
            if port is not None:
                adopt, source = _runtime_ports_file_ownership(rp_file)
                if adopt:
                    return _bridge_base_from_port(port), source
    except Exception:  # noqa: BLE001
        pass
    try:
        truth_db = (os.environ.get(ENV_TRUTH_DB) or "").strip()
        if truth_db:
            instance_dir, offset, tag = _instances_anchor(truth_db)
            if instance_dir is not None:
                names: list[str] = []
                if offset is not None:
                    names.append(f"runtime_ports_dev-{offset}.json")
                elif tag:
                    names.append(f"runtime_ports_{tag}.json")
                dirs = _candidate_bridge_dirs(instance_dir)
                for directory in dirs:
                    for name in names:
                        port = _read_bridge_port_file(directory / name)
                        if port is not None:
                            return _bridge_base_from_port(port), "truth_db_runtime_ports"
                # 通用 runtime_ports.json：仅实例目录 / 父目录（避免误取 dev-default 投影）
                for directory in dirs[:2]:
                    port = _read_bridge_port_file(directory / "runtime_ports.json")
                    if port is not None:
                        return _bridge_base_from_port(port), "truth_db_runtime_ports"
                if offset is not None:
                    return _bridge_base_from_port(8770 + offset), "derived"
    except Exception:  # noqa: BLE001
        pass
    return _bridge_base_from_port(int(DEFAULT_BRIDGE_PORT)), "default"


def _resolve_governance_bridge_base() -> str:
    """治理/文件桥址（多级）：BASE_URL > PORT > RUNTIME_PORTS_FILE > TRUTH_DB 推导 > 8770。"""
    return _resolve_governance_bridge_base_with_source()[0]


def _governance_status_message(status: str) -> str:
    messages = {
        "awaiting_human": "上交已受理，等待人类裁决",
        "decision_approved": "人类已批准，等待治理代理调度",
        "dispatching": "治理代理正在调度",
        "executing": "治理代理正在执行",
        "execution_succeeded": "治理代理执行成功",
        "execution_failed": "治理代理执行失败",
        "recovery_required": "执行状态需要人工恢复处理",
        "rejected": "人类已拒绝",
    }
    return messages.get(status, f"收到未识别的治理状态：{status}")


# ------------------------------------------------------- 治理文件工具 辅助函数
def _agent_of(context: Any) -> str | None:
    """从执行上下文取 agent（``context["session"].agent``）；缺失/空/未知返回 None。"""
    if not isinstance(context, dict):
        return None
    session = context.get("session")
    if session is None:
        return None
    agent = getattr(session, "agent", None)
    if not isinstance(agent, str) or not agent.strip():
        return None
    return agent.strip()


def _repo_root_path() -> Path:
    raw = CURRENT_REPO_ROOT.get() or REPO_ROOT
    return Path(raw).resolve()


def _relative_posix(resolved: Path, root: Path) -> str:
    """仓库根内相对路径（posix 形式，用于前缀权限判定）。"""
    try:
        return resolved.relative_to(root).as_posix()
    except ValueError:  # 已由 _resolve_in_root 拦截；防御性回退
        return ""


def _has_prefix(rel: str, prefixes: tuple[str, ...]) -> bool:
    return any(rel.startswith(prefix) for prefix in prefixes)


def _resolve_in_root(raw: Any) -> tuple[Path | None, str | None]:
    """把相对/绝对路径解析到仓库根内；越界（``..`` / symlink / 出仓绝对路径）→ 拒绝。"""
    if not isinstance(raw, str) or not raw.strip():
        return None, "tool_bad_arguments"
    root = _repo_root_path()
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / raw
    try:
        resolved = candidate.resolve()
    except (OSError, RuntimeError):
        return None, "path_not_allowed"
    if resolved != root and root not in resolved.parents:
        return None, "path_not_allowed"
    return resolved, None


def _read_allowed(agent: str, rel: str) -> bool:
    """read 权限（G-TOOL-1）：所有 agent 全仓可读；边界仅由 ``_resolve_in_root`` 保证。"""
    return True


def _public_write_denied(name: str, agent: str, rel: str) -> dict | None:
    """非 Geass 写 ``public/**`` → 拒绝；返回可行动反馈（Geass + s0601）。"""
    if rel and _has_prefix(rel, (PUBLIC_WRITE_PREFIX,)) and agent != "Geass":
        return _error(
            name, "path_not_allowed",
            f"public/ 是受保护契约目录，写入须经 Geass（s0601 流程）；"
            f"agent={agent} 无权直写 {rel}。正路：用 governance_submit 上交契约变更，"
            f"或请 Geass 执行写入。")
    return None


def _write_target(name: str, raw_path: Any,
                  agent: str) -> tuple[Path | None, str, dict | None]:
    """解析写目标 + public/ 保护 + 目录/父目录校验（write / edit / patch 共用）。"""
    resolved, err = _resolve_in_root(raw_path)
    if err is not None:
        return None, "", _error(name, err, "路径非法或越出仓库根")
    assert resolved is not None
    rel = _relative_posix(resolved, _repo_root_path())
    denied = _public_write_denied(name, agent, rel)
    if denied is not None:
        return None, rel, denied
    if resolved.is_dir():
        return None, rel, _error(name, "path_not_allowed", "目标是目录，不能写")
    if not resolved.parent.is_dir():
        return None, rel, _error(name, "path_not_allowed", "父目录不存在")
    return resolved, rel, None


def _atomic_write(name: str, resolved: Path, data: bytes) -> dict | None:
    """同目录 temp -> fsync -> os.replace；失败删除 temp、原文件不变。"""
    parent = resolved.parent
    tmp_path = ""
    try:
        fd, tmp_path = tempfile.mkstemp(dir=str(parent), prefix=".eureka_write_", suffix=".tmp")
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        _os_replace(tmp_path, str(resolved))
        tmp_path = ""
    except Exception as exc:  # noqa: BLE001 - 工具面永不抛
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        return _error(name, "write_failed", f"{type(exc).__name__}: {exc}")
    return None


# --------------------------------------------------------------- read / write
def _run_echo(parsed: dict, context: Any, name: str) -> dict:
    """f701_echo 纯回显（测试专用；生产不下发，仅 EUREKA_TEST_TOOL_F701=1 可达）。"""
    text = parsed.get("text")
    if not isinstance(text, str):
        return {"ok": False, "error_code": "tool_bad_arguments", "name": name}
    return {"ok": True, "name": name, "content": {"text": text}}


_READ_ENCODINGS = ("auto", "utf-8", "native")
_READ_BINARY_HINT = ("content looks binary or cannot be decoded as requested; text is empty. "
                     "Use grep/glob/list to scan or a bash script to process it.")


def _read_options_error(parsed: dict) -> str | None:
    """read v2 参数校验（additive）：offset / limit / line_numbers / encoding。"""
    offset = parsed.get("offset", 0)
    if offset is None:
        offset = 0
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        return "offset 必须是 >=0 的整数"
    limit = parsed.get("limit")
    if limit is not None and (isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0):
        return "limit 必须是 >0 的整数"
    if not isinstance(parsed.get("line_numbers", False), bool):
        return "line_numbers 必须是布尔值"
    encoding = parsed.get("encoding", "auto")
    if not isinstance(encoding, str) or encoding not in _READ_ENCODINGS:
        return "encoding 必须是 auto|utf-8|native"
    return None


def _normalize_read_encoding(name: str) -> str:
    """把共享编码层名映射为 read 契约既有的可读别名（兼容 gbk/mbcs 记账）。

    ``encoding_utils`` 把 GBK 识别为 ``gb18030``（超集）；read 既有契约在 Windows
    上以平台默认 ``mbcs``（cp936/gbk）记账，这里保持该可读别名不变。
    """
    if name == "gb18030" and os.name == "nt":
        return _console_fallback_encoding()
    return name


_READ_UNCERTAIN_WARNING = (
    "encoding uncertain: undecodable bytes were replaced with U+FFFD "
    "(bytes replaced) in the read window")


def _decode_read_bytes_ex(
        data: bytes, encoding: str) -> tuple[str, str, str | None, str | None, bool, str]:
    """read v2 解码 → 6 元组含置信度 ``confidence ∈ {"high","low"}``。

    auto：共享层 :func:`encoding_utils.decode_text` 探测（BOM / 严格 utf-8 /
    无 BOM UTF-16 启发 / gb18030 / big5 / mbcs / latin-1；二进制即 ``is_binary``）；
    utf-8 / native：按指定编码严格解码，失败返回空文本 + 错误原因（``is_binary=False``，
    交由调用方的 decode_error 分支处理）。

    ``confidence`` 口径（冻结）：``high`` = 解码器可信（``Decoded.confident``）；
    ``low`` = 不可信（latin-1 兜底 / 二进制 / 显式解码失败）或解码文本含替换符
    ``\\ufffd``（此时补一条明确 warning）。
    """
    if encoding == "utf-8":
        used = "utf-8-sig" if data.startswith(b"\xef\xbb\xbf") else "utf-8"
        try:
            text = data.decode(used)
        except UnicodeDecodeError as exc:
            return "", used, f"not valid {used}: {exc.reason}", None, False, "low"
        return text, used, None, None, False, "high"
    if encoding == "native":
        used = _console_fallback_encoding()
        try:
            text = data.decode(used)
        except (UnicodeDecodeError, LookupError) as exc:
            return "", str(used), f"not valid {used}: {exc}", None, False, "low"
        return text, used, None, None, False, "high"
    decoded = encoding_utils.decode_text(data)
    if decoded.is_binary:
        return "", "binary", None, decoded.warning, True, "low"
    confidence = "high" if decoded.confident else "low"
    warning = decoded.warning
    if "\ufffd" in decoded.text:
        confidence = "low"
        if not warning:
            warning = _READ_UNCERTAIN_WARNING
    return (decoded.text, _normalize_read_encoding(decoded.encoding), None,
            warning, False, confidence)


def _decode_read_bytes(data: bytes, encoding: str) -> tuple[str, str, str | None, str | None, bool]:
    """read v2 解码 → ``(text, encoding_used, decode_error, warning, is_binary)``。

    向后兼容薄包装（报告 D3 与既有测试直接调 5 元组）；置信度见
    :func:`_decode_read_bytes_ex`。
    """
    text, used, decode_error, warning, is_binary, _confidence = (
        _decode_read_bytes_ex(data, encoding))
    return text, used, decode_error, warning, is_binary


def _looks_binary(data: bytes, text: str) -> bool:
    """防御性二进制启发（UTF-16/32 安全）：以解码文本质量为主判据。

    NUL 字节本身不再是二进制证据——UTF-16/32 文本天然含 NUL；只有当已解码文本出现
    高比例替换符 / 控制字符，或文本为空且无 UTF-16/32 BOM 却含 NUL 时才判二进制。
    主判定已由 ``encoding_utils.decode_text().is_binary`` 承担，本函数仅作防御。
    """
    if text:
        if "\ufffd" in text:
            return text.count("\ufffd") / len(text) > 0.05
        sample = text[:4096]
        control = sum(1 for ch in sample
                      if (ord(ch) < 32 and ch not in "\t\n\r\f\b") or ord(ch) == 0x7F)
        return bool(sample) and control / len(sample) > 0.30
    if data.startswith((b"\x00\x00\xfe\xff", b"\xff\xfe\x00\x00",
                        b"\xfe\xff", b"\xff\xfe")):
        return False
    return b"\x00" in data


def _slice_read_text(text: str, offset: int, limit: int | None,
                     line_numbers: bool) -> tuple[str, int, bool]:
    """按行截取 → ``(body, lines_total, truncated)``；``body`` 保留原换行。"""
    lines = text.splitlines(keepends=True)
    total = len(lines)
    start = offset
    end = total if limit is None else start + limit
    selected = lines[start:end]
    if line_numbers:
        body = "".join(f"{start + index + 1}: {line}"
                       for index, line in enumerate(selected))
    else:
        body = "".join(selected)
    truncated = end < total
    return body, total, truncated

def _run_read(parsed: dict, context: Any, name: str) -> dict:
    agent = _agent_of(context)
    if agent is None:
        return _error(name, "tool_not_allowed", "缺少可判定的 agent 上下文")
    option_error = _read_options_error(parsed)
    if option_error is not None:
        return _error(name, "tool_bad_arguments", option_error)
    offset = parsed.get("offset")
    offset = 0 if offset is None else int(offset)
    limit = parsed.get("limit")
    limit = None if limit is None else int(limit)
    if limit is not None:
        limit = min(limit, READ_LIMIT_CAP)  # 契约：limit cap 2000
    line_numbers = bool(parsed.get("line_numbers", False))
    encoding = parsed.get("encoding") or "auto"
    resolved, err = _resolve_in_root(parsed.get("path"))
    if err is not None:
        return _error(name, err, "路径非法或越出仓库根")
    assert resolved is not None
    root = _repo_root_path()
    rel = _relative_posix(resolved, root)
    if not rel or not _read_allowed(agent, rel):
        return _error(name, "path_not_allowed", f"agent={agent} 无权读取 {rel or '?'}")
    if resolved.is_dir():
        return _error(name, "path_not_allowed", "目标是目录，不是文件")
    if not resolved.is_file():
        return _error(name, "file_not_found", rel)
    try:
        size = resolved.stat().st_size
    except OSError as exc:
        return _error(name, "read_failed", f"{type(exc).__name__}: {exc}")
    if size > MAX_READ_BYTES:
        # 大文件不再报 file_too_large：改为分页可读（流式，内存有界）。
        win = _read_windowed(
            resolved, offset, limit if limit is not None else READ_DEFAULT_LIMIT,
            line_numbers=line_numbers)
        if "error" in win:
            return _error(name, "read_failed", win["error"])
        encoding_used = win.get("encoding_used") or "utf-8"
        if win.get("is_binary"):
            binary_content = {
                "path": rel, "text": "", "binary": True, "hint": _READ_BINARY_HINT,
                "lines_total": 0, "offset": offset, "limit": limit,
                "truncated": False, "next_offset": None,
                "encoding_used": encoding_used,
                "confidence": win.get("confidence", "low")}
            if win.get("warning"):
                binary_content["warning"] = win["warning"]
            return {"ok": True, "name": name, "content": binary_content}
        large_content = {
            "path": rel, "text": win["text"], "lines_total": win["total_lines"],
            "offset": offset, "limit": win["limit"], "truncated": win["truncated"],
            "next_offset": win["next_offset"], "encoding_used": encoding_used,
            "total_lines_known": win["total_known"], "large_file": True,
            "confidence": win.get("confidence", "high")}
        if win.get("warning"):
            large_content["warning"] = win["warning"]
        return {"ok": True, "name": name, "content": large_content}
    try:
        data = resolved.read_bytes()
    except OSError as exc:
        return _error(name, "read_failed", f"{type(exc).__name__}: {exc}")
    (text, encoding_used, decode_error, warning,
     is_binary, confidence) = _decode_read_bytes_ex(data, encoding)
    if is_binary or decode_error is not None:
        hint = _READ_BINARY_HINT if decode_error is None else f"{_READ_BINARY_HINT} ({decode_error})"
        binary_content = {
            "path": rel, "text": "", "binary": True, "hint": hint,
            "lines_total": 0, "offset": offset, "limit": limit,
            "truncated": False, "next_offset": None, "encoding_used": encoding_used,
            "confidence": "low"}
        if warning:
            binary_content["warning"] = warning
        return {"ok": True, "name": name, "content": binary_content}
    body, lines_total, truncated = _slice_read_text(text, offset, limit, line_numbers)
    # 兼容既有 P2 契约：offset 越界（> 总行数）仍标记 truncated=True，与末页
    # （end == total → False）区分；next_offset 仍按 end < lines_total 口径。
    if offset > lines_total:
        truncated = True
    end = lines_total if limit is None else min(lines_total, offset + limit)
    next_offset = end if end < lines_total else None
    content = {"path": rel, "text": body, "lines_total": lines_total, "offset": offset,
               "limit": limit, "truncated": truncated, "next_offset": next_offset,
               "encoding_used": encoding_used, "confidence": confidence}
    if warning:
        content["warning"] = warning
    return {"ok": True, "name": name, "content": content}


def _read_decoded_target(resolved: Path) -> tuple[encoding_utils.Decoded | None, OSError | None]:
    """读取目标文件 bytes 并交给共享编码层探测（write / edit / patch 共用）。

    OSError 原样返回由调用方映射为各自的失败语义（工具面永不抛）。
    """
    try:
        raw = resolved.read_bytes()
    except OSError as exc:
        return None, exc
    return encoding_utils.decode_text(raw), None


# --------------------------------------------------------------- EOL 保真 helper
# 不变量 1（冻结）：逐行保留原始换行；新增行用「文件主导 EOL」。
def _split_keepends(text: str) -> list[str]:
    """按行切分并保留各自终止符（\\r\\n / \\n / \\r 原样）。"""
    return text.splitlines(keepends=True)


def _dominant_eol(text: str) -> str:
    """文件主导换行：``\\r\\n`` 当且仅当 crlf_count > lf_only_count，否则 ``\\n``。"""
    crlf_count = text.count("\r\n")
    lf_only_count = text.count("\n") - crlf_count
    return "\r\n" if crlf_count > lf_only_count else "\n"


def _normalize_newlines(text: str, eol: str) -> str:
    """把 CRLF / CR / LF 统一归一为指定 ``eol``（``\\r\\n`` 或 ``\\n``）。"""
    if eol not in ("\r\n", "\n"):
        eol = "\n"
    unified = text.replace("\r\n", "\n").replace("\r", "\n")
    if eol == "\n":
        return unified
    return unified.replace("\n", "\r\n")


def _strip_line_eol(line: str) -> str:
    """去掉单行末尾终止符（仅 \\r\\n / \\n / \\r），用于与补丁上下文比对。"""
    if line.endswith("\r\n"):
        return line[:-2]
    if line.endswith("\n") or line.endswith("\r"):
        return line[:-1]
    return line


_WRITE_ENCODING_ALIASES = {
    "utf-8": "utf-8", "utf8": "utf-8",
    "utf-8-sig": "utf-8-sig",
    "gbk": "gbk", "gb18030": "gb18030", "gb2312": "gb18030",
    "big5": "big5",
    "latin-1": "latin-1", "latin1": "latin-1", "iso-8859-1": "latin-1",
    "utf-16": "utf-16", "utf-16-le": "utf-16-le", "utf-16-be": "utf-16-be",
    "utf-32": "utf-32", "ascii": "ascii",
}


def _resolve_write_encoding(raw: str) -> str | None:
    """把 ``encoding`` 参数解析成具体 codec；``native`` → 平台默认；未知返回 None。"""
    key = raw.strip().lower()
    if key in ("native", "mbcs", "locale"):
        return _console_fallback_encoding()
    codec = _WRITE_ENCODING_ALIASES.get(key, raw)
    try:
        codecs.lookup(codec)
    except LookupError:
        return None
    return codec


def _encode_with_codec(text: str, codec: str) -> tuple[bytes | None, str | None]:
    """按指定 codec 严格编码；不可表示返回 ``(None, 原因)``。"""
    try:
        return text.encode(codec), None
    except (UnicodeEncodeError, LookupError) as exc:
        return None, f"content cannot be encoded as {codec!r}: {exc}"


def _run_write(parsed: dict, context: Any, name: str) -> dict:
    agent = _agent_of(context)
    if agent is None:
        return _error(name, "tool_not_allowed", "缺少可判定的 agent 上下文")
    content = parsed.get("content")
    if not isinstance(content, str):
        return _error(name, "tool_bad_arguments", "content 必须是字符串")
    force = bool(parsed.get("force", False))
    encoding_arg = parsed.get("encoding")
    if encoding_arg is not None and (not isinstance(encoding_arg, str) or not encoding_arg):
        return _error(name, "tool_bad_arguments", "encoding 必须是非空字符串")
    explicit_codec: str | None = None
    if isinstance(encoding_arg, str):
        explicit_codec = _resolve_write_encoding(encoding_arg)
        if explicit_codec is None:
            return _error(name, "tool_bad_arguments",
                          f"未知 encoding={encoding_arg!r}；可用 utf-8/gbk/gb18030/native/utf-16 等")
    resolved, rel, err = _write_target(name, parsed.get("path"), agent)
    if err is not None:
        return err
    assert resolved is not None
    note = None
    if not resolved.is_file():
        if explicit_codec is not None:
            data, enc_err = _encode_with_codec(content, explicit_codec)
            if enc_err is not None:
                return _error(name, "encoding_unrepresentable", enc_err)
            assert data is not None
            encoding = explicit_codec
        else:
            data = encoding_utils.encode_new(content)
            encoding = "utf-8"
    else:
        decoded, read_err = _read_decoded_target(resolved)
        if read_err is not None:
            return _error(name, "write_failed",
                          f"{type(read_err).__name__}: {read_err}")
        assert decoded is not None
        # 二进制默认拒绝（不变量 3）：仅 force=true 或显式 encoding= 才可覆盖。
        if decoded.is_binary and not force and explicit_codec is None:
            return _error(
                name, "binary_overwrite_refused",
                f"{rel} 是二进制；传 force=true 或显式 encoding=\"utf-8\" 才能覆盖")
        if explicit_codec is not None:
            # 显式 encoding 逃生口（H8）：文本按主导 EOL 归一再按指定 codec 落盘。
            normalized = content if decoded.is_binary else _normalize_newlines(
                content, _dominant_eol(decoded.text))
            data, enc_err = _encode_with_codec(normalized, explicit_codec)
            if enc_err is not None:
                return _error(name, "encoding_unrepresentable", enc_err)
            assert data is not None
            encoding = explicit_codec
            if decoded.is_binary:
                note = f"binary target overwritten as {explicit_codec}"
        elif decoded.is_binary or force:
            # force 覆盖二进制：以 utf-8 写入（文本目标仍保 EOL / 原编码）。
            if decoded.is_binary:
                data = encoding_utils.encode_new(content)
                encoding = "utf-8"
                note = "binary target overwritten as utf-8 (force=true)"
            else:
                normalized = _normalize_newlines(content, _dominant_eol(decoded.text))
                try:
                    data = encoding_utils.encode_like(normalized, decoded)
                except encoding_utils.EncodingError as exc:
                    return _error(name, "encoding_unrepresentable", exc.message)
                encoding = decoded.encoding
        else:
            # 普通文本文件：按文件主导 EOL 归一回写（原 CRLF 写后仍全 CRLF；保 BOM）。
            normalized = _normalize_newlines(content, _dominant_eol(decoded.text))
            try:
                data = encoding_utils.encode_like(normalized, decoded)
            except encoding_utils.EncodingError as exc:
                return _error(
                    name, "encoding_unrepresentable",
                    f"{exc.message}；如确需改用其他编码，请传 encoding=...（如 utf-8/gb18030）")
            encoding = decoded.encoding
    if len(data) > MAX_WRITE_BYTES:
        return _error(name, "file_too_large", f"{len(data)} > {MAX_WRITE_BYTES}")
    atomic_err = _atomic_write(name, resolved, data)
    if atomic_err is not None:
        return atomic_err
    result_content: dict = {"path": rel, "bytes": len(data), "encoding": encoding,
                            "tool_impl_version": TOOL_IMPL_VERSION}
    if note is not None:
        result_content["encoding_note"] = note
    return {"ok": True, "name": name, "content": result_content}


def _run_edit(parsed: dict, context: Any, name: str) -> dict:
    agent = _agent_of(context)
    if agent is None:
        return _error(name, "tool_not_allowed", "缺少可判定的 agent 上下文")
    old = parsed.get("oldString")
    new = parsed.get("newString")
    if not isinstance(old, str) or not old:
        return _error(name, "tool_bad_arguments", "oldString 必须是非空字符串")
    if not isinstance(new, str):
        return _error(name, "tool_bad_arguments", "newString 必须是字符串")
    replace_all = bool(parsed.get("replaceAll", False))
    resolved, rel, err = _write_target(name, parsed.get("path"), agent)
    if err is not None:
        return err
    assert resolved is not None
    if not resolved.is_file():
        return _error(name, "file_not_found", rel)
    decoded, read_err = _read_decoded_target(resolved)
    if read_err is not None:
        return _error(name, "edit_failed", f"{type(read_err).__name__}: {read_err}")
    assert decoded is not None
    if decoded.is_binary:
        return _error(name, "encoding_binary",
                      "目标是二进制文件，不能用 edit；请用 write 重建或改用 bash")
    if not decoded.confident:
        return _error(name, "encoding_undetected",
                      "目标编码无法可靠判定（低置信），拒绝就地改写以防乱码；请用 write 明确重建")
    text = decoded.text
    eol = _dominant_eol(text)
    # EOL 归一匹配（不变量 1）：原样 / 全 CRLF / 全 LF 三种 old 变体依次匹配，
    # 支持「纯 CRLF 文件的多行 oldString 使用 \n 书写」。
    variants: list[str] = []
    for candidate in (old, _normalize_newlines(old, "\r\n"), _normalize_newlines(old, "\n")):
        if candidate and candidate not in variants:
            variants.append(candidate)
    matched_old: str | None = None
    for candidate in variants:
        if text.count(candidate):
            matched_old = candidate
            break
    if matched_old is None:
        detail = f"未在 {rel} 中找到 oldString"
        if eol == "\r\n":
            detail += "（文件使用 CRLF 换行；请把 oldString 的换行写成 CRLF，或改用 patch）"
        return _error(name, "edit_no_match", detail)
    count = text.count(matched_old)
    if count > 1 and not replace_all:
        return _error(name, "edit_multiple_matches",
                      f"oldString 在 {rel} 中出现 {count} 次；请提供更长上下文或 replaceAll=true")
    replacements = count if replace_all else 1
    # 新增内容按文件主导 EOL 归一；未触碰行保持原 EOL（只替换命中片段）。
    normalized_new = _normalize_newlines(new, eol)
    updated = (text.replace(matched_old, normalized_new) if replace_all
               else text.replace(matched_old, normalized_new, 1))
    try:
        data = encoding_utils.encode_like(updated, decoded)
    except encoding_utils.EncodingError as exc:
        return _error(name, "encoding_unrepresentable", exc.message)
    if len(data) > MAX_WRITE_BYTES:
        return _error(name, "file_too_large", f"{len(data)} > {MAX_WRITE_BYTES}")
    atomic_err = _atomic_write(name, resolved, data)
    if atomic_err is not None:
        return atomic_err
    return {"ok": True, "name": name,
            "content": {"path": rel, "replacements": replacements,
                        "bytes": len(data), "encoding": decoded.encoding,
                        "tool_impl_version": TOOL_IMPL_VERSION}}


_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


class _PatchError(Exception):
    """unified diff 解析/应用失败（带 typed error code）。"""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail


def _strip_diff_path(raw: str) -> str | None:
    text = raw.strip()
    if "\t" in text:
        text = text.split("\t", 1)[0].strip()
    if text.startswith("a/") or text.startswith("b/"):
        text = text[2:]
    if text == "/dev/null" or not text:
        return None
    return text


def _hunk_complete(hunk: dict) -> bool:
    old_seen = sum(1 for tag, _ in hunk["lines"] if tag in (" ", "-"))
    new_seen = sum(1 for tag, _ in hunk["lines"] if tag in (" ", "+"))
    return old_seen >= hunk["old_count"] and new_seen >= hunk["new_count"]


def _parse_unified_diff(patch_text: str) -> tuple[list[str], list[dict]]:
    """最小 unified diff 解析：``---/+++`` 头 + ``@@`` hunk；不完整即 ``patch_parse_error``。"""
    lines = patch_text.splitlines()
    files: list[str] = []
    hunks: list[dict] = []
    current: dict | None = None
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("--- "):
            if index + 1 >= len(lines) or not lines[index + 1].startswith("+++ "):
                raise _PatchError("patch_parse_error", "--- 行后缺少 +++ 行")
            old_path = _strip_diff_path(line[4:])
            new_path = _strip_diff_path(lines[index + 1][4:])
            target = new_path or old_path
            if target is None:
                raise _PatchError("patch_parse_error", "不支持删除文件 / 空路径的补丁")
            files.append(target)
            index += 2
            continue
        match = _HUNK_RE.match(line)
        if match:
            current = {
                "old_start": int(match.group(1)),
                "old_count": int(match.group(2) or "1"),
                "new_start": int(match.group(3)),
                "new_count": int(match.group(4) or "1"),
                "lines": [],
            }
            hunks.append(current)
            index += 1
            continue
        if current is not None and not _hunk_complete(current):
            if line[:1] in (" ", "-", "+"):
                current["lines"].append((line[0], line[1:]))
                index += 1
                continue
            if line.startswith("\\"):
                index += 1
                continue
            if line == "":
                current["lines"].append((" ", ""))
                index += 1
                continue
        elif current is not None and _hunk_complete(current):
            current = None
            continue
        raise _PatchError("patch_parse_error", f"无法解析补丁行：{line[:80]}")
    if not hunks:
        raise _PatchError("patch_parse_error", "补丁不含任何 @@ hunk")
    return files, hunks


def _apply_hunks(original: str, hunks: list[dict]) -> tuple[str | None, str | None]:
    """把 hunk 应用到原始文本；上下文/删除行不匹配 → 返回失败原因（不改原文件）。

    逐行保留原始终止符（不变量 1）：上下文/保留行沿用原行 EOL，``+`` 行用文件主导
    EOL；原文件无尾换行则末尾保持无尾。禁止 ``ending.join(splitlines())`` 整文件归一。
    """
    eol = _dominant_eol(original)
    trailing = original == "" or original.endswith(("\n", "\r"))
    lines = _split_keepends(original)
    result: list[str] = []
    cursor = 0
    for hunk in hunks:
        start = hunk["old_start"] - 1
        if start < 0:
            start = 0
        if start < cursor or start > len(lines):
            return None, f"hunk 起始行越界（第 {hunk['old_start']} 行）"
        result.extend(lines[cursor:start])
        cursor = start
        for tag, content in hunk["lines"]:
            if tag in (" ", "-"):
                if cursor >= len(lines) or _strip_line_eol(lines[cursor]) != content:
                    return None, f"第 {cursor + 1} 行与补丁上下文不匹配"
                if tag == " ":
                    result.append(lines[cursor])
                cursor += 1
            else:  # "+"
                result.append(content + eol)
    result.extend(lines[cursor:])
    text = "".join(result)
    if result and not trailing:
        if text.endswith("\r\n"):
            text = text[:-2]
        elif text.endswith(("\n", "\r")):
            text = text[:-1]
    return text, None


def _run_patch(parsed: dict, context: Any, name: str) -> dict:
    agent = _agent_of(context)
    if agent is None:
        return _error(name, "tool_not_allowed", "缺少可判定的 agent 上下文")
    patch_text = parsed.get("patch")
    if not isinstance(patch_text, str) or not patch_text.strip():
        return _error(name, "tool_bad_arguments", "patch 必须是非空字符串")
    try:
        files, hunks = _parse_unified_diff(patch_text)
    except _PatchError as exc:
        return _error(name, exc.code, exc.detail)
    if len(files) > 1:
        return _error(name, "patch_parse_error", "仅支持单文件补丁")
    header_path = files[0] if files else None
    path_arg = parsed.get("path")
    raw_path = path_arg if isinstance(path_arg, str) and path_arg.strip() else header_path
    if not raw_path:
        return _error(name, "patch_parse_error", "缺少目标路径（path 参数或 ---/+++ 头）")
    # path 参数与补丁头路径均须通过根内解析 + public/ 保护，且不得互相矛盾。
    target_rels: set[str] = set()
    for candidate in (path_arg, header_path):
        if not isinstance(candidate, str) or not candidate.strip():
            continue
        resolved_candidate, err_candidate = _resolve_in_root(candidate)
        if err_candidate is not None:
            return _error(name, "patch_parse_error", "补丁路径非法或越出仓库根")
        assert resolved_candidate is not None
        rel_candidate = _relative_posix(resolved_candidate, _repo_root_path())
        denied = _public_write_denied(name, agent, rel_candidate)
        if denied is not None:
            return denied
        target_rels.add(rel_candidate)
    if len(target_rels) > 1:
        return _error(name, "patch_parse_error", "path 参数与补丁头路径不一致")
    resolved, rel, err = _write_target(name, raw_path, agent)
    if err is not None:
        return err
    assert resolved is not None
    if not resolved.is_file():
        return _error(name, "file_not_found", rel)
    decoded, read_err = _read_decoded_target(resolved)
    if read_err is not None:
        return _error(name, "patch_apply_failed", f"{type(read_err).__name__}: {read_err}")
    assert decoded is not None
    if decoded.is_binary:
        return _error(name, "encoding_binary",
                      "目标是二进制文件，不能用 patch；请用 write 重建或改用 bash")
    if not decoded.confident:
        return _error(name, "encoding_undetected",
                      "目标编码无法可靠判定（低置信），拒绝就地改写以防乱码；请用 write 明确重建")
    original = decoded.text
    updated, failure = _apply_hunks(original, hunks)
    if failure is not None or updated is None:
        return _error(name, "patch_apply_failed", failure or "补丁应用失败")
    try:
        data = encoding_utils.encode_like(updated, decoded)
    except encoding_utils.EncodingError as exc:
        return _error(name, "encoding_unrepresentable", exc.message)
    if len(data) > MAX_WRITE_BYTES:
        return _error(name, "file_too_large", f"{len(data)} > {MAX_WRITE_BYTES}")
    atomic_err = _atomic_write(name, resolved, data)
    if atomic_err is not None:
        return atomic_err
    return {"ok": True, "name": name,
            "content": {"path": rel, "hunks": len(hunks),
                        "bytes": len(data), "encoding": decoded.encoding,
                        "tool_impl_version": TOOL_IMPL_VERSION}}


def _run_question(parsed: dict, context: Any, name: str) -> dict:
    questions = parsed.get("questions")
    if not isinstance(questions, list) or not questions:
        return _error(name, "tool_bad_arguments", "questions 必须是非空数组")
    for item in questions:
        if (not isinstance(item, dict)
                or not isinstance(item.get("question"), str)
                or not item["question"].strip()):
            return _error(name, "tool_bad_arguments",
                          "每个 question 须含非空 question 字段")
    if _session_is_child(context):
        # 深防：origin 为子会话时拒绝（用户可见面已不暴露该工具）；不阻塞。
        return _error(name, "tool_not_allowed", "question 仅根会话可用")
    try:
        import question_runtime  # 延迟导入：W3 落地前模块缺失
    except Exception:  # noqa: BLE001 - 运行时缺失 → typed error
        return _error(name, "question_unavailable",
                      "question 运行时未就绪（question_runtime 缺失；W3 负责）")
    ask = getattr(question_runtime, "ask", None)
    if not callable(ask):
        return _error(name, "question_unavailable", "question_runtime.ask 不可调用")
    try:
        answer = ask(context, questions)
    except Exception as exc:  # noqa: BLE001 - 工具面永不抛
        code = getattr(exc, "error_code", None) or "question_failed"
        return _error(name, str(code), f"{type(exc).__name__}: {exc}")
    if isinstance(answer, dict):
        return {"ok": True, "name": name, "content": answer}
    return {"ok": True, "name": name, "content": {"answers": answer}}



def _decode_console(raw: Any) -> str:
    """控制台输出解码（委托健壮解码）。"""
    return _decode_console_ex(raw)[0]


def _console_fallback_encoding() -> str:
    """平台默认控制台编码：Windows=mbcs；POSIX=locale 首选（通常 UTF-8）。"""
    if os.name == "nt":
        return "mbcs"
    try:
        return locale.getpreferredencoding(False) or "utf-8"
    except Exception:  # noqa: BLE001 - locale 查询异常 → UTF-8
        return "utf-8"


def _decode_console_ex(raw: Any) -> tuple[str, str]:
    """控制台输出解码并返回 ``(text, encoding)``（P0 additive，编码用于 ``decode_enc`` 记账）。

    探测：UTF-32/16/8 BOM → 严格 utf-8 / 平台默认 / gb18030 / big5 → utf-8 replace 兜底。
    """
    if not isinstance(raw, (bytes, bytearray)):
        return str(raw or ""), "text"
    data = bytes(raw)
    if data.startswith(b"\x00\x00\xfe\xff") or data.startswith(b"\xff\xfe\x00\x00"):
        try:
            return data.decode("utf-32"), "utf-32"
        except (UnicodeDecodeError, LookupError):
            pass
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        try:
            return data.decode("utf-16"), "utf-16"
        except (UnicodeDecodeError, LookupError):
            pass
    if data.startswith(b"\xef\xbb\xbf"):
        try:
            return data.decode("utf-8-sig"), "utf-8-sig"
        except (UnicodeDecodeError, LookupError):
            pass
    for encoding in ("utf-8", _console_fallback_encoding(), "gb18030", "big5"):
        try:
            return data.decode(encoding), encoding
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("utf-8", "replace"), "utf-8-replace"


def _kill_process(proc: subprocess.Popen, wait_timeout: float = 5.0) -> None:
    try:
        proc.kill()
    except Exception:  # noqa: BLE001 - 已退出 / 句柄失效
        pass
    try:
        proc.wait(timeout=wait_timeout)
    except Exception:  # noqa: BLE001
        pass


# --------------------------------------------- WP-C：Windows JobObject 进程树
# POSIX 下 creationflags 非 0 会 ValueError，故非 Windows 置 0。
_CREATE_SUSPENDED = 0x00000004 if os.name == "nt" else 0
_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION_CLASS = 9
_PROCESS_TERMINATE = 0x0001
_PROCESS_SET_QUOTA = 0x0100
_PROCESS_SUSPEND_RESUME = 0x0800
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_TH32CS_SNAPPROCESS = 0x00000002
_STILL_ACTIVE = 259
_WIN_JOB_API: dict | None = None
_WIN_JOB_API_READY = False


class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_int64),
        ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", ctypes.c_uint32),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", ctypes.c_uint32),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", ctypes.c_uint32),
        ("SchedulingClass", ctypes.c_uint32),
    ]


class _IO_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_uint64),
        ("WriteOperationCount", ctypes.c_uint64),
        ("OtherOperationCount", ctypes.c_uint64),
        ("ReadTransferCount", ctypes.c_uint64),
        ("WriteTransferCount", ctypes.c_uint64),
        ("OtherTransferCount", ctypes.c_uint64),
    ]


class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
        ("IoInfo", _IO_COUNTERS),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", ctypes.c_uint32),
        ("cntUsage", ctypes.c_uint32),
        ("th32ProcessID", ctypes.c_uint32),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", ctypes.c_uint32),
        ("cntThreads", ctypes.c_uint32),
        ("th32ParentProcessID", ctypes.c_uint32),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", ctypes.c_uint32),
        ("szExeFile", ctypes.c_wchar * 260),
    ]


class _FILETIME(ctypes.Structure):
    _fields_ = [
        ("dwLowDateTime", ctypes.c_uint32),
        ("dwHighDateTime", ctypes.c_uint32),
    ]


def _win_job_api() -> dict | None:
    """懒加载 Win32 JobObject / 进程枚举 API（非 Windows 返回 None）。"""
    global _WIN_JOB_API, _WIN_JOB_API_READY
    if _WIN_JOB_API_READY:
        return _WIN_JOB_API
    _WIN_JOB_API_READY = True
    if os.name != "nt":
        _WIN_JOB_API = None
        return None
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        ntdll = ctypes.WinDLL("ntdll", use_last_error=True)
        kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        kernel32.CreateJobObjectW.restype = ctypes.c_void_p
        kernel32.SetInformationJobObject.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
        kernel32.SetInformationJobObject.restype = ctypes.c_int
        kernel32.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        kernel32.AssignProcessToJobObject.restype = ctypes.c_int
        kernel32.TerminateJobObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        kernel32.TerminateJobObject.restype = ctypes.c_int
        kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.GetExitCodeProcess.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
        kernel32.GetExitCodeProcess.restype = ctypes.c_int
        kernel32.GetProcessTimes.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(_FILETIME), ctypes.POINTER(_FILETIME),
            ctypes.POINTER(_FILETIME), ctypes.POINTER(_FILETIME)]
        kernel32.GetProcessTimes.restype = ctypes.c_int
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel32.CloseHandle.restype = ctypes.c_int
        kernel32.CreateToolhelp32Snapshot.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
        kernel32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
        kernel32.Process32FirstW.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(_PROCESSENTRY32W)]
        kernel32.Process32FirstW.restype = ctypes.c_int
        kernel32.Process32NextW.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(_PROCESSENTRY32W)]
        kernel32.Process32NextW.restype = ctypes.c_int
        ntdll.NtResumeProcess.argtypes = [ctypes.c_void_p]
        ntdll.NtResumeProcess.restype = ctypes.c_long
        _WIN_JOB_API = {
            "CreateJobObjectW": kernel32.CreateJobObjectW,
            "SetInformationJobObject": kernel32.SetInformationJobObject,
            "AssignProcessToJobObject": kernel32.AssignProcessToJobObject,
            "TerminateJobObject": kernel32.TerminateJobObject,
            "OpenProcess": kernel32.OpenProcess,
            "GetExitCodeProcess": kernel32.GetExitCodeProcess,
            "GetProcessTimes": kernel32.GetProcessTimes,
            "CloseHandle": kernel32.CloseHandle,
            "CreateToolhelp32Snapshot": kernel32.CreateToolhelp32Snapshot,
            "Process32FirstW": kernel32.Process32FirstW,
            "Process32NextW": kernel32.Process32NextW,
            "NtResumeProcess": ntdll.NtResumeProcess,
        }
    except Exception:  # noqa: BLE001 - 旧系统 / API 缺失 → 回退 taskkill
        _WIN_JOB_API = None
    return _WIN_JOB_API


class _WinJobObject:
    """KILL_ON_JOB_CLOSE 作业对象：作业内全部进程随句柄关闭/显式 terminate 清零。"""

    def __init__(self, handle: int, api: dict) -> None:
        self._handle = handle
        self._api = api
        self._closed = False

    @classmethod
    def create(cls) -> "_WinJobObject | None":
        api = _win_job_api()
        if api is None:
            return None
        handle = api["CreateJobObjectW"](None, None)
        if not handle:
            return None
        info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        ok = api["SetInformationJobObject"](
            handle, _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION_CLASS,
            ctypes.byref(info), ctypes.sizeof(info))
        if not ok:
            api["CloseHandle"](handle)
            return None
        return cls(handle, api)

    def assign(self, pid: int) -> bool:
        if self._closed or not self._handle:
            return False
        process = self._api["OpenProcess"](
            _PROCESS_SET_QUOTA | _PROCESS_TERMINATE, False, int(pid))
        if not process:
            return False
        try:
            return bool(self._api["AssignProcessToJobObject"](self._handle, process))
        finally:
            self._api["CloseHandle"](process)

    def terminate(self) -> bool:
        if self._closed or not self._handle:
            return False
        return bool(self._api["TerminateJobObject"](self._handle, 1))

    def close(self) -> None:
        if self._handle and not self._closed:
            self._api["CloseHandle"](self._handle)
        self._handle = None
        self._closed = True


def _resume_process(pid: int) -> bool:
    """恢复 CREATE_SUSPENDED 主线程（作业已 assign 后调用），消除孙进程逃逸竞态。"""
    api = _win_job_api()
    if api is None:
        return False
    handle = api["OpenProcess"](_PROCESS_SUSPEND_RESUME, False, int(pid))
    if not handle:
        return False
    try:
        return api["NtResumeProcess"](handle) == 0
    except Exception:  # noqa: BLE001
        return False
    finally:
        api["CloseHandle"](handle)


def _descendant_pids(root_pid: int) -> list[int]:
    """Toolhelp 快照：root 的全部后代 PID（BFS，去重）。"""
    api = _win_job_api()
    if api is None:
        return []
    snapshot = api["CreateToolhelp32Snapshot"](_TH32CS_SNAPPROCESS, 0)
    if not snapshot:
        return []
    children: dict[int, list[int]] = {}
    try:
        entry = _PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
        ok = api["Process32FirstW"](snapshot, ctypes.byref(entry))
        while ok:
            children.setdefault(int(entry.th32ParentProcessID), []).append(
                int(entry.th32ProcessID))
            entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
            ok = api["Process32NextW"](snapshot, ctypes.byref(entry))
    except Exception:  # noqa: BLE001
        pass
    finally:
        api["CloseHandle"](snapshot)
    result: list[int] = []
    seen: set[int] = set()
    stack = list(children.get(int(root_pid), []))
    while stack:
        pid = stack.pop()
        if pid in seen:
            continue
        seen.add(pid)
        result.append(pid)
        stack.extend(children.get(pid, []))
    return result


def _pid_alive(pid: int) -> bool:
    """进程是否仍存活（Windows 用 GetExitCodeProcess；其他平台 os.kill(0)）。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        api = _win_job_api()
        if api is None:
            return False
        handle = api["OpenProcess"](_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_uint32(0)
            if not api["GetExitCodeProcess"](handle, ctypes.byref(code)):
                return False
            return code.value == _STILL_ACTIVE
        finally:
            api["CloseHandle"](handle)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _process_creation_time(pid: int) -> int | None:
    """进程创建时间（FILETIME 合成为 int）；不可得 → None（PID 复用判定 unknown）。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return None
    if pid <= 0 or os.name != "nt":
        return None
    api = _win_job_api()
    if api is None:
        return None
    handle = api["OpenProcess"](_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        creation = _FILETIME()
        exit_time = _FILETIME()
        kernel_time = _FILETIME()
        user_time = _FILETIME()
        ok = api["GetProcessTimes"](
            handle, ctypes.byref(creation), ctypes.byref(exit_time),
            ctypes.byref(kernel_time), ctypes.byref(user_time))
        if not ok:
            return None
        return (int(creation.dwHighDateTime) << 32) | int(creation.dwLowDateTime)
    except Exception:  # noqa: BLE001
        return None
    finally:
        api["CloseHandle"](handle)


def _taskkill_tree(pid: int) -> bool:
    """`taskkill /PID <pid> /T /F` 兜底（精确 PID，不按进程名）。"""
    if os.name != "nt":
        return False
    try:
        completed = subprocess.run(
            ["taskkill", "/PID", str(int(pid)), "/T", "/F"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=_CREATE_NO_WINDOW, timeout=10)
        return completed.returncode == 0
    except Exception:  # noqa: BLE001
        return False


# --------------------------------------------- WP-D 预留：bash 墙 grant 消费
_TIME_WALL_GRANT_MODULE: Any = None
_TIME_WALL_GRANT_READY = False


def _load_time_wall_grant() -> Any:
    """可选加载 WP-D grant ledger；模块缺失/损坏 → None（回默认墙）。"""
    global _TIME_WALL_GRANT_MODULE, _TIME_WALL_GRANT_READY
    if _TIME_WALL_GRANT_READY:
        return _TIME_WALL_GRANT_MODULE
    _TIME_WALL_GRANT_READY = True
    candidates: list[str] = []
    env_path = os.environ.get(ENV_TIME_WALL_GRANT_MODULE)
    if env_path:
        candidates.append(env_path)
    candidates.append(os.path.join(
        REPO_ROOT, "modules", "模块0_核适配层", "time_wall_grant.py"))
    for path in candidates:
        try:
            if not path or not os.path.isfile(path):
                continue
            import importlib.util
            spec = importlib.util.spec_from_file_location("eureka_time_wall_grant", path)
            if spec is None or spec.loader is None:
                continue
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            _TIME_WALL_GRANT_MODULE = module
            return module
        except Exception:  # noqa: BLE001 - 预留 hook：模块未就绪不阻断
            continue
    _TIME_WALL_GRANT_MODULE = None
    return None


def _resolve_bash_timeout(context: Any, command: str) -> float:
    """无 grant → clamp 默认（env 覆写仅作默认）；有 grant → 用批准时长（单次消费）。"""
    default_s = max(0.2, _env_float(ENV_BASH_TIMEOUT_S, DEFAULT_BASH_TIMEOUT_S))
    session_id = _session_id_of(context)
    if not session_id:
        return default_s
    module = _load_time_wall_grant()
    if module is None:
        return default_s
    # 冻结接口（time_wall_grant §5.1）：wall 用模块常量，参数名 keyword-only。
    wall = getattr(module, "WALL_BASH", "bash")
    digest_fn = getattr(module, "command_digest", None)
    consume_fn = getattr(module, "consume_grant", None)
    if not callable(digest_fn) or not callable(consume_fn):
        return default_s
    try:
        digest = digest_fn(command)
        grant = consume_fn(session_id=session_id, wall=wall, command_digest=digest)
    except Exception:  # noqa: BLE001
        return default_s
    if not isinstance(grant, dict):
        return default_s
    try:
        value = float(grant.get("timeout_s"))
    except (TypeError, ValueError):
        return default_s
    if value <= 0:
        return default_s
    return max(0.2, value)


def _spawn_bash_process(command: Any, *,
                        cwd: str | None = None,
                        env: dict | None = None,
                        shell: bool = True,
                        stdin: Any = subprocess.DEVNULL,
                        capture_stderr: bool = False,
                        ) -> tuple[subprocess.Popen, Any, str]:
    """spawn bash；Windows 优先 suspended + JobObject（消除孙进程逃逸竞态）。

    返回 ``(proc, job_or_None, spawn_method)``；JobObject 创建/分配/恢复失败时回退
    普通 spawn（超时/取消路径改走 ``taskkill /T``）。``cwd=None`` → 继承父进程（旧行为）；
    非 None 时传 ``Popen(cwd=...)``。P1：``command`` 可为字符串（``shell=True`` 旧路径）
    或 argv 列表（``shell=False`` 直执）；``env`` 合并环境；``stdin`` 控制子进程 stdin
    （默认 ``DEVNULL``，有 stdin 数据时传 ``PIPE``）。P3：``capture_stderr=True`` →
    ``stderr=PIPE``（独立 reader 分离收集）；默认 ``stderr=STDOUT``（合流旧行为）。
    """
    base: dict = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE if capture_stderr else subprocess.STDOUT,
        "stdin": stdin,
        "shell": shell,
    }
    if cwd is not None:
        base["cwd"] = cwd
    if env is not None:
        base["env"] = env
    if os.name != "nt":
        return subprocess.Popen(command, **base), None, "direct"
    job = _WinJobObject.create()
    if job is not None:
        try:
            proc = subprocess.Popen(
                command, creationflags=_CREATE_NO_WINDOW | _CREATE_SUSPENDED, **base)
        except OSError:
            job.close()
            raise
        if job.assign(proc.pid) and _resume_process(proc.pid):
            return proc, job, "job_object"
        try:
            proc.kill()
        except Exception:  # noqa: BLE001
            pass
        job.close()
    return subprocess.Popen(command, creationflags=_CREATE_NO_WINDOW, **base), None, "direct"


def _bash_kill_audit_path() -> str | None:
    """审计落点：显式 env 优先；否则 ``runtime/instances/<tag>/bash_kills.jsonl``。

    ``EUREKA_INSTANCE_TAG`` 缺失 / 非法（含路径分隔符）→ None（跳过，绝不写共享全局）。
    """
    explicit = os.environ.get(ENV_BASH_KILL_AUDIT_PATH)
    if explicit and explicit.strip():
        return os.path.abspath(explicit.strip())
    tag = (os.environ.get(ENV_INSTANCE_TAG) or "").strip()
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        base = os.path.abspath(os.path.expanduser(user_data))
        if tag and _TAG_SAFE_RE.match(tag):
            return os.path.join(base, "instances", tag, "bash_kills.jsonl")
        return os.path.join(base, "bash_kills.jsonl")
    if tag and _TAG_SAFE_RE.match(tag):
        return os.path.join(REPO_ROOT, "runtime", "instances", tag,
                            "bash_kills.jsonl")
    return None


def _audit_ts() -> str:
    now = time.time()
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(now)) + (
        ".%03dZ" % int((now % 1) * 1000))


def _bound_audit_line(record: dict) -> str:
    """序列化单行并保证 ≤4KB（先裁 pids，再裁 command；空则放弃）。"""
    record["command"] = record.get("command") if isinstance(record.get("command"), str) else ""
    record["pids"] = list(record.get("pids") or [])
    while True:
        line = json.dumps(record, ensure_ascii=False)
        if len(line.encode("utf-8")) <= _MAX_BASH_KILL_AUDIT_BYTES:
            return line
        if record["pids"]:
            record["pids"] = record["pids"][: len(record["pids"]) // 2]
            continue
        if record["command"]:
            record["command"] = record["command"][: len(record["command"]) // 2]
            continue
        return ""


def _append_bash_kill_audit(*, session_id: Any, command: Any, evidence: dict,
                            pids: list[int]) -> None:
    """独立杀树审计（会话被 terminate 后仍可取证）；失败只 warning，不阻断 kill。"""
    path = _bash_kill_audit_path()
    if not path:
        return
    try:
        command_text = command if isinstance(command, str) else ""
        orphan = evidence.get("orphan_count", 0)
        orphan = orphan if isinstance(orphan, int) else "unknown"
        record = {
            "ts": _audit_ts(),
            "ts_ms": int(time.time() * 1000),
            "session_id": session_id if isinstance(session_id, str) else "",
            "command": command_text,
            "command_digest": hashlib.sha256(command_text.encode("utf-8")).hexdigest(),
            "kill_method": str(evidence.get("kill_method", "direct")),
            "tree_kill": bool(evidence.get("tree_kill")),
            "orphan_count": orphan,
            "pids": [int(pid) for pid in pids],
        }
        line = _bound_audit_line(record)
        if not line:
            return
        parent = os.path.dirname(path)
        with _BASH_KILL_AUDIT_LOCK:
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(path, "a", encoding="utf-8", newline="\n") as handle:
                handle.write(line + "\n")
                handle.flush()
                os.fsync(handle.fileno())
    except Exception as exc:  # noqa: BLE001 - 审计失败不得阻断 kill
        try:
            sys.stderr.write(
                f"[warn] bash_kill_audit failed: {type(exc).__name__}: {exc}\n")
            sys.stderr.flush()
        except Exception:  # noqa: BLE001
            pass


def _terminate_bash_tree(proc: subprocess.Popen, job: Any, *,
                         tracked: dict[int, int | None] | None = None,
                         session_id: Any = None, command: Any = None) -> dict:
    """终止命令树；返回 ``tree_kill`` / ``orphan_count`` / ``kill_method``。

    ``tracked`` = 运行期累积的 **命令树 PID → 创建时间**（不得在 kill 后 BFS）；
    缺省仅含 root。``orphan_count`` 只统计该集合中仍存活且创建时间可确认相同的 PID；
    任一存活 PID 无法判定（创建时间不可得）→ ``"unknown"``（不把 live dev 栈计入）。
    完成后追加独立 JSONL 杀树审计（即使父会话随即被 terminate 也可事后取证）。
    """
    if tracked is None:
        tracked = {int(proc.pid): _process_creation_time(proc.pid)}
    tracked_pids = [int(pid) for pid in tracked]
    kill_method = "direct"
    tree_kill = False
    try:
        if job is not None and job.terminate():
            tree_kill = True
            kill_method = "job_object"
        elif os.name == "nt" and _taskkill_tree(proc.pid):
            tree_kill = True
            kill_method = "taskkill_tree"
    finally:
        if job is not None:
            job.close()
        _kill_process(proc, wait_timeout=_BASH_KILL_REAP_WAIT_S)
    survivors: list[int] = []
    unknown = False
    deadline = time.monotonic() + _BASH_KILL_PID_WAIT_S
    while True:
        survivors = [pid for pid in tracked_pids if _pid_alive(pid)]
        if not survivors or time.monotonic() >= deadline:
            break
        time.sleep(0.02)
    # PID 复用判定：存活 PID 的创建时间必须与捕获时一致，否则视为复用（不计孤儿）。
    confirmed: list[int] = []
    for pid in survivors:
        created = tracked.get(pid)
        current = _process_creation_time(pid)
        if created is None or current is None:
            unknown = True
        elif int(created) == int(current):
            confirmed.append(pid)
    if unknown:
        orphan_count: int | str = "unknown"
    else:
        orphan_count = len(confirmed)
    evidence = {"tree_kill": bool(tree_kill), "orphan_count": orphan_count,
                "kill_method": kill_method}
    _append_bash_kill_audit(session_id=session_id, command=command,
                            evidence=evidence, pids=tracked_pids)
    return evidence


def _bash_kill_error(name: str, code: str, detail: Any, evidence: dict,
                     *, recursive_listing: bool = False) -> dict:
    """typed timeout/cancel error + 树杀证据（additive，不破坏既有 ``content.detail``）。

    递归列举类命令的超时/取消附 ``BASH_RECURSIVE_HINT`` + ``next_action``（引导改用 glob/list）。
    """
    orphan = evidence.get("orphan_count", 0)
    if not isinstance(orphan, int):  # "unknown"：PID 复用无法判定，不伪造成数字
        orphan = "unknown"
    content = {
        "detail": str(detail)[:300],
        "tree_kill": bool(evidence.get("tree_kill")),
        "orphan_count": orphan,
        "kill_method": str(evidence.get("kill_method", "direct")),
    }
    if recursive_listing:
        content["hint"] = BASH_RECURSIVE_HINT
        content["next_action"] = BASH_RECURSIVE_NEXT_ACTION
    return {
        "ok": False,
        "error_code": code,
        "name": name,
        "content": content,
    }


def _bash_default_cwd() -> str | None:
    """默认 cwd = 会话工作根；``EUREKA_BASH_CWD_DEFAULT=process/0/false/off/no`` 回退继承。"""
    raw = os.environ.get(ENV_BASH_CWD_DEFAULT)
    if raw is not None and str(raw).strip().lower() in (
            "process", "0", "false", "off", "no"):
        return None
    try:
        root = _repo_root_path()
        if root.is_dir():
            return str(root)
    except Exception:  # noqa: BLE001 - cwd 解析失败 → 继承旧行为（不阻断执行）
        return None
    return None


def _bash_max_output_bytes() -> int | None:
    """输出上限（字节）：默认 1MiB；``EUREKA_BASH_MAX_OUTPUT_BYTES=0`` → None（旧无界）。"""
    value = _env_int(ENV_BASH_MAX_OUTPUT_BYTES, DEFAULT_BASH_MAX_OUTPUT_BYTES)
    return value if value > 0 else None


# ------------------------------------------- P1：参数校验 / spawn 分支 / 诊断
_BASH_ALLOWED_KEYS = (
    "command", "argv", "script", "interpreter", "shell", "cwd", "env",
    "stdin", "timeout_s", "max_output_bytes", "capture_stderr", "description",
)
_BASH_SHELLS = ("auto", "cmd", "powershell", "pwsh", "sh", "bash")
_BASH_INTERPRETERS = ("python", "node", "powershell", "pwsh", "sh", "bash", "cmd")
_BASH_STDIN_MAX_BYTES = 1024 * 1024
# P1 回退开关：=0/false/off/no → 旧行为（仅 command 串；argv/script/诊断关闭）。
ENV_BASH_V2 = "EUREKA_BASH_V2"


def _validate_bash_spec_legacy(parsed: dict, name: str = "bash"
                               ) -> tuple[dict | None, dict | None]:
    """``EUREKA_BASH_V2=off`` 回退：仅接受 command 串（旧行为，忽略其他键）。"""
    command = parsed.get("command")
    if not isinstance(command, str) or not command.strip():
        return None, _error(name, "bash_bad_arguments", "command 必须是非空字符串")
    return ({"form": "command", "command": command, "digest_text": command,
             "shell": "auto"}, None)


def _nearest_existing_dir(path: Path) -> str:
    """cwd 诊断：最近一个真实存在的目录（仅用于提示，不用于执行）。"""
    current = path
    for _ in range(64):
        if current.is_dir():
            return str(current)
        parent = current.parent
        if parent == current:
            break
        current = parent
    return str(current)


def _validate_bash_spec(parsed: dict, name: str = "bash"
                        ) -> tuple[dict | None, dict | None]:
    """校验并归一化 bash 参数（P1）。返回 ``(spec, error)``；error 为 typed dict。

    ``command|argv|script`` 恰选一；未知键 / 类型错 / 互斥一律 typed error，不静默忽略。
    """
    if not isinstance(parsed, dict):
        return None, _error(name, "bash_bad_arguments", "参数必须是对象")
    if not _env_truthy(ENV_BASH_V2, True):
        return _validate_bash_spec_legacy(parsed, name)
    unknown = [key for key in parsed.keys() if key not in _BASH_ALLOWED_KEYS]
    if unknown:
        return None, _error(
            name, "bash_bad_arguments",
            f"未知参数 {sorted(unknown)}；合法键 ⊂ {list(_BASH_ALLOWED_KEYS)}")

    forms = [key for key in ("command", "argv", "script")
             if parsed.get(key) is not None]
    if len(forms) != 1:
        return None, _error(
            name, "bash_conflicting_args",
            f"command|argv|script 必须恰选其一（当前 {forms}）")

    form = forms[0]
    spec: dict = {"form": form}

    if form == "command":
        command = parsed.get("command")
        if not isinstance(command, str) or not command.strip():
            return None, _error(name, "bash_bad_arguments",
                                "command 必须是非空字符串")
        spec["command"] = command
        spec["digest_text"] = command
    elif form == "argv":
        argv = parsed.get("argv")
        if not isinstance(argv, list) or not argv:
            return None, _error(name, "bash_bad_argv",
                                "argv 必须是非空字符串数组")
        bad_index = None
        for index, item in enumerate(argv):
            if not isinstance(item, str) or not item:
                bad_index = index
                break
        if bad_index is not None:
            return None, _error(
                name, "bash_bad_argv",
                f"argv[{bad_index}] 不是非空字符串（argv 全部元素必须是字符串）")
        spec["argv"] = list(argv)
        spec["digest_text"] = " ".join(argv)
    else:  # script
        script = parsed.get("script")
        if not isinstance(script, str) or not script.strip():
            return None, _error(name, "bash_bad_arguments",
                                "script 必须是非空字符串")
        interpreter = parsed.get("interpreter")
        if not isinstance(interpreter, str) or interpreter not in _BASH_INTERPRETERS:
            return None, _error(
                name, "bash_bad_arguments",
                f"script 需要合法 interpreter ⊂ {list(_BASH_INTERPRETERS)}")
        spec["script"] = script
        spec["interpreter"] = interpreter
        spec["digest_text"] = script

    shell = parsed.get("shell")
    if shell is not None:
        if not isinstance(shell, str) or shell not in _BASH_SHELLS:
            return None, _error(name, "bash_bad_arguments",
                                f"shell 必须是 {list(_BASH_SHELLS)} 之一")
        spec["shell"] = shell
    else:
        spec["shell"] = "auto"

    interpreter = parsed.get("interpreter")
    if interpreter is not None and form != "script":
        if not isinstance(interpreter, str) or interpreter not in _BASH_INTERPRETERS:
            return None, _error(name, "bash_bad_arguments",
                                f"interpreter 必须是 {list(_BASH_INTERPRETERS)} 之一")
        spec["interpreter"] = interpreter

    cwd_raw = parsed.get("cwd")
    if cwd_raw is not None and cwd_raw != "":
        if not isinstance(cwd_raw, str):
            return None, _error(name, "bash_bad_arguments", "cwd 必须是字符串")
        candidate = Path(cwd_raw)
        if not candidate.is_absolute():
            candidate = _repo_root_path() / candidate
        try:
            resolved = candidate.resolve()
        except OSError:
            resolved = candidate
        if not resolved.is_dir():
            return None, _error(
                name, "bash_cwd_not_found",
                f"cwd 不存在: resolved={resolved}; "
                f"nearest_existing={_nearest_existing_dir(resolved)}")
        spec["cwd"] = str(resolved)

    env = parsed.get("env")
    if env is not None:
        if not isinstance(env, dict) or any(
                not isinstance(key, str) or not isinstance(value, str)
                for key, value in env.items()):
            return None, _error(name, "bash_bad_arguments",
                                "env 必须是 string→string 对象")
        spec["env"] = dict(env)

    stdin_data = parsed.get("stdin")
    if stdin_data is not None:
        if not isinstance(stdin_data, str):
            return None, _error(name, "bash_bad_arguments", "stdin 必须是字符串")
        size = len(stdin_data.encode("utf-8"))
        if size > _BASH_STDIN_MAX_BYTES:
            return None, _error(
                name, "bash_stdin_too_large",
                f"stdin {size} 字节超过上限 {_BASH_STDIN_MAX_BYTES}")
        spec["stdin"] = stdin_data

    timeout_s = parsed.get("timeout_s")
    if timeout_s is not None:
        if (not isinstance(timeout_s, (int, float)) or isinstance(timeout_s, bool)
                or timeout_s <= 0):
            return None, _error(name, "bash_bad_timeout",
                                "timeout_s 必须是 >0 的数字")
        spec["timeout_s"] = float(timeout_s)

    max_output = parsed.get("max_output_bytes")
    if max_output is not None:
        if (not isinstance(max_output, int) or isinstance(max_output, bool)
                or max_output < 0):
            return None, _error(name, "bash_bad_arguments",
                                "max_output_bytes 必须是 ≥0 的整数")
        spec["max_output_bytes"] = int(max_output)

    capture = parsed.get("capture_stderr")
    if capture is not None:
        if not isinstance(capture, bool):
            return None, _error(name, "bash_bad_arguments",
                                "capture_stderr 必须是布尔值")
        # P3：分离 stderr（独立 reader 线程）；=false 保持旧合流行为。
        spec["capture_stderr"] = bool(capture)

    description = parsed.get("description")
    if description is not None and not isinstance(description, str):
        return None, _error(name, "bash_bad_arguments", "description 必须是字符串")

    return spec, None


def _env_truthy(name: str, default: bool = True) -> bool:
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    return str(raw).strip().lower() not in ("0", "false", "no", "off")


def _build_bash_env(extra: dict | None) -> dict:
    """继承 env + UTF-8 配方（``EUREKA_BASH_UTF8_ENV=0`` 关闭）+ 调用方 env 覆盖。"""
    env = dict(os.environ)
    if _env_truthy("EUREKA_BASH_UTF8_ENV", True):
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8:replace"
        env["NO_COLOR"] = "1"
        env["TERM"] = "dumb"
        env["PAGER"] = "cat"
        env["GIT_PAGER"] = "cat"
        if os.name != "nt":
            env.setdefault("LC_ALL", "C.UTF-8")
            env.setdefault("LANG", "C.UTF-8")
    if extra:
        env.update({str(key): str(value) for key, value in extra.items()})
    return env


def _resolve_executable(kind: str) -> str | None:
    """解析 shell/interpreter 可执行文件；找不到返回 None（→ ``bash_shell_unavailable``）。"""
    import shutil
    if kind == "python":
        if sys.executable and os.path.isfile(sys.executable):
            return sys.executable
        return shutil.which("python") or shutil.which("python3")
    if kind == "node":
        return shutil.which("node")
    if kind == "powershell":
        return shutil.which("powershell") or shutil.which("powershell.exe")
    if kind == "pwsh":
        return shutil.which("pwsh") or shutil.which("pwsh.exe")
    if kind == "cmd":
        if os.name != "nt":
            return None
        return os.environ.get("COMSPEC") or shutil.which("cmd") or "cmd"
    if kind == "bash":
        return shutil.which("bash") or (
            "/bin/bash" if os.path.exists("/bin/bash") else None)
    if kind == "sh":
        return shutil.which("sh") or (
            "/bin/sh" if os.path.exists("/bin/sh") else None)
    return None


def _powershell_encoded(script_text: str) -> str:
    """PowerShell ``-EncodedCommand``：UTF-16LE base64，首行注入 UTF-8 OutputEncoding。"""
    import base64
    prefix = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
              "$OutputEncoding=[Text.Encoding]::UTF8;\n")
    full = prefix + script_text
    return base64.b64encode(full.encode("utf-16-le")).decode("ascii")


def _prepare_bash_spawn(spec: dict, name: str = "bash"
                        ) -> tuple[dict | None, dict | None]:
    """构造 spawn 参数。返回 ``({"args","shell","stdin","temp"}, error)``。"""
    form = spec["form"]
    temp_files: list[str] = []
    stdin_mode = (subprocess.PIPE if spec.get("stdin") is not None
                  else subprocess.DEVNULL)

    if form == "command":
        shell = spec.get("shell", "auto")
        if shell in ("auto", None):
            # 旧路径：字符串交 OS shell（向后兼容，行为同 P0）。
            return ({"args": spec["command"], "shell": True,
                     "stdin": stdin_mode, "temp": temp_files}, None)
        if shell in ("powershell", "pwsh"):
            exe = _resolve_executable(shell)
            if exe is None:
                return None, _error(name, "bash_shell_unavailable",
                                    f"shell={shell} 不可用（未找到可执行文件）")
            return ({"args": [exe, "-NoProfile", "-EncodedCommand",
                              _powershell_encoded(spec["command"])],
                     "shell": False, "stdin": stdin_mode, "temp": temp_files}, None)
        if shell == "cmd":
            exe = _resolve_executable("cmd")
            if exe is None:
                return None, _error(name, "bash_shell_unavailable",
                                    "shell=cmd 仅在 Windows 可用")
            return ({"args": [exe, "/d", "/s", "/c", spec["command"]],
                     "shell": False, "stdin": stdin_mode, "temp": temp_files}, None)
        if shell in ("sh", "bash"):
            exe = _resolve_executable(shell)
            if exe is None:
                return None, _error(name, "bash_shell_unavailable",
                                    f"shell={shell} 不可用（未找到可执行文件）")
            return ({"args": [exe, "-c", spec["command"]],
                     "shell": False, "stdin": stdin_mode, "temp": temp_files}, None)
        return None, _error(name, "bash_bad_arguments", f"未知 shell={shell}")

    if form == "argv":
        return ({"args": list(spec["argv"]), "shell": False,
                 "stdin": stdin_mode, "temp": temp_files}, None)

    # script：优先临时文件（绕 8171 墙 / 避免 stdin 冲突）。
    interpreter = spec["interpreter"]
    script_text = spec["script"]
    if interpreter in ("powershell", "pwsh"):
        exe = _resolve_executable(interpreter)
        if exe is None:
            return None, _error(name, "bash_shell_unavailable",
                                f"interpreter={interpreter} 不可用")
        return ({"args": [exe, "-NoProfile", "-EncodedCommand",
                          _powershell_encoded(script_text)],
                 "shell": False, "stdin": stdin_mode, "temp": temp_files}, None)

    exe = _resolve_executable(interpreter)
    if exe is None:
        return None, _error(name, "bash_shell_unavailable",
                            f"interpreter={interpreter} 不可用（未找到可执行文件）")

    suffix = {"python": ".py", "node": ".js", "sh": ".sh",
              "bash": ".sh", "cmd": ".cmd"}.get(interpreter, ".txt")
    fd, path = tempfile.mkstemp(prefix="eureka_bash_", suffix=suffix)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(script_text)
    except Exception:
        try:
            os.remove(path)
        except OSError:
            pass
        raise
    temp_files.append(path)
    if interpreter == "cmd":
        args = [exe, "/d", "/s", "/c", path]
    else:
        args = [exe, path]
    return ({"args": args, "shell": False,
             "stdin": stdin_mode, "temp": temp_files}, None)


def _cleanup_temp_files(paths: list[str]) -> None:
    for path in paths:
        try:
            os.remove(path)
        except OSError:
            pass


_BASH_COMMAND_NOT_FOUND = re.compile(
    r"is not recognized as an internal or external command"
    r"|不是内部或外部命令|无法将.*项识别为|command not found",
    re.IGNORECASE)
_BASH_SYNTAX = re.compile(
    r"TerminatorExpected|was unexpected|SyntaxError|unexpected token",
    re.IGNORECASE)
_BASH_PATH_NOT_FOUND = re.compile(
    r"cannot find the path|系统找不到指定的路径|No such file or directory"
    r"|cannot find the file|系统找不到指定的文件",
    re.IGNORECASE)
_BASH_PERMISSION = re.compile(
    r"Permission denied|Access is denied|拒绝访问", re.IGNORECASE)
_BASH_SINGLE_AMP = re.compile(r"(?<!&)&(?!&)")
_BASH_CJK = re.compile(r"[\u4e00-\u9fff]")
_BASH_MIGRATION = {
    "ls": {"tool": "list"},
    "cat": {"tool": "read"},
    "grep": {"tool": "grep"},
    "dir": {"tool": "list"},
    "findstr": {"tool": "grep"},
    "head": {"tool": "read", "args": {"offset": 0, "limit": 50}},
    "tail": {"tool": "read", "args": {"offset": 0, "limit": 50}},
}
_BASH_HINTS = {
    "command_not_found": ("该命令在当前 shell/平台不可用（POSIX 命令或未安装）；"
                          "优先改用结构化工具或 argv。"),
    "syntax_quote": ("引号/括号/多行导致解析失败；改用 argv 或 script（多行）"
                     "避免 shell 引号规则。"),
    "path_not_found": "路径不存在；检查 cwd 或改用绝对路径/结构化工具。",
    "permission_denied": "权限不足或文件被占用；不是编码问题。",
    "encoding_suspect": ("输出编码可疑（非 UTF-8 且含中文）；建议改用 "
                         "script+python/powershell 或设置 env。"),
    "output_truncated": ("输出超过上限被截断（保留头部+尾部）；需要完整内容请写文件后 "
                         "read。"),
    "exit_semantics": ("命令含单 & / %ERRORLEVEL% / 2>nul，cmd 退出码语义可能被掩盖；"
                       "用 && 或依赖工具返回的 exit_code。"),
    "nonzero_exit": "命令以非零退出；查看输出末尾或改用结构化工具。",
    "stderr_only": ("stdout 为空但 stderr 有内容：错误/告警在 stderr；请查看 stderr 字段。"),
    "empty_output": ("命令未产生任何输出（退出码 0）；若为多行 python 请改用 "
                     "script + interpreter=\"python\"，勿用多行 python -c（cmd 会吞换行）。"),
}


def _classify_bash_failure(spec: dict, stdout_text: str, exit_code: int,
                           truncated: bool, decode_enc: str,
                           stderr_text: str = "", stderr_captured: bool = False,
                           ) -> tuple[str | None, dict | None]:
    """additive 诊断：返回 ``(failure_class, diagnosis)``；不改变 ``ok``/``exit_code``。

    P3：``capture_stderr=True`` 时 ``stderr_text`` 参与 marker 扫描；stdout 空而 stderr
    有内容追加 ``stderr_only`` marker；``exit_code==0`` 且 stdout/stderr 皆空只给
    ``diagnosis.category="empty_output"``（``failure_class`` 仍为 None，不误判静默成功）。
    """
    if not _env_truthy(ENV_BASH_V2, True):
        return None, None
    markers: list[str] = []
    command_text = spec.get("command") or spec.get("digest_text") or ""
    stdout_empty = not stdout_text.strip()
    stderr_nonempty = bool(stderr_captured and stderr_text.strip())
    scan_text = stdout_text + "\n" + stderr_text if stderr_nonempty else stdout_text
    if _BASH_COMMAND_NOT_FOUND.search(scan_text) or exit_code in (9009, 127):
        markers.append("command_not_found")
    if _BASH_SYNTAX.search(scan_text):
        markers.append("syntax_quote")
    if _BASH_PATH_NOT_FOUND.search(scan_text):
        markers.append("path_not_found")
    if _BASH_PERMISSION.search(scan_text):
        markers.append("permission_denied")
    if not str(decode_enc).startswith("utf-8") and _BASH_CJK.search(scan_text):
        markers.append("encoding_suspect")
    if truncated:
        markers.append("output_truncated")
    if (spec.get("form") == "command"
            and (_BASH_SINGLE_AMP.search(command_text)
                 or "%ERRORLEVEL%" in command_text
                 or "2>nul" in command_text.lower())):
        markers.append("exit_semantics")
    if stderr_nonempty and stdout_empty:
        markers.append("stderr_only")
    if exit_code != 0 and not markers:
        markers.append("nonzero_exit")
    if not markers:
        if exit_code == 0 and stdout_empty and not stderr_nonempty:
            return None, {"category": "empty_output",
                          "hint": _BASH_HINTS.get("empty_output", "")}
        return None, None
    priority = ("command_not_found", "syntax_quote", "path_not_found",
                "permission_denied", "encoding_suspect", "output_truncated",
                "exit_semantics", "stderr_only", "nonzero_exit")
    category = next(marker for marker in priority if marker in markers)
    diagnosis: dict = {"category": category, "hint": _BASH_HINTS.get(category, "")}
    if category == "command_not_found":
        stripped = command_text.strip()
        first = stripped.split()[0].lower() if stripped else ""
        suggestion = _BASH_MIGRATION.get(first)
        if suggestion:
            diagnosis["suggested_tool"] = dict(suggestion)
    return category, diagnosis


# ---------------------------------------------------------------------- bash
def _bash_is_recursive_listing(command: str) -> bool:
    """识别递归列举类命令（软护栏：短墙 + hint；不硬禁 bash）。"""
    low = (command or "").lower()
    if not low:
        return False
    if "-recurse" in low:
        return True
    if re.search(r"(^|[\s;&|()])find\s", low):
        return True
    if re.search(r"\bls\s+-\w*r", low):
        return True
    if re.search(r"\bdir\b[^\n\r]*\s/s\b", low):
        return True
    return False


def _run_bash(parsed: dict, context: Any, name: str) -> dict:
    """完整开放 shell（F702 面-C B2）：任意命令串交 OS shell 执行。

    无命令白名单 / 审批门 / 沙箱 / 命令解析式拦截。``public/`` 保护见 write 工具（非 Geass 拒绝+引导 Geass(s0601)）；shell 全开不封堵。
    仅保留：父会话 halt → ``bash_cancelled``；超时 → ``bash_timeout``；
    stdout / exit_code 回传；Windows 无窗旗标（AGENTS §4.15）。
    命令进程树：Windows JobObject 主（超时/取消 ``TerminateJobObject``），不可用回退
    ``taskkill /PID /T /F``；正常结束也关闭 JobObject 句柄（KILL_ON_JOB_CLOSE 清残余）。
    树 PID 在运行期累积（kill 后不再 BFS）；halt/cancel 走快返回预算（PID 等待 ≤0.3s、
    reader.join ≤0.1s），避免核 500ms interrupt join 超时。杀树后追加独立 JSONL 审计
    （``EUREKA_BASH_KILL_AUDIT_PATH`` 或 ``runtime/instances/<tag>/bash_kills.jsonl``；
    均缺失则跳过）。
    """
    spec, spec_error = _validate_bash_spec(parsed, name)
    if spec_error is not None:
        return spec_error

    form = spec["form"]
    audit_command = spec.get("digest_text") or ""

    # P0：Windows 命令长度预检（仅 command 串；argv/script 不经命令行）。
    if form == "command" and os.name == "nt":
        max_cmd = max(1, _env_int(ENV_BASH_MAX_COMMAND_CHARS,
                                  DEFAULT_BASH_MAX_COMMAND_CHARS))
        if len(spec["command"]) > max_cmd:
            return _error(
                name, "bash_command_too_long",
                f"命令长度 {len(spec['command'])} 超过 Windows 上限 {max_cmd} 字符；"
                f"建议改用 argv 或 script（临时文件，绕命令行长度墙）；"
                f"可用 {ENV_BASH_MAX_COMMAND_CHARS} 调整阈值。")

    service, session = _context_parts(context)
    if service is None or session is None:
        return _error(name, "tool_context_missing", "bash 需要执行上下文 {service, session}")
    halt = getattr(session, "halt", None)
    if halt is not None and halt.is_set():
        return _error(name, "bash_cancelled", "父会话已取消（未启动子进程）")

    # WP-D 预留：有 grant 用批准时长（消费即失效）；无 grant clamp 默认墙。
    timeout_s = _resolve_bash_timeout(context, audit_command)
    # P1：per-call timeout_s 只做缩短（min(requested, governed)），不延长。
    requested = spec.get("timeout_s")
    if requested is not None:
        timeout_s = min(timeout_s, float(requested))

    # 软护栏：递归列举类命令用较短默认墙（不硬禁），并附 hint（见 content）。
    recursive_listing = _bash_is_recursive_listing(spec.get("command") or audit_command)
    if recursive_listing:
        list_wall = max(0.2, _env_float(
            ENV_BASH_LIST_TIMEOUT_S, DEFAULT_BASH_LIST_TIMEOUT_S))
        timeout_s = min(timeout_s, list_wall)

    # cwd：显式 cwd > 会话工作根（=process/0/false/off 回退继承旧行为）。
    cwd = spec.get("cwd") or _bash_default_cwd()

    prepared, spawn_error = _prepare_bash_spawn(spec, name)
    if spawn_error is not None:
        return spawn_error
    args = prepared["args"]
    shell_flag = prepared["shell"]
    stdin_mode = prepared["stdin"]
    temp_files = prepared["temp"]

    env = _build_bash_env(spec.get("env"))
    capture_stderr = bool(spec.get("capture_stderr"))
    try:
        proc, job, _spawn_method = _spawn_bash_process(
            args, cwd=cwd, env=env, shell=shell_flag, stdin=stdin_mode,
            capture_stderr=capture_stderr)
    except OSError as exc:
        _cleanup_temp_files(temp_files)
        return _error(name, "bash_spawn_failed", f"{type(exc).__name__}: {exc}")

    # P1：stdin 数据经独立 writer 线程写入后关闭（与 reader 并发，防互锁）。
    stdin_data = spec.get("stdin")
    if stdin_data is not None and getattr(proc, "stdin", None) is not None:
        def _writer() -> None:
            try:
                proc.stdin.write(stdin_data.encode("utf-8"))
                proc.stdin.close()
            except Exception:  # noqa: BLE001 - 子进程提前退出 / 管道断开
                pass

        threading.Thread(target=_writer, name="bash-stdin", daemon=True).start()

    # P0/P1：分块读 + 上限（前 70% + 标记 + 后 30%）；超限继续 drain 丢弃防子进程阻塞。
    if "max_output_bytes" in spec:
        max_bytes = (None if spec["max_output_bytes"] == 0
                     else spec["max_output_bytes"])
    else:
        max_bytes = _bash_max_output_bytes()
    head = bytearray()
    tail = bytearray()
    read_state = {"total": 0}
    if max_bytes is None:
        head_cap: int | None = None
        tail_cap = 0
    else:
        head_cap = int(max_bytes * 0.7)
        tail_cap = max_bytes - head_cap

    def _make_reader(stream: Any, head_buf: bytearray, tail_buf: bytearray,
                     state: dict) -> None:
        if stream is None:
            return
        try:
            while True:
                chunk = stream.read(_BASH_READ_CHUNK)
                if not chunk:
                    break
                state["total"] += len(chunk)
                if head_cap is None:
                    head_buf.extend(chunk)
                    continue
                if len(head_buf) < head_cap:
                    take = min(len(chunk), head_cap - len(head_buf))
                    head_buf.extend(chunk[:take])
                    chunk = chunk[take:]
                if chunk:
                    tail_buf.extend(chunk)
                    overflow = len(tail_buf) - tail_cap
                    if overflow > 0:
                        del tail_buf[:overflow]
        except Exception:  # noqa: BLE001 - 进程被终止时读端可能报错
            pass

    reader = threading.Thread(
        target=_make_reader, args=(proc.stdout, head, tail, read_state),
        name="bash-reader", daemon=True)
    reader.start()
    readers = [reader]
    stderr_head = bytearray()
    stderr_tail = bytearray()
    stderr_state = {"total": 0}
    if capture_stderr:
        stderr_reader = threading.Thread(
            target=_make_reader,
            args=(proc.stderr, stderr_head, stderr_tail, stderr_state),
            name="bash-stderr-reader", daemon=True)
        stderr_reader.start()
        readers.append(stderr_reader)
    # 运行期累积命令树 PID→创建时间；kill 后不再 BFS（防 PID 复用 / 整栈误捕）。
    tracked_tree: dict[int, int | None] = {
        int(proc.pid): _process_creation_time(proc.pid)}
    next_tree_scan = time.monotonic() + _BASH_TREE_SCAN_INTERVAL_S
    started = time.monotonic()
    try:
        while True:
            if proc.poll() is not None:
                break
            now = time.monotonic()
            if os.name == "nt" and now >= next_tree_scan:
                for pid in _descendant_pids(proc.pid):
                    if pid not in tracked_tree:
                        tracked_tree[pid] = _process_creation_time(pid)
                next_tree_scan = now + _BASH_TREE_SCAN_INTERVAL_S
            if halt is not None and halt.is_set():
                evidence = _terminate_bash_tree(proc, job, tracked=tracked_tree,
                                                session_id=_session_id_of(context),
                                                command=audit_command)
                job = None
                for _r in readers:
                    _r.join(timeout=_BASH_READER_JOIN_S)
                return _bash_kill_error(name, "bash_cancelled",
                                        "父会话已取消，子进程已终止", evidence,
                                        recursive_listing=recursive_listing)
            if time.monotonic() - started > timeout_s:
                evidence = _terminate_bash_tree(proc, job, tracked=tracked_tree,
                                                session_id=_session_id_of(context),
                                                command=audit_command)
                job = None
                for _r in readers:
                    _r.join(timeout=_BASH_READER_JOIN_S)
                return _bash_kill_error(name, "bash_timeout",
                                        f"命令超过 {timeout_s:.1f}s 未结束", evidence,
                                        recursive_listing=recursive_listing)
            time.sleep(0.02)
    finally:
        _cleanup_temp_files(temp_files)

    if job is not None:
        job.close()  # 正常结束也清句柄；KILL_ON_JOB_CLOSE 清掉残留后代（orphan=0）
        job = None
    join_budget = max(0.1, min(5.0, timeout_s))
    for _r in readers:
        _r.join(timeout=join_budget)

    total_bytes = int(read_state["total"])
    truncated = bool(max_bytes is not None and total_bytes > max_bytes)
    if truncated:
        truncated_bytes = total_bytes - (len(head) + len(tail))
        head_text, decode_enc = _decode_console_ex(bytes(head))
        try:
            tail_text = bytes(tail).decode(decode_enc, "replace")
        except LookupError:
            tail_text = bytes(tail).decode("utf-8", "replace")
        marker = f"\n...[truncated {truncated_bytes} bytes]...\n"
        stdout = head_text + marker + tail_text
    else:
        truncated_bytes = 0
        stdout, decode_enc = _decode_console_ex(bytes(head) + bytes(tail))

    stderr_text = ""
    stderr_total_bytes = 0
    if capture_stderr:
        stderr_total_bytes = int(stderr_state["total"])
        stderr_truncated = bool(
            max_bytes is not None and stderr_total_bytes > max_bytes)
        if stderr_truncated:
            stderr_dropped = stderr_total_bytes - (
                len(stderr_head) + len(stderr_tail))
            stderr_head_text, stderr_enc = _decode_console_ex(bytes(stderr_head))
            try:
                stderr_tail_text = bytes(stderr_tail).decode(stderr_enc, "replace")
            except LookupError:
                stderr_tail_text = bytes(stderr_tail).decode("utf-8", "replace")
            stderr_text = (stderr_head_text
                           + f"\n...[truncated {stderr_dropped} bytes]...\n"
                           + stderr_tail_text)
        else:
            stderr_text, _ = _decode_console_ex(
                bytes(stderr_head) + bytes(stderr_tail))

    raw_exit = proc.returncode
    exit_code = int(raw_exit or 0)
    failure_class, diagnosis = _classify_bash_failure(
        spec, stdout, exit_code, truncated, decode_enc,
        stderr_text=stderr_text, stderr_captured=capture_stderr)
    content = {
        "stdout": stdout,
        "stderr": stderr_text,
        "stderr_bytes_total": stderr_total_bytes,
        "stderr_captured": capture_stderr,
        "exit_code": exit_code,
        "exit_code_known": raw_exit is not None,
        "stdout_bytes_total": total_bytes,
        "truncated": truncated,
        "truncated_bytes": truncated_bytes,
        "decode_enc": decode_enc,
        "failure_class": failure_class,
        "diagnosis": diagnosis,
    }
    if recursive_listing:
        content["hint"] = BASH_RECURSIVE_HINT
        content["next_action"] = BASH_RECURSIVE_NEXT_ACTION
    if raw_exit != 0:
        return {"ok": False, "error_code": "bash_failed", "name": name, "content": content}
    return {"ok": True, "name": name, "content": content}


# ---------------------------------------------------------------------- task
def _safe_interrupt(service: Any, session_id: str) -> None:
    try:
        service.interrupt(session_id, {})
    except Exception:  # noqa: BLE001 - 取消路径尽力而为，不掩盖主结论
        pass


# ---------------------------------------------- B4：异步在途 child / 孤儿中断
def _task_async_enabled() -> bool:
    """B6 异步开关：默认异步；``EUREKA_TASK_ASYNC_DEFAULT=0/false/no/off`` → 同步臂。"""
    raw = os.environ.get(ENV_TASK_ASYNC_DEFAULT)
    if raw is None or str(raw).strip() == "":
        return True
    return str(raw).strip().lower() not in ("0", "false", "no", "off")


def _halt_watcher(parent_sid: str, parent: Any, service: Any) -> None:
    """父 halt 守护线程：阻塞式等待（无 busy loop / 无界循环），置位后中断全部在途 child。"""
    halt = getattr(parent, "halt", None)
    wait = getattr(halt, "wait", None)
    if not callable(wait):
        return
    try:
        wait()
    except Exception:  # noqa: BLE001 - 取消路径尽力而为
        pass
    with _INFLIGHT_LOCK:
        children = list(_INFLIGHT_CHILDREN.pop(parent_sid, set()))
        _INFLIGHT_WATCHERS.pop(parent_sid, None)
    for child_sid in children:
        _safe_interrupt(service, child_sid)


def _register_inflight_child(parent_sid: str, parent: Any, service: Any,
                             child_sid: str) -> None:
    """把 async child 登记到父会话名下；每个父会话最多一个 halt 守护线程。"""
    if not isinstance(parent_sid, str) or not parent_sid:
        return
    thread: threading.Thread | None = None
    with _INFLIGHT_LOCK:
        _INFLIGHT_CHILDREN.setdefault(parent_sid, set()).add(child_sid)
        existing = _INFLIGHT_WATCHERS.get(parent_sid)
        if existing is None or not existing.is_alive():
            thread = threading.Thread(
                target=_halt_watcher, args=(parent_sid, parent, service),
                name=f"task-orphan-{parent_sid}", daemon=True)
            _INFLIGHT_WATCHERS[parent_sid] = thread
    if thread is not None:
        thread.start()


def _inflight_children_for(parent_sid: str) -> list[str]:
    """只读视图（供测试 / 诊断）：该父会话当前登记的在途 async child。"""
    with _INFLIGHT_LOCK:
        return sorted(_INFLIGHT_CHILDREN.get(parent_sid, set()))


# ---------------------------------------------- B5：深度契约（env > public > 无上限）
def _env_max_depth_override() -> int | None:
    """``EUREKA_TASK_MAX_DEPTH`` 存在且为数字时返回该值；否则 None（交给 public 契约）。"""
    raw = os.environ.get(ENV_TASK_MAX_DEPTH)
    if raw is None:
        return None
    text = str(raw).strip()
    if text == "":
        return None
    try:
        value = int(text)
    except (TypeError, ValueError):
        return None
    return value if value >= 0 else None


def _extract_contract_max_depth(data: Any) -> Any:
    """从 schema 取 ``maxDepth`` 默认值。真实契约（public/config_template/subagent_limits.schema.json）
    把默认嵌套在 ``properties.defaults.properties.maxDepth.default``；兼容合成/旧 schema 的
    顶层 ``defaults.maxDepth`` 或直接 ``maxDepth``（防「契约默认非 0 时收紧被静默忽略」）。"""
    if not isinstance(data, dict):
        return None
    # 1) 真实契约：properties.defaults.properties.maxDepth.default
    try:
        return data["properties"]["defaults"]["properties"]["maxDepth"]["default"]
    except (KeyError, TypeError):
        pass
    # 2) 合成/旧：顶层 defaults.maxDepth
    top = data.get("defaults")
    if isinstance(top, dict) and "maxDepth" in top:
        return top.get("maxDepth")
    # 3) 直接 maxDepth
    if "maxDepth" in data:
        return data.get("maxDepth")
    return None


def _contract_max_depth() -> int | None:
    """public ``subagent_limits.schema.json`` 的 ``maxDepth``（0/缺失 = 不设上限）。"""
    try:
        with open(SUBAGENT_LIMITS_SCHEMA_PATH, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception:  # noqa: BLE001 - 契约不可读 → 不设上限（不误杀）
        return None
    value = _extract_contract_max_depth(data)
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if value > 0 else None


def _effective_max_depth() -> int | None:
    """有效 maxDepth：env（若为数字，含 0）> public defaults.maxDepth > None；0/None=无上限。"""
    env_value = _env_max_depth_override()
    if env_value is not None:
        return env_value if env_value > 0 else None
    contract = _contract_max_depth()
    return contract if contract is not None and contract > 0 else None


def _child_final_text(service: Any, session_id: str) -> str:
    """child 最后一条非空 assistant 文本（无则空串）。

    分页读取（每页 200、最多 50 页 = 10k 消息），避免单页截断把最终回复漏掉。
    """
    text = ""
    after_seq = -1
    for _ in range(50):
        try:
            page = service.messages(session_id=session_id, after_seq=after_seq, limit=200)
        except Exception:  # noqa: BLE001
            return text
        items = page.get("messages") if isinstance(page, dict) else None
        if not isinstance(items, list) or not items:
            break
        for node in items:
            if not isinstance(node, dict) or node.get("role") != "assistant":
                continue
            for part in node.get("parts") or []:
                if not isinstance(part, dict) or part.get("type") != "text":
                    continue
                value = (part.get("data") or {}).get("text")
                if isinstance(value, str) and value.strip():
                    text = value
        next_cursor = page.get("next_cursor")
        if not next_cursor:
            break
        try:
            after_seq = int(next_cursor)
        except (TypeError, ValueError):
            break
    return text


def _task_identity_error(name: str, code: str, detail: Any, child_sid: str,
                         subagent_type: str) -> dict:
    """批④ C5：task 失败/超时/取消错误带上 child 身份（add-only）。

    多 task 批次里父可据此把失败映射回具体 child（``child_session_id`` +
    ``subagent_type``），不再只能靠顺序猜。
    """
    return {
        "ok": False,
        "error_code": code,
        "name": name,
        "content": {
            "detail": str(detail)[:300],
            "child_session_id": child_sid,
            "task_id": child_sid,
            "subagent_type": subagent_type,
        },
    }


def _child_progress(service: Any, child_sid: str, frame: dict) -> dict:
    """失败面进度遥测（add-only，有界；异常一律降级 None/0/False，不伪造、不抛）。

    用 ``service.messages(child_sid, after_seq=-1, limit=200)`` 有界计数：
    ``message_count`` / ``assistant_text_parts`` / ``has_final_text`` / ``last_seq``；
    ``elapsed_ms`` 用 frame 的 ``created_at_ms``/``updated_at_ms``（齐全时）。
    """
    progress: dict = {
        "message_count": 0,
        "assistant_text_parts": 0,
        "has_final_text": False,
        "last_seq": None,
        "elapsed_ms": None,
    }
    try:
        page = service.messages(session_id=child_sid, after_seq=-1, limit=200)
        items = page.get("messages") if isinstance(page, dict) else None
        if isinstance(items, list):
            count = 0
            text_parts = 0
            last_seq: int | None = None
            for node in items:
                if not isinstance(node, dict):
                    continue
                count += 1
                seq = node.get("seq")
                if isinstance(seq, int) and not isinstance(seq, bool):
                    if last_seq is None or seq > last_seq:
                        last_seq = seq
                if node.get("role") == "assistant":
                    for part in node.get("parts") or []:
                        if not isinstance(part, dict) or part.get("type") != "text":
                            continue
                        value = (part.get("data") or {}).get("text")
                        if isinstance(value, str) and value.strip():
                            text_parts += 1
            progress["message_count"] = count
            progress["assistant_text_parts"] = text_parts
            progress["has_final_text"] = text_parts > 0
            progress["last_seq"] = last_seq
            if isinstance(page, dict) and page.get("next_cursor"):
                progress["message_count_at_least_200"] = True
    except Exception:  # noqa: BLE001 - 进度读取失败 → 降级（不伪造、不抛）
        pass
    try:
        if isinstance(frame, dict):
            created = frame.get("created_at_ms")
            updated = frame.get("updated_at_ms")
            if (isinstance(created, int) and not isinstance(created, bool)
                    and isinstance(updated, int) and not isinstance(updated, bool)
                    and updated >= created):
                progress["elapsed_ms"] = int(updated - created)
    except Exception:  # noqa: BLE001
        progress["elapsed_ms"] = None
    return progress


def _child_terminal_failure(name: str, service: Any, child_sid: str,
                            frame: dict, subagent_type: str = "general") -> dict:
    """非 completed 终态 → typed ``task_failed``，content 透传 child 的错误细节。

    content 保留 ``terminal_reason``（原样）并追加：
    - ``error_code``：child 终态 ``terminal_error_code``（等价于 terminal 事件
      ``data.error_code``）；
    - ``error_details``：terminal 事件 ``data.error_details``（含 http_status /
      latency_ms / ttft_ms 等原值）。

    事件面不可读 / 无 ``fetch_events`` 时降级为仅 frame 字段（不伪造、不吞 error_code）。
    """
    reason = frame.get("terminal_reason") if isinstance(frame, dict) else None
    error_code = frame.get("terminal_error_code") if isinstance(frame, dict) else None
    error_details = None
    seq = frame.get("seq") if isinstance(frame, dict) else None
    try:
        after_seq = int(seq) - 1 if isinstance(seq, int) else -1
        rows = service.fetch_events(session_id=child_sid, after_seq=after_seq, limit=20)
    except Exception:  # noqa: BLE001 - 事件面不可读 → 降级（不伪造细节）
        rows = []
    for row in rows or []:
        if not isinstance(row, dict) or row.get("type") != "session.terminal":
            continue
        data = row.get("data")
        if isinstance(data, dict):
            if error_code is None:
                error_code = data.get("error_code")
            error_details = data.get("error_details")
        break
    content: dict = {"detail": f"child terminal_reason={reason}",
                     "terminal_reason": reason,
                     "child_session_id": child_sid,
                     "task_id": child_sid,
                     "subagent_type": subagent_type}
    if error_code is not None:
        content["error_code"] = error_code
    if error_details is not None:
        content["error_details"] = error_details
    # 2026-12-12（P2 信息层）：失败面进度遥测（add-only）+ 可续接提示。
    content["progress"] = _child_progress(service, child_sid, frame)
    if reason != "completed":
        content["resumable"] = True
        content["resume_hint"] = (
            "可用 task(task_id=<child_session_id>, prompt=...) 续接同一 child；"
            "终态续接会开新 run 并保留前序 messages/tool outputs，勿重头重做。")
    return {"ok": False, "error_code": "task_failed", "name": name, "content": content}


class _NullLock:
    """无 lock 的 parent 替身用空锁（测试 / 轻量对象）。"""

    def __enter__(self) -> "_NullLock":
        return self

    def __exit__(self, *exc: Any) -> bool:
        return False


_NULL_LOCK = _NullLock()
_SUSPEND_TASK = "SU-01"


def _parent_lock(parent: Any) -> Any:
    lock = getattr(parent, "lock", None)
    return lock if lock is not None else _NULL_LOCK


def _apply_parent_activity(parent: Any) -> None:
    """批③：对已判定「child epoch 严格前进」的父做一次 O(1) 续命（持 parent.lock）。

    只增不减：``last_progress_mono=now`` 且 ``activity_epoch += 1``。幂等去重由调用方
    的 local ``last_seen`` 负责；本函数只执行一次刷新。
    """
    if parent is None:
        return
    try:
        with _parent_lock(parent):
            parent.last_progress_mono = time.monotonic()
            parent.activity_epoch = int(getattr(parent, "activity_epoch", 0) or 0) + 1
    except Exception:  # noqa: BLE001 - 观测/续命失败不得影响等待主路径
        pass


def _parent_suspend_begin(service: Any, parent: Any, kind: str) -> bool:
    """进入父会话 SU-01 suspend（优先复用 service 方法，测试替身可只提供字段面）。"""
    if parent is None:
        return False
    try:
        fn = getattr(service, "_suspend_begin", None)
        if callable(fn):
            fn(parent, kind)
        else:
            now = time.monotonic()
            with _parent_lock(parent):
                if int(getattr(parent, "suspend_depth", 0) or 0) == 0:
                    parent.suspend_kind = kind
                    parent.suspend_started_mono = now
                parent.suspend_depth = int(getattr(parent, "suspend_depth", 0) or 0) + 1
                parent.liveness_state = "suspended"
        return True
    except Exception:  # noqa: BLE001
        return False


def _parent_suspend_end(service: Any, parent: Any, kind: str) -> None:
    """结束父会话 SU-01 suspend，结算到 ``task_wait_accum_s``（幂等）。"""
    if parent is None:
        return
    try:
        fn = getattr(service, "_suspend_end", None)
        if callable(fn):
            fn(parent, kind)
            return
        now = time.monotonic()
        with _parent_lock(parent):
            depth = int(getattr(parent, "suspend_depth", 0) or 0)
            if depth <= 0:
                return
            depth -= 1
            parent.suspend_depth = depth
            if depth == 0:
                started = float(getattr(parent, "suspend_started_mono", 0.0) or 0.0)
                if started > 0:
                    elapsed = max(0.0, now - started)
                    if kind == _SUSPEND_TASK:
                        parent.task_wait_accum_s = float(
                            getattr(parent, "task_wait_accum_s", 0.0) or 0.0) + elapsed
                    else:
                        parent.suspend_accum_s = float(
                            getattr(parent, "suspend_accum_s", 0.0) or 0.0) + elapsed
                parent.suspend_kind = None
                parent.suspend_started_mono = 0.0
                parent.liveness_state = "active"
    except Exception:  # noqa: BLE001
        pass


def _child_is_resident(service: Any, child_sid: str) -> bool:
    """child 是否在父 executor 真实内存（重建态 / 跨 shard 视为非 resident）。

    无 ``is_resident`` 面（最小 fake）时按 resident 处理，保持旧测试兼容。
    """
    fn = getattr(service, "is_resident", None)
    if not callable(fn):
        return True
    try:
        return bool(fn(child_sid))
    except Exception:  # noqa: BLE001
        return True


def await_child_terminal(service: Any, child_sid: str, *, halt: Any,
                         name: str = "task", subagent_type: str = "general",
                         timeout_s: float | None = None,
                         arm: str | None = None,
                         parent: Any = None) -> dict:
    """等待 child 进入终态并取回最终 assistant 文本（同步臂 / 异步合成臂共用）。

    - 终态 ``completed`` 且有文本 → ``{ok:True, content:{text, child_session_id,
      subagent_type[, arm, status]}}``；
    - 非 completed / 无文本 / 读失败 / 父取消 / 超时 → typed error（不伪造结果）；
    - 父 ``halt`` 或超时 → 中断 child（无孤儿）。

    批③（add-only）：提供 ``parent`` 时，
    - 进入/退出记 SU-01 suspend（V1/V2 扣除）；批④ C4 起 ``timeout_s`` 语义改为
      「child 无进展窗口」+ ``EUREKA_TASK_TIMEOUT_MAX_S`` 硬顶（覆盖批③无条件 600s）；
    - 每轮读 child ``frame["activity_epoch"]``，**严格大于本轮已见值且 child 为真实内存帧**
      才 ``_apply_parent_activity(parent)``（last_progress 刷新 + activity_epoch+1）；
      epoch 相等 / 重建态恒 0 → 完全 no-op（不自续命；跨 shard/LRU 降级为无联动）。
    """
    if timeout_s is None:
        timeout_s = max(0.1, _env_float(ENV_TASK_TIMEOUT_S, DEFAULT_TASK_TIMEOUT_S))
    # C4：timeout_s 语义 = child 无进展窗口（非总时长）；max_total = 硬顶（总时长）。
    # 覆盖批③「无条件 600s」，见 20261209_模块i_EurekaProkaryon_委派并行语义修复.md
    # §6.3/§2.1。硬顶至少不低于窗口，保证默认 3600s 生效。
    max_total = max(timeout_s, _env_float(ENV_TASK_TIMEOUT_MAX_S,
                                          DEFAULT_TASK_TIMEOUT_MAX_S))
    started = time.monotonic()
    last_progress = started
    idle_deadline = started + timeout_s
    last_seq: int | None = None
    last_progress_epoch = 0
    # local seen 初值 0：epoch=0（idle / 重建）不算进展；首个正 epoch 只续命一次。
    last_seen_epoch = 0
    resume_count = 0  # B：瞬态故障自动续推计数（有限次）
    interrupted_resume_count = 0  # 模块17 P3：中断(可续)同 child 续跑计数（有限次）
    # K2：module17 公开 await_child_outcome 消费面（KernelClientPort 注入；帧缺 canonical 轴时回退）。
    _m17_pub, _m17_provider, _m17_port = _new_module17_outcome_probe(service)
    suspended = _parent_suspend_begin(service, parent, _SUSPEND_TASK)
    try:
        while True:
            try:
                frame = service.state(child_sid)
            except Exception as exc:  # noqa: BLE001
                return _task_identity_error(
                    name, "task_failed",
                    f"child state 读取失败: {type(exc).__name__}: {exc}",
                    child_sid, subagent_type)
            now = time.monotonic()
            outcome_info = None
            if _m17_pub is not None and _frame_has_canonical_axes_keys(frame):
                outcome_info = _module17_await_outcome(
                    _m17_pub, _m17_provider, _m17_port, child_sid, frame)
            lifecycle = None
            canonical_resumable: bool | None = None
            if outcome_info is not None:
                env = outcome_info.get("envelope")
                if isinstance(env, dict):
                    lifecycle = env.get("lifecycle")
                    canonical_resumable = env.get("terminal_resumable")
            if isinstance(frame, dict):
                # C4 进展判定：seq / activity_epoch 严格前进即视为进展并重置无进展窗口。
                seq = frame.get("seq")
                if isinstance(seq, int) and (last_seq is None or seq > last_seq):
                    last_seq = seq
                    last_progress = now
                    idle_deadline = now + timeout_s
                progress_epoch = frame.get("activity_epoch")
                if isinstance(progress_epoch, int) and progress_epoch > last_progress_epoch:
                    last_progress_epoch = progress_epoch
                    last_progress = now
                    idle_deadline = now + timeout_s
            if parent is not None and isinstance(frame, dict):
                child_epoch = frame.get("activity_epoch")
                if (isinstance(child_epoch, int) and child_epoch > last_seen_epoch
                        and _child_is_resident(service, child_sid)):
                    last_seen_epoch = child_epoch
                    _apply_parent_activity(parent)
            state = frame.get("state") if isinstance(frame, dict) else None
            if lifecycle is not None:
                # module17 canonical lifecycle 优先（closed≠dead；terminal_resumable 三态）。
                is_terminal = lifecycle in ("completed", "failed", "interrupted")
                if not is_terminal and isinstance(outcome_info, dict):
                    is_terminal = outcome_info.get("outcome") in ("dead", "superseded")
            else:
                is_terminal = (state == "terminal")
            if is_terminal:
                reason = frame.get("terminal_reason") if isinstance(frame, dict) else None
                if lifecycle in ("completed", "failed", "interrupted"):
                    reason = lifecycle
                if reason != "completed":
                    # 模块17 §三 P3 / §九 INV-4（resume-not-redo）：child 被标「中断(可续)」→
                    # 父侧**续推同一 child（同 task_id）**，绝不弃子重 spawn / 整任务重来。
                    # canonical 三态：仅 terminal_resumable is True 才续；null(legacy) 不臆测 true。
                    if lifecycle == "interrupted":
                        resumable_signal = canonical_resumable
                    else:
                        resumable_signal = frame.get("resumable")
                    if (reason == "interrupted"
                            and isinstance(resumable_signal, bool) and resumable_signal
                            and interrupted_resume_count < _TASK_INTERRUPTED_RESUME_MAX
                            and (halt is None or not halt.is_set())):
                        interrupted_resume_count += 1
                        resumed = False
                        resume_fn = getattr(service, "resume_interrupted_session", None)
                        try:
                            if callable(resume_fn):
                                outcome = resume_fn(child_sid)
                                resumed = bool(isinstance(outcome, dict)
                                               and outcome.get("resumed"))
                            else:
                                # 最小 fake / 旧服务无续跑入口：走既有 prompt 新 run 语义
                                # （同 child 历史保留，仍是 task_id 续接而非重 spawn）。
                                service.prompt(child_sid,
                                               {"text": _TASK_INTERRUPTED_RESUME_PROMPT})
                                resumed = True
                        except Exception:  # noqa: BLE001 - 续跑失败 → 按原终态返回（不伪造）
                            resumed = False
                        if resumed:
                            now2 = time.monotonic()
                            last_progress = now2
                            idle_deadline = now2 + timeout_s
                            last_seq = None
                            last_progress_epoch = 0
                            last_seen_epoch = 0
                            time.sleep(max(0.01, min(TASK_POLL_S, 1.0)))
                            continue
                    # B：瞬态模型故障 → re-prompt 同一 child 续推（历史保留，有限次），
                    # 不直接判 task_failed。错误码取自 frame，缺失时回退读 session.terminal 事件。
                    err_code = frame.get("terminal_error_code") if isinstance(frame, dict) else None
                    err_details = (frame.get("terminal_error_details")
                                   if isinstance(frame, dict) else None)
                    if err_code is None or err_details is None:
                        try:
                            _seq0 = frame.get("seq") if isinstance(frame, dict) else None
                            _after0 = int(_seq0) - 1 if isinstance(_seq0, int) else -1
                            for _row in service.fetch_events(
                                    session_id=child_sid, after_seq=_after0, limit=20) or []:
                                if (isinstance(_row, dict)
                                        and _row.get("type") == "session.terminal"):
                                    _d0 = _row.get("data")
                                    if isinstance(_d0, dict):
                                        if err_code is None:
                                            err_code = _d0.get("error_code")
                                        if err_details is None:
                                            err_details = _d0.get("error_details")
                                    break
                        except Exception:  # noqa: BLE001 - 事件面不可读 → 不续推
                            pass
                    if (_is_transient_terminal(err_code, err_details)
                            and resume_count < _TASK_TRANSIENT_RESUME_MAX
                            and (halt is None or not halt.is_set())):
                        resume_count += 1
                        try:
                            service.prompt(child_sid, {"text": _TASK_TRANSIENT_RESUME_PROMPT})
                        except Exception:  # noqa: BLE001 - 续推失败 → 按原终态返回
                            return _child_terminal_failure(name, service, child_sid, frame,
                                                           subagent_type)
                        # 续推 = 新活动：重置无进展窗口与已见游标（不重置 max_total 总预算）。
                        now2 = time.monotonic()
                        last_progress = now2
                        idle_deadline = now2 + timeout_s
                        last_seq = None
                        last_progress_epoch = 0
                        last_seen_epoch = 0
                        time.sleep(max(0.01, min(TASK_POLL_S, 1.0)))
                        continue
                    return _child_terminal_failure(name, service, child_sid, frame,
                                                   subagent_type)
                text = _child_final_text(service, child_sid)
                if not text:
                    return _error(name, "task_failed", "child 无最终 assistant 文本")
                content = {"text": text, "child_session_id": child_sid,
                           "task_id": child_sid,
                           "subagent_type": subagent_type}
                if arm is not None:
                    content["arm"] = arm
                    content["status"] = "completed"
                return {"ok": True, "name": name, "content": content}
            if halt is not None and halt.is_set():
                _safe_interrupt(service, child_sid)
                return _task_identity_error(
                    name, "task_cancelled", "父会话已取消，child 已 interrupt",
                    child_sid, subagent_type)
            if now > idle_deadline:
                _safe_interrupt(service, child_sid)
                return _task_identity_error(
                    name, "task_timeout",
                    f"child 在 {timeout_s:.1f}s 内无进展", child_sid, subagent_type)
            if now - started > max_total:
                _safe_interrupt(service, child_sid)
                return _task_identity_error(
                    name, "task_timeout",
                    f"child 超过硬顶 {max_total:.1f}s 仍未终态（已暂停，仍存活）。"
                    f"若确认非卡死，可用 task(task_id={child_sid}, prompt=...) 续接同一 child 继续；"
                    f"否则视为放弃该 child。", child_sid, subagent_type)
            time.sleep(max(0.01, min(TASK_POLL_S, 1.0)))
    finally:
        if suspended:
            _parent_suspend_end(service, parent, _SUSPEND_TASK)


def _resume_child_binding(parent: Any, resume_frame: Any, subagent_type: str,
                          context: Any) -> tuple[dict | None, str | None]:
    """续接 child 时解析本轮应携带的 model / variant（2026-12-14）。

    背景：child 只在**创建时**继承父 model（`_run_task` 新建分支）；后续续接
    `service.prompt(task_id, {text})` 不带 model，child 会永久锁死在创建时的
    provider（典型症状：父已切到 openai，长期 subagent 仍打旧的自定义 / cf 端点）。
    本函数让续接跟随**父会话当前 model**；自定义 subagent 的 ``lock_model`` /
    ``lock_variant`` 仍优先（与新建分支同口径）。builtin general/eureka 不做锁。
    """
    parent_model = getattr(parent, "model", None)
    parent_provider = parent_model.get("provider") if isinstance(parent_model, dict) else None
    parent_model_id = parent_model.get("model_id") if isinstance(parent_model, dict) else None
    parent_variant = getattr(parent, "variant", None)
    if not isinstance(parent_variant, str) or not parent_variant.strip():
        parent_variant = None

    frame = resume_frame if isinstance(resume_frame, dict) else {}
    frame_model = frame.get("model") if isinstance(frame.get("model"), dict) else {}
    child_provider = frame_model.get("provider")
    child_model_id = frame_model.get("model_id")

    is_builtin = str(subagent_type or "").lower() in _BUILTIN_TASK_LOWER
    custom_record = None if is_builtin else _custom_agent_record(context, subagent_type)
    if custom_record is not None:
        eureka_cfg = custom_record.get("eureka") or {}
        if bool(eureka_cfg.get("lock_model")):
            locked = custom_record.get("model")
            if isinstance(locked, str) and locked.strip():
                fallback = child_provider if isinstance(child_provider, str) else ""
                locked_provider, locked_id = _split_model_ref(locked, fallback)
                if locked_provider and locked_id:
                    child_provider, child_model_id = locked_provider, locked_id
            # 锁模型：不回退父 model；沿用 child 当前 model。
            model = ({"provider": child_provider, "model_id": child_model_id}
                     if isinstance(child_provider, str) and child_provider
                     and isinstance(child_model_id, str) and child_model_id else None)
        else:
            model = ({"provider": parent_provider, "model_id": parent_model_id}
                     if isinstance(parent_provider, str) and parent_provider
                     and isinstance(parent_model_id, str) and parent_model_id else None)
        if bool(eureka_cfg.get("lock_variant")):
            locked_variant = custom_record.get("variant")
            variant = locked_variant.strip() if isinstance(locked_variant, str) and \
                locked_variant.strip() else None
        else:
            variant = parent_variant
        return model, variant

    model = ({"provider": parent_provider, "model_id": parent_model_id}
             if isinstance(parent_provider, str) and parent_provider
             and isinstance(parent_model_id, str) and parent_model_id else None)
    return model, parent_variant


def _run_task(parsed: dict, context: Any, name: str) -> dict:
    prompt = parsed.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        return _error(name, "task_bad_arguments", "prompt 必须是非空字符串")
    raw_task_id = parsed.get("task_id")
    resume_requested = raw_task_id is not None
    subagent_type = parsed.get("subagent_type", "general")
    if resume_requested:
        # 续接：child 实际 agent/model 不变；subagent_type 仅用于错误文案，不做新建校验。
        if not isinstance(subagent_type, str) or not subagent_type.strip():
            subagent_type = "general"
    else:
        allowed_subagents = task_allowed_subagents(context)
        if not isinstance(subagent_type, str) or subagent_type not in allowed_subagents:
            return _error(
                name, "task_subagent_not_allowed",
                f"仅支持 subagent_type ∈ {allowed_subagents}；自定义 agent 须在 "
                f".eureka/agents/<id>.md 定义且 mode=subagent|all。")
    description = parsed.get("description")
    if description is not None and not isinstance(description, str):
        return _error(name, "task_bad_arguments", "description 必须是字符串")

    service, parent = _context_parts(context)
    if service is None or parent is None:
        return _error(name, "tool_context_missing", "task 需要执行上下文 {service, session}")
    halt = getattr(parent, "halt", None)
    if halt is not None and halt.is_set():
        return _error(name, "task_cancelled", "父会话已取消（未创建 child）")

    parent_sid = getattr(parent, "session_id", "") or ""
    # 可选续接（task_id）：复用同一 child，不新建、不改深度/父 model。
    if resume_requested:
        if not isinstance(raw_task_id, str) or not raw_task_id.strip():
            return _error(name, "task_bad_arguments",
                          "task_id 必须是非空字符串（上次 task 返回的 child_session_id）")
        try:
            resume_frame = service.state(raw_task_id)
        except Exception as exc:  # noqa: BLE001 - 不存在 / 读面失败 → typed（不静默新建）
            return _error(name, "task_resume_not_found",
                          f"task_id 对应 child 不可用: {type(exc).__name__}: {exc}")
        owner = None
        if isinstance(resume_frame, dict):
            metadata = resume_frame.get("metadata")
            owner = resume_frame.get("parentID") or (
                (metadata or {}).get("parent_session_id") if isinstance(metadata, dict) else None)
        if owner != parent_sid:
            return _error(name, "task_resume_forbidden",
                          f"task_id {raw_task_id!r} 不属于当前父会话，拒绝续接")
        try:
            # 2026-12-14：续接跟随父会话当前 model（自定义 subagent 的 lock 优先），
            # 防止 long-lived child 永久锁死在创建时的 provider。
            resume_subagent_type = subagent_type
            frame_meta = resume_frame.get("metadata") if isinstance(resume_frame, dict) else None
            if isinstance(frame_meta, dict) and isinstance(
                    frame_meta.get("subagent_type"), str) and frame_meta["subagent_type"].strip():
                resume_subagent_type = frame_meta["subagent_type"].strip()
            resume_model, resume_variant = _resume_child_binding(
                parent, resume_frame, resume_subagent_type, context)
            resume_body: dict = {"text": prompt}
            if resume_model is not None:
                resume_body["model"] = resume_model
            if resume_variant is not None:
                resume_body["variant"] = resume_variant
            service.prompt(raw_task_id, resume_body)
        except Exception as exc:  # noqa: BLE001
            return _error(name, "task_resume_failed",
                          f"续接 child 失败: {type(exc).__name__}: {exc}")
        if _task_async_enabled():
            _register_inflight_child(parent_sid, parent, service, raw_task_id)
            return {
                "ok": True,
                "name": name,
                "content": {"child_session_id": raw_task_id, "task_id": raw_task_id,
                            "arm": "async", "status": "running"},
            }
        return await_child_terminal(service, raw_task_id, halt=halt, name=name,
                                    subagent_type=subagent_type, parent=parent)

    parent_meta = getattr(parent, "metadata", None)
    parent_meta = parent_meta if isinstance(parent_meta, dict) else {}
    # W6-A：子会话继承父会话工作目录（会话根；空则回退进程根）——保证嵌套同仓。
    parent_root = getattr(parent, "repo_root", "") or str(_repo_root_path())
    try:
        parent_depth = int(parent_meta.get("task_depth", 0))
    except (TypeError, ValueError):
        parent_depth = 0
    depth = parent_depth + 1
    # B5 深度契约：env（数字）> public defaults.maxDepth（0=不限）> 无上限；超限 fail-loud。
    max_depth = _effective_max_depth()
    if max_depth is not None and depth > max_depth:
        return _error(name, "task_depth_exceeded",
                      f"task 嵌套深度 {depth} 超有效上限 {max_depth}")

    parent_model = getattr(parent, "model", None)
    provider = parent_model.get("provider") if isinstance(parent_model, dict) else None
    model_id = parent_model.get("model_id") if isinstance(parent_model, dict) else None
    if not isinstance(provider, str) or not provider or \
            not isinstance(model_id, str) or not model_id:
        return _error(name, "task_create_failed", "父会话 model 不可用于创建 child")

    # f45 P9：自定义 subagent 的 child 使用其**自身**配置——agent=该 id，prompt 由
    # P7 的 prompt_assembly 依 child.agent 自行装配；tools 由 create_session 应用
    # registry profile（restrict_tools/allowed_tools）。model/variant 语义 =
    # ``lock ? agent.model/variant : 父``；治理三族 / general 行为保持不变。
    is_builtin_subagent = subagent_type.lower() in _BUILTIN_TASK_LOWER
    custom_record = None if is_builtin_subagent else \
        _custom_agent_record(context, subagent_type)
    if not is_builtin_subagent and custom_record is None:
        return _error(name, "task_subagent_not_allowed",
                      f"自定义 subagent {subagent_type!r} 当前不可解析（registry 未命中 / 非法）")
    child_agent = "eureka" if subagent_type == "general" else subagent_type
    child_model: dict = {"provider": provider, "model_id": model_id}
    if custom_record is not None:
        eureka_cfg = custom_record.get("eureka") or {}
        if bool(eureka_cfg.get("lock_model")):
            locked = custom_record.get("model")
            if isinstance(locked, str) and locked.strip():
                locked_provider, locked_id = _split_model_ref(locked, provider)
                child_model = {"provider": locked_provider, "model_id": locked_id}
        if bool(eureka_cfg.get("lock_variant")):
            locked_variant = custom_record.get("variant")
            if isinstance(locked_variant, str) and locked_variant.strip():
                child_model["variant"] = locked_variant.strip()
        else:
            parent_variant = getattr(parent, "variant", None)
            if isinstance(parent_variant, str) and parent_variant.strip():
                child_model["variant"] = parent_variant.strip()

    metadata = {
        "parent_session_id": getattr(parent, "session_id", ""),
        "tool": "task",
        "subagent_type": subagent_type,
        "task_depth": depth,
        # B7 R-1-a（面-C×面-B 协同 §10.2，2026-11-26）：task 路径 spawn 的创建方
        # 显式提供结构化来历，供面-B 投影到 session.created.info/data 顶层
        # （面-C 不推断、不写 title 反推；面-B add-only 投影）。
        "session_kind": "spawn",
    }
    if isinstance(description, str) and description.strip():
        metadata["description"] = description.strip()[:200]
    # W6-A（add-only）：子会话同仓——workspace_root 随 metadata 持久化。
    if parent_root:
        metadata["workspace_root"] = parent_root

    # P11：child 出生即带「核 task 签名形态」title 与 parentID——
    # 桥 `u0_task_subagent_synthesizer._TASK_TITLE_SIGNATURE` 的唯一判据是
    # `<description> (@<agent> subagent)`；缺它则零合成（委派区/agents.db 无行）。
    label = (description or "").strip()[:120] or "task"
    child_title = f"{label} (@{subagent_type} subagent)"
    parent_sid = metadata.get("parent_session_id") or ""
    # general 保持 eureka（现状）；治理三族 / 自定义 subagent child 直接以真实 agent
    # 出生（权限矩阵 / prompt 装配 / 左栏徽标依赖真实 ``agent``）。
    create_body = {
        "agent": child_agent,
        "model": child_model,
        "metadata": metadata,
        "title": child_title,
        "parentID": parent_sid,
    }
    # W6-A（add-only）：把父会话工作目录作为 child location 传入，嵌套子会话同仓。
    if parent_root:
        create_body["location"] = {"directory": parent_root.replace("\\", "/")}
    try:
        _status, frame = service.create_session(create_body)
    except Exception as exc:  # noqa: BLE001 - 统一映射为 typed error（不伪造）
        return _error(name, "task_create_failed", f"{type(exc).__name__}: {exc}")
    child_sid = frame.get("session_id") if isinstance(frame, dict) else None
    if not isinstance(child_sid, str) or not child_sid:
        return _error(name, "task_create_failed", "child session_id 缺失")

    try:
        service.prompt(child_sid, {"text": prompt})
    except Exception as exc:  # noqa: BLE001
        _safe_interrupt(service, child_sid)
        return _error(name, "task_prompt_failed", f"{type(exc).__name__}: {exc}")

    # B6 默认异步臂：创建 + prompt 后立即返回；父 worker 释放，支持 fan-out>1。
    if _task_async_enabled():
        _register_inflight_child(parent_sid, parent, service, child_sid)
        return {
            "ok": True,
            "name": name,
            "content": {"child_session_id": child_sid, "task_id": child_sid,
                        "arm": "async", "status": "running"},
        }

    # 同步开关臂（EUREKA_TASK_ASYNC_DEFAULT=0）：保持现状轮询到终态。
    return await_child_terminal(service, child_sid, halt=halt, name=name,
                                subagent_type=subagent_type, parent=parent)


def _run_governance_submit(parsed: dict, context: Any, name: str) -> dict:
    """治理上交：转发到本实例治理桥 ``/api/governance/submit``（typed error，永不抛）。

    发起会话 ``session_id`` **强制**取自执行上下文（覆盖任何模型参数，不得省略/伪造）。
    ``wait`` 缺省 false，不阻塞治理终态。桥返回 ``{"data": {...}}`` 时解包归一。
    """
    session_id = _session_id_of(context)
    if session_id is None:
        return _error(name, "tool_context_missing",
                      "governance_submit 缺少发起会话 session_id")
    submission_type = parsed.get("submission_type")
    if submission_type not in GOVERNANCE_SUBMISSION_TYPES:
        return _error(name, "tool_bad_arguments",
                      f"submission_type 必须是 {list(GOVERNANCE_SUBMISSION_TYPES)} 之一")
    if submission_type == "exemption" and parsed.get("skip_human_review") is True:
        # 与 contract 同口径硬拒：时间墙特批必经人类裁决 / 狂奔档档位机制，不靠信封字段。
        return _error(name, "tool_bad_arguments",
                      "submission_type=exemption 不接受 skip_human_review=true"
                      "（时间墙特批必经人类裁决，狂奔档由档位机制免裁决）")
    for field in ("submission_id", "initiator", "target", "what", "why"):
        value = parsed.get(field)
        if not isinstance(value, str) or not value.strip():
            return _error(name, "tool_bad_arguments", f"{field} 必须是非空字符串")
    if not isinstance(parsed.get("excluded_alternatives"), list):
        return _error(name, "tool_bad_arguments", "excluded_alternatives 必须是数组")

    payload = dict(parsed)
    payload["session_id"] = session_id  # 强制执行上下文会话；模型参数不可伪造/省略
    payload.setdefault("wait", False)
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    url = _resolve_governance_bridge_base() + "/api/governance/submit"
    request = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=GOVERNANCE_BRIDGE_TIMEOUT_S) as resp:
            raw = resp.read()
            http_status = int(getattr(resp, "status", 0) or 0)
    except urllib.error.HTTPError as exc:  # 4xx/5xx：桥已返回结构化错误体
        try:
            raw = exc.read()
        except Exception:  # noqa: BLE001
            raw = b""
        http_status = int(getattr(exc, "code", 0) or 0)
    except Exception as exc:  # noqa: BLE001 - 连接拒绝 / DNS / 超时
        return _error(name, "governance_bridge_unreachable",
                      f"{type(exc).__name__}: {exc}")

    try:
        parsed_body = json.loads(raw.decode("utf-8")) if raw else {}
    except Exception:  # noqa: BLE001
        return _error(name, "governance_bad_response",
                      f"桥响应不是 JSON（HTTP {http_status}）")
    if not isinstance(parsed_body, dict):
        return _error(name, "governance_bad_response",
                      f"桥响应不是 JSON 对象（HTTP {http_status}）")

    data = parsed_body.get("data")
    snapshot = dict(data) if isinstance(data, dict) else dict(parsed_body)
    status = snapshot.get("status")
    status = status if isinstance(status, str) and status else "unknown"
    if not snapshot.get("submission_id"):
        snapshot["submission_id"] = parsed.get("submission_id")

    if http_status and not (200 <= http_status < 300):
        return _error(name, "governance_submit_failed",
                      snapshot.get("message") or f"治理桥返回 HTTP {http_status}")
    if snapshot.get("ok") is False:
        result = _error(name, "governance_submit_failed",
                        snapshot.get("message") or "上交失败")
        result["content"] = {**snapshot, "ok": False, "status": status}
        return result
    if status not in GOVERNANCE_KNOWN_STATUSES:
        result = _error(name, "governance_bad_response",
                        snapshot.get("message") or "上交响应缺少事务状态")
        result["content"] = {**snapshot, "ok": False, "status": status}
        return result
    return {
        "ok": True,
        "name": name,
        "content": {
            **snapshot,
            "ok": True,
            "status": status,
            "message": _governance_status_message(status),
        },
    }


# ---------------------------------------------------------------- skill 工具
SKILL_DIRS_DEFAULT = (".eureka/skills", ".opencode/skills")
SKILL_FILE_LIST_LIMIT = 10


def _skill_dirs(context: Any = None) -> list[Path]:
    raw = (os.environ.get("EUREKA_SKILLS_DIRS") or "").strip()
    if not raw and isinstance(context, dict):
        service = context.get("service")
        cfg = getattr(service, "config", None)
        raw = str(getattr(cfg, "skills_dirs", "") or "").strip()
    root = _repo_root_path()
    if raw:
        dirs: list[Path] = []
        for item in raw.split(","):
            item = item.strip()
            if not item:
                continue
            path = Path(item)
            dirs.append(path if path.is_absolute() else root / item)
        return dirs
    return [root / item for item in SKILL_DIRS_DEFAULT]


def _skill_md_direct(skill_name: str, context: Any = None) -> Path | None:
    """直接命中 ``<dir>/<name>/SKILL.md``；解析后必须仍在基目录内（防路径穿越）。"""
    for base in _skill_dirs(context):
        try:
            base_resolved = base.resolve()
        except OSError:
            continue
        if not base_resolved.is_dir():
            continue
        candidate = base_resolved / skill_name / "SKILL.md"
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if base_resolved in resolved.parents and resolved.is_file():
            return resolved
    return None


def _skill_md_by_frontmatter(skill_name: str, context: Any = None) -> Path | None:
    """frontmatter name 与目录名不一致时的回退发现。"""
    import skills as skills_mod  # 本地导入：可选依赖（pyyaml），不在工具面加载期硬绑
    found = skills_mod.discover_skills([str(d) for d in _skill_dirs(context)])
    for item in found:
        if item.get("name") == skill_name:
            return Path(str(item.get("location")))
    return None


def _skill_files(base_dir: Path) -> list[str]:
    files: list[str] = []
    try:
        for path in sorted(base_dir.rglob("*")):
            if not path.is_file() or path.name == "SKILL.md":
                continue
            files.append(str(path.resolve()))
            if len(files) >= SKILL_FILE_LIST_LIMIT:
                break
    except OSError:
        pass
    return files


def _run_skill(parsed: dict, context: Any, name: str) -> dict:
    """加载技能 SKILL.md（只读；权限全 agent 开放）。"""
    skill_name = parsed.get("name")
    if not isinstance(skill_name, str) or not skill_name.strip():
        return _error(name, "tool_bad_arguments", "name 必须是非空字符串")
    skill_name = skill_name.strip()
    md = _skill_md_direct(skill_name, context)
    if md is None:
        md = _skill_md_by_frontmatter(skill_name, context)
    if md is None:
        return {"ok": False, "error_code": "skill_not_found", "name": name,
                "content": {"detail": f"skill_not_found: {skill_name}"}}
    try:
        text = md.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return _error(name, "skill_read_failed", f"{type(exc).__name__}: {exc}")
    base_dir = md.parent
    files = _skill_files(base_dir)
    content = "\n".join([
        f'<skill_content name="{skill_name}">',
        f"# Skill: {skill_name}",
        "",
        text.strip(),
        "",
        f"Base directory for this skill: {base_dir}",
        "Relative paths in this skill (e.g., scripts/, reference/) are relative to this base directory.",
        "Note: file list is sampled.",
        "",
        "<skill_files>",
        "\n".join(f"<file>{item}</file>" for item in files),
        "</skill_files>",
        "</skill_content>",
    ])
    return {"ok": True, "name": name,
            "content": {"name": skill_name, "base_dir": str(base_dir),
                        "content": content, "files": files}}


# ------------------------------------------------------- 代码库搜索（grep/glob/list）
# 只读搜索面：纯 Python 有界遍历（不依赖本机 ripgrep，保证可复现）。
# 权限与 read 工具同源（_agent_of / _resolve_in_root / 读权限矩阵）；
# 有界预算：文件数 / 代码级 deadline / 单文件大小 / 二进制 / 结果字节上限。
ENV_SEARCH_EXCLUDE = "EUREKA_SEARCH_EXCLUDE"
ENV_SEARCH_MAX_FILES = "EUREKA_SEARCH_MAX_FILES"
ENV_SEARCH_TIMEOUT_S = "EUREKA_SEARCH_TIMEOUT_S"
ENV_SEARCH_MAX_FILE_BYTES = "EUREKA_SEARCH_MAX_FILE_BYTES"
DEFAULT_SEARCH_EXCLUDE = (
    ".git", "node_modules", "__pycache__", ".pytest_cache", ".venv", "venv",
    "target", "dist", "build", "out-offset-*", "test_reports", "runtime", "cold-archive",
    ".eureka-self-iteration",
)
SEARCH_MAX_SCANNED_FILES = 20000
SEARCH_MAX_SCANNED_FILES_CAP = 200000
SEARCH_TIMEOUT_S = 20.0
SEARCH_TIMEOUT_MIN_S = 1.0
SEARCH_TIMEOUT_MAX_S = 120.0
SEARCH_MAX_FILE_BYTES = 2 * 1024 * 1024
SEARCH_BINARY_PROBE_BYTES = 8192
SEARCH_LINE_MAX_CHARS = 500
SEARCH_RESULT_MAX_BYTES = 200 * 1024
SEARCH_PATTERN_MAX_CHARS = 500
SEARCH_CHILD_GRACE_S = 3.0
_FILE_ATTRIBUTE_REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
# ---- 分页 / 续页（T0）与快路开关（T1/T2）----
SEARCH_CURSOR_VERSION = 1
SEARCH_PAGE_GREP = 100
SEARCH_PAGE_GREP_CAP = 500
SEARCH_PAGE_GLOB = 200
SEARCH_PAGE_GLOB_CAP = 1000
SEARCH_PAGE_LIST = 200
SEARCH_PAGE_LIST_CAP = 500
LIST_MAX_DEPTH = 5
READ_DEFAULT_LIMIT = 200
READ_LIMIT_CAP = 2000
READ_SMALL_FULL_BYTES = 256 * 1024
ENV_SEARCH_RG = "EUREKA_SEARCH_RG"
ENV_SEARCH_MANIFEST = "EUREKA_SEARCH_MANIFEST"
ENV_SEARCH_PARALLEL = "EUREKA_SEARCH_PARALLEL"
SEARCH_PARALLEL_MIN_FILES = 200
SEARCH_PARALLEL_MAX_WORKERS = 4
# ---- WPD 结果裁定 / 覆盖度（search_claim@1，add-only；EUREKA_SEARCH_CLAIM=0 关闭）----
ENV_SEARCH_CLAIM = "EUREKA_SEARCH_CLAIM"
SEARCH_STATE_FOUND = "FOUND"
SEARCH_STATE_ABSENT = "ABSENT"
SEARCH_STATE_INCOMPLETE = "INCOMPLETE"
SEARCH_CLAIM_FOUND = "match_found"
SEARCH_CLAIM_ABSENT = "no_match_in_complete_universe"
SEARCH_CLAIM_INCOMPLETE = "no_match_not_proven"
SEARCH_NEXT_TRUST = "trust"
SEARCH_NEXT_CONTINUE = "continue"
SEARCH_NEXT_NARROW = "narrow"
SEARCH_ERROR_INCOMPLETE = "search_incomplete"
ENV_BASH_LIST_TIMEOUT_S = "EUREKA_BASH_LIST_TIMEOUT_S"
DEFAULT_BASH_LIST_TIMEOUT_S = 10.0
BASH_RECURSIVE_NEXT_ACTION = "use_glob_or_list"
BASH_RECURSIVE_HINT = ("hint: 递归列举已被短墙(默认 10s)限流——文件发现请改用 "
                       "glob / list --depth / list --summary（有分页/预算/完备性），"
                       "内容搜索用 grep；确需 shell 时先做根层非递归列举")


def _search_exclude_names() -> tuple[str, ...]:
    """遍历途中生效的排除目录名（env 逗号分隔可覆写）。"""
    raw = (os.environ.get(ENV_SEARCH_EXCLUDE) or "").strip()
    if raw:
        names = tuple(item.strip() for item in raw.split(",") if item.strip())
        if names:
            return names
    return DEFAULT_SEARCH_EXCLUDE


def _search_is_excluded(name: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)


def _search_path_allowed(agent: str, rel: str) -> bool:
    """搜索入口路径的读权限（G-TOOL-1 / D4）：所有 agent 全仓可读。

    边界仅由 ``_resolve_in_root`` 保证（禁止 ``..`` / symlink / 出仓绝对路径）。
    """
    return True


def _search_halt(context: Any) -> Any:
    if not isinstance(context, dict):
        return None
    return getattr(context.get("session"), "halt", None)


def _search_opt_int(parsed: dict, key: str, default: int, low: int,
                    high: int) -> tuple[int | None, str | None]:
    value = parsed.get(key)
    if value is None:
        return default, None
    if isinstance(value, bool) or not isinstance(value, int):
        return None, "tool_bad_arguments"
    return max(low, min(high, value)), None


def _search_env_int(name: str, default: int, low: int, high: int) -> int:
    """env 整数 + 硬上/下界夹取（A2：无上界可被放大扫描时长）。"""
    return max(low, min(high, _env_int(name, default)))


def _search_env_float(name: str, default: float, low: float, high: float) -> float:
    """env 浮点 + 硬上/下界夹取（非法值由 ``_env_float`` 回落默认后仍受界约束）。"""
    return max(low, min(high, _env_float(name, default)))


def _env_flag(name: str) -> bool:
    raw = (os.environ.get(name) or "").strip().lower()
    return raw in ("1", "true", "yes", "on")


def _search_rg_enabled() -> bool:
    """rg 快路是否启用：``EUREKA_SEARCH_RG`` 真值 或 显式 ``EUREKA_RG_PATH``（默认关，保既有语义）。"""
    if _env_flag(ENV_SEARCH_RG):
        return True
    return bool((os.environ.get("EUREKA_RG_PATH") or "").strip())


def _search_manifest_enabled() -> bool:
    """manifest 结构快路：人类裁决（2026-12-07）默认**开启**；``EUREKA_SEARCH_MANIFEST=0/false/no/off`` 显式关闭。"""
    raw = os.environ.get(ENV_SEARCH_MANIFEST)
    if raw is None or str(raw).strip() == "":
        return True
    return str(raw).strip().lower() not in ("0", "false", "no", "off")


def _manifest_nonblocking(root: Path) -> dict:
    """非阻塞 manifest 查询（新鲜->manifest；否则立即 walk + 后台构建）。任何异常 -> 不可用。"""
    if not _search_manifest_enabled():
        return {"available": False, "source": "disabled"}
    try:
        import search_manifest as _search_manifest_mod
    except Exception:  # noqa: BLE001
        return {"available": False, "source": "walk"}
    try:
        return _search_manifest_mod.query_paths_nonblocking(
            str(root), enabled=True, exclude=tuple(_search_exclude_names()))
    except Exception:  # noqa: BLE001
        return {"available": False, "source": "walk"}


def _base_in_excluded(base_rel: str, exclude: tuple[str, ...]) -> bool:
    """请求 base 是否位于被排除目录内（manifest 不建这些目录 → 必须回退 walk）。"""
    if not base_rel or base_rel == ".":
        return False
    return any(_search_is_excluded(part, exclude) for part in base_rel.split("/") if part)


def _manifest_glob_page(root: Path, base_rel: str, pattern: str,
                        cursor: str | None, page_size: int) -> dict:
    """manifest SQL 游标分页 glob（不可翻译/未就绪 -> available False 由调用方 walk）。"""
    if not _search_manifest_enabled():
        return {"available": False}
    try:
        import search_manifest as _mod
    except Exception:  # noqa: BLE001
        return {"available": False}
    try:
        return _mod.glob_page(
            str(root), base_rel=base_rel, pattern=pattern, cursor=cursor,
            page_size=int(page_size), exclude=tuple(_search_exclude_names()))
    except Exception:  # noqa: BLE001
        return {"available": False}


def _manifest_summary_rows(root: Path, base_rel: str) -> dict:
    """manifest 下 base 子树全部行（供 list --summary）；未就绪 -> available False。"""
    if not _search_manifest_enabled():
        return {"available": False}
    try:
        import search_manifest as _mod
    except Exception:  # noqa: BLE001
        return {"available": False}
    try:
        return _mod.summary_rows(
            str(root), base_rel=base_rel, exclude=tuple(_search_exclude_names()))
    except Exception:  # noqa: BLE001
        return {"available": False}


def _search_parallel_enabled() -> bool:
    return _env_flag(ENV_SEARCH_PARALLEL)


def _cursor_encode(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _cursor_decode(raw: Any) -> tuple[dict | None, bool]:
    """返回 ``(payload, valid)``：None/空 -> (None, True)；非法 -> (None, False)。"""
    if raw is None:
        return None, True
    if not isinstance(raw, str) or not raw.strip():
        return None, True
    try:
        data = json.loads(
            base64.urlsafe_b64decode(raw.strip().encode("ascii")).decode("utf-8"))
    except Exception:  # noqa: BLE001 - 非法游标按 bad_arguments 处理
        return None, False
    if not isinstance(data, dict) or data.get("v") != SEARCH_CURSOR_VERSION:
        return None, False
    return data, True


def _search_page_size(parsed: dict, default: int,
                      cap: int) -> tuple[int | None, str | None]:
    """``page_size`` 优先，``max_results`` 作为兼容别名，都缺省用 default。"""
    raw = parsed.get("page_size")
    if raw is None:
        raw = parsed.get("max_results")
    if raw is None:
        return default, None
    if isinstance(raw, bool) or not isinstance(raw, int):
        return None, "tool_bad_arguments"
    return max(1, min(cap, raw)), None


def _search_claim_enabled() -> bool:
    """WPD claim/coverage 是否启用（默认开；``EUREKA_SEARCH_CLAIM=0`` 关闭新字段，
    **不恢复旧伪否定**——真实截断仍如实置 truncated）。"""
    raw = os.environ.get(ENV_SEARCH_CLAIM)
    if raw is None or str(raw).strip() == "":
        return True
    return str(raw).strip().lower() not in ("0", "false", "no", "off")


def _adjudicate(*, has_witness: bool, path_complete: bool,
                content_complete: bool, unstable: bool
                ) -> tuple[bool, str, str, str | None]:
    """**唯一**存在性裁决构造器（ABSENT 只能由本函数在完备证明下构造）。

    不变式：FOUND 只需见证；ABSENT 必须证明（path_complete && content_complete &&
    !unstable）；其余 INCOMPLETE。返回 ``(ok, state, claim, error_code)``。
    ``ok=False`` 仅当 INCOMPLETE 且无正 witness，且必须携带 ``search_incomplete``。
    """
    if has_witness:
        return True, SEARCH_STATE_FOUND, SEARCH_CLAIM_FOUND, None
    if path_complete and content_complete and not unstable:
        return True, SEARCH_STATE_ABSENT, SEARCH_CLAIM_ABSENT, None
    return False, SEARCH_STATE_INCOMPLETE, SEARCH_CLAIM_INCOMPLETE, \
        SEARCH_ERROR_INCOMPLETE


def _claim_message(state: str, scan_incomplete: bool, has_more: bool,
                   resume_token: str | None, truncated: bool = False) -> str:
    """模型可读短句：显式说明「找到/不存在/未证明」与是否完备（防消费侧误判完备）。"""
    if state == SEARCH_STATE_INCOMPLETE:
        return ("扫描不完整 / 未证明『不存在』（不等于没有）；用 resume 续扫，"
                "或 next_action=narrow 缩小范围（加 include / 更具体 path）后重查。")
    if state == SEARCH_STATE_FOUND:
        if has_more or truncated:
            return ("找到部分匹配，但结果被分页/截断（还有 next_cursor / 未取完），不是完整结果；"
                    "用 next_cursor / resume 续取，或 next_action=narrow。")
        if scan_incomplete:
            return ("找到部分匹配，但扫描不完整（可能还有更多）；用 resume / next_cursor 续扫，"
                    "切勿当作完整结果（如需收敛用 next_action=narrow）。")
        return "找到匹配（扫描完整）。"
    return "完整搜索：无匹配（已在当前论域证明不存在）。"


def _apply_claim(name: str, content: dict, *, has_witness: bool,
                 path_complete: bool, content_complete: bool, unstable: bool,
                 resume_token: str | None, coverage: dict) -> dict:
    """把 state/claim/coverage/resume/next_action/scan_incomplete/message 注入 content。

    claim 关闭时保持旧形态（返回 ok=True，不新增字段，不翻 ok），但 ``content`` 已由
    调用方按**真实截断**填好 truncated/truncate_reason，故不会恢复伪否定。
    """
    if not _search_claim_enabled():
        return {"ok": True, "name": name, "content": content}
    ok, state, claim, error_code = _adjudicate(
        has_witness=has_witness, path_complete=path_complete,
        content_complete=content_complete, unstable=unstable)
    has_more = bool(content.get("has_more"))
    truncated = bool(content.get("truncated"))
    # has_more / truncated 也是「不完备」——FOUND 但分页/截断绝非完整结果，绝不 trust。
    scan_incomplete = ((not path_complete) or (not content_complete)
                       or has_more or truncated
                       or state == SEARCH_STATE_INCOMPLETE)
    # next_action：INCOMPLETE→continue(有 resume)否则 narrow；FOUND 部分→绝不 trust。
    if state == SEARCH_STATE_INCOMPLETE:
        next_action = SEARCH_NEXT_CONTINUE if resume_token else SEARCH_NEXT_NARROW
    elif state == SEARCH_STATE_FOUND:
        if scan_incomplete:
            next_action = (SEARCH_NEXT_CONTINUE if (has_more or resume_token)
                           else SEARCH_NEXT_NARROW)
        else:
            next_action = SEARCH_NEXT_TRUST
    else:  # ABSENT（仅完备证明下构造）→ trust
        next_action = SEARCH_NEXT_TRUST
    cov = dict(coverage)
    cov["as_of"] = time.time()
    cov.setdefault("generation", None)
    cov.setdefault("stale", None)
    cov.setdefault("stop_reason", content.get("truncate_reason"))
    content["state"] = state
    content["claim"] = claim
    content["coverage"] = cov
    content["resume"] = resume_token
    content["next_action"] = next_action
    content["scan_incomplete"] = bool(scan_incomplete)
    content["message"] = _claim_message(state, scan_incomplete, has_more,
                                        resume_token, truncated)
    result: dict = {"ok": bool(ok), "name": name, "content": content}
    if not ok:
        result["error_code"] = error_code
    return result


SEARCH_ERROR_UNSUPPORTED_PATTERN = "unsupported_pattern"


def _unsupported_pattern_result(name: str, reason: str, *, list_key: str,
                                base: str, include: str | None = None) -> dict:
    """不支持 pattern 的 WPD 结果：INCOMPLETE（未执行扫描 / 未证明不存在），绝不 ABSENT、
    绝不 ``glob_bad_pattern``（后者留给畸形语法）。"""
    cov = {
        "path_complete": False,
        "content_complete": False,
        "universe": {"base": base or ".", "include": include,
                     "exclude": list(_search_exclude_names()),
                     "policy": "unsupported_pattern"},
        "scanned": 0, "candidates": 0,
        "skipped": {"binary": 0, "too_large": 0, "permission": 0,
                    "reparse": 0, "uncertain_encoding": 0, "unstable": 0},
        "generation": None, "as_of": time.time(), "stale": None,
        "stop_reason": SEARCH_ERROR_UNSUPPORTED_PATTERN,
    }
    content = {
        list_key: [], "count": 0, "returned": 0,
        "has_more": False, "truncated": True,
        "truncate_reason": SEARCH_ERROR_UNSUPPORTED_PATTERN,
        "next_cursor": None, "resume": None,
        "scanned_files": 0, "elapsed_ms": 0,
        "state": SEARCH_STATE_INCOMPLETE, "claim": SEARCH_CLAIM_INCOMPLETE,
        "coverage": cov, "next_action": SEARCH_NEXT_NARROW,
        "scan_incomplete": True,
        "message": ("不支持的 pattern 语法：" + str(reason) + "。未执行扫描，"
                    "不等于『不存在』；请改用 * ? [..] ** 等支持语法，next_action=narrow。"),
    }
    if list_key == "matches":
        content["match_count"] = 0
    return {"ok": False, "error_code": SEARCH_ERROR_UNSUPPORTED_PATTERN,
            "name": name, "content": content}


def _coverage_skipped(raw: Any) -> dict:
    """归一化子进程/快路返回的 skipped 计数（缺省 0）。"""
    base = {"binary": 0, "too_large": 0, "permission": 0,
            "reparse": 0, "uncertain_encoding": 0, "unstable": 0}
    if isinstance(raw, dict):
        for key in base:
            try:
                base[key] = int(raw.get(key) or 0)
            except (TypeError, ValueError):
                base[key] = 0
    return base


def _search_within_real(abs_path: str, real_base: str) -> bool:
    """``read`` 同源 realpath 归属校验（对 ``search_engine`` 返回的 abs 复校验）。"""
    try:
        real = os.path.realpath(abs_path)
    except (OSError, ValueError):
        return False
    return real == real_base or real.startswith(real_base + os.sep)


def _has_non_ascii(sample: bytes) -> bool:
    """样本是否含非 ASCII 字节（``>=0x80``）。"""
    return any(byte >= 0x80 for byte in sample)


def _probe_stream_codec(head: bytes, *,
                        sample_truncated: bool = False) -> encoding_utils.Decoded:
    """大文件头部编码探测（扫描式；防边界截断误判 / 不得对纯 ASCII 头谎报高置信）。

    - 纯 ASCII 头 + 样本被截断（``sample_truncated``）→ **不得**升级为 confident
      utf-8：尾部编码未验证，返回低置信 + warning（读侧透明不阻断）。
    - 头部样本可能恰好截断一个多字节字符，导致严格解码失败而落到低置信 ``latin-1``：
      此时去掉尾部 1..3 字节重探，取第一个「可信且非二进制」结果——**仅当**去尾后
      样本仍含非 ASCII 才允许（**禁止**把纯 ASCII 样本 trim 成 confident）。
    - UTF-16/32 BOM 等本就高置信，直接返回。
    """
    decoded = encoding_utils.decode_text(head)
    if decoded.is_binary:
        return decoded
    if sample_truncated and not _has_non_ascii(head):
        return encoding_utils.Decoded(
            text=decoded.text, encoding=decoded.encoding, bom=decoded.bom,
            is_binary=False, confident=False,
            warning="encoding uncertain: head sample is pure ASCII but the file has "
                    "more bytes; trailing encoding not verified",
            narrow_codec=decoded.narrow_codec)
    if decoded.confident:
        return decoded
    for trim in (1, 2, 3):
        if len(head) > trim:
            trimmed = head[:-trim]
            if not _has_non_ascii(trimmed):
                continue
            alt = encoding_utils.decode_text(trimmed)
            if alt.confident and not alt.is_binary:
                return alt
    return decoded


def _read_windowed(path: Path, offset: int, limit: int,
                   line_numbers: bool = False) -> dict:
    """行窗口读取。小文件全量 splitlines；大文件流式（不整读），返回窗口 + 行信息。

    编码由共享层 :func:`encoding_utils.decode_text` 探测（不再硬编码 utf-8）：
    - 小文件：整段探测后按探测编码报告的 ``encoding_used`` 切行。
    - 大文件：先读头部样本探测编码 / 二进制，再以该编码 ``errors="replace"`` 流式读窗口
      （UTF-16/32 使用带 BOM 的 codec 名 ``utf-16`` / ``utf-32`` 以正确消费 BOM）。
    头部判定二进制时返回空窗口 + ``is_binary=True``。
    """
    try:
        size = path.stat().st_size
    except OSError as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}
    if size <= MAX_READ_BYTES:
        try:
            data = path.read_bytes()
        except OSError as exc:
            return {"error": f"{type(exc).__name__}: {exc}"}
        decoded = encoding_utils.decode_text(data)
        if decoded.is_binary:
            return {"text": "", "full_text": "", "offset": offset, "limit": limit,
                    "total_lines": 0, "next_offset": None, "truncated": False,
                    "total_known": True, "encoding_used": "binary",
                    "is_binary": True, "confidence": "low",
                    "warning": decoded.warning or _READ_UNCERTAIN_WARNING}
        text = decoded.text
        encoding_used = _normalize_read_encoding(decoded.encoding)
        confidence = "high" if decoded.confident else "low"
        warning = decoded.warning
        if "\ufffd" in text:
            confidence = "low"
            warning = warning or _READ_UNCERTAIN_WARNING
        lines = text.splitlines()
        total = len(lines)
        page = lines[offset: offset + limit]
        if line_numbers:
            body = "\n".join(f"{offset + i + 1}: {line}"
                             for i, line in enumerate(page))
        else:
            body = "\n".join(page)
        end = offset + len(page)
        has_more = end < total
        result = {"text": body, "full_text": text, "offset": offset,
                  "limit": limit, "total_lines": total,
                  "next_offset": end if has_more else None,
                  "truncated": has_more, "total_known": True,
                  "encoding_used": encoding_used, "confidence": confidence}
        if warning:
            result["warning"] = warning
        return result
    # 大文件：先读头部样本探测编码 / 二进制，再以该编码流式读取（内存有界）。
    try:
        with open(path, "rb") as head_handle:
            head = head_handle.read(min(size, 1024 * 1024))
    except OSError as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}
    head_decoded = _probe_stream_codec(head, sample_truncated=len(head) < size)
    if head_decoded.is_binary:
        return {"text": "", "offset": offset, "limit": limit, "total_lines": 0,
                "next_offset": None, "truncated": False, "total_known": True,
                "encoding_used": "binary", "is_binary": True, "confidence": "low",
                "warning": head_decoded.warning or _READ_UNCERTAIN_WARNING}
    stream_codec = head_decoded.encoding
    encoding_used = _normalize_read_encoding(stream_codec)
    confidence = "high" if head_decoded.confident else "low"
    warning = head_decoded.warning
    max_scan_lines = 2_000_000
    total = 0
    page_lines: list[str] = []
    capped = False
    try:
        with open(path, "r", encoding=stream_codec, errors="replace", newline="") as handle:
            for index, line in enumerate(handle):
                if index >= max_scan_lines:
                    capped = True
                    break
                total = index + 1
                if offset <= index < offset + limit:
                    body_line = line.rstrip("\r\n")
                    if line_numbers:
                        body_line = f"{index + 1}: {body_line}"
                    page_lines.append(body_line)
    except OSError as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}
    except LookupError as exc:
        return {"error": f"unknown encoding {stream_codec!r}: {exc}"}
    end = offset + len(page_lines)
    if capped:
        has_more = True
        total_value: int | None = None
    else:
        has_more = end < total
        total_value = total
    joined = "\n".join(page_lines)
    if "\ufffd" in joined:
        confidence = "low"
        warning = warning or _READ_UNCERTAIN_WARNING
    result = {"text": joined, "offset": offset, "limit": limit,
              "total_lines": total_value, "next_offset": end if has_more else None,
              "truncated": has_more, "total_known": not capped,
              "encoding_used": encoding_used, "confidence": confidence}
    if warning:
        result["warning"] = warning
    return result


def _list_walk_tree(base: Path, root: Path, *, depth: int, max_files: int,
                    deadline: float, halt: Any, exclude: tuple[str, ...],
                    apply_exclude: bool):
    """预序遍历 base（深度≤depth）。返回 (nodes, dir_stats, totals, scanned, truncated, cancelled)。

    ``nodes`` 每项 ``{path,name,type,bytes,depth}``（预序，确定性）；``dir_stats`` 每目录直接子项
    ``{files,dirs,bytes}``（键 = rel，根为 "."）；``totals`` = 全量汇总。预算超限置 truncated。
    """
    nodes: list[dict] = []
    dir_stats: dict[str, dict] = {}
    totals = {"files": 0, "dirs": 0, "bytes": 0}
    scanned = 0
    truncated = False
    cancelled = False
    stack: list[tuple[Path, str, int]] = [(base, "", 1)]
    while stack:
        if halt is not None and halt.is_set():
            cancelled = True
            return nodes, dir_stats, totals, scanned, truncated, cancelled
        if time.monotonic() > deadline:
            truncated = True
            break
        current, cur_rel, level = stack.pop()
        try:
            with os.scandir(current) as iterator:
                entries = sorted(
                    iterator,
                    key=lambda e: (0 if e.is_dir(follow_symlinks=False) else 1, e.name))
        except OSError:
            continue
        child_dirs: list[tuple[Path, str, int]] = []
        files_i = dirs_i = bytes_i = 0
        for entry in entries:
            if _search_is_reparse(entry):
                continue
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
                size = None if is_dir else int(
                    entry.stat(follow_symlinks=False).st_size)
            except OSError:
                continue
            if is_dir and apply_exclude and _search_is_excluded(entry.name, exclude):
                continue
            rel = f"{cur_rel}/{entry.name}" if cur_rel else entry.name
            if scanned >= max_files:
                truncated = True
                break
            scanned += 1
            if is_dir:
                dirs_i += 1
            else:
                files_i += 1
                bytes_i += int(size or 0)
            nodes.append({"path": rel,
                          "name": entry.name + ("/" if is_dir else ""),
                          "type": "dir" if is_dir else "file",
                          "bytes": size, "depth": level})
            if is_dir and level < depth:
                child_dirs.append((Path(entry.path), rel, level + 1))
        dir_stats[cur_rel or "."] = {"files": files_i, "dirs": dirs_i, "bytes": bytes_i}
        totals["files"] += files_i
        totals["dirs"] += dirs_i
        totals["bytes"] += bytes_i
        for item in reversed(child_dirs):
            stack.append(item)
    return nodes, dir_stats, totals, scanned, truncated, cancelled


def _scan_file_literal(task: tuple) -> list[dict]:
    """并行 worker（模块级，可 picklable）：对单文件做字面量子串匹配。

    任务 = ``(abs_path, rel, literal, include, include_glob_pattern, max_bytes, line_max)``；
    ``include_glob_pattern`` 为已编译 glob 的正则字符串（None 不过滤）。返回 match 列表。
    """
    abs_path, rel, literal, include, include_regex, max_bytes, line_max = task
    import re as _re
    target = rel.rsplit("/", 1)[-1] if include is not None and "/" not in include else rel
    if include_regex:
        try:
            if _re.match(include_regex, target) is None:
                return []
        except Exception:  # noqa: BLE001
            return []
    text = _search_read_text(Path(abs_path), max_bytes)
    if text is None:
        return []
    out: list[dict] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        if literal in line:
            out.append({"path": rel, "line": line_no,
                        "text": _search_trim_line(line)})
    return out


def _parallel_grep_literal(root: Path, base: Path, agent: str, *, pattern: str,
                           include: str | None, max_file_bytes: int,
                           max_results: int, deadline_s: float,
                           max_files: int) -> list[dict] | None:
    """opt-in 并行字面量扫描；任何异常/不满足条件 -> None（上层回退 walk）。"""
    if not _search_parallel_enabled():
        return None
    try:
        from concurrent.futures import ProcessPoolExecutor
        state = _new_search_state(max_files, max(0.1, deadline_s))
        halt = None
        files: list[tuple[str, str]] = []
        for file_path, file_rel in _search_iter_files(base, root, state, halt, agent):
            files.append((str(file_path), file_rel))
        if state["cancelled"] or state["truncated"] or len(files) < SEARCH_PARALLEL_MIN_FILES:
            # 文件收集被预算/取消截断 → 交回 walk（walk 正确处理预算与分页），不返回部分结果。
            return None
        include_regex = None
        if include:
            include_regex = _glob_to_regex(include).pattern
        tasks = [(abs_p, rel, pattern, include, include_regex,
                  max_file_bytes, SEARCH_LINE_MAX_CHARS) for abs_p, rel in files]
        workers = max(1, min(SEARCH_PARALLEL_MAX_WORKERS, os.cpu_count() or 1))
        collected: list[dict] = []
        with ProcessPoolExecutor(max_workers=workers) as executor:
            # 必须收集全部匹配（父层按 (rel,line) 全局排序 + 续页）；此处不得早停截断，
            # 否则会与全局游标序不一致导致丢结果。
            for chunk in executor.map(_scan_file_literal, tasks):
                collected.extend(chunk)
        return collected
    except Exception:  # noqa: BLE001 - 并行失败一律回退
        return None


def _search_entry(parsed: dict, context: Any, name: str) -> tuple[Any, Any, str, dict | None]:
    """公共前置：agent + 路径解析 + 读权限（不满足即 typed error，不静默空结果）。"""
    agent = _agent_of(context)
    if agent is None:
        return None, None, "", _error(name, "tool_not_allowed", "缺少可判定的 agent 上下文")
    resolved, err = _resolve_in_root(parsed.get("path", "."))
    if err is not None:
        return None, None, "", _error(name, err, "路径非法或越出仓库根")
    root = _repo_root_path()
    rel = _relative_posix(resolved, root)
    if not _search_path_allowed(agent, rel):
        return None, None, rel, _error(
            name, "path_not_allowed", f"agent={agent} 无权搜索 {rel or '.'}")
    return agent, resolved, rel, None


def _new_search_state(max_files: int, timeout_s: float) -> dict:
    return {"scanned_files": 0, "max_files": max(1, max_files),
            "deadline": time.monotonic() + max(0.0, timeout_s),
            "truncated": False, "truncate_reason": None, "cancelled": False}


def _mark_budget(state: dict) -> None:
    if state["truncate_reason"] is None:
        state["truncated"] = True
        state["truncate_reason"] = "budget"


def _search_is_reparse(entry: os.DirEntry) -> bool:
    """符号链接 / Windows junction / 其它 reparse point 一律视为不可跟随。

    Windows 目录 junction **不是** symlink（``is_symlink()`` 为 False、
    ``is_dir(follow_symlinks=False)`` 为 True），只靠 symlink 判定会被绕过。
    """
    try:
        if entry.is_symlink():
            return True
        is_junction = getattr(entry, "is_junction", None)
        if callable(is_junction):
            try:
                if is_junction():
                    return True
            except OSError:
                return True
        attrs = int(getattr(entry.stat(follow_symlinks=False),
                            "st_file_attributes", 0) or 0)
        return bool(attrs & _FILE_ATTRIBUTE_REPARSE_POINT)
    except OSError:
        return True


def _search_within(path: str, real_base: str) -> bool:
    """``realpath`` 归属校验：真实目标必须仍在允许根（已 realpath）之下。"""
    try:
        real = os.path.realpath(path)
    except (OSError, ValueError):
        return False
    return real == real_base or real.startswith(real_base + os.sep)


def _search_iter_files(base: Path, root: Path, state: dict, halt: Any,
                       agent: str | None = None):
    """DFS 产出 (abs_path, rel_posix)；排除只作用于遍历途中遇到的目录。

    不跟随符号链接 / junction / reparse point（防环 + 防读隔离绕过）；目录进入前
    与文件产出前都做 ``realpath`` 归属校验；文件数 / deadline 超预算即置 budget
    并停止。``agent`` 提供时对每条 ``rel`` 再做一次读权限纵深校验。
    """
    exclude = _search_exclude_names()
    real_base = os.path.realpath(str(base))
    stack: list[Path] = [base]
    while stack:
        if state["cancelled"]:
            return
        if time.monotonic() > state["deadline"]:
            _mark_budget(state)
            return
        current = stack.pop()
        try:
            with os.scandir(current) as iterator:
                entries = sorted(iterator, key=lambda e: e.name)
        except OSError:
            continue
        subdirs: list[Path] = []
        for entry in entries:
            if halt is not None and halt.is_set():
                state["cancelled"] = True
                return
            if time.monotonic() > state["deadline"]:
                _mark_budget(state)
                return
            if _search_is_reparse(entry):
                continue
            try:
                if entry.is_dir(follow_symlinks=False):
                    if _search_is_excluded(entry.name, exclude):
                        continue
                    if not _search_within(entry.path, real_base):
                        continue
                    subdirs.append(Path(entry.path))
                    continue
                if not entry.is_file(follow_symlinks=False):
                    continue
            except OSError:
                continue
            if not _search_within(entry.path, real_base):
                continue
            if state["scanned_files"] >= state["max_files"]:
                _mark_budget(state)
                return
            state["scanned_files"] += 1
            rel = _relative_posix(Path(entry.path), root)
            if rel and (agent is None or _search_path_allowed(agent, rel)):
                yield Path(entry.path), rel
        stack.extend(reversed(subdirs))


def _decode_text_bytes(data: bytes) -> str | None:
    """字节 → 文本（None = 二进制）。共享层：委托 ``encoding_utils.decode_text``（BOM 优先）。"""
    decoded = encoding_utils.decode_text(data)
    return None if decoded.is_binary else decoded.text


def _search_read_text(path: Path, max_bytes: int) -> str | None:
    """读文本（>max_bytes / 二进制 / 不可读 → None）：BOM → NUL 探测 → utf-8/gb18030/mbcs。"""
    try:
        size = path.stat().st_size
    except OSError:
        return None
    if size > max_bytes:
        return None
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError:
        return None
    return _decode_text_bytes(data)


def _search_trim_line(line: str) -> str:
    text = line.rstrip("\r\n")
    if len(text) > SEARCH_LINE_MAX_CHARS:
        return text[:SEARCH_LINE_MAX_CHARS] + "…"
    return text


def _search_payload_len(item: Any) -> int:
    """序列化后的 **UTF-8 字节数**（A3：预算必须按字节而非字符，CJK 会超 2.8×）。"""
    try:
        return len(json.dumps(item, ensure_ascii=False).encode("utf-8"))
    except (TypeError, ValueError):
        return 0


def _search_fit_bytes(content: dict, list_key: str, count_key: str) -> dict:
    """兜底：把 content 整体序列化字节压到 ``SEARCH_RESULT_MAX_BYTES`` 内。"""
    items = content.get(list_key)
    if not isinstance(items, list):
        return content
    while items and _search_payload_len(content) > SEARCH_RESULT_MAX_BYTES:
        items.pop()
        content[count_key] = len(items)
        content["truncated"] = True
        content["truncate_reason"] = "bytes"
    return content


_SEARCH_META_CHARS = frozenset("\\^$.*+?()[]{}|")
_NESTED_QUANTIFIER_RE = re.compile(
    r"\((?:[^()\\]|\\.)*?(?:[*+?]|\{\d+(?:,\d*)?\})(?:[^()\\]|\\.)*?\)"
    r"(?:[*+?]|\{\d+(?:,\d*)?\})")


def _search_pattern_too_complex(pattern: str) -> bool:
    """快速拒绝：超长 / 嵌套量词（``(...+)+`` 类）→ 灾难性回溯高危模式。"""
    if len(pattern) > SEARCH_PATTERN_MAX_CHARS:
        return True
    return _NESTED_QUANTIFIER_RE.search(pattern) is not None


def _search_is_literal(pattern: str) -> bool:
    """无正则元字符 → 子进程内走 ``str.find`` 快路径。"""
    return not any(char in _SEARCH_META_CHARS for char in pattern)


# 子进程 runner：源码内嵌（不新增文件）。stdin 收 JSON，stdout 回 JSON。
# 遍历 + 匹配都在此完成，父进程只做权限校验与结果整形；灾难性回溯由父进程
# 硬超时 kill（re 无法在单次 search 内被打断）。
_SEARCH_RUNNER = r'''
import json, os, re, sys, time


def _pua_count(text):
    count = 0
    for ch in text:
        code = ord(ch)
        if 0xE000 <= code <= 0xF8FF:
            count += 1
    return count


def _read_text_ex(path, max_bytes):
    """读文本，返回 (text|None, confident)。镜像 encoding_utils 的候选仲裁。

    text is None 表示不可解 / 二进制 / 超限；confident=False 表示低置信（latin-1 兜底
    或含 PUA / 多候选同等合法），调用方可继续匹配但应把完备性降级。
    """
    try:
        size = os.stat(path).st_size
    except OSError:
        return None, False
    if size > max_bytes:
        return None, False
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError:
        return None, False

    def _ctrl_ratio(text):
        sample = text[:4096]
        if not sample:
            return 0.0
        allowed = "\t\n\r\f\b"
        bad = 0
        for ch in sample:
            code = ord(ch)
            if (code < 32 and ch not in allowed) or code == 0x7F:
                bad += 1
        return bad / len(sample)

    # 1) UTF-32 BOM
    if data.startswith(b"\x00\x00\xfe\xff") or data.startswith(b"\xff\xfe\x00\x00"):
        try:
            return data.decode("utf-32"), True
        except (UnicodeDecodeError, LookupError):
            pass
    # 2) UTF-16 BOM
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        try:
            return data.decode("utf-16"), True
        except (UnicodeDecodeError, LookupError):
            pass
    # 3) UTF-8 BOM
    if data.startswith(b"\xef\xbb\xbf"):
        try:
            return data.decode("utf-8-sig"), True
        except (UnicodeDecodeError, LookupError):
            pass
    # 4) 严格 utf-8（真 UTF-8 文本不含 0x00）
    if b"\x00" not in data:
        try:
            return data.decode("utf-8"), True
        except UnicodeDecodeError:
            pass
    # 5) 无 BOM UTF-16 启发（NUL 奇偶分布，能判定才判）
    if len(data) >= 4 and len(data) % 2 == 0:
        sample = data[:8192]
        total = len(sample)
        even = sample[0::2]
        odd = sample[1::2]
        nul_even = even.count(0)
        nul_odd = odd.count(0)
        total_nul = nul_even + nul_odd
        if total > 0 and total_nul / total >= 0.10:
            codec = None
            if nul_odd > nul_even * 3 and nul_odd >= 2:
                codec = "utf-16-le"
            elif nul_even > nul_odd * 3 and nul_even >= 2:
                codec = "utf-16-be"
            if codec is not None:
                try:
                    text = data.decode(codec)
                except (UnicodeDecodeError, LookupError):
                    text = None
                if text is not None and _ctrl_ratio(text) == 0.0:
                    return text, True
    # 6) 仍有 NUL → 二进制
    if b"\x00" in data:
        return None, False
    # 7) 中文代码页候选收集 + PUA 仲裁（镜像 encoding_utils.decode_text 第 7 步）
    candidates = []
    seen_texts = []
    for codec in ("gb18030", "big5", "mbcs"):
        try:
            text = data.decode(codec)
        except (UnicodeDecodeError, LookupError):
            continue
        if "\ufffd" in text or _ctrl_ratio(text) != 0.0:
            continue
        if any(text == seen for seen in seen_texts):
            continue
        seen_texts.append(text)
        candidates.append((codec, text))
    if candidates:
        best_codec = None
        best_text = None
        best_pua = None
        for codec, text in candidates:
            pua = _pua_count(text)
            if best_pua is None or pua < best_pua:
                best_codec, best_text, best_pua = codec, text, pua
        tie = any(text != best_text and _pua_count(text) == best_pua
                  for _, text in candidates)
        confident = (best_pua == 0 and (best_codec == "gb18030" or not tie))
        return best_text, confident
    # 8) 兜底 latin-1：高控制 → 二进制，否则低置信文本（不用 utf-8 replace）
    latin = data.decode("latin-1")
    if _ctrl_ratio(latin) > 0.30:
        return None, False
    return latin, False


def _read_text(path, max_bytes):
    return _read_text_ex(path, max_bytes)[0]


def _trim(line, limit):
    text = line.rstrip("\r\n")
    if len(text) > limit:
        return text[:limit] + "\u2026"
    return text


def _glob_tokens(pattern):
    tokens = []
    index = 0
    length = len(pattern)
    while index < length:
        char = pattern[index]
        if char == "*":
            if index + 1 < length and pattern[index + 1] == "*":
                cursor = index
                while cursor < length and pattern[cursor] == "*":
                    cursor += 1
                if cursor < length and pattern[cursor] == "/":
                    tokens.append(("anyseg", ""))
                    index = cursor + 1
                else:
                    tokens.append(("any", ""))
                    index = cursor
            else:
                tokens.append(("star", ""))
                index += 1
        elif char == "?":
            tokens.append(("one", ""))
            index += 1
        elif char == "[":
            close = pattern.find("]", index + 1)
            if close == -1:
                tokens.append(("char", "["))
                index += 1
            else:
                tokens.append(("class", pattern[index + 1:close]))
                index = close + 1
        else:
            tokens.append(("char", char))
            index += 1
    return tokens


def _class_match(body, char):
    negate = body.startswith("!")
    if negate:
        body = body[1:]
    matched = False
    index = 0
    while index < len(body):
        if index + 2 < len(body) and body[index + 1] == "-":
            if body[index] <= char <= body[index + 2]:
                matched = True
            index += 3
        else:
            if body[index] == char:
                matched = True
            index += 1
    return (not matched) if negate else matched


def _glob_match(pattern, name):
    """非回溯 glob 匹配（DP，O(模式×名字)）：杜绝 ``*a*a*...b`` 类指数回溯。"""
    tokens = _glob_tokens(pattern)
    total = len(name)
    state = [False] * (total + 1)
    state[0] = True
    for kind, arg in tokens:
        nxt = [False] * (total + 1)
        if kind == "char":
            for ti in range(total):
                if state[ti] and name[ti] == arg:
                    nxt[ti + 1] = True
        elif kind == "one":
            for ti in range(total):
                if state[ti] and name[ti] != "/":
                    nxt[ti + 1] = True
        elif kind == "class":
            for ti in range(total):
                if state[ti] and name[ti] != "/" and _class_match(arg, name[ti]):
                    nxt[ti + 1] = True
        elif kind == "star":
            active = False
            for ti in range(total + 1):
                if state[ti]:
                    active = True
                nxt[ti] = active
                if ti < total and name[ti] == "/":
                    active = False
        elif kind == "any":
            active = False
            for ti in range(total + 1):
                if state[ti]:
                    active = True
                nxt[ti] = active
        else:  # anyseg: "**/" —— 零或多段（每段以 '/' 结束）
            prefix = False
            nxt[0] = state[0]
            for ti in range(1, total + 1):
                prefix = prefix or state[ti - 1]
                nxt[ti] = state[ti] or (name[ti - 1] == "/" and prefix)
        state = nxt
        if not any(state):
            return False
    return state[total]


def _blen(item):
    return len(json.dumps(item, ensure_ascii=False).encode("utf-8"))


_REPARSE_ATTR = 0x400


def _is_reparse_entry(entry):
    try:
        if entry.is_symlink():
            return True
        junction = getattr(entry, "is_junction", None)
        if callable(junction):
            try:
                if junction():
                    return True
            except OSError:
                return True
        attrs = int(getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0) or 0)
        return bool(attrs & _REPARSE_ATTR)
    except OSError:
        return True


def _excluded_name(name, patterns):
    import fnmatch
    for pattern in patterns:
        if fnmatch.fnmatchcase(name, pattern):
            return True
    return False


def _rel_posix(path, root):
    rel = os.path.relpath(path, root)
    rel = rel.replace(os.sep, "/")
    if os.altsep:
        rel = rel.replace(os.altsep, "/")
    return rel


def _walk_files(base, root, exclude, deadline, max_files, state, resume_rel=None,
                include=None, include_full=False):
    import heapq
    heap = []
    skipped = state.setdefault("skipped", {"binary": 0, "too_large": 0,
                                           "permission": 0, "reparse": 0,
                                           "uncertain_encoding": 0, "unstable": 0})

    def push(dirpath):
        try:
            with os.scandir(dirpath) as iterator:
                for entry in iterator:
                    if _is_reparse_entry(entry):
                        skipped["reparse"] += 1
                        continue
                    try:
                        isdir = entry.is_dir(follow_symlinks=False)
                    except OSError:
                        skipped["permission"] += 1
                        continue
                    if isdir and _excluded_name(entry.name, exclude):
                        continue
                    heapq.heappush(heap, (_rel_posix(entry.path, root), entry.path, isdir))
        except OSError:
            skipped["permission"] += 1

    push(base)
    while heap:
        if time.monotonic() > deadline:
            state["truncated"] = True
            if state["reason"] is None:
                state["reason"] = "budget"
            return
        rel, path, isdir = heapq.heappop(heap)
        if isdir:
            push(path)
            continue
        if resume_rel is not None and rel < resume_rel:
            # 游标前缀：跳过且不计入 scanned 预算（避免小预算下续页重复计满预算而卡死）。
            continue
        if include is not None:
            # include 谓词下推到枚举：被 include 排除的文件不计入路径预算。
            target = rel if include_full else rel.rsplit("/", 1)[-1]
            if not _glob_match(include, target):
                continue
        if state["scanned"] >= max_files:
            state["truncated"] = True
            if state["reason"] is None:
                state["reason"] = "budget"
            return
        state["scanned"] += 1
        state["last_rel"] = rel
        yield path, rel
    state["scan_complete"] = True


def _run_grep_walk(payload, deadline, result_max):
    root = payload["root"]
    base = payload["base"]
    exclude = tuple(payload.get("exclude") or ())
    pattern = payload.get("pattern") or ""
    literal = payload.get("literal")
    include = payload.get("include")
    include_full = "/" in include if isinstance(include, str) else False
    max_results = int(payload.get("max_results", 101))
    max_file_bytes = int(payload.get("max_file_bytes", 2 * 1024 * 1024))
    line_max = int(payload.get("line_max", 500))
    max_files = int(payload.get("max_files", 20000))
    resume_rel = payload.get("resume_rel")
    resume_line = int(payload.get("resume_line", 0) or 0)
    regex = None if literal is not None else re.compile(pattern)
    state = {"scanned": 0, "truncated": False, "reason": None,
             "last_rel": None, "last_line": 0, "scan_complete": False,
             "candidates": 0,
             "skipped": {"binary": 0, "too_large": 0, "permission": 0,
                         "reparse": 0, "uncertain_encoding": 0, "unstable": 0}}
    matches = []
    used = 0

    def done():
        return {"ok": True, "matches": matches, "truncated": bool(state["truncated"]),
                "truncate_reason": state["reason"], "scanned_files": state["scanned"],
                "finished": not state["truncated"],
                "scan_complete": bool(state.get("scan_complete")),
                "last_rel": state.get("last_rel"),
                "last_line": int(state.get("last_line") or 0),
                "candidates": int(state.get("candidates") or 0),
                "skipped": dict(state.get("skipped") or {})}

    for abs_path, rel in _walk_files(base, root, exclude, deadline, max_files, state,
                                     resume_rel, include, include_full):
        if resume_rel is not None and rel < resume_rel:
            continue
        try:
            fsize = os.stat(abs_path).st_size
        except OSError:
            state["skipped"]["permission"] += 1
            continue
        if fsize > max_file_bytes:
            state["skipped"]["too_large"] += 1
            continue
        state["candidates"] += 1
        text, confident = _read_text_ex(abs_path, max_file_bytes)
        if text is None:
            state["skipped"]["binary"] += 1
            continue
        if not confident:
            # 低置信解码：不跳过（保留可解段命中），但登记取证不确定性 → 完备性降级。
            state["skipped"]["uncertain_encoding"] += 1
        lines = text.splitlines()
        state["last_rel"] = rel
        state["last_line"] = len(lines)
        for line_no, line in enumerate(lines, start=1):
            if resume_rel is not None and rel == resume_rel and line_no <= resume_line:
                continue
            if literal is not None:
                hit = literal in line
            else:
                hit = regex.search(line) is not None
            if not hit:
                continue
            item = {"path": rel, "line": line_no, "text": _trim(line, line_max)}
            size = _blen(item) + 1
            if used + size > result_max:
                state["truncated"] = True
                if state["reason"] is None:
                    state["reason"] = "bytes"
                return done()
            matches.append(item)
            used += size
            if len(matches) >= max_results:
                state["truncated"] = True
                if state["reason"] is None:
                    state["reason"] = "max_results"
                return done()
            if time.monotonic() > deadline:
                state["truncated"] = True
                if state["reason"] is None:
                    state["reason"] = "budget"
                return done()
    return done()


def _run_glob_rel(payload, deadline, result_max):
    glob_pattern = payload.get("glob_pattern") or ""
    basename_only = bool(payload.get("basename_only"))
    max_results = int(payload.get("max_results", 200))
    paths = []
    used = 0
    truncated = False
    reason = None
    for rel in payload.get("rels", []):
        if time.monotonic() > deadline:
            truncated = True
            reason = "budget"
            break
        target = rel.rsplit("/", 1)[-1] if basename_only else rel
        if not _glob_match(glob_pattern, target):
            continue
        size = len(rel.encode("utf-8")) + 4
        if used + size > result_max:
            truncated = True
            reason = "bytes"
            break
        paths.append(rel)
        used += size
        if len(paths) >= max_results:
            truncated = True
            reason = "max_results"
            break
    paths.sort()
    return {"ok": True, "matches": [], "paths": paths,
            "truncated": truncated, "truncate_reason": reason}


def _run_glob_walk(payload, deadline, result_max):
    root = payload["root"]
    base = payload["base"]
    exclude = tuple(payload.get("exclude") or ())
    glob_pattern = payload.get("glob_pattern") or ""
    basename_only = bool(payload.get("basename_only"))
    max_results = int(payload.get("max_results", 201))
    max_files = int(payload.get("max_files", 20000))
    resume_rel = payload.get("resume_rel")
    state = {"scanned": 0, "truncated": False, "reason": None,
             "last_rel": None, "scan_complete": False,
             "skipped": {"binary": 0, "too_large": 0, "permission": 0,
                         "reparse": 0, "unstable": 0}}
    paths = []
    used = 0

    def done():
        return {"ok": True, "matches": [], "paths": paths,
                "truncated": bool(state["truncated"]),
                "truncate_reason": state["reason"],
                "scanned_files": state["scanned"],
                "finished": not state["truncated"],
                "scan_complete": bool(state.get("scan_complete")),
                "last_rel": state.get("last_rel"),
                "skipped": dict(state.get("skipped") or {})}

    for abs_path, rel in _walk_files(base, root, exclude, deadline, max_files,
                                     state, resume_rel):
        if resume_rel is not None and rel < resume_rel:
            continue
        target = rel.rsplit("/", 1)[-1] if basename_only else rel
        if not _glob_match(glob_pattern, target):
            continue
        size = len(rel.encode("utf-8")) + 4
        if used + size > result_max:
            state["truncated"] = True
            if state["reason"] is None:
                state["reason"] = "bytes"
            return done()
        paths.append(rel)
        used += size
        if len(paths) >= max_results:
            state["truncated"] = True
            if state["reason"] is None:
                state["reason"] = "max_results"
            return done()
        if time.monotonic() > deadline:
            state["truncated"] = True
            if state["reason"] is None:
                state["reason"] = "budget"
            return done()
    return done()


def main():
    payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    mode = payload.get("mode")
    deadline = time.monotonic() + max(0.0, float(payload.get("deadline_s", 0)))
    result_max = int(payload.get("result_max_bytes", 204800))
    try:
        if mode == "grep_walk":
            out = _run_grep_walk(payload, deadline, result_max)
        elif mode == "glob_walk":
            out = _run_glob_walk(payload, deadline, result_max)
        else:
            out = _run_glob_rel(payload, deadline, result_max)
    except Exception as exc:  # noqa: BLE001
        sys.stdout.buffer.write(json.dumps(
            {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc)},
            ensure_ascii=True).encode("utf-8"))
        return
    sys.stdout.buffer.write(json.dumps(out, ensure_ascii=True).encode("utf-8"))


main()
'''

_SEARCH_LAST_PROC: subprocess.Popen | None = None


def _run_search_child(payload: dict, hard_timeout: float) -> tuple[dict | None, str | None]:
    """拉起内嵌 runner 子进程；超时即 kill 并回收（无孤儿），返回 (data, tag)。"""
    global _SEARCH_LAST_PROC
    flags = 0x08000000 if os.name == "nt" else 0
    try:
        proc = subprocess.Popen(
            [sys.executable, "-c", _SEARCH_RUNNER],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, creationflags=flags)
    except OSError as exc:
        return None, f"spawn: {type(exc).__name__}: {exc}"
    _SEARCH_LAST_PROC = proc
    data = json.dumps(payload, ensure_ascii=True).encode("utf-8")
    try:
        out, _err = proc.communicate(input=data, timeout=max(0.2, hard_timeout))
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.communicate(timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            pass
        return None, "timeout"
    if proc.returncode != 0:
        return None, f"exit={proc.returncode}"
    try:
        parsed = json.loads(out.decode("utf-8", errors="replace"))
    except (ValueError, UnicodeError):
        return None, "bad_output"
    if not isinstance(parsed, dict) or parsed.get("ok") is not True:
        detail = parsed.get("error") if isinstance(parsed, dict) else None
        return None, f"child: {detail}"
    return parsed, None


def _run_grep(parsed: dict, context: Any, name: str) -> dict:
    agent, base, rel, entry_error = _search_entry(parsed, context, name)
    if entry_error is not None:
        return entry_error
    pattern = parsed.get("pattern")
    if not isinstance(pattern, str) or not pattern:
        return _error(name, "tool_bad_arguments", "pattern 必须是非空字符串")
    if _search_pattern_too_complex(pattern):
        return _error(name, "grep_pattern_too_complex",
                      "pattern 过长或含嵌套量词，已拒绝以防灾难性回溯")
    try:
        re.compile(pattern)
    except re.error as exc:
        return _error(name, "grep_bad_pattern", f"{type(exc).__name__}: {exc}")
    include = parsed.get("include")
    if include is not None and not isinstance(include, str):
        return _error(name, "tool_bad_arguments", "include 必须是字符串")
    include = (include or "").strip() or None
    if include is not None and "\\" in include:
        return _error(name, "tool_bad_arguments", "include 不支持反斜杠")
    if include is not None:
        unsupported_include = _glob_unsupported_reason(include)
        if unsupported_include is not None:
            return _unsupported_pattern_result(
                name, "include: " + unsupported_include, list_key="matches",
                base=rel or ".", include=include)
        try:
            _glob_to_regex(include)
        except re.error as exc:
            return _error(name, "tool_bad_arguments",
                          f"include 不是合法模式: {type(exc).__name__}: {exc}")
    page_size, arg_error = _search_page_size(parsed, SEARCH_PAGE_GREP, SEARCH_PAGE_GREP_CAP)
    if arg_error is not None:
        return _error(name, arg_error, "page_size/max_results 必须是整数")
    cursor, cursor_ok = _cursor_decode(parsed.get("cursor"))
    if not cursor_ok:
        return _error(name, "tool_bad_arguments", "cursor 非法（必须是上一页返回的 next_cursor）")
    assert base is not None and page_size is not None
    if not base.is_dir():
        if base.exists():
            return _error(name, "path_not_a_directory",
                          f"{rel or '.'} 不是目录；请传 path=<父目录> + include=<文件名>")
        return _error(name, "path_not_allowed", f"{rel or '.'} 不是目录")

    timeout_s = _search_env_float(
        ENV_SEARCH_TIMEOUT_S, SEARCH_TIMEOUT_S,
        SEARCH_TIMEOUT_MIN_S, SEARCH_TIMEOUT_MAX_S)
    state = _new_search_state(
        _search_env_int(ENV_SEARCH_MAX_FILES, SEARCH_MAX_SCANNED_FILES,
                        1, SEARCH_MAX_SCANNED_FILES_CAP),
        timeout_s)
    max_file_bytes = max(1, _env_int(ENV_SEARCH_MAX_FILE_BYTES, SEARCH_MAX_FILE_BYTES))
    root = _repo_root_path()
    halt = _search_halt(context)
    if halt is not None and halt.is_set():
        return _error(name, "grep_cancelled", "父会话已取消")
    started = time.monotonic()
    target = page_size + 1
    resume_rel = cursor.get("last_rel") if cursor else None
    resume_line = int(cursor.get("last_line") or 0) if cursor else 0

    matches: list[dict] | None = None
    scanned = 0
    more = False
    reason: str | None = None
    engine = "walk"
    # 覆盖度遥测（walk 子进程优先；rg/parallel 只证有）
    scan_complete = True
    skipped = {"binary": 0, "too_large": 0, "permission": 0,
               "reparse": 0, "uncertain_encoding": 0, "unstable": 0}
    candidates = 0
    child_last_rel = None
    child_last_line = 0

    # 1) rg 快路：**快层只证有**——仅当有命中且未截断时采信；零命中也回退 walk 证无。
    if cursor is None and _search_rg_enabled():
        try:
            import search_engine as _search_engine_mod
        except Exception:  # noqa: BLE001 - rg 模块缺失 → 回退 walk
            _search_engine_mod = None
        if _search_engine_mod is not None:
            try:
                rg_result = _search_engine_mod.rg_search(
                    root, base, pattern=pattern, include=include,
                    max_results=target, max_file_bytes=max_file_bytes,
                    timeout_s=timeout_s, exclude=tuple(_search_exclude_names()))
            except Exception:  # noqa: BLE001
                rg_result = {"engine": "unavailable"}
            if (rg_result.get("engine") == "rg" and not rg_result.get("truncated")
                    and (rg_result.get("matches") or [])):
                real_base_rg = os.path.realpath(str(base))
                converted: list[dict] = []
                for item in rg_result.get("matches") or []:
                    abs_p = item.get("abs")
                    line_no = item.get("line")
                    if not isinstance(abs_p, str) or not isinstance(line_no, int):
                        continue
                    try:
                        rrel = _relative_posix(Path(abs_p).resolve(), root)
                    except (OSError, ValueError):
                        continue
                    if not rrel or not _search_path_allowed(agent, rrel):
                        continue
                    if not _search_within_real(abs_p, real_base_rg):
                        continue
                    converted.append({"path": rrel, "line": line_no,
                                      "text": _search_trim_line(item.get("text") or "")})
                if converted:
                    matches = converted
                    scanned = int(rg_result.get("scanned_files") or 0)
                    candidates = scanned
                    engine = "rg"

    # 2) opt-in 并行字面量扫描（失败/不满足条件返回 None → 回退 walk）。
    if (matches is None and cursor is None and _search_is_literal(pattern)
            and _search_parallel_enabled()):
        parallel = _parallel_grep_literal(
            root, base, agent, pattern=pattern, include=include,
            max_file_bytes=max_file_bytes, max_results=target,
            deadline_s=max(0.2, timeout_s), max_files=state["max_files"])
        if parallel is not None:
            matches = parallel
            engine = "parallel"
            candidates = len(parallel)
            reason = "max_results" if len(matches) > page_size else None
            more = len(matches) > page_size

    # 3) 规范 walk（子进程 heap-walk，早停 + 游标续页）。
    if matches is None:
        remaining = max(0.2, state["deadline"] - time.monotonic())
        payload = {
            "mode": "grep_walk",
            "root": str(root),
            "base": str(base),
            "exclude": list(_search_exclude_names()),
            "pattern": pattern,
            "literal": pattern if _search_is_literal(pattern) else None,
            "include": include,
            "max_results": target,
            "max_file_bytes": max_file_bytes,
            "line_max": SEARCH_LINE_MAX_CHARS,
            "result_max_bytes": SEARCH_RESULT_MAX_BYTES - 1024,
            "deadline_s": remaining,
            "max_files": state["max_files"],
            "resume_rel": resume_rel,
            "resume_line": resume_line,
        }
        data, tag = _run_search_child(payload, remaining + SEARCH_CHILD_GRACE_S)
        if tag == "timeout":
            return _error(name, "grep_timeout",
                          f"搜索超过 {remaining + SEARCH_CHILD_GRACE_S:.1f}s 被终止")
        if tag is not None:
            return _error(name, "grep_internal_error", tag)
        assert data is not None
        real_base = os.path.realpath(str(base))
        kept: list[dict] = []
        for item in data.get("matches") or []:
            path_value = item.get("path")
            line_no = item.get("line")
            if not isinstance(path_value, str) or not isinstance(line_no, int):
                continue
            if not _search_path_allowed(agent, path_value):
                continue
            if not _search_within_real(str(root / path_value), real_base):
                continue
            kept.append({"path": path_value, "line": line_no,
                         "text": item.get("text") or ""})
        matches = kept
        scanned = int(data.get("scanned_files") or state["scanned_files"])
        reason = data.get("truncate_reason")
        more = bool(data.get("truncated"))
        scan_complete = bool(data.get("scan_complete", not more))
        skipped = _coverage_skipped(data.get("skipped"))
        candidates = int(data.get("candidates") or 0)
        child_last_rel = data.get("last_rel")
        child_last_line = int(data.get("last_line") or 0)

    scan_incomplete = not scan_complete
    matches.sort(key=lambda item: (item["path"], item["line"]))
    page = matches[:page_size]
    pagination_more = len(matches) > page_size
    if pagination_more:
        reason = reason or "max_results"
    if scan_incomplete and reason is None:
        reason = "budget"
    truncated = bool(scan_incomplete or pagination_more)
    # H5 锁定：任一「预算未扫完」路径必须给正向截断信号（claim 关闭也不得反转）。
    if scan_incomplete:
        truncated = True
        if reason is None:
            reason = "budget"
    original_len = len(page)

    content = {
        "matches": page, "match_count": original_len, "count": original_len,
        "returned": original_len, "has_more": False,
        "truncated": truncated,
        "truncate_reason": reason if truncated else None,
        "next_cursor": None,
        "scanned_files": scanned,
        "elapsed_ms": int((time.monotonic() - started) * 1000),
        "engine": engine,
        "budget": {"max_files": state["max_files"], "timeout_s": timeout_s,
                   "result_max_bytes": SEARCH_RESULT_MAX_BYTES},
    }
    _search_fit_bytes(content, "matches", "match_count")
    final_matches = content["matches"]
    final_len = len(final_matches)
    bytes_cut = final_len < original_len
    if bytes_cut and reason is None:
        reason = "bytes"
    truncated = bool(truncated or content.get("truncated") or bytes_cut)

    # 续扫锚点：命中→从最后命中；零命中但扫描未完备→从子进程最后枚举文件。
    continuation = None
    if (scan_incomplete or pagination_more or bytes_cut) and final_matches:
        last = final_matches[-1]
        continuation = {"v": SEARCH_CURSOR_VERSION, "engine": engine,
                        "last_rel": last["path"], "last_line": last["line"]}
    elif scan_incomplete and not final_matches and child_last_rel:
        continuation = {"v": SEARCH_CURSOR_VERSION, "engine": engine,
                        "last_rel": child_last_rel,
                        "last_line": 0 if not child_last_line else child_last_line}
    resume_token = _cursor_encode(continuation) if continuation else None
    # next_cursor 仅承载分页/命中续页；零命中续扫由 resume 承载。
    next_cursor = resume_token if (final_matches and continuation) else None
    has_more = bool(next_cursor)
    content["has_more"] = has_more
    content["truncated"] = truncated
    content["truncate_reason"] = reason if truncated else None
    content["returned"] = final_len
    content["count"] = final_len
    content["match_count"] = final_len
    content["next_cursor"] = next_cursor

    has_witness = len(matches) > 0
    path_complete = bool(scan_complete)
    content_complete = bool(path_complete
                            and skipped.get("too_large", 0) == 0
                            and skipped.get("permission", 0) == 0
                            and skipped.get("uncertain_encoding", 0) == 0)
    unstable = bool(skipped.get("unstable", 0) > 0)
    coverage = {
        "path_complete": path_complete,
        "content_complete": content_complete,
        "universe": {"base": rel or ".", "include": include,
                     "exclude": list(_search_exclude_names()),
                     "policy": "read_scope_all"},
        "scanned": scanned,
        "candidates": candidates,
        "skipped": skipped,
        "generation": None,
        "stale": None,
        "stop_reason": content.get("truncate_reason"),
    }
    return _apply_claim(name, content, has_witness=has_witness,
                        path_complete=path_complete,
                        content_complete=content_complete, unstable=unstable,
                        resume_token=resume_token, coverage=coverage)


def _glob_to_regex(pattern: str) -> re.Pattern[str]:
    """glob → 正则：``**`` 跨层（含零层），``*``/``?`` 不跨 ``/``，``[..]`` 透传。"""
    index = 0
    length = len(pattern)
    out = ["\\A"]
    while index < length:
        char = pattern[index]
        if char == "*":
            if index + 1 < length and pattern[index + 1] == "*":
                cursor = index
                while cursor < length and pattern[cursor] == "*":
                    cursor += 1
                if cursor < length and pattern[cursor] == "/":
                    out.append("(?:.*/)?")
                    index = cursor + 1
                else:
                    out.append(".*")
                    index = cursor
            else:
                out.append("[^/]*")
                index += 1
        elif char == "?":
            out.append("[^/]")
            index += 1
        elif char == "[":
            close = pattern.find("]", index + 1)
            if close == -1:
                out.append(re.escape(char))
                index += 1
            else:
                body = pattern[index + 1:close]
                if body.startswith("!"):
                    body = "^" + body[1:]
                out.append("[" + body.replace("\\", "\\\\") + "]")
                index = close + 1
        else:
            out.append(re.escape(char))
            index += 1
    out.append("\\Z")
    return re.compile("".join(out))


def _glob_unsupported_reason(pattern: str) -> str | None:
    """不支持的 glob **扩展**（非畸形）：花括号扩展 ``{}``。仅在字符类 ``[]`` 之外检测；
    ``[{}]`` 视为合法字符类（返回 None）。P0：花括号曾被 SQLite GLOB/DP 当字面量 →
    ``*{a,b}*`` 永远零命中 → 假 ABSENT。返回原因字符串或 None。
    """
    index = 0
    length = len(pattern)
    while index < length:
        ch = pattern[index]
        if ch == "[":
            close = pattern.find("]", index + 1)
            if close == -1:
                return None  # 未闭合 [ 交 _glob_validate 报 glob_bad_pattern
            index = close + 1
            continue
        if ch in "{}":
            return ("glob 不支持花括号扩展 {}（如 *{a,b}*）；请拆成多次 *a* / *b*，"
                    "或改用字符类 [..]（如 *[ab]*）")
        index += 1
    return None


def _glob_validate(pattern: str) -> str | None:
    """畸形 glob 前置校验：反斜杠 / 不支持的花括号扩展 / 未闭合 ``[`` → 明确原因。"""
    if "\\" in pattern:
        return "glob 模式不支持反斜杠"
    unsupported = _glob_unsupported_reason(pattern)
    if unsupported is not None:
        return unsupported
    index = 0
    length = len(pattern)
    while index < length:
        if pattern[index] == "[":
            close = pattern.find("]", index + 1)
            if close == -1:
                return "字符类 [ 未闭合"
            index = close + 1
        else:
            index += 1
    return None


def _glob_match_dp(pattern: str, name: str) -> bool:
    """非回溯 glob 匹配（DP；与子进程 runner 同算法）：manifest 父层匹配用，防 ReDoS。"""
    tokens = _glob_tokens_dp(pattern)
    total = len(name)
    state = [False] * (total + 1)
    state[0] = True
    for kind, arg in tokens:
        nxt = [False] * (total + 1)
        if kind == "char":
            for ti in range(total):
                if state[ti] and name[ti] == arg:
                    nxt[ti + 1] = True
        elif kind == "one":
            for ti in range(total):
                if state[ti] and name[ti] != "/":
                    nxt[ti + 1] = True
        elif kind == "class":
            for ti in range(total):
                if state[ti] and name[ti] != "/" and _class_match_dp(arg, name[ti]):
                    nxt[ti + 1] = True
        elif kind == "star":
            active = False
            for ti in range(total + 1):
                if state[ti]:
                    active = True
                nxt[ti] = active
                if ti < total and name[ti] == "/":
                    active = False
        elif kind == "any":
            active = False
            for ti in range(total + 1):
                if state[ti]:
                    active = True
                nxt[ti] = active
        else:  # anyseg
            prefix = False
            nxt[0] = state[0]
            for ti in range(1, total + 1):
                prefix = prefix or state[ti - 1]
                nxt[ti] = state[ti] or (name[ti - 1] == "/" and prefix)
        state = nxt
        if not any(state):
            return False
    return state[total]


def _glob_tokens_dp(pattern: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    index = 0
    length = len(pattern)
    while index < length:
        char = pattern[index]
        if char == "*":
            if index + 1 < length and pattern[index + 1] == "*":
                cursor = index
                while cursor < length and pattern[cursor] == "*":
                    cursor += 1
                if cursor < length and pattern[cursor] == "/":
                    tokens.append(("anyseg", ""))
                    index = cursor + 1
                else:
                    tokens.append(("any", ""))
                    index = cursor
            else:
                tokens.append(("star", ""))
                index += 1
        elif char == "?":
            tokens.append(("one", ""))
            index += 1
        elif char == "[":
            close = pattern.find("]", index + 1)
            if close == -1:
                tokens.append(("char", "["))
                index += 1
            else:
                tokens.append(("class", pattern[index + 1:close]))
                index = close + 1
        else:
            tokens.append(("char", char))
            index += 1
    return tokens


def _class_match_dp(body: str, char: str) -> bool:
    negate = body.startswith("!")
    if negate:
        body = body[1:]
    matched = False
    index = 0
    while index < len(body):
        if index + 2 < len(body) and body[index + 1] == "-":
            if body[index] <= char <= body[index + 2]:
                matched = True
            index += 3
        else:
            if body[index] == char:
                matched = True
            index += 1
    return (not matched) if negate else matched


def _run_glob(parsed: dict, context: Any, name: str) -> dict:
    agent, base, rel, entry_error = _search_entry(parsed, context, name)
    if entry_error is not None:
        return entry_error
    pattern = parsed.get("pattern")
    if not isinstance(pattern, str) or not pattern.strip():
        return _error(name, "tool_bad_arguments", "pattern 必须是非空字符串")
    pattern = pattern.strip()
    unsupported = _glob_unsupported_reason(pattern)
    if unsupported is not None:
        return _unsupported_pattern_result(name, unsupported, list_key="paths",
                                           base=rel or ".")
    bad = _glob_validate(pattern)
    if bad is not None:
        return _error(name, "glob_bad_pattern", bad)
    page_size, arg_error = _search_page_size(
        parsed, SEARCH_PAGE_GLOB, SEARCH_PAGE_GLOB_CAP)
    if arg_error is not None:
        return _error(name, arg_error, "page_size/max_results 必须是整数")
    cursor, cursor_ok = _cursor_decode(parsed.get("cursor"))
    if not cursor_ok:
        return _error(name, "tool_bad_arguments", "cursor 非法（必须是上一页返回的 next_cursor）")
    assert base is not None and page_size is not None
    if not base.is_dir():
        if base.exists():
            return _error(name, "path_not_a_directory",
                          f"{rel or '.'} 不是目录；请传 path=<父目录>")
        return _error(name, "path_not_allowed", f"{rel or '.'} 不是目录")
    try:
        regex = _glob_to_regex(pattern)
    except re.error as exc:
        return _error(name, "glob_bad_pattern", f"{type(exc).__name__}: {exc}")
    basename_only = "/" not in pattern
    state = _new_search_state(
        _search_env_int(ENV_SEARCH_MAX_FILES, SEARCH_MAX_SCANNED_FILES,
                        1, SEARCH_MAX_SCANNED_FILES_CAP),
        _search_env_float(ENV_SEARCH_TIMEOUT_S, SEARCH_TIMEOUT_S,
                          SEARCH_TIMEOUT_MIN_S, SEARCH_TIMEOUT_MAX_S))
    root = _repo_root_path()
    halt = _search_halt(context)
    if halt is not None and halt.is_set():
        return _error(name, "glob_cancelled", "父会话已取消")
    started = time.monotonic()
    exclude = _search_exclude_names()

    paths: list[str] | None = None
    source = "walk"
    stale: bool | None = None
    scan_complete = True
    scan_truncated = False
    scanned = 0
    manifest_more = False
    generation: str | None = None
    manifest_complete = True
    holes: list = []
    child_last_rel = None
    base_rel = "" if rel in ("", ".") else rel
    cursor_rel = cursor.get("last_rel") if cursor else None
    exclude_list = list(exclude)

    # manifest：**SQL 有序游标分页**（每页 O(局部密度)，不再全量重走）。
    # 不可安全翻译 / 分片未就绪 / base 在排除目录内 -> 回退 walk（不硬塞错误语义）。
    if not _base_in_excluded(base_rel, exclude):
        gp = _manifest_glob_page(root, base_rel, pattern, cursor_rel, page_size)
        if gp.get("available"):
            # 跨代 cursor：cursor 绑定的 generation 与当前 manifest 代际不一致 → 拒绝并要求重查。
            cur_gen = cursor.get("gen") if cursor else None
            new_gen = gp.get("generation")
            if cur_gen is not None and new_gen is not None and str(cur_gen) != str(new_gen):
                return _error(name, "glob_cursor_stale",
                              "manifest generation 已变（cursor 绑代失效），请省略 cursor 重新查询")
            paths = [p for p in (gp.get("paths") or [])
                     if isinstance(p, str) and _search_path_allowed(agent, p)]
            source = "manifest"
            stale = bool(gp.get("stale"))
            generation = new_gen
            manifest_complete = bool(gp.get("paths_complete", not stale))
            holes = list(gp.get("holes") or [])
            scanned = 0
            manifest_more = bool(gp.get("has_more"))
            if generation is None:
                # 无真实 generation 不得承诺「绑代完备」→ 负例不可证 ABSENT。
                manifest_complete = False
            if stale and paths:
                # stale 正例须 stat 复核：只把仍真实存在的路径当作 witness。
                paths = [p for p in paths
                         if os.path.isfile(os.path.join(str(root), p.replace("/", os.sep)))]

    # H2：manifest 可用但完备性未证（stale / 有 holes / 非 paths_complete）且本页 0 命中
    # → 回落 walk 复核，避免大仓首次「manifest 0 命中」与随后 walk 命中的结果翻转。
    manifest_untrusted_empty = (
        source == "manifest" and not paths
        and (not manifest_complete or bool(stale) or bool(holes)))

    if paths is None or manifest_untrusted_empty:
        remaining = max(0.2, state["deadline"] - time.monotonic())
        payload = {
            "mode": "glob_walk",
            "root": str(root),
            "base": str(base),
            "exclude": exclude_list,
            "glob_pattern": pattern,
            "basename_only": basename_only,
            "max_results": page_size + 1,
            "result_max_bytes": 64 * 1024 * 1024,
            "deadline_s": remaining,
            "max_files": state["max_files"],
            "resume_rel": cursor_rel,
        }
        data, tag = _run_search_child(payload, remaining + SEARCH_CHILD_GRACE_S)
        if tag == "timeout":
            return _error(name, "glob_timeout",
                          f"匹配超过 {remaining + SEARCH_CHILD_GRACE_S:.1f}s 被终止")
        if tag is not None:
            return _error(name, "glob_internal_error", tag)
        assert data is not None
        matched = [p for p in (data.get("paths") or [])
                   if isinstance(p, str) and _search_path_allowed(agent, p)]
        if cursor_rel is not None:
            matched = [p for p in matched if p > cursor_rel]
        scan_truncated = bool(data.get("truncated"))
        scan_complete = bool(data.get("scan_complete", not scan_truncated))
        scanned = int(data.get("scanned_files") or 0)
        child_last_rel = data.get("last_rel")
        paths = matched
        source = "walk"
        generation = None

    scan_incomplete = (source == "walk" and not scan_complete)

    # D3 共识：不做 BFS/根层预扫（仅精确路径 PK/stat）；根级结果自然并入 walk/manifest 全局序。
    page = paths[:page_size]
    pag_more = len(paths) > page_size or manifest_more
    reason: str | None = "max_results" if pag_more else None
    if scan_incomplete and reason is None:
        reason = "budget"
    truncated = bool(pag_more or scan_incomplete)
    original_len = len(page)
    content = {
        "paths": page, "count": original_len, "returned": original_len,
        "has_more": False, "truncated": truncated,
        "truncate_reason": reason if truncated else None,
        "next_cursor": None,
        "scanned_files": scanned,
        "source": source, "stale": stale, "engine": "walk",
        "elapsed_ms": int((time.monotonic() - started) * 1000),
        "budget": {"max_files": state["max_files"],
                   "timeout_s": round(state["deadline"] - time.monotonic(), 3),
                   "result_max_bytes": SEARCH_RESULT_MAX_BYTES},
    }
    _search_fit_bytes(content, "paths", "count")
    final_paths = content["paths"]
    final_len = len(final_paths)
    bytes_cut = final_len < original_len
    if bytes_cut and reason is None:
        reason = "bytes"
    truncated = bool(truncated or content.get("truncated") or bytes_cut)

    continuation = None
    if (pag_more or scan_incomplete or bytes_cut) and final_paths:
        continuation = {"v": SEARCH_CURSOR_VERSION, "last_rel": final_paths[-1]}
        if source == "manifest":
            continuation["gen"] = generation
    elif scan_incomplete and not final_paths and child_last_rel:
        continuation = {"v": SEARCH_CURSOR_VERSION, "last_rel": child_last_rel}
    resume_token = _cursor_encode(continuation) if continuation else None
    next_cursor = resume_token if (final_paths and continuation) else None
    has_more = bool(next_cursor)
    content["has_more"] = has_more
    content["truncated"] = truncated
    content["truncate_reason"] = reason if truncated else None
    content["returned"] = final_len
    content["count"] = final_len
    content["next_cursor"] = next_cursor

    has_witness = len(paths) > 0
    if source == "manifest":
        path_complete = bool(manifest_complete) and not bool(stale) and not holes
        unstable = bool(stale)
    else:
        path_complete = bool(scan_complete)
        unstable = False
    coverage = {
        "path_complete": path_complete,
        "content_complete": True,
        "universe": {"base": rel or ".", "include": pattern,
                     "exclude": exclude_list, "policy": "glob_path"},
        "scanned": scanned,
        "candidates": 0,
        "skipped": {"binary": 0, "too_large": 0, "permission": 0,
                    "reparse": 0, "unstable": (1 if unstable else 0)},
        "generation": generation,
        "stale": stale,
        "stop_reason": content.get("truncate_reason"),
    }
    if holes:
        coverage["holes"] = holes
    return _apply_claim(name, content, has_witness=has_witness,
                        path_complete=path_complete, content_complete=True,
                        unstable=unstable, resume_token=resume_token,
                        coverage=coverage)


def _list_summary_from_manifest(entries: list[dict], base_rel: str, depth: int,
                                exclude: tuple[str, ...],
                                max_files: int | None = None) -> dict:
    """由 manifest entries **逐字模拟 `_list_walk_tree`**（同序 / 同 dirs 键 / 同 totals / 同预算截断）。

    manifest 构建期已按默认排除裁剪目录；``exclude`` 保留以对齐签名。``max_files`` 与 walk 同口径：
    达到即置 truncated 并按 walk 相同控制流停止继续 append（含排队目录的空统计行为一致）。
    """
    base_rel = "" if base_rel in ("", ".") else base_rel
    children: dict[str, list[tuple[str, bool, int]]] = {}
    for entry in entries:
        r = entry.get("rel") or ""
        if not r:
            continue
        parent = r.rsplit("/", 1)[0] if "/" in r else ""
        name = r.rsplit("/", 1)[-1]
        children.setdefault(parent, []).append(
            (name, bool(entry.get("is_dir")), int(entry.get("size") or 0)))
    nodes: list[dict] = []
    dir_stats: dict[str, dict] = {}
    totals = {"files": 0, "dirs": 0, "bytes": 0}
    scanned = 0
    truncated = False
    stack: list[tuple[str, str, int]] = [(base_rel, "", 1)]
    while stack:
        cur_abs, cur_rel, level = stack.pop()
        kids = children.get(cur_abs, [])
        kids.sort(key=lambda item: (0 if item[1] else 1, item[0]))
        child_dirs: list[tuple[str, str, int]] = []
        files_i = dirs_i = bytes_i = 0
        for name, is_dir, size in kids:
            if max_files is not None and scanned >= max_files:
                truncated = True
                break
            scanned += 1
            relb = f"{cur_rel}/{name}" if cur_rel else name
            if is_dir:
                dirs_i += 1
            else:
                files_i += 1
                bytes_i += int(size or 0)
            nodes.append({"path": relb, "name": name + ("/" if is_dir else ""),
                          "type": "dir" if is_dir else "file",
                          "bytes": None if is_dir else int(size or 0),
                          "depth": level})
            if is_dir and level < depth:
                child_abs = f"{cur_abs}/{name}" if cur_abs else name
                child_dirs.append((child_abs, relb, level + 1))
        dir_stats[cur_rel or "."] = {"files": files_i, "dirs": dirs_i, "bytes": bytes_i}
        totals["files"] += files_i
        totals["dirs"] += dirs_i
        totals["bytes"] += bytes_i
        for item in reversed(child_dirs):
            stack.append(item)
    return {"nodes": nodes, "dir_stats": dir_stats, "totals": totals,
            "scanned": scanned, "truncated": truncated}


def _list_claim_result(name: str, content: dict, *, truncated: bool) -> dict:
    """list 的 add-only claim 注入（不改行为：目录存在即 witness=FOUND，ok 恒 True）。"""
    coverage = {
        "path_complete": not bool(truncated),
        "content_complete": True,
        "universe": {"base": None, "include": None,
                     "exclude": list(_search_exclude_names()),
                     "policy": "list_structural"},
        "scanned": int(content.get("scanned_files") or 0),
        "candidates": 0,
        "skipped": {"binary": 0, "too_large": 0, "permission": 0,
                    "reparse": 0, "unstable": 0},
        "generation": None,
        "stale": content.get("stale"),
        "stop_reason": content.get("truncate_reason"),
    }
    return _apply_claim(name, content, has_witness=True,
                        path_complete=not bool(truncated), content_complete=True,
                        unstable=False, resume_token=None, coverage=coverage)


def _run_list(parsed: dict, context: Any, name: str) -> dict:
    _agent, base, rel, entry_error = _search_entry(parsed, context, name)
    if entry_error is not None:
        return entry_error
    page_size, arg_error = _search_page_size(
        parsed, SEARCH_PAGE_LIST, SEARCH_PAGE_LIST_CAP)
    if arg_error is not None:
        return _error(name, arg_error, "page_size/max_results 必须是整数")
    cursor, cursor_ok = _cursor_decode(parsed.get("cursor"))
    if not cursor_ok:
        return _error(name, "tool_bad_arguments", "cursor 非法（必须是上一页返回的 next_cursor）")
    depth, depth_err = _search_opt_int(parsed, "depth", 1, 1, LIST_MAX_DEPTH)
    if depth_err is not None:
        return _error(name, depth_err, f"depth 必须是 1..{LIST_MAX_DEPTH} 的整数")
    summary = bool(parsed.get("summary", False))
    assert base is not None and page_size is not None and depth is not None
    halt = _search_halt(context)
    if halt is not None and halt.is_set():
        return _error(name, "list_cancelled", "父会话已取消")
    if not base.is_dir():
        if base.exists():
            return _error(name, "path_not_a_directory",
                          f"{rel or '.'} 不是目录；请传 path=<父目录>")
        return _error(name, "path_not_allowed", f"{rel or '.'} 不是目录")
    started = time.monotonic()
    offset = int(cursor.get("offset") or 0) if cursor else 0

    # 单层（depth==1 且非 summary）：逐字保留旧语义（不套默认排除）。
    if depth == 1 and not summary:
        entries: list[dict] = []
        try:
            with os.scandir(base) as iterator:
                for entry in iterator:
                    if halt is not None and halt.is_set():
                        return _error(name, "list_cancelled", "父会话已取消")
                    if _search_is_reparse(entry):
                        continue
                    try:
                        is_dir = entry.is_dir(follow_symlinks=False)
                        size = None if is_dir else int(
                            entry.stat(follow_symlinks=False).st_size)
                    except OSError:
                        continue
                    entries.append({"name": entry.name + "/" if is_dir else entry.name,
                                    "type": "dir" if is_dir else "file", "bytes": size})
        except OSError as exc:
            return _error(name, "list_internal_error", f"{type(exc).__name__}: {exc}")
        entries.sort(key=lambda item: (0 if item["type"] == "dir" else 1, item["name"]))
        page = entries[offset: offset + page_size]
        has_more = offset + page_size < len(entries)
        next_cursor = (_cursor_encode({"v": SEARCH_CURSOR_VERSION,
                                       "offset": offset + len(page)})
                       if has_more else None)
        return _list_claim_result(name, {
            "entries": page, "count": len(page), "returned": len(page),
            "has_more": bool(has_more), "truncated": bool(has_more),
            "truncate_reason": "max_results" if has_more else None,
            "next_cursor": next_cursor, "depth": 1, "summary": False,
            "scanned_files": len(entries),
            "elapsed_ms": int((time.monotonic() - started) * 1000)}, truncated=has_more)

    state = _new_search_state(
        _search_env_int(ENV_SEARCH_MAX_FILES, SEARCH_MAX_SCANNED_FILES,
                        1, SEARCH_MAX_SCANNED_FILES_CAP),
        _search_env_float(ENV_SEARCH_TIMEOUT_S, SEARCH_TIMEOUT_S,
                          SEARCH_TIMEOUT_MIN_S, SEARCH_TIMEOUT_MAX_S))
    # summary 结构快路：manifest 新鲜可用时直接由索引构造（跳过 walk）；否则 walk。
    if summary:
        base_rel = "" if rel in ("", ".") else rel
        if not _base_in_excluded(base_rel, _search_exclude_names()):
            mres = _manifest_summary_rows(_repo_root_path(), base_rel)
            if mres.get("available") and mres.get("entries") is not None:
                built = _list_summary_from_manifest(
                    mres["entries"], rel, depth, _search_exclude_names(),
                    max_files=state["max_files"])
                return _list_claim_result(name, {
                    "tree": built["nodes"], "dirs": built["dir_stats"],
                    "summary": built["totals"], "depth": depth, "summary_mode": True,
                    "scanned_files": built["scanned"], "truncated": bool(built["truncated"]),
                    "truncate_reason": "budget" if built["truncated"] else None,
                    "next_cursor": None,
                    "source": "manifest", "stale": bool(mres.get("stale")),
                    "elapsed_ms": int((time.monotonic() - started) * 1000)},
                    truncated=bool(built["truncated"]))
    nodes, dir_stats, totals, scanned, truncated, cancelled = _list_walk_tree(
        base, _repo_root_path(), depth=depth, max_files=state["max_files"],
        deadline=state["deadline"], halt=halt, exclude=_search_exclude_names(),
        apply_exclude=True)
    if cancelled:
        return _error(name, "list_cancelled", "父会话已取消")
    if summary:
        return _list_claim_result(name, {
            "tree": nodes, "dirs": dir_stats, "summary": totals, "depth": depth,
            "summary_mode": True,
            "scanned_files": scanned, "truncated": bool(truncated),
            "truncate_reason": "budget" if truncated else None,
            "next_cursor": None,
            "elapsed_ms": int((time.monotonic() - started) * 1000)},
            truncated=bool(truncated))
    page = nodes[offset: offset + page_size]
    # H7：has_more 只反映「本次已扫描结果里 offset 之后确有剩余」；预算截断且已无法安全
    # 续页（offset 越过已扫描集 / 空页）时必须截断收口，绝不出「空页 + has_more + 游标不前进」。
    has_more = offset + len(page) < len(nodes)
    budget_stop = bool(truncated and not has_more)
    next_cursor = (_cursor_encode({"v": SEARCH_CURSOR_VERSION,
                                   "offset": offset + len(page)})
                   if has_more else None)
    out_truncated = bool(has_more or budget_stop)
    truncate_reason = ("budget" if budget_stop
                       else ("max_results" if has_more else None))
    content = {
        "entries": page, "count": len(page), "returned": len(page),
        "has_more": bool(has_more), "truncated": out_truncated,
        "truncate_reason": truncate_reason,
        "next_cursor": next_cursor, "depth": depth, "summary": False,
        "scanned_files": scanned,
        "elapsed_ms": int((time.monotonic() - started) * 1000)}
    if budget_stop:
        content["hint"] = ("预算截断，结果不完整且无法安全续页；"
                           "请收窄 path/depth 或减少条目后重试")
    return _list_claim_result(name, content, truncated=out_truncated)


# ------------------------------------------------- 联网能力（websearch / webfetch）
ENV_SEARCH_PROVIDER = "EUREKA_SEARCH_PROVIDER"  # free|deepseek（legacy auto|exa|parallel）
ENV_FETCH_PROVIDER = "EUREKA_FETCH_PROVIDER"  # auto|direct|deepseek
ENV_SEARCH_TIMEOUT_S = "EUREKA_SEARCH_TIMEOUT_S"
ENV_FETCH_TIMEOUT_S = "EUREKA_FETCH_TIMEOUT_S"
ENV_FETCH_MAX_BYTES = "EUREKA_FETCH_MAX_BYTES"
ENV_EXA_KEY = "EXA_API_KEY"
ENV_PARALLEL_KEY = "PARALLEL_API_KEY"
ENV_DEEPSEEK_KEY = "DEEPSEEK_API_KEY"
ENV_EUREKA_DEEPSEEK_KEY = "EUREKA_DEEPSEEK_API_KEY"
ENV_DEEPSEEK_BASE = "EUREKA_DEEPSEEK_BASE_URL"
ENV_F701_MODEL_BASE = "F701_MODEL_BASE"
ENV_PROVIDER_KEYS_PATH = "EUREKA_PROVIDER_KEYS_PATH"
ENV_PROVIDER_CONTRACT = "EUREKA_PROVIDER_CONTRACT"
ENV_USER_DATA_DIR = "EUREKA_USER_DATA_DIR"
ENV_INSTANCE_TAG = "EUREKA_INSTANCE_TAG"
ENV_PROJECT_ROOT = "EUREKA_PROJECT_ROOT"
FREE_SEARCH_PROVIDER = "free"
DEFAULT_SEARCH_PROVIDER = FREE_SEARCH_PROVIDER
DEFAULT_FETCH_PROVIDER = "auto"
DEFAULT_SEARCH_TIMEOUT_S = 25.0
DEFAULT_FETCH_TIMEOUT_S = 25.0
DEFAULT_FETCH_MAX_BYTES = 2 * 1024 * 1024
SEARCH_MAX_RESULTS = 8
SEARCH_MAX_RESULTS_CAP = 20
SEARCH_SNIPPET_MAX_CHARS = 500
SEARCH_SUMMARY_MAX_CHARS = 2000
SEARCH_PAYLOAD_MAX_BYTES = 200 * 1024
EXA_MCP_URL = "https://mcp.exa.ai/mcp"
PARALLEL_MCP_URL = "https://search.parallel.ai/mcp"
DEEPSEEK_BASE_DEFAULT = "https://api.deepseek.com"
DEFAULT_USER_AGENT = "eureka-agent"
DIRECT_USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                     "AppleWebKit/537.36 (KHTML, like Gecko) "
                     "Chrome/143.0.0.0 Safari/537.36")
DIRECT_RETRY_USER_AGENT = "opencode"
DIRECT_ACCEPT_BY_FORMAT = {
    "markdown": ("text/markdown;q=1.0, text/x-markdown;q=0.9, "
                 "text/plain;q=0.8, text/html;q=0.7, */*;q=0.1"),
    "text": "text/plain;q=1.0, text/markdown;q=0.9, text/html;q=0.8, */*;q=0.1",
    "html": ("text/html;q=1.0, application/xhtml+xml;q=0.9, "
             "text/plain;q=0.8, text/markdown;q=0.7, */*;q=0.1"),
}
DIRECT_ACCEPT_LANGUAGE = "en-US,en;q=0.9"
SEARCH_CONFIG_REL_PATH = os.path.join(".eureka", "config", "search_and_files.json")
_TEXTUAL_MIME_TYPES = frozenset({
    "application/json", "application/xml", "application/xhtml+xml",
    "application/javascript", "application/x-javascript", "application/ld+json",
    "application/rss+xml", "application/atom+xml", "application/yaml",
})


class _ResponseTooLarge(Exception):
    """内部信号：响应超过 ``EUREKA_FETCH_MAX_BYTES``（映射为 fetch_too_large）。"""


def _provider_keys_path_candidates() -> list[str]:
    """key 覆盖文件候选路径（按优先级）：显式 env → userData → 临时目录默认。

    与 app 侧 ``prokaryonProviderContract.resolveProkaryonProviderKeysPath`` /
    核侧 ``provider_runner_pool.provider_keys_path`` 同口径。
    """
    candidates: list[str] = []
    explicit = (os.environ.get(ENV_PROVIDER_KEYS_PATH) or "").strip()
    if explicit:
        candidates.append(explicit)
    user_data = (os.environ.get(ENV_USER_DATA_DIR) or "").strip()
    if user_data:
        candidates.append(os.path.join(
            user_data, "eureka", "provider", "provider_keys.json"))
    tag = (os.environ.get(ENV_INSTANCE_TAG) or "").strip() or "default"
    candidates.append(os.path.join(
        tempfile.gettempdir(), f"eureka-provider-keys-{tag}.json"))
    return candidates


def _provider_keys_overlay() -> dict:
    """读 key 覆盖文件（每次重读，无缓存，fail-open）。

    按 ``_provider_keys_path_candidates`` 顺序取首个实际存在且可读的 JSON object：
    显式路径不存在 / 坏 JSON / 非对象都继续尝试后续候选；全部不可用 → ``{}``。
    不打印、不落盘 key。
    """
    for path in _provider_keys_path_candidates():
        if not path or not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception:  # noqa: BLE001 - 缺失 / 坏 JSON / IO 异常继续下一候选
            continue
        if isinstance(data, dict):
            return data
    return {}


def _provider_contract_path() -> str:
    """provider contract 路径：显式 ``EUREKA_PROVIDER_CONTRACT`` → userData 下默认。"""
    explicit = (os.environ.get(ENV_PROVIDER_CONTRACT) or "").strip()
    if explicit:
        return explicit
    user_data = (os.environ.get(ENV_USER_DATA_DIR) or "").strip()
    if user_data:
        return os.path.join(
            user_data, "eureka", "provider", "provider_contract.json")
    return ""


def _provider_contract() -> dict:
    """读 provider contract JSON（每次重读，缺失 / 坏 JSON / 非对象 fail-open → ``{}``）。"""
    path = _provider_contract_path()
    if not path:
        return {}
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception:  # noqa: BLE001 - 缺失 / 坏 JSON / IO 异常一律忽略
        return {}
    return data if isinstance(data, dict) else {}


def _is_deepseek_base_url(url: object) -> bool:
    """``url`` hostname 为 ``deepseek.com`` 或 ``*.deepseek.com``。"""
    if not isinstance(url, str) or not url.strip():
        return False
    try:
        host = (urllib.parse.urlparse(url.strip()).hostname or "").lower()
    except Exception:  # noqa: BLE001
        return False
    return host == "deepseek.com" or host.endswith(".deepseek.com")


def _deepseek_contract_entries() -> list[dict]:
    """contract 中所有官方 DeepSeek provider 条目（保序去重）。

    顺序：id 小写 ``deepseek`` 的条目优先，其次 ``base_url`` host 为 ``deepseek.com`` /
    ``*.deepseek.com`` 的任意条目。返回值不含 key。
    """
    contract = _provider_contract()
    providers = contract.get("providers")
    if not isinstance(providers, dict):
        return []
    entries: list[dict] = []
    seen: set[str] = set()
    for name, entry in providers.items():
        if (isinstance(name, str) and name.strip().lower() == "deepseek"
                and isinstance(entry, dict)):
            entries.append(entry)
            seen.add(name)
    for name, entry in providers.items():
        if name in seen:
            continue
        if isinstance(entry, dict) and _is_deepseek_base_url(entry.get("base_url")):
            entries.append(entry)
            seen.add(name)
    return entries


def _deepseek_contract_entry() -> dict:
    """contract 中首个官方 DeepSeek provider 条目（兼容旧调用）。"""
    entries = _deepseek_contract_entries()
    return entries[0] if entries else {}


def _provider_api_key(env_name: str) -> str:
    """key：env 优先，其次 key 覆盖文件 overlay 同名项（每调用重读）。"""
    raw = (os.environ.get(env_name) or "").strip()
    if raw:
        return raw
    value = _provider_keys_overlay().get(env_name)
    return value.strip() if isinstance(value, str) else ""


def _deepseek_credentials() -> tuple[str, str]:
    """解析 DeepSeek ``(key, base_url)``（不打印 key；每次重读）。

    - 按 ``_deepseek_contract_entries`` 顺序遍历官方条目，用每条目 ``api_key_env`` 经
      env→overlay 找 key；找到第一个有 key 的条目即返回该 key + 该条目 base_url
      （默认 ``deepseek`` 条目无 key 时不屏蔽有 key 的自定义官方条目）。
    - 都无 key → 回退 env/overlay ``DEEPSEEK_API_KEY`` / ``EUREKA_DEEPSEEK_API_KEY``。
    - base_url：env ``EUREKA_DEEPSEEK_BASE_URL`` / ``F701_MODEL_BASE`` 始终优先，其次
      命中有 key 条目的 base_url，其次第一条目 base_url，最后默认值；统一规范化。
    """
    entries = _deepseek_contract_entries()
    key = ""
    selected_base = ""
    for entry in entries:
        api_key_env = entry.get("api_key_env")
        if isinstance(api_key_env, str) and api_key_env.strip():
            candidate = _provider_api_key(api_key_env.strip())
            if candidate:
                key = candidate
                base = entry.get("base_url")
                if isinstance(base, str):
                    selected_base = base.strip()
                break
    if not key:
        for name in (ENV_DEEPSEEK_KEY, ENV_EUREKA_DEEPSEEK_KEY):
            raw = (os.environ.get(name) or "").strip()
            if raw:
                key = raw
                break
    if not key:
        overlay = _provider_keys_overlay()
        for name in (ENV_DEEPSEEK_KEY, ENV_EUREKA_DEEPSEEK_KEY):
            value = overlay.get(name)
            if isinstance(value, str) and value.strip():
                key = value.strip()
                break

    env_base = (os.environ.get(ENV_DEEPSEEK_BASE)
                or os.environ.get(ENV_F701_MODEL_BASE) or "").strip()
    first_base = ""
    if entries:
        base = entries[0].get("base_url")
        if isinstance(base, str):
            first_base = base.strip()
    raw_base = env_base or selected_base or first_base
    return key, _normalize_deepseek_base_url(raw_base)


def _deepseek_api_key() -> str:
    """DeepSeek key（共享 ``_deepseek_credentials``；env→overlay，不打印不落盘）。"""
    return _deepseek_credentials()[0]


def _normalize_deepseek_base_url(raw: str) -> str:
    """base_url 规范化：去尾部 ``/``；若尾部为 ``/v1`` 也去掉（最终固定拼 ``/v1/tools/*``）。"""
    base = (raw or "").strip().rstrip("/")
    if base.lower().endswith("/v1"):
        base = base[:-3].rstrip("/")
    return base or DEEPSEEK_BASE_DEFAULT


def _deepseek_base_url() -> str:
    """DeepSeek base（共享 ``_deepseek_credentials``；env override 优先，规范化）。"""
    return _deepseek_credentials()[1]


def _search_config_candidates() -> list[str]:
    """配置根候选顺序：会话工作根 → REPO_ROOT（dev/测试兼容）→ EUREKA_PROJECT_ROOT。"""
    roots: list[str] = []
    current = CURRENT_REPO_ROOT.get()
    if current:
        roots.append(str(current))
    roots.append(REPO_ROOT)
    env_root = (os.environ.get(ENV_PROJECT_ROOT) or "").strip()
    if env_root:
        roots.append(env_root)
    return roots


def _load_search_and_files_config() -> dict:
    """读 ``<root>/.eureka/config/search_and_files.json``（每次调用重读，无跨 turn 缓存）。

    按候选根顺序取第一个实际存在的配置文件；缺失 / 非法 JSON / 非对象 → 返回空 dict
    （= 全默认）。配置**不含密钥**（密钥由 env / key 覆盖文件提供）。
    """
    for root in _search_config_candidates():
        path = os.path.join(root, SEARCH_CONFIG_REL_PATH)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception:  # noqa: BLE001 - 非法 JSON / 读取失败不影响默认解析
            return {}
        return data if isinstance(data, dict) else {}
    return {}


def _section_bool(cfg: dict, section: str, key: str, default: bool) -> bool:
    """section.key 布尔（非布尔 / 缺失 → default）。"""
    sec = cfg.get(section)
    if not isinstance(sec, dict):
        return default
    value = sec.get(key)
    return value if isinstance(value, bool) else default


def _section_int(cfg: dict, section: str, key: str, default: int,
                 low: int, high: int) -> int:
    """section.key 整数（非整数 / 越界 / 缺失 → default，不崩）。"""
    sec = cfg.get(section)
    if not isinstance(sec, dict):
        return default
    value = sec.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    if value < low or value > high:
        return default
    return value


def _section_provider(cfg: dict, section: str,
                      allowed: tuple[str, ...]) -> str | None:
    """section.provider 合法值（缺失 / 非法 → None）。"""
    sec = cfg.get(section)
    if not isinstance(sec, dict):
        return None
    value = sec.get("provider")
    if not isinstance(value, str):
        return None
    value = value.strip().lower()
    return value if value in allowed else None


def _section_search_provider_raw(cfg: dict) -> str | None:
    """``search.provider`` 原文（小写去空白；缺失 / 非字符串 → None）。"""
    sec = cfg.get("search")
    if not isinstance(sec, dict):
        return None
    value = sec.get("provider")
    return value.strip().lower() if isinstance(value, str) and value.strip() else None


def _normalize_search_provider(value: str | None) -> str:
    """搜索方案归一：``deepseek`` 保留；``free`` / 旧 ``auto|exa|parallel`` / 未知 → ``free``。"""
    if isinstance(value, str) and value.strip().lower() == "deepseek":
        return "deepseek"
    return FREE_SEARCH_PROVIDER


def _free_search_provider(session_id: str | None) -> str:
    """免费搜索选路（对齐 opencode ``selectWebSearchProvider`` + ``checksum``）。

    session_id 的 UTF-16LE code units 做 FNV-1a 32-bit 校验和，偶数 → ``exa``，
    奇数 → ``parallel``；无 session_id 按 0 → ``exa``。
    """
    if not session_id:
        return "exa"
    hash_value = 0x811C9DC5
    raw = session_id.encode("utf-16-le", errors="surrogatepass")
    for idx in range(0, len(raw) - 1, 2):
        unit = raw[idx] | (raw[idx + 1] << 8)
        hash_value ^= unit
        hash_value = (hash_value * 0x01000193) & 0xFFFFFFFF
    return "exa" if (hash_value & 1) == 0 else "parallel"


def _resolve_search_provider(cfg: dict | None = None) -> tuple[str | None, str | None]:
    """provider 解析：env > 配置文件 > ``free``；显式 ``deepseek`` 必须有 key。

    值域 ``free|deepseek``；旧值 ``auto|exa|parallel`` 与未知值规范为 ``free``。
    env ``EUREKA_SEARCH_PROVIDER`` 保留显式 ``exa|parallel``（测试 / 高级 env 兼容）。
    """
    if cfg is None:
        cfg = _load_search_and_files_config()
    env_raw = (os.environ.get(ENV_SEARCH_PROVIDER) or "").strip().lower()
    if env_raw in ("exa", "parallel"):
        return env_raw, None
    if env_raw:
        raw = env_raw
    else:
        raw = _section_search_provider_raw(cfg) or DEFAULT_SEARCH_PROVIDER
    if _normalize_search_provider(raw) == "deepseek":
        if not _deepseek_api_key():
            return None, "deepseek_api_key_missing"
        return "deepseek", None
    return FREE_SEARCH_PROVIDER, None


def _resolve_fetch_provider(cfg: dict | None = None) -> tuple[str | None, str | None]:
    """抓取 provider：env > 配置文件 > auto；auto = 有 deepseek key → deepseek。

    env ``auto|direct|deepseek`` 优先；否则文件 ``fetch.provider``（同域）；
    再否则默认 auto。
    """
    if cfg is None:
        cfg = _load_search_and_files_config()
    raw = (os.environ.get(ENV_FETCH_PROVIDER) or "").strip().lower()
    if not raw:
        raw = (_section_provider(cfg, "fetch", ("auto", "direct", "deepseek"))
               or DEFAULT_FETCH_PROVIDER)
    if raw == "direct":
        return "direct", None
    if raw == "deepseek":
        if not _deepseek_api_key():
            return None, "deepseek_api_key_missing"
        return "deepseek", None
    if _deepseek_api_key():
        return "deepseek", None
    return "direct", None


def _raise_timeout(exc: Any = None) -> None:
    raise TimeoutError(str(exc) if exc is not None else "timeout")


def _http_post_json(url: str, payload: dict, headers: dict,
                    timeout_s: float) -> tuple[int, bytes, str]:
    """POST JSON → ``(status, body, content_type)``；超时抛 ``TimeoutError``。

    非 2xx 不抛（由调用方映射 ``*_http_<status>``）；测试 monkeypatch 本函数即可注入。
    """
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:
            status = int(getattr(response, "status", 0) or 200)
            content_type = response.headers.get("content-type", "") or ""
            return status, response.read(), content_type
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read() or b""
        except Exception:  # noqa: BLE001
            body = b""
        return int(getattr(exc, "code", 0) or 0), body, ""
    except (TimeoutError, socket.timeout) as exc:
        _raise_timeout(exc)
    except urllib.error.URLError as exc:
        if isinstance(getattr(exc, "reason", None), (TimeoutError, socket.timeout)):
            _raise_timeout(exc.reason)
        raise
    raise TimeoutError("unreachable")


class _LimitedRedirectHandler(urllib.request.HTTPRedirectHandler):
    max_redirections = 5


def _http_get(url: str, headers: dict, timeout_s: float,
              max_bytes: int) -> tuple[int, bytes, str, str]:
    """GET → ``(status, body, content_type, final_url)``；超时抛 ``TimeoutError``。

    仅 http/https（调用方已校验）；最多 5 次重定向；body > max_bytes 抛
    ``_ResponseTooLarge``；非 2xx 不抛（由调用方映射）。
    """
    request = urllib.request.Request(url, method="GET", headers=headers or {})
    opener = urllib.request.build_opener(_LimitedRedirectHandler())
    try:
        with opener.open(request, timeout=timeout_s) as response:
            status = int(getattr(response, "status", 0) or 200)
            content_type = response.headers.get("content-type", "") or ""
            length = response.headers.get("content-length")
            if length:
                try:
                    if int(length) > max_bytes:
                        raise _ResponseTooLarge(f"content-length {length} > {max_bytes}")
                except ValueError:
                    pass
            body = response.read(max_bytes + 1)
            if len(body) > max_bytes:
                raise _ResponseTooLarge(f"body > {max_bytes}")
            return status, body, content_type, response.geturl()
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read(max_bytes + 1) or b""
        except Exception:  # noqa: BLE001
            body = b""
        content_type = exc.headers.get("content-type", "") if exc.headers else ""
        return int(getattr(exc, "code", 0) or 0), body, content_type, url
    except (TimeoutError, socket.timeout) as exc:
        _raise_timeout(exc)
    except urllib.error.URLError as exc:
        if isinstance(getattr(exc, "reason", None), (TimeoutError, socket.timeout)):
            _raise_timeout(exc.reason)
        raise
    raise TimeoutError("unreachable")


# ---------------------------------------------------------- HTML 最小处理
_HTML_SKIP_RE = re.compile(r"<(script|style|noscript)[^>]*>.*?</\1\s*>",
                           re.IGNORECASE | re.DOTALL)
_HTML_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title\s*>", re.IGNORECASE | re.DOTALL)
_HTML_HEADING_RE = re.compile(r"<h([1-6])[^>]*>(.*?)</h\1\s*>", re.IGNORECASE | re.DOTALL)
_HTML_BLOCK_RE = re.compile(
    r"</?(?:p|div|br|li|tr|h[1-6]|section|article|header|footer|ul|ol|table|blockquote|pre)"
    r"[^>]*>", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_HTML_WS_RE = re.compile(r"[ \t\f\v]+")
_HTML_NL_RE = re.compile(r"\n{3,}")


def _html_title(raw: str) -> str | None:
    match = _HTML_TITLE_RE.search(raw)
    if match is None:
        return None
    title = html.unescape(_HTML_TAG_RE.sub("", match.group(1))).strip()
    return title or None


def _html_to_text(raw: str) -> str:
    text = _HTML_SKIP_RE.sub("", raw)
    text = _HTML_BLOCK_RE.sub("\n", text)
    text = _HTML_TAG_RE.sub("", text)
    text = html.unescape(text)
    text = _HTML_WS_RE.sub(" ", text)
    lines = [line.strip() for line in text.splitlines()]
    return _HTML_NL_RE.sub("\n\n", "\n".join(lines)).strip()


def _html_to_markdown(raw: str) -> str:
    """最小 markdown：标题降为 ``#`` 前缀，其余保留段落文本（**非**完整 turndown）。"""
    body = _HTML_SKIP_RE.sub("", raw)
    body = _HTML_HEADING_RE.sub(
        lambda match: "\n" + ("#" * int(match.group(1))) + " "
        + _HTML_TAG_RE.sub("", match.group(2)).strip() + "\n", body)
    return _html_to_text(body)


def _is_textual_content_type(content_type: str) -> bool:
    mime = (content_type or "").split(";")[0].strip().lower()
    if not mime:
        return True
    if mime.startswith("text/"):
        return True
    return mime in _TEXTUAL_MIME_TYPES


def _url_parts(url: str) -> tuple[str, str]:
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return "", ""
    return parts.scheme.lower(), parts.netloc


# ------------------------------------------------------- 搜索响应归一 / 结构
def _clip_text(value: Any, limit: int) -> tuple[str, bool]:
    if not isinstance(value, str):
        return "", False
    if len(value) <= limit:
        return value, False
    return value[:max(0, limit - 1)] + "…", True


def _first_str(data: dict, keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = data.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _normalize_search_result(item: Any) -> tuple[dict, bool]:
    data = item if isinstance(item, dict) else {}
    clipped = False
    title = data.get("title") if isinstance(data.get("title"), str) else ""
    url = _first_str(data, ("url", "link")) or ""
    snippet_source = _first_str(data, ("snippet", "text", "content")) or ""
    snippet, cut = _clip_text(snippet_source, SEARCH_SNIPPET_MAX_CHARS)
    clipped = clipped or cut
    summary_source = data.get("summary")
    summary = None
    if isinstance(summary_source, str) and summary_source:
        summary, cut = _clip_text(summary_source, SEARCH_SUMMARY_MAX_CHARS)
        clipped = clipped or cut
    date = _first_str(data, ("date", "published_date"))
    site_name = _first_str(data, ("site_name", "domain"))
    entry = {
        "title": title,
        "url": url,
        "snippet": snippet,
        "summary": summary,
        "date": date,
        "site_name": site_name,
    }
    return entry, clipped


def _build_search_content(provider: str, query: str, raw_results: list,
                          num_results: int) -> dict:
    entries: list[dict] = []
    truncated = False
    for item in raw_results:
        if len(entries) >= num_results:
            truncated = True
            break
        entry, clipped = _normalize_search_result(item)
        entries.append(entry)
        truncated = truncated or clipped
    content = {"provider": provider, "query": query, "results": entries,
               "count": len(entries), "truncated": truncated}
    while entries and len(json.dumps(content, ensure_ascii=False).encode("utf-8")) \
            > SEARCH_PAYLOAD_MAX_BYTES:
        entries.pop()
        truncated = True
    content["count"] = len(entries)
    content["truncated"] = truncated
    return content


def _mcp_payload_text(body: str) -> str | None:
    text = body.strip()
    if not text.startswith("{"):
        return None
    try:
        data = json.loads(text)
    except Exception:  # noqa: BLE001
        return None
    try:
        for item in data["result"]["content"]:
            if isinstance(item, dict) and isinstance(item.get("text"), str) and item["text"]:
                return item["text"]
    except (KeyError, TypeError):
        return None
    return None


def _mcp_text_from_body(raw: bytes) -> str | None:
    """MCP 响应双形态：整体 JSON → 逐行 ``data: `` SSE 帧（对齐参考核 parseResponse）。"""
    try:
        body = raw.decode("utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        return None
    direct = _mcp_payload_text(body)
    if direct:
        return direct
    for line in body.split("\n"):
        if not line.startswith("data: "):
            continue
        found = _mcp_payload_text(line[6:])
        if found:
            return found
    return None


def _parse_text_search_blocks(text: str) -> list[dict]:
    """Exa 公共 MCP 纯文本结果 → 结构化条目（``Title:/URL:/Published:/Author:/Highlights:``）。

    仅按行 ``---`` 且下一非空行以 ``Title:`` 开头切块（正文 markdown ``---`` 不误切）。
    无任何 ``Title:`` 块 → 返回空 list（调用方回落旧单条 snippet 行为）。
    """
    lines = text.splitlines()

    def _next_nonempty(idx: int) -> int:
        j = idx + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        return j

    raw_blocks: list[list[str]] = []
    current: list[str] = []
    for idx, line in enumerate(lines):
        if line.strip() == "---":
            nxt = _next_nonempty(idx)
            if nxt < len(lines) and lines[nxt].lstrip().startswith("Title:"):
                raw_blocks.append(current)
                current = []
                continue
        current.append(line)
    raw_blocks.append(current)

    header_keys = ("Title", "URL", "Published", "Author", "Highlights")
    entries: list[dict] = []
    for block in raw_blocks:
        first_title = None
        for idx, line in enumerate(block):
            if line.lstrip().startswith("Title:"):
                first_title = idx
                break
        if first_title is None:
            continue
        fields = {key: "" for key in header_keys}
        in_highlights = False
        body_lines: list[str] = []
        for line in block[first_title:]:
            if in_highlights:
                body_lines.append(line)
                continue
            stripped = line.lstrip()
            matched = None
            for key in header_keys:
                if stripped.startswith(key + ":"):
                    matched = key
                    break
            if matched is None:
                continue
            fields[matched] = stripped[len(matched) + 1:].strip()
            if matched == "Highlights":
                in_highlights = True
        highlights = "\n".join(body_lines).strip() or fields["Highlights"]
        published = fields["Published"].strip()
        date_value = published if published and published.lower() != "n/a" else None
        author = fields["Author"].strip()
        url = fields["URL"].strip()
        if author and author.lower() != "n/a":
            site_name = author
        else:
            try:
                host = urllib.parse.urlsplit(url).hostname or ""
            except ValueError:
                host = ""
            site_name = host or None
        entries.append({
            "title": fields["Title"].strip(),
            "url": url,
            "snippet": highlights,
            "date": date_value,
            "site_name": site_name,
        })
    return entries


def _parse_mcp_results(text: str) -> list | None:
    try:
        data = json.loads(text)
    except Exception:  # noqa: BLE001 - provider 返回自然语言时按单条 snippet 兜底
        stripped = text.strip()
        if not stripped:
            return None
        blocks = _parse_text_search_blocks(text)
        if blocks:
            return blocks
        return [{"snippet": stripped}]
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("results", "items", "data"):
            items = data.get(key)
            if isinstance(items, list):
                return items
        return [data]
    return None


def _mcp_search(provider: str, query: str, search_type: str, num_results: int,
                context: Any, timeout_s: float) -> tuple[list | None, str | None]:
    if provider == FREE_SEARCH_PROVIDER:
        provider = _free_search_provider(_session_id_of(context))
    headers = {"Accept": "application/json, text/event-stream",
               "User-Agent": DEFAULT_USER_AGENT}
    if provider == "exa":
        url = EXA_MCP_URL
        key = _provider_api_key(ENV_EXA_KEY)
        if key:
            url = f"{EXA_MCP_URL}?exaApiKey={urllib.parse.quote(key, safe='')}"
        tool = "web_search_exa"
        args = {"query": query, "type": search_type or "auto",
                "numResults": num_results, "livecrawl": "fallback"}
    else:
        url = PARALLEL_MCP_URL
        key = _provider_api_key(ENV_PARALLEL_KEY)
        if key:
            headers["Authorization"] = f"Bearer {key}"
        tool = "web_search"
        args = {"objective": query, "search_queries": [query]}
        session_id = _session_id_of(context)
        if session_id:
            args["session_id"] = session_id
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": tool, "arguments": args}}
    status, raw, _content_type = _http_post_json(url, payload, headers, timeout_s)
    if not 200 <= status < 300:
        return None, f"search_http_{status}"
    text = _mcp_text_from_body(raw)
    if text is None:
        return None, "search_bad_response"
    results = _parse_mcp_results(text)
    if results is None:
        return None, "search_bad_response"
    return results, None


def _deepseek_search(query: str, count: int,
                     timeout_s: float) -> tuple[list | None, str | None]:
    headers = {"Authorization": f"Bearer {_deepseek_api_key()}",
               "User-Agent": DEFAULT_USER_AGENT}
    status, raw, _content_type = _http_post_json(
        _deepseek_base_url() + "/v1/tools/search",
        {"query": query, "count": count, "need_content": False},
        headers, timeout_s)
    if not 200 <= status < 300:
        return None, f"search_http_{status}"
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception:  # noqa: BLE001
        return None, "search_bad_response"
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        return None, "search_bad_response"
    return data["results"], None


def _run_websearch(parsed: dict, context: Any, name: str) -> dict:
    """联网搜索：provider = free（Exa / Parallel，无 key） | deepseek（typed error，永不抛）。

    配置 ``.eureka/config/search_and_files.json``（每调用重读）：``search.enabled=false``
    → ``tool_disabled``；``search.max_results`` 作 numResults 缺省；优先级 env > 文件 > 默认。
    """
    cfg = _load_search_and_files_config()
    if not _section_bool(cfg, "search", "enabled", True):
        return {"ok": False, "error_code": "tool_disabled", "name": name}

    query = parsed.get("query")
    if not isinstance(query, str) or not query.strip():
        return _error(name, "tool_bad_arguments", "query 必须是非空字符串")
    query = query.strip()

    num_results = parsed.get("numResults")
    if num_results is None:
        num_results = _section_int(
            cfg, "search", "max_results", SEARCH_MAX_RESULTS, 1, SEARCH_MAX_RESULTS_CAP)
    if isinstance(num_results, bool) or not isinstance(num_results, int):
        return _error(name, "tool_bad_arguments", "numResults 必须是整数")
    num_results = max(1, min(SEARCH_MAX_RESULTS_CAP, num_results))

    search_type = parsed.get("type")
    if search_type is None:
        search_type = "auto"
    if search_type not in ("auto", "fast", "deep"):
        return _error(name, "tool_bad_arguments", "type 必须是 auto|fast|deep")

    halt = _search_halt(context)
    if halt is not None and halt.is_set():
        return _error(name, "search_cancelled", "父会话已取消")

    provider, provider_error = _resolve_search_provider(cfg)
    fallback = None
    if provider is None and provider_error == "deepseek_api_key_missing":
        # 显式要求 deepseek 但 key 缺失：透明回退免费搜索（不伪造 provider）。
        provider = FREE_SEARCH_PROVIDER
        fallback = {"from": "deepseek", "reason": "deepseek_api_key_missing"}
    if provider is None:
        return _error(name, "search_provider_unavailable",
                      f"无可用的搜索 provider（{provider_error}）")
    actual_provider = (provider if provider != FREE_SEARCH_PROVIDER
                       else _free_search_provider(_session_id_of(context)))

    timeout_s = max(1.0, _env_float(ENV_SEARCH_TIMEOUT_S, DEFAULT_SEARCH_TIMEOUT_S))
    try:
        if provider == "deepseek":
            raw_results, failure = _deepseek_search(query, num_results, timeout_s)
        else:
            raw_results, failure = _mcp_search(
                actual_provider, query, search_type, num_results, context, timeout_s)
        if failure is not None:
            return _error(name, failure, "搜索 provider 请求失败")
        content = _build_search_content(actual_provider, query, raw_results or [],
                                        num_results)
        if fallback is not None:
            content["fallback"] = fallback
        return {"ok": True, "name": name, "content": content}
    except TimeoutError:
        return _error(name, "search_timeout", f"搜索请求超过 {timeout_s:.1f}s")
    except Exception as exc:  # noqa: BLE001 - 工具面永不抛
        return _error(name, "search_internal_error", f"{type(exc).__name__}: {exc}")


def _run_webfetch(parsed: dict, context: Any, name: str) -> dict:
    """抓取单个 URL：provider = direct（urllib） | deepseek（官方 fetch）。

    配置 ``.eureka/config/search_and_files.json``（每调用重读）：``fetch.enabled=false``
    → ``tool_disabled``；``fetch.provider`` 作文件层来源；优先级 env > 文件 > 默认。
    """
    cfg = _load_search_and_files_config()
    if not _section_bool(cfg, "fetch", "enabled", True):
        return {"ok": False, "error_code": "tool_disabled", "name": name}

    url = parsed.get("url")
    if not isinstance(url, str) or not url.strip():
        return _error(name, "tool_bad_arguments", "url 必须是非空字符串")
    url = url.strip()

    fmt = parsed.get("format")
    if fmt is None:
        fmt = "markdown"
    if fmt not in ("markdown", "text", "html"):
        return _error(name, "tool_bad_arguments", "format 必须是 markdown|text|html")

    halt = _search_halt(context)
    if halt is not None and halt.is_set():
        return _error(name, "fetch_cancelled", "父会话已取消")

    scheme, netloc = _url_parts(url)
    if scheme not in ("http", "https") or not netloc:
        return _error(name, "fetch_bad_url", "仅允许 http:// 或 https:// 的绝对 URL")

    provider, provider_error = _resolve_fetch_provider(cfg)
    if provider is None:
        return _error(name, "fetch_internal_error",
                      f"无可用的抓取 provider（{provider_error}）")

    timeout_s = max(1.0, _env_float(ENV_FETCH_TIMEOUT_S, DEFAULT_FETCH_TIMEOUT_S))
    max_bytes = max(1, _env_int(ENV_FETCH_MAX_BYTES, DEFAULT_FETCH_MAX_BYTES))
    try:
        if provider == "deepseek":
            status, raw, _content_type = _http_post_json(
                _deepseek_base_url() + "/v1/tools/fetch", {"url": url},
                {"Authorization": f"Bearer {_deepseek_api_key()}",
                 "User-Agent": DEFAULT_USER_AGENT}, timeout_s)
            if not 200 <= status < 300:
                return _error(name, f"fetch_http_{status}", "抓取 provider 请求失败")
            try:
                data = json.loads(raw.decode("utf-8"))
            except Exception:  # noqa: BLE001
                return _error(name, "fetch_internal_error", "抓取 provider 响应不是 JSON")
            if not isinstance(data, dict):
                return _error(name, "fetch_internal_error", "抓取 provider 响应不是 JSON 对象")
            content_text = data.get("content")
            content_text = content_text if isinstance(content_text, str) else ""
            truncated = False
            encoded = content_text.encode("utf-8")
            if len(encoded) > max_bytes:
                content_text = encoded[:max_bytes].decode("utf-8", errors="replace")
                truncated = True
            title = data.get("title")
            title = title.strip() if isinstance(title, str) and title.strip() else None
            return {"ok": True, "name": name, "content": {
                "url": url, "final_url": url, "title": title,
                "content": content_text, "provider": "deepseek",
                "truncated": truncated}}

        direct_headers = {
            "User-Agent": DIRECT_USER_AGENT,
            "Accept": DIRECT_ACCEPT_BY_FORMAT[fmt],
            "Accept-Language": DIRECT_ACCEPT_LANGUAGE,
        }
        status, raw, content_type, final_url = _http_get(
            url, direct_headers, timeout_s, max_bytes)
        if status == 403:
            retry_headers = {**direct_headers, "User-Agent": DIRECT_RETRY_USER_AGENT}
            status, raw, content_type, final_url = _http_get(
                url, retry_headers, timeout_s, max_bytes)
        if not 200 <= status < 300:
            return _error(name, f"fetch_http_{status}", "目标返回非 2xx")
        if len(raw) > max_bytes:
            return _error(name, "fetch_too_large", f"响应超过 {max_bytes} 字节")
        if not _is_textual_content_type(content_type):
            mime = (content_type or "?").split(";")[0].strip()
            return _error(name, "fetch_unsupported_content_type",
                          f"不支持的内容类型：{mime}")
        text = raw.decode("utf-8", errors="replace")
        is_html = "html" in (content_type or "").lower()
        title = _html_title(text) if is_html else None
        if fmt == "html":
            content_text = text
        elif not is_html:
            content_text = text
        elif fmt == "markdown":
            content_text = _html_to_markdown(text)
        else:
            content_text = _html_to_text(text)
        return {"ok": True, "name": name, "content": {
            "url": url, "final_url": final_url, "title": title,
            "content": content_text, "provider": "direct", "truncated": False}}
    except TimeoutError:
        return _error(name, "fetch_timeout", f"抓取请求超过 {timeout_s:.1f}s")
    except _ResponseTooLarge:
        return _error(name, "fetch_too_large", f"响应超过 {max_bytes} 字节")
    except Exception as exc:  # noqa: BLE001 - 工具面永不抛
        return _error(name, "fetch_internal_error", f"{type(exc).__name__}: {exc}")


# ---------------------------------------------------- attach_file（文件上传代理）
# DeepSeek 文件输入：先经桥 ``POST {bridge}/api/files``（multipart 透传，桥注入 key）
# 拿 ``file_id``，再在 user message 用 ``{"type":"file","file_id":...}`` 引用。
ENV_FILES_UPLOAD_TIMEOUT_S = "EUREKA_FILES_UPLOAD_TIMEOUT_S"
DEFAULT_FILES_UPLOAD_TIMEOUT_S = 180.0
ATTACH_FILE_PURPOSES = ("text_recognition", "rich_layout_recognition", "user_data")
_ATTACH_DOC_EXTS = frozenset({".pdf", ".doc", ".docx", ".ppt", ".pptx"})
_ATTACH_IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp",
                                ".tif", ".tiff"})
_ATTACH_DOC_LIMIT = 100 * 1024 * 1024
_ATTACH_IMAGE_LIMIT = 64 * 1024 * 1024
_ATTACH_OTHER_LIMIT = 32 * 1024 * 1024


def _default_file_purpose() -> str:
    """``files.default_purpose``（.eureka/config/search_and_files.json）→ 否则 text_recognition。"""
    cfg = _load_search_and_files_config()
    files = cfg.get("files")
    if isinstance(files, dict):
        value = files.get("default_purpose")
        if isinstance(value, str) and value.strip().lower() in ATTACH_FILE_PURPOSES:
            return value.strip().lower()
    return "text_recognition"


def _attach_file_size_limit(ext: str) -> int:
    if ext in _ATTACH_DOC_EXTS:
        return _ATTACH_DOC_LIMIT
    if ext in _ATTACH_IMAGE_EXTS:
        return _ATTACH_IMAGE_LIMIT
    return _ATTACH_OTHER_LIMIT


def _attach_purpose_mismatch(ext: str, purpose: str) -> bool:
    """PDF/Word/PPT 仅接受 text_recognition / rich_layout_recognition。"""
    if ext in _ATTACH_DOC_EXTS:
        return purpose not in ("text_recognition", "rich_layout_recognition")
    return False


def _attach_file_size(path: Path) -> int:
    """模块级间接引用：测试可替换以注入大文件（验证大小上限）。"""
    return path.stat().st_size


def _ascii_safe_filename(filename: Any) -> str:
    """header 内安全的 ASCII 回退名：引号/CRLF/控制字符/非 ASCII → ``_``。"""
    out: list[str] = []
    for ch in str(filename):
        code = ord(ch)
        if ch in ('"', "\r", "\n") or code < 0x20 or code == 0x7F:
            out.append("_")
        elif code < 0x80:
            out.append(ch)
        else:
            out.append("_")
    return "".join(out) or "_"


def _filename_header_value(filename: Any) -> str:
    """``Content-Disposition`` 的 file 参数：ASCII 回退 + 非 ASCII 时附 RFC5987 ``filename*``。"""
    raw = str(filename)
    value = f'filename="{_ascii_safe_filename(raw)}"'
    if any(ord(ch) >= 0x80 for ch in raw):
        encoded = urllib.parse.quote(raw, safe="")
        value += f"; filename*=UTF-8''{encoded}"
    return value


class _MultipartBoundaryError(Exception):
    """文件内容与 boundary 反复碰撞（重试耗尽）——由工具层映射为 typed error。"""


def _new_multipart_boundary(data: bytes, retries: int = 3) -> str:
    """生成不与文件内容冲突的 boundary；重试 ``retries`` 次仍冲突则抛 typed 异常。"""
    for _ in range(retries):
        boundary = "----eureka" + os.urandom(16).hex()
        if boundary.encode("ascii") not in data:
            return boundary
    raise _MultipartBoundaryError("multipart boundary 与文件内容冲突（重试耗尽）")


def _build_multipart_body(purpose: str, filename: str, data: bytes) -> tuple[bytes, str]:
    """手工 multipart：``purpose`` 字段必须**在 file 之前**；返回 (body, content_type)。"""
    boundary = _new_multipart_boundary(data)
    disposition = _filename_header_value(filename)
    chunks: list[bytes] = [
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="purpose"\r\n\r\n'
        f"{purpose}\r\n".encode("utf-8"),
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; {disposition}\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n".encode("utf-8"),
        data,
        f"\r\n--{boundary}--\r\n".encode("utf-8"),
    ]
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"



def _post_file_multipart(url: str, body: bytes, content_type: str,
                         timeout_s: float) -> tuple[int, bytes]:
    """POST multipart → ``(status, body)``；超时抛 ``TimeoutError``，连接错误上抛。"""
    request = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Content-Type": content_type, "Content-Length": str(len(body))})
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:
            status = int(getattr(response, "status", 0) or 200)
            return status, response.read()
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read() or b""
        except Exception:  # noqa: BLE001
            raw = b""
        return int(getattr(exc, "code", 0) or 0), raw
    except (TimeoutError, socket.timeout) as exc:
        _raise_timeout(exc)
    except urllib.error.URLError as exc:
        if isinstance(getattr(exc, "reason", None), (TimeoutError, socket.timeout)):
            _raise_timeout(exc.reason)
        raise
    raise TimeoutError("unreachable")


def _register_pending_attachment(context: Any, attachment: dict) -> bool:
    """把附件登记到当前 session 的 ``pending_attachments``（sess.lock 保护）。"""
    if not isinstance(context, dict):
        return False
    session = context.get("session")
    if session is None:
        return False
    pending = getattr(session, "pending_attachments", None)
    if not isinstance(pending, list):
        return False
    lock = getattr(session, "lock", None)
    if lock is not None:
        with lock:
            pending.append(dict(attachment))
    else:
        pending.append(dict(attachment))
    return True


def _session_halted(context: Any) -> bool:
    if not isinstance(context, dict):
        return False
    session = context.get("session")
    halt = getattr(session, "halt", None)
    return bool(halt is not None and halt.is_set())


def _run_attach_file(parsed: dict, context: Any, name: str) -> dict:
    agent = _agent_of(context)
    if agent is None:
        return _error(name, "attach_file_not_allowed", "缺少可判定的 agent 上下文")
    if _session_halted(context):
        return _error(name, "attach_file_cancelled", "turn 已取消")
    resolved, err = _resolve_in_root(parsed.get("path"))
    if err is not None:
        return _error(name, "attach_file_not_allowed", "路径非法或越出仓库根")
    assert resolved is not None
    root = _repo_root_path()
    rel = _relative_posix(resolved, root)
    if not rel or not _read_allowed(agent, rel):
        return _error(name, "attach_file_not_allowed", f"agent={agent} 无权读取 {rel or '?'}")
    if not resolved.is_file():
        return _error(name, "attach_file_not_found", rel)
    ext = resolved.suffix.lower()
    limit = _attach_file_size_limit(ext)
    try:
        size = int(_attach_file_size(resolved))
    except OSError as exc:
        return _error(name, "attach_file_not_found", f"{type(exc).__name__}: {exc}")
    if size > limit:
        return _error(name, "attach_file_too_large", f"{size} > {limit}")

    raw_purpose = parsed.get("purpose")
    if raw_purpose is None:
        purpose = _default_file_purpose()
    elif isinstance(raw_purpose, str) and raw_purpose.strip().lower() in ATTACH_FILE_PURPOSES:
        purpose = raw_purpose.strip().lower()
    else:
        return _error(name, "attach_file_purpose_mismatch",
                      f"非法 purpose：{raw_purpose!r}")
    if _attach_purpose_mismatch(ext, purpose):
        return _error(name, "attach_file_purpose_mismatch",
                      f"{ext or '?'} 不接受 purpose={purpose}（仅 text_recognition/"
                      f"rich_layout_recognition）")

    try:
        data = resolved.read_bytes()
    except OSError as exc:
        return _error(name, "attach_file_failed", f"读取文件失败：{type(exc).__name__}: {exc}")
    filename = resolved.name
    try:
        body, content_type = _build_multipart_body(purpose, filename, data)
    except _MultipartBoundaryError as exc:
        return _error(name, "attach_file_internal_error", str(exc))
    base_url, base_source = _resolve_governance_bridge_base_with_source()
    url = base_url + "/api/files"
    timeout_s = _env_float(ENV_FILES_UPLOAD_TIMEOUT_S, DEFAULT_FILES_UPLOAD_TIMEOUT_S)
    try:
        status, raw = _post_file_multipart(url, body, content_type, timeout_s)
    except TimeoutError:
        return _error(name, "attach_file_timeout", f"上传超过 {timeout_s:.1f}s")
    except Exception as exc:  # noqa: BLE001 - 桥不可达 / 连接错误
        return _error(name, "attach_file_bridge_unavailable",
                      f"{type(exc).__name__}: {exc}")
    if status == 503:
        detail = ""
        try:
            err_payload = json.loads(raw.decode("utf-8"))
            err_obj = err_payload.get("error") if isinstance(err_payload, dict) else None
            msg = err_obj.get("message") if isinstance(err_obj, dict) else None
            if isinstance(msg, str) and msg.strip():
                detail = msg.strip()[:400]
        except Exception:  # noqa: BLE001 - 非 JSON / 缺字段 → 保留原兜底文案
            detail = ""
        suffix = f"：{detail}" if detail else ""
        return _error(name, "attach_file_bridge_unavailable",
                      f"桥返回 503（files_provider_unavailable）{suffix}")
    if status == 404:
        # 上游桥无 /api/files（多为回落到共享旧构桥）：给出可诊断的 base 与 status。
        return _error(name, "attach_file_bridge_unavailable",
                      f"bridge_missing_files_api base={base_url} status=404 "
                      f"source={base_source}")
    if not 200 <= status < 300:
        return _error(name, "attach_file_failed", f"桥返回 HTTP {status}")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except Exception:  # noqa: BLE001
        return _error(name, "attach_file_bad_response", "响应不是 JSON")
    if not isinstance(payload, dict):
        return _error(name, "attach_file_bad_response", "响应不是 JSON 对象")
    file_id = payload.get("id")
    if not isinstance(file_id, str) or not file_id.startswith("file-api-"):
        return _error(name, "attach_file_bad_response", "响应缺少合法 file id")
    if _session_halted(context):
        return _error(name, "attach_file_cancelled", "上传完成但 turn 已取消")
    resp_filename = payload.get("filename")
    resp_filename = resp_filename if isinstance(resp_filename, str) else filename
    resp_bytes = payload.get("bytes")
    if isinstance(resp_bytes, bool) or not isinstance(resp_bytes, int) or resp_bytes < 0:
        resp_bytes = size
    resp_purpose = payload.get("purpose")
    resp_purpose = resp_purpose if isinstance(resp_purpose, str) else purpose
    attachment = {"file_id": file_id, "filename": resp_filename,
                  "purpose": resp_purpose, "bytes": resp_bytes, "mime_type": None}
    if not _register_pending_attachment(context, attachment):
        return _error(name, "attach_file_internal_error",
                      "缺少执行会话上下文，无法登记附件")
    return {"ok": True, "name": name, "content": {
        "file_id": file_id, "filename": resp_filename, "purpose": resp_purpose,
        "bytes": resp_bytes, "attached": True}}


def _effective_allowed_tool_names(context: Any) -> set | None:
    """从执行上下文取本轮允许工具集（dispatch 二次校验）；不可判定 → None（不拦）。"""
    if not isinstance(context, dict):
        return None
    service = context.get("service")
    session = context.get("session")
    if service is None or session is None:
        return None
    method = getattr(service, "effective_tool_names", None)
    if not callable(method):
        return None
    try:
        return set(method(session))
    except Exception:  # noqa: BLE001 - 校验不可判定时退回白名单层（不误杀）
        return None


def _mcp_hub_base_url() -> str:
    url = os.environ.get("EUREKA_MCP_HUB_URL")
    return url.strip().rstrip("/") if isinstance(url, str) and url.strip() else ""


def _mcp_status_report() -> dict:
    """MCP 状态摘要（``mcp_status`` 工具与 diagnostics 共用形状）。

    - MCP 禁用 / hub 不可用 → ``{"enabled": False}``（不抛）。
    - 其它异常 → 由调用方转 typed error。
    """
    raw = (os.environ.get("EUREKA_MCP_DISABLE") or "").strip().lower()
    if raw in ("1", "true", "yes", "on"):
        return {"enabled": False}
    hub_url = _mcp_hub_base_url()
    if not hub_url:
        return {"enabled": False}
    request = urllib.request.Request(hub_url + "/diagnostics", method="GET")
    with urllib.request.urlopen(request, timeout=5.0) as response:
        diagnostic = json.loads(response.read().decode("utf-8") or "{}")
    if not isinstance(diagnostic, dict):
        raise ValueError("hub /diagnostics 返回非法响应")
    servers = []
    for item in diagnostic.get("servers") or []:
        if not isinstance(item, dict):
            continue
        servers.append({
            "id": item.get("id"),
            "state": item.get("state"),
            "tools": item.get("tools"),
            "last_error": item.get("last_error"),
        })
    mcp_tools = diagnostic.get("mcp_tools") or []
    return {
        "enabled": bool(diagnostic.get("enabled", True)),
        "config_path": diagnostic.get("config_path"),
        "repo_root": diagnostic.get("repo_root"),
        "servers": servers,
        "mcp_tool_count": len(mcp_tools) if isinstance(mcp_tools, list) else 0,
        "builtin_tool_count": len(ALLOWED_TOOL_NAMES),
    }


def _run_mcp_status(parsed: dict, context: Any = None, name: str = "mcp_status") -> dict:
    """``mcp_status`` 工具：只读 MCP 状态；永不抛，异常转 typed error。"""
    try:
        report = _mcp_status_report()
    except Exception as exc:  # noqa: BLE001 - 工具面永不抛
        return {"ok": False, "error_code": "mcp_status_error", "name": name,
                "content": {"detail": f"{type(exc).__name__}: {exc}"}}
    return {"ok": True, "name": name, "content": report}


def _task_frame_terminal_resumable(frame: Any) -> bool | None:
    """从 child 状态帧派生 ``terminal_resumable``（仅 lifecycle=interrupted 有意义）。

    - interrupted → 显式键 ``terminal_resumable`` 在场即**保真**（含显式 null=legacy 未回填，
      不得回落 ``resumable`` 压成 false）；仅当显式键缺失才兼容回落 ``resumable`` 旧别名；
    - 其余（completed/failed/starting/running/未知）→ None。
    """
    if not isinstance(frame, dict):
        return None
    if frame.get("lifecycle") != "interrupted":
        return None
    if "terminal_resumable" in frame:
        raw = frame.get("terminal_resumable")
    else:
        raw = frame.get("resumable")
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, int):
        return bool(raw)
    return None


def _task_frame_resumable(frame: Any) -> bool | None:
    """``task_status.resumable`` 的真实信号（取代硬编码 True）。

    - interrupted → 真实 ``terminal_resumable``（用户 stop=false 即不可续；null=不可判定）；
    - 非 interrupted（completed/failed 终态 / 运行中）→ True：task 契约允以 ``task_id``
      续开新 run（与工具描述一致），保持既有语义。
    """
    if isinstance(frame, dict) and frame.get("lifecycle") == "interrupted":
        return _task_frame_terminal_resumable(frame)
    return True


def _task_resumable_from_axes(lifecycle: Any, terminal_resumable: Any) -> bool | None:
    """canonical envelope 四轴/三态 → ``task_status.resumable``（非 interrupted 仍可 task_id 续开）。"""
    if lifecycle == "interrupted":
        if isinstance(terminal_resumable, bool):
            return terminal_resumable
        return None
    return True


def _run_task_status(parsed: dict, context: Any = None, name: str = "task_status") -> dict:
    """``task_status`` 工具：只读查询某 child 的状态；永不抛，异常转 typed error。

    - ``task_id`` 非空校验 → ``task_bad_arguments``；
    - 归属校验（``parentID`` / ``metadata.parent_session_id`` == 当前父会话）→
      否则 ``task_status_forbidden``（typed，不泄漏目标内容）；
    - ``service.state`` 异常 → ``task_status_not_found``；
    - 其余异常 → ``task_status_error``。
    """
    task_id = parsed.get("task_id") if isinstance(parsed, dict) else None
    if not isinstance(task_id, str) or not task_id.strip():
        return _error(name, "task_bad_arguments",
                      "task_id 必须是非空字符串（上次 task 返回的 child_session_id）")
    service, parent = _context_parts(context)
    if service is None or parent is None:
        return _error(name, "tool_context_missing",
                      "task_status 需要执行上下文 {service, session}")
    parent_sid = getattr(parent, "session_id", "") or ""
    try:
        frame = service.state(task_id)
    except Exception as exc:  # noqa: BLE001 - 不存在 / 读面失败 → typed（不静默）
        return _error(name, "task_status_not_found",
                      f"task_id 对应 child 不可用: {type(exc).__name__}: {exc}")
    if not isinstance(frame, dict):
        return _error(name, "task_status_not_found", "task_id 对应 child 不可用（无状态帧）")
    metadata = frame.get("metadata")
    owner = frame.get("parentID") or (
        (metadata or {}).get("parent_session_id") if isinstance(metadata, dict) else None)
    if owner != parent_sid:
        # typed，不泄漏目标内容（不返回 state/消息等）。
        return {"ok": False, "error_code": "task_status_forbidden", "name": name}
    try:
        progress = _child_progress(service, task_id, frame)
    except Exception:  # noqa: BLE001 - 进度读取失败 → 降级清晰默认，不抛
        progress = {"message_count": 0, "assistant_text_parts": 0,
                    "has_final_text": False, "last_seq": None, "elapsed_ms": None}
    # K2：消费 module17 StateEnvelope（公开入口 + KernelClientPort 注入）输出 canonical 四轴。
    # 仅当帧带 canonical 显式键（lifecycle + terminal_resumable）才走 envelope；缺键的
    # legacy/合成帧回退原帧派生（保留 resumable 旧别名兼容且 null 保真）。
    envelope = (_module17_state_envelope(service, task_id, frame)
                if _frame_has_canonical_axes_keys(frame) else None)
    if isinstance(envelope, dict):
        lifecycle = envelope.get("lifecycle")
        liveness = envelope.get("liveness")
        suspend_kind = envelope.get("suspend_kind")
        transport = envelope.get("transport")
        terminal_resumable = envelope.get("terminal_resumable")
        if not isinstance(terminal_resumable, bool):
            terminal_resumable = None
        resumable = _task_resumable_from_axes(lifecycle, terminal_resumable)
    else:
        # legacy / 合成帧缺 canonical 轴：回退原帧派生（null 保真修复同样生效）。
        lifecycle = frame.get("lifecycle")
        liveness = frame.get("liveness")
        suspend_kind = frame.get("suspend_kind")
        transport = frame.get("transport")
        terminal_resumable = _task_frame_terminal_resumable(frame)
        resumable = _task_frame_resumable(frame)
    content = {
        "task_id": task_id,
        "state": frame.get("state"),
        "terminal_reason": frame.get("terminal_reason"),
        "terminal_error_code": frame.get("terminal_error_code"),
        # 模块17 K2：canonical 四轴 + 三态（经 StateEnvelope；add-only transport）。
        "lifecycle": lifecycle,
        "liveness": liveness,
        "suspend_kind": suspend_kind,
        "transport": transport,
        "terminal_resumable": terminal_resumable,
        "message_count": progress.get("message_count", 0),
        "assistant_text_parts": progress.get("assistant_text_parts", 0),
        "has_final_text": progress.get("has_final_text", False),
        "last_seq": progress.get("last_seq"),
        "elapsed_ms": progress.get("elapsed_ms"),
        "resumable": resumable,
        "hint": ("Use task(task_id=<task_id>, prompt=...) to resume this child; a terminal "
                 "child opens a NEW run on the SAME child and preserves prior "
                 "messages/tool outputs."),
    }
    return {"ok": True, "name": name, "content": content}


def _run_mcp_tool(name: str, arguments: Any, context: Any = None) -> dict:
    """``dispatch_tool`` 的 MCP 分支：经 hub ``/call`` 调用命名空间工具。

    结果映射（spec §4.2）：成功 → ``{ok, name, content, mcp}``；工具 isError →
    ``mcp_tool_error``；超时 → ``mcp_timeout``；hub 不可用/未连接 → ``mcp_not_connected``；
    未知 mcp 名 → ``mcp_unknown_tool``（可诊断）。
    """
    parsed, error = _parse_arguments(arguments)
    if error is not None:
        return {"ok": False, "error_code": error, "name": name}
    hub_url = _mcp_hub_base_url()
    if not hub_url:
        return _error(name, "mcp_not_connected", "MCP hub 不可用（EUREKA_MCP_HUB_URL 未设置）")
    # Wave B：allowedAgents dispatch 二次过滤（hub 侧按 agent 判定；缺省 [] = 全允许）。
    payload = json.dumps({"name": name, "arguments": parsed or {},
                          "agent": _agent_of(context)},
                         ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        hub_url + "/call", data=payload, method="POST",
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=130.0) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        code = "mcp_not_connected" if exc.code == 503 else "mcp_tool_error"
        detail = ""
        try:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
        except Exception:  # noqa: BLE001
            pass
        return _error(name, code, detail or f"hub HTTP {exc.code}")
    except (socket.timeout, TimeoutError):
        return _error(name, "mcp_timeout", "等待 MCP hub 调用超时")
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, (socket.timeout, TimeoutError)):
            return _error(name, "mcp_timeout", "等待 MCP hub 调用超时")
        return _error(name, "mcp_not_connected", f"MCP hub 不可达: {reason}")
    except Exception as exc:  # noqa: BLE001 - 工具面永不抛
        return _error(name, "mcp_not_connected", f"{type(exc).__name__}: {exc}")
    try:
        result = json.loads(body.decode("utf-8") or "{}")
    except Exception:  # noqa: BLE001
        return _error(name, "mcp_tool_error", "MCP hub 返回非 JSON 响应")
    if not isinstance(result, dict):
        return _error(name, "mcp_tool_error", "MCP hub 返回非法响应")
    if result.get("ok"):
        return {"ok": True, "name": name,
                "content": result.get("content"),
                "attachments": result.get("attachments"),
                "mcp": result.get("mcp")}
    mapped: dict = {"ok": False,
                    "error_code": result.get("error_code") or "mcp_tool_error",
                    "name": name}
    if result.get("content") is not None:
        mapped["content"] = result["content"]
    elif result.get("error_detail") is not None:
        mapped["content"] = {"detail": str(result.get("error_detail"))[:300]}
    if result.get("attachments") is not None:
        mapped["attachments"] = result.get("attachments")
    if result.get("mcp") is not None:
        mapped["mcp"] = result.get("mcp")
    return mapped


def dispatch_tool(name: str, arguments: Any, context: Any = None) -> dict:
    """执行白名单工具；返回 ``{ok, content|error_code, name}``（永不抛）。

    ``context`` 为可选执行上下文：``{"service": ExecutionService, "session": SessionState}``。
    仅 ``task`` / ``bash`` 需要；缺上下文时显式 ``tool_context_missing``（不得假成功）。

    f45 P8：白名单之后再做**运行时工具子集二次校验**（``effective_tool_names``），
    伪造 / 未允许的 ``tool_call`` 返回 typed ``tool_not_allowed`` + 可行动理由。
    """
    if isinstance(name, str) and name.startswith("mcp__"):
        return _run_mcp_tool(name, arguments, context)
    names = set(ALLOWED_TOOL_NAMES)
    if _f701_test_enabled():
        names.add(_F701_TOOL_NAME)
    if not isinstance(name, str) or name not in names:
        return _error(name, "tool_not_allowed",
                      f"未知工具 {name!r}；允许工具 ⊂ {sorted(names)}")
    allowed = _effective_allowed_tool_names(context)
    if allowed is not None and name not in allowed:
        # f701_echo 是测试专用工具：不在服务端工具子集时，测试开关下仍放行。
        if not (name == _F701_TOOL_NAME and _f701_test_enabled()):
            return _error(
                name, "tool_not_allowed",
                f"当前 agent 本轮工具子集不含 {name!r}（allowed={sorted(allowed)}）；"
                f"请改用被允许的工具，或经治理调整该 agent 的 allowed_tools。")
    parsed, error = _parse_arguments(arguments)
    if error is not None:
        return {"ok": False, "error_code": error, "name": name}
    assert parsed is not None
    if name == "mcp_status":
        try:
            return _run_mcp_status(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "mcp_status_error", f"{type(exc).__name__}: {exc}")
    if name == "f701_echo":
        try:
            return _run_echo(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "tool_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "bash":
        try:
            return _run_bash(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "bash_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "task":
        try:
            return _run_task(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "task_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "task_status":
        try:
            return _run_task_status(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "task_status_error", f"{type(exc).__name__}: {exc}")
    if name == "read":
        try:
            return _run_read(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "read_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "write":
        try:
            return _run_write(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "write_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "edit":
        try:
            return _run_edit(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "edit_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "patch":
        try:
            return _run_patch(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "patch_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "question":
        try:
            return _run_question(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "question_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "governance_submit":
        try:
            return _run_governance_submit(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "governance_submit_internal_error",
                          f"{type(exc).__name__}: {exc}")
    if name == "skill":
        try:
            return _run_skill(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "skill_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "grep":
        try:
            return _run_grep(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "grep_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "glob":
        try:
            return _run_glob(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "glob_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "list":
        try:
            return _run_list(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "list_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "websearch":
        try:
            return _run_websearch(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "search_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "webfetch":
        try:
            return _run_webfetch(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "fetch_internal_error", f"{type(exc).__name__}: {exc}")
    if name == "attach_file":
        try:
            return _run_attach_file(parsed, context, name)
        except Exception as exc:  # noqa: BLE001 - 工具面永不抛
            return _error(name, "attach_file_internal_error",
                          f"{type(exc).__name__}: {exc}")
    return {"ok": False, "error_code": "tool_not_allowed", "name": name}
