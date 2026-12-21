# -*- coding: utf-8 -*-
"""f28 C1 · WP0 能力矩阵穷尽性**真机判**（机器可复算）。

判据来源
    `.trae/specs/f28-capability-fusion/spec.md §三 f28-C1`
    `test_reports/f28/closeout_package.md §二 C1`（rev.2）
    `test_reports/f28/w1/clean_20261103/README.md §四` / `clean2_20261103/README.md §四`

三向核对（真读源码，不用 mock、不读快照）
    1. 核侧 in-scope 能力项 ↔ 矩阵行
       - 矩阵每行的核路由必须真实存在于 `session.ts`（解析 `SessionPaths` + `HttpApiEndpoint`）；
       - `session.ts` 的全部会话路由必须被判为 in-scope 或显式 out-of-scope（无「多余」未分类项）。
    2. 矩阵 capability id ↔ `模块3.capability_keys.CAPABILITIES` ↔
       `模块0.u0_session_capability_bridge.CAPABILITY_ROUTES`（集合相等）。
    3. cherry 菜单 / 会话栏项 ↔ 矩阵（逐 key 分类为 in 或 out；eureka 锚点集合必须落在矩阵内）。

红先证（两跑制的 RED 侧）
    `F28_WP0_RED=extra`   → 注入一个多余能力 id（期望 AssertionError）
    `F28_WP0_RED=missing` → 删掉一个矩阵能力 id（期望 AssertionError）
    默认（未设）= GREEN，正向断言全过并写 `matrix_exhaustive.json`。
    判据不是恒真：上述注入必然打挂第 2 组集合相等的断言。
"""

from __future__ import annotations

import json
import os
import re
import sys
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

SESSION_TS = os.path.join(
    ROOT,
    "opencode",
    "packages",
    "opencode",
    "src",
    "server",
    "routes",
    "instance",
    "httpapi",
    "groups",
    "session.ts",
)
MENUBAR_TSX = os.path.join(
    ROOT,
    "cherry-studio-v1.9",
    "src",
    "renderer",
    "src",
    "pages",
    "home",
    "Messages",
    "MessageMenubar.tsx",
)
TOPICS_TSX = os.path.join(
    ROOT,
    "cherry-studio-v1.9",
    "src",
    "renderer",
    "src",
    "pages",
    "home",
    "Tabs",
    "components",
    "Topics.tsx",
)
SESSION_ITEM_TSX = os.path.join(
    ROOT,
    "cherry-studio-v1.9",
    "src",
    "renderer",
    "src",
    "pages",
    "agents",
    "components",
    "SessionItem.tsx",
)
MENUBAR_REGISTRY = os.path.join(
    ROOT,
    "cherry-studio-v1.9",
    "src",
    "renderer",
    "src",
    "config",
    "registry",
    "messageMenubar.ts",
)
U0_HTTP_BRIDGE = os.path.join(
    ROOT, "modules", "模块0_核适配层", "u0_http_bridge.py"
)
OUT_JSON = os.path.join(HERE, "matrix_exhaustive.json")
MATRIX_MD = os.path.join(HERE, "capability_matrix_frozen.md")

# ---------------------------------------------------------------------------
# 冻结矩阵（C1 设计面；capability_matrix_frozen.md 是其人读投影）
# kernel = (method, 核形状 path)；None = 纯本地能力（无核路由）
# ---------------------------------------------------------------------------
MATRIX = (
    {
        "id": "revert",
        "scope": "in",
        "kernel": ("POST", "/session/:sessionID/revert"),
        "handler": True,
        "idempotency": "cap.revert:{sid}:{messageID}[:{partID}]",
        "mechanism": "modules/模块3_控制面闸门/capability_keys.py:23-36,83-110",
        "bridge": "modules/模块0_核适配层/u0_http_bridge.py:2829,3376-3384",
        "renderer": "MessageMenubar.tsx:336-340 / useMessageOperations.ts:646-652 / Topics.tsx:680-684",
    },
    {
        "id": "unrevert",
        "scope": "in",
        "kernel": ("POST", "/session/:sessionID/unrevert"),
        "handler": True,
        "idempotency": "cap.unrevert:{sid}",
        "mechanism": "modules/模块3_控制面闸门/capability_keys.py:23-36,83-110",
        "bridge": "modules/模块0_核适配层/u0_http_bridge.py:2830,3386-3388",
        "renderer": "useMessageOperations.ts:654-657（钩子）；UI 触发点未实现（设计=回滚态「恢复」）",
    },
    {
        "id": "compact",
        "scope": "in",
        "kernel": ("POST", "/session/:sessionID/summarize"),
        "handler": True,
        "idempotency": "cap.compact:{sid}:content-<nonCompactionCount>-<sha1(messageIdSequence)[:16]>",
        "mechanism": "modules/模块3_控制面闸门/capability_keys.py:23-36,83-110（f26 self_compaction_gate 对齐）",
        "bridge": "modules/模块0_核适配层/u0_http_bridge.py:2831,3390-3418",
        "renderer": "MessageMenubar.tsx:342-352 / useMessageOperations.ts:659",
    },
    {
        "id": "fork",
        "scope": "in",
        "kernel": ("POST", "/session/:sessionID/fork"),
        "handler": True,
        "idempotency": "cap.fork:{sid}:{messageID}:{requestID} | cap.fork:{sid}:session:{requestID}",
        "mechanism": "modules/模块3_控制面闸门/capability_keys.py:23-39,97-110",
        "bridge": "modules/模块0_核适配层/u0_http_bridge.py:2832,3420-3441 + u0_capability_ledger.py:114-140",
        "renderer": "MessageMenubar.tsx:353-359 / useMessageOperations.ts:660-668 / Topics.tsx:680-684",
    },
    {
        "id": "title.update",
        "scope": "in",
        "kernel": ("PATCH", "/session/:sessionID"),
        "handler": True,
        "idempotency": "cap.title.update:{sid}:{normalizedTitle}",
        "mechanism": "modules/模块3_控制面闸门/capability_keys.py:23-36,83-110",
        "bridge": "modules/模块0_核适配层/u0_http_bridge.py:2833,3443-3448",
        "renderer": "Topics.tsx:290-309（命名链 f29 主导，f28 只接线）",
    },
    {
        "id": "session.delete",
        "scope": "in",
        "kernel": ("DELETE", "/session/:sessionID"),
        "handler": True,
        "idempotency": "cap.session.delete:{sid}",
        "mechanism": "modules/模块3_控制面闸门/capability_keys.py:23-36,83-110",
        "bridge": "modules/模块0_核适配层/u0_http_bridge.py:2834,3450-3452",
        "renderer": "Topics.tsx:507-516（删除话题，危险项置底）",
    },
    {
        "id": "message.delete",
        "scope": "in",
        "kernel": ("DELETE", "/session/:sessionID/message/:messageID"),
        "handler": True,
        "idempotency": "cap.message.delete:{sid}:{messageID}",
        "mechanism": "modules/模块3_控制面闸门/capability_keys.py:23-36,83-110",
        "bridge": "modules/模块0_核适配层/u0_http_bridge.py:2836-2839,3454-3458",
        "renderer": "MessageMenubar.tsx:1020-1035（delete 按钮；registry :14,:27-40）",
    },
    {
        "id": "part.delete",
        "scope": "in",
        "kernel": ("DELETE", "/session/:sessionID/message/:messageID/part/:partID"),
        "handler": True,
        "idempotency": "cap.part.delete:{sid}:{messageID}:{partID}",
        "mechanism": "modules/模块3_控制面闸门/capability_keys.py:23-36,83-110",
        "bridge": "modules/模块0_核适配层/u0_http_bridge.py:2840-2844,3460-3467",
        "renderer": "MessageMenubar.tsx:3（DeleteIcon）/ :367-373 编辑路径（f28 不自造入口）",
    },
    {
        "id": "part.update",
        "scope": "in",
        "kernel": ("PATCH", "/session/:sessionID/message/:messageID/part/:partID"),
        "handler": True,
        "idempotency": "cap.part.update:{sid}:{messageID}:{partID}:{contentHash}",
        "mechanism": "modules/模块3_控制面闸门/capability_keys.py:23-36,83-110",
        "bridge": "modules/模块0_核适配层/u0_http_bridge.py:2845-2849,3469-3480",
        "renderer": "MessageMenubar.tsx:367-373 / :795（user-edit）",
    },
    {
        "id": "regenerate",
        "scope": "in",
        "kernel": ("POST", "/session/:sessionID/prompt_async"),
        "handler": False,
        "reuse": "prompt_async",
        "idempotency": "cap.regenerate:{sid}:{messageID}:{requestID}",
        "mechanism": "modules/模块3_控制面闸门/capability_keys.py:23-39",
        "bridge": "u0_session_capability_bridge.py:119-125（reuse=prompt；无独立 handler）",
        "renderer": "MessageMenubar.tsx:753,816（原生重生成按钮；f28 不新增）",
    },
    {
        "id": "branch",
        "scope": "in",
        "kernel": ("POST", "/session/:sessionID/fork"),
        "handler": False,
        "reuse": "fork",
        "idempotency": "cap.branch:{sid}:{messageID}:{requestID}（禁止与 fork 共用同一键）",
        "mechanism": "modules/模块3_控制面闸门/capability_keys.py:23-39",
        "bridge": "u0_session_capability_bridge.py:126-132（reuse=fork；渲染层未接桥）",
        "renderer": "MessageMenubar.tsx:375-380（new-branch，cherry 原生）",
    },
    {
        "id": "export",
        "scope": "in",
        "kernel": None,
        "handler": False,
        "idempotency": "无（本地能力；本地幂等）",
        "mechanism": "无（纯呈现/文件，不进机制层）",
        "bridge": "u0_session_capability_bridge.py:133-139（path=None，禁止构造桥请求）",
        "renderer": "MessageMenubar.tsx:411-419 / Topics.tsx:420-",
    },
)

#: 已登记的**模块0 路由字面漂移**（只登记、不改模块0；归 C3 追加批）
#: CAPABILITY_ROUTES 里 regenerate 的 path 是「复用哨兵」，不是真实核路由；
#: 实际复用通道 = U0 `send_prompt` → 核 `POST /session/:sid/prompt_async`。
DOCUMENTED_ROUTE_DRIFT = {
    "regenerate": {
        "declared_path": "/session/{session_id}/prompt",
        "actual_kernel_route": "POST /session/:sessionID/prompt_async",
        "reason": "reuse 哨兵；生产无 regenerate handler，build_request 不会为该能力产出请求",
    }
}

#: 核会话路由的显式 out-of-scope 分类（原因必须落地，防「多余」误判）
KERNEL_OUT_SCOPE = {
    "GET /session": "会话列表（读投影，非备忘点 17 能力项）",
    "GET /session/status": "会话状态（读投影）",
    "GET /session/:sessionID": "会话详情（读投影/探活）",
    "GET /session/:sessionID/children": "子会话列表（读投影）",
    "GET /session/:sessionID/todo": "Todo 列表（读投影）",
    "GET /session/:sessionID/diff": "文件 diff（读投影）",
    "GET /session/:sessionID/message": "消息列表（读投影）",
    "GET /session/:sessionID/message/:messageID": "单条消息（读投影）",
    "POST /session": "新建会话（不在备忘点 17 能力集）",
    "POST /session/:sessionID/abort": "中止（eureka 另有 interrupt 通道）",
    "POST /session/:sessionID/terminate": "终止（eureka 另有终止/守卫链）",
    "POST /session/:sessionID/init": "初始化 AGENTS.md（不在备忘点 17）",
    "POST /session/:sessionID/share": "分享（不在备忘点 17）",
    "DELETE /session/:sessionID/share": "取消分享（不在备忘点 17）",
    "POST /session/:sessionID/message": "同步 prompt 端点（SessionPaths.prompt）；f28 regenerate 实际复用 U0 send_prompt→prompt_async",
    "POST /session/:sessionID/command": "命令（不在备忘点 17）",
    "POST /session/:sessionID/shell": "shell（不在备忘点 17）",
    "POST /session/:sessionID/permissions/:permissionID": "权限应答（治理通道，非能力融汇项）",
}

# ---------------------------------------------------------------------------
# cherry 菜单 / 会话栏逐 key 分类（in → 矩阵 capability id；out → 原因）
# ---------------------------------------------------------------------------
CHATBOX_BUTTON_MAP = {
    "user-regenerate": "regenerate",
    "assistant-regenerate": "regenerate",
    "user-edit": "part.update",
    "delete": "message.delete",
    "copy": "out:cherry-native:copy",
    "assistant-mention-model": "out:cherry-native:mention-model",
    "translate": "out:cherry-native:translate",
    "useful": "out:cherry-native:useful-feedback",
    "notes": "out:cherry-native:save-to-notes",
    "trace": "out:observability:trace",
    "inspect-data": "out:dev-only:inspect-data",
    "more-menu": "out:container:more-menu",
}

CHATBOX_DROPDOWN_MAP = {
    "edit": "part.update",
    "new-branch": "branch",
    "multi-select": "out:cherry-native:multiselect",
    "save": "out:cherry-native:save",
    "file": "out:cherry-native:save-file",
    "knowledge": "out:cherry-native:save-knowledge",
    "export": "export",
    "copy_message_plain_text": "export",
    "img": "export",
    "image": "export",
    "markdown": "export",
    "markdown_reason": "export",
    "word": "export",
    "notion": "export",
    "yuque": "export",
    "obsidian": "export",
    "joplin": "export",
    "siyuan": "export",
    "translate-copy": "out:cherry-native:translate-copy",
    "translate-close": "out:cherry-native:translate-close",
    "eureka-divider": "out:ui:divider",
    "eureka-revert": "revert",
    "eureka-compact": "compact",
    "eureka-fork": "fork",
}

TOPICS_KEY_MAP = {
    "auto-rename": "out:naming-chain:f29(auto-rename)",
    "rename": "title.update",
    "topic-prompt": "out:cherry-native:topic-prompt-edit",
    "pin": "out:cherry-native:topic-pin",
    "notes": "out:cherry-native:save-to-notes",
    "clear-messages": "out:cherry-native:topic-clear",
    "topic-position": "out:ui:topic-position",
    "left": "out:ui:topic-position",
    "right": "out:ui:topic-position",
    "copy": "out:cherry-native:copy",
    "img": "out:cherry-native:copy-image",
    "md": "out:cherry-native:copy-markdown",
    "plain_text": "out:cherry-native:copy-plain-text",
    "save": "out:cherry-native:save",
    "knowledge": "out:cherry-native:save-knowledge",
    "export": "export",
    "image": "export",
    "markdown": "export",
    "markdown_reason": "export",
    "word": "export",
    "notion": "export",
    "yuque": "export",
    "obsidian": "export",
    "joplin": "export",
    "siyuan": "export",
    "move": "out:ui:move-topic",
    "delete": "session.delete",
}

#: 设计面渲染落点锚（in-scope 能力必须能在对应面找到，或显式登记「设计未实现」）
DESIGN_RENDERER_ANCHOR = {
    "revert": ("chatbox", ("eureka-revert",)),
    "unrevert": ("sessionbar", ()),  # 设计=回滚态「恢复」，UI 触发点未实现（C5 追加批）
    "compact": ("chatbox", ("eureka-compact",)),
    "fork": ("chatbox", ("eureka-fork",)),
    "title.update": ("sessionbar", ("rename",)),
    "session.delete": ("sessionbar", ("delete",)),
    "message.delete": ("chatbox", ("delete",)),
    "part.delete": ("chatbox", ("edit",)),
    "part.update": ("chatbox", ("edit", "user-edit")),
    "regenerate": ("chatbox", ("assistant-regenerate", "user-regenerate")),
    "branch": ("chatbox", ("new-branch",)),
    "export": ("chatbox", ("export",)),
}

RED_MODE = (os.environ.get("F28_WP0_RED") or "").strip()

#: spec §三 C5 原文所列 5 项（外部判据文本；不是从矩阵反推）
SPEC_C5_ITEMS = (
    {"label": "编辑话题名", "capability": "title.update", "wiring": "in"},
    {"label": "导出", "capability": "export", "wiring": "in"},
    {"label": "重新生成话题名", "capability": "title.autorename", "wiring": "out(native)"},
    {"label": "固定", "capability": "topic.pin", "wiring": "out(native)"},
    {"label": "清除", "capability": "topic.clear", "wiring": "out(native)"},
)

#: C5 表里允许出现的额外证据项（不在 spec 原文 5 项、也不在 12 能力矩阵）
C5_IN_EXTRA_CAPS = frozenset({"revert.state", "fork.state"})
C5_OUT_EXTRA_CAPS = frozenset(
    {"title.autorename", "topic.pin", "topic.clear", "topic.prompt.edit"}
)
C5_WIRING_VALUES = frozenset({"in", "out(native)"})


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def parse_session_routes(src: str):
    """解析 session.ts 的路由清单（外部真值，不从矩阵反推）。"""
    block_match = re.search(r"export const SessionPaths = \{(.*?)\} as const", src, re.S)
    assert block_match, "session.ts: 未找到 SessionPaths 定义"
    block = block_match.group(1)

    paths = {}
    for line in block.splitlines():
        m = re.match(r"\s{2}(\w+):\s*(.+?)\s*,?\s*$", line)
        if not m:
            continue
        name, raw = m.group(1), m.group(2)
        if raw == "root":
            paths[name] = "/session"
        else:
            tmpl = re.match(r"`\$\{root\}([^`]*)`", raw)
            if not tmpl:
                continue
            paths[name] = "/session" + tmpl.group(1)

    endpoints = re.findall(
        r'HttpApiEndpoint\.(get|post|patch|delete)\(\s*"(\w+)",\s*SessionPaths\.(\w+)',
        src,
    )
    assert endpoints, "session.ts: 未解析到任何 HttpApiEndpoint"

    inventory = {}
    for method, name, key in endpoints:
        assert key in paths, f"session.ts: endpoint {name} 引用了未知 SessionPaths.{key}"
        inventory[f"{method.upper()} {paths[key]}"] = name
    return paths, inventory


def _norm(path: str) -> str:
    return (
        path.replace("{session_id}", ":sessionID")
        .replace("{message_id}", ":messageID")
        .replace("{part_id}", ":partID")
    )


def _key(method: str, path: str) -> str:
    return f"{method.upper()} {_norm(path)}"


def parse_button_ids(src: str):
    m = re.search(r"export type MessageMenubarButtonId =(.*?)\n\n", src, re.S)
    assert m, "messageMenubar.ts: 未找到 MessageMenubarButtonId 联合类型"
    return set(re.findall(r"'([\w-]+)'", m.group(1)))


def parse_static_keys(src: str):
    return set(re.findall(r"key: '([\w-]+)'", src))


def parse_eureka_anchors(src: str):
    return set(re.findall(r'data-eureka-capability="([\w.-]+)"', src))


def _md_section(md: str, heading_prefix: str) -> str:
    idx = md.find(heading_prefix)
    assert idx >= 0, f"冻结矩阵缺少章节：{heading_prefix}"
    rest = md[idx + len(heading_prefix):]
    nxt = re.search(r"\n## ", rest)
    return heading_prefix + (rest[: nxt.start() + 1] if nxt else rest)


def parse_c5_matrix(md: str):
    """从冻结矩阵 §四-2 解析 C5 项集合（唯一真相源；不用脚本内常量）。"""
    sec = _md_section(md, "## 四-2、")
    rows = []
    header_seen = False
    for line in sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not header_seen:
            if "f28_wiring" in cells:
                header_seen = True
            continue
        if not cells or all(set(c) <= set("-: ") for c in cells):
            continue
        if len(cells) < 4:
            continue
        rows.append(
            {
                "item": cells[0],
                "capability": cells[1].strip("` "),
                "cherry": cells[2].strip("` "),
                "wiring": cells[3].strip("` "),
                "note": cells[4] if len(cells) > 4 else "",
            }
        )
    assert rows, "冻结矩阵 §四-2：未解析到任何 C5 行"
    return rows


def parse_compact_key(md: str) -> str:
    """从冻结矩阵 §五 解析 compact 幂等键公式。"""
    sec = _md_section(md, "## 五、")
    for line in sec.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        if cells[0].strip("` ") == "compact":
            formula = cells[1].strip("` ")
            assert formula, "compact 键公式为空"
            return formula
    raise AssertionError("冻结矩阵 §五：未找到 compact 行")



def main() -> int:
    session_src = _read(SESSION_TS)
    _, kernel_inventory = parse_session_routes(session_src)

    # 模块真值（导入而非抄写）
    sys.path.insert(0, ROOT)
    from modules.模块3_控制面闸门 import capability_keys as cap_keys  # noqa: E402
    from modules.模块0_核适配层 import u0_session_capability_bridge as cap_bridge  # noqa: E402

    module_caps = set(cap_keys.CAPABILITIES)
    route_caps = set(cap_bridge.CAPABILITY_ROUTES.keys())

    matrix_rows = [dict(row) for row in MATRIX]
    matrix_ids = {row["id"] for row in matrix_rows}

    # 红先证注入：只改矩阵 id 集合（其余真值不动），必然打挂集合相等断言。
    injection = None
    if RED_MODE == "extra":
        injection = "多余项 phantom.cap"
        matrix_ids.add("phantom.cap")
    elif RED_MODE == "missing":
        injection = "缺失项 revert（从矩阵移除）"
        matrix_ids.discard("revert")

    checks = []

    # ---- 检查 2：三处能力 id 集合相等 -------------------------------------
    ids_equal = matrix_ids == module_caps == route_caps
    checks.append(
        {
            "check": "capability_id_set_equality",
            "passed": ids_equal,
            "matrix_ids": sorted(matrix_ids),
            "capability_keys": sorted(module_caps),
            "capability_routes": sorted(route_caps),
            "injection": injection,
        }
    )
    assert ids_equal, (
        "矩阵 capability id ↔ CAPABILITIES ↔ CAPABILITY_ROUTES 集合不相等："
        f"matrix={sorted(matrix_ids)} "
        f"capability_keys={sorted(module_caps)} "
        f"capability_routes={sorted(route_caps)}"
        + (f"（红先证注入：{injection}）" if injection else "")
    )

    # ---- 检查 1：核侧 in-scope ↔ 矩阵行 -----------------------------------
    matrix_kernel_routes = {}
    for row in matrix_rows:
        if row["kernel"] is None:
            continue
        matrix_kernel_routes.setdefault(_key(*row["kernel"]), []).append(row["id"])
    in_scope = set(matrix_kernel_routes)
    out_scope = set(KERNEL_OUT_SCOPE)

    missing_in_kernel = sorted(in_scope - set(kernel_inventory))
    checks.append(
        {
            "check": "matrix_kernel_routes_exist_in_session_ts",
            "passed": not missing_in_kernel,
            "in_scope_routes": sorted(in_scope),
            "unique_route_count": len(in_scope),
            "capability_route_entries": sum(
                1 for row in matrix_rows if row["kernel"] is not None
            ),
            "missing": missing_in_kernel,
        }
    )
    assert not missing_in_kernel, f"矩阵核路由在 session.ts 不存在：{missing_in_kernel}"

    overlap = in_scope & out_scope
    uncovered = set(kernel_inventory) - in_scope - out_scope
    phantom_out = out_scope - set(kernel_inventory)
    coverage_ok = not overlap and not uncovered and not phantom_out
    checks.append(
        {
            "check": "kernel_route_classification_bidirectional",
            "passed": coverage_ok,
            "session_ts_route_count": len(kernel_inventory),
            "in_scope_count": len(in_scope),
            "out_scope_count": len(out_scope),
            "overlap": sorted(overlap),
            "unclassified": sorted(uncovered),
            "out_scope_phantom": sorted(phantom_out),
        }
    )
    assert coverage_ok, (
        "session.ts 路由分类不闭合："
        f"同时 in/out={sorted(overlap)} 未分类={sorted(uncovered)} "
        f"out 表多余={sorted(phantom_out)}"
    )

    # ---- 检查 2b：CAPABILITY_ROUTES 路由字面 ↔ 矩阵设计路由（含已登记漂移）--
    route_literal = {}
    for cap, route in cap_bridge.CAPABILITY_ROUTES.items():
        declared = None if route["path"] is None else _key(route["method"], route["path"])
        row = next(r for r in matrix_rows if r["id"] == cap)
        expected = None if row["kernel"] is None else _key(*row["kernel"])
        drift = DOCUMENTED_ROUTE_DRIFT.get(cap)
        ok = declared == expected
        if not ok and drift is not None:
            ok = declared == _key(
                *("POST", drift["declared_path"])
            ) and expected == _key(*("POST", drift["actual_kernel_route"].split(" ", 1)[1]))
        route_literal[cap] = {
            "declared": declared,
            "matrix_design": expected,
            "ok": ok,
            "documented_drift": None if drift is None else drift["reason"],
        }
    route_literal_ok = all(v["ok"] for v in route_literal.values())
    checks.append(
        {
            "check": "capability_route_literal_vs_matrix_design",
            "passed": route_literal_ok,
            "detail": route_literal,
        }
    )
    assert route_literal_ok, f"CAPABILITY_ROUTES 路由字面与矩阵设计不一致：{route_literal}"

    # ---- 检查 3：cherry 菜单 / 会话栏 --------------------------------------
    menubar_src = _read(MENUBAR_TSX)
    topics_src = _read(TOPICS_TSX)
    session_item_src = _read(SESSION_ITEM_TSX)
    registry_src = _read(MENUBAR_REGISTRY)

    buttons = parse_button_ids(registry_src)
    dropdown = parse_static_keys(menubar_src)
    topics_keys = parse_static_keys(topics_src)
    eureka_anchors = parse_eureka_anchors(menubar_src)

    unknown_buttons = sorted(buttons - set(CHATBOX_BUTTON_MAP))
    unknown_dropdown = sorted(dropdown - set(CHATBOX_DROPDOWN_MAP))
    unknown_topics = sorted(topics_keys - set(TOPICS_KEY_MAP))

    def _resolve(mapping, keys):
        resolved = {}
        for key in keys:
            value = mapping.get(key)
            if value is None:
                continue
            if value.startswith("out:"):
                resolved[key] = {"scope": "out", "reason": value[4:]}
            else:
                resolved[key] = {"scope": "in", "capability": value}
        return resolved

    chatbox = _resolve(CHATBOX_BUTTON_MAP, buttons)
    chatbox.update(_resolve(CHATBOX_DROPDOWN_MAP, dropdown))
    sessionbar = _resolve(TOPICS_KEY_MAP, topics_keys)

    weird_caps = sorted(
        {v["capability"] for v in list(chatbox.values()) + list(sessionbar.values()) if v["scope"] == "in"}
        - matrix_ids
    )
    classification_ok = not unknown_buttons and not unknown_dropdown and not unknown_topics and not weird_caps
    checks.append(
        {
            "check": "cherry_items_classified_against_matrix",
            "passed": classification_ok,
            "unknown_chatbox_buttons": unknown_buttons,
            "unknown_chatbox_dropdown_keys": unknown_dropdown,
            "unknown_sessionbar_keys": unknown_topics,
            "in_scope_values_not_in_matrix": weird_caps,
            "chatbox": chatbox,
            "sessionbar": sessionbar,
        }
    )
    assert classification_ok, (
        "cherry 项分类不闭合："
        f"未知 chatbox 按钮={unknown_buttons} 未知 chatbox 菜单 key={unknown_dropdown} "
        f"未知会话栏 key={unknown_topics} 指向矩阵外能力={weird_caps}"
    )

    # eureka 锚点必须落在矩阵
    expected_anchors = {"revert", "compact", "fork"}
    anchors_ok = eureka_anchors == expected_anchors
    checks.append(
        {
            "check": "eureka_chatbox_anchors",
            "passed": anchors_ok,
            "observed": sorted(eureka_anchors),
            "expected": sorted(expected_anchors),
        }
    )
    assert anchors_ok, f"chatbox eureka 锚点集合不符：{sorted(eureka_anchors)}"

    # 设计面渲染落点：in-scope 能力在对应面必须可定位（或显式登记未实现）
    renderer_missing = []
    renderer_notes = {}
    for row in matrix_rows:
        cap = row["id"]
        surface, anchors = DESIGN_RENDERER_ANCHOR[cap]
        pool = set(chatbox) | eureka_anchors if surface == "chatbox" else set(sessionbar) | topics_keys
        missing = [a for a in anchors if a not in pool]
        if anchors and missing:
            renderer_missing.append({"capability": cap, "surface": surface, "missing": missing})
        if not anchors:
            renderer_notes[cap] = "设计落点存在，但当前 UI 触发点未实现（已登记残余）"
    renderer_ok = not renderer_missing
    checks.append(
        {
            "check": "design_renderer_anchors_present",
            "passed": renderer_ok,
            "missing": renderer_missing,
            "notes": renderer_notes,
        }
    )
    assert renderer_ok, f"矩阵能力在渲染面缺锚：{renderer_missing}"

    # 会话栏状态呈现锚（revert/fork）
    state_anchor_ok = (
        "data-eureka-topic-state" in topics_src
        and "data-eureka-topic-state" in session_item_src
    )
    checks.append(
        {
            "check": "topic_state_anchor_present",
            "passed": state_anchor_ok,
            "topics_md": "Topics.tsx:680-684",
            "session_item": "SessionItem.tsx:222-225",
        }
    )
    assert state_anchor_ok, "会话栏 revert/fork 状态锚缺失"

    # ---- 检查 4（H1）：C5 项集合以冻结矩阵为唯一真相源 ---------------------
    matrix_md = _read(MATRIX_MD)
    supersede_ok = (
        "以本冻结矩阵为准" in matrix_md
        and "唯一真相源" in matrix_md
        and "w0/f28_w0_capability_matrix.md" in matrix_md
    )
    c5_rows = parse_c5_matrix(matrix_md)
    if RED_MODE == "c5-missing":
        injection = "C5 缺项（移除 spec 原文『固定』行）"
        c5_rows = [r for r in c5_rows if r["item"] != "固定"]
    elif RED_MODE == "c5-extra":
        injection = "C5 多项（注入 ghost.cap）"
        c5_rows = c5_rows + [
            {
                "item": "幽灵项",
                "capability": "ghost.cap",
                "cherry": "ghost",
                "wiring": "in",
                "note": "red-first injection",
            }
        ]

    by_item = {}
    duplicate_items = []
    for row in c5_rows:
        if row["item"] in by_item:
            duplicate_items.append(row["item"])
        by_item[row["item"]] = row

    spec_c5_mismatch = [
        {
            "spec_item": item["label"],
            "expected": {"capability": item["capability"], "wiring": item["wiring"]},
            "observed": by_item.get(item["label"]),
        }
        for item in SPEC_C5_ITEMS
        if item["label"] not in by_item
        or by_item[item["label"]]["capability"] != item["capability"]
        or by_item[item["label"]]["wiring"] != item["wiring"]
    ]

    bad_wiring = [r["item"] for r in c5_rows if r["wiring"] not in C5_WIRING_VALUES]
    bad_in_caps = [
        r["capability"]
        for r in c5_rows
        if r["wiring"] == "in"
        and r["capability"] not in matrix_ids
        and r["capability"] not in C5_IN_EXTRA_CAPS
    ]
    bad_out_caps = [
        r["capability"]
        for r in c5_rows
        if r["wiring"] == "out(native)" and r["capability"] not in C5_OUT_EXTRA_CAPS
    ]

    c5_cherry_missing = []
    for row in c5_rows:
        landing = row["cherry"]
        if landing == "data-eureka-topic-state":
            if not (
                "data-eureka-topic-state" in topics_src
                and "data-eureka-topic-state" in session_item_src
            ):
                c5_cherry_missing.append({"item": row["item"], "landing": landing})
        elif landing not in topics_keys:
            c5_cherry_missing.append({"item": row["item"], "landing": landing})

    c5_ok = (
        supersede_ok
        and not spec_c5_mismatch
        and not bad_wiring
        and not bad_in_caps
        and not bad_out_caps
        and not c5_cherry_missing
        and not duplicate_items
    )
    checks.append(
        {
            "check": "c5_matrix_source_of_truth",
            "passed": c5_ok,
            "supersede_declaration": supersede_ok,
            "spec_c5_expected": list(SPEC_C5_ITEMS),
            "spec_c5_mismatch": spec_c5_mismatch,
            "c5_rows": c5_rows,
            "duplicate_items": duplicate_items,
            "bad_wiring": bad_wiring,
            "in_caps_not_in_matrix": bad_in_caps,
            "out_native_caps_unexpected": bad_out_caps,
            "cherry_landing_missing": c5_cherry_missing,
        }
    )
    assert c5_ok, (
        "C5 冻结矩阵源不闭合："
        f"supersede={supersede_ok} spec_mismatch={spec_c5_mismatch} "
        f"bad_wiring={bad_wiring} in_caps={bad_in_caps} out_caps={bad_out_caps} "
        f"cherry_missing={c5_cherry_missing} duplicate={duplicate_items}"
        + (f"（红先证注入：{injection}）" if injection else "")
    )

    # ---- 检查 5（H2）：compact 内容边界键 ↔ 桥层实现 ----------------------
    compact_formula = parse_compact_key(matrix_md)
    if RED_MODE == "compact-old":
        injection = "compact 旧公式（{mid}/{session}）"
        compact_formula = "cap.compact:{sid}:{messageID}[:{partID}] | cap.compact:{sid}:session"
    bridge_src = _read(U0_HTTP_BRIDGE)
    compact_code_tokens = [
        "def compact_boundary_targets(",
        "def _fetch_compact_boundary_targets(",
        "if _is_compaction_message(info, parts):",
        'hashlib.sha1("\\n".join(content).encode("utf-8")).hexdigest()[:16]',
        'return [f"content-{len(content)}-{digest}"]',
        'return ["content-0-empty"]',
        "body=body, targets=targets, dedupe=True",
    ]
    compact_code_missing = [t for t in compact_code_tokens if t not in bridge_src]
    compact_formula_ok = (
        "content-" in compact_formula
        and "nonCompactionCount" in compact_formula
        and "sha1(messageIdSequence)[:16]" in compact_formula
    )
    compact_ok = compact_formula_ok and not compact_code_missing
    checks.append(
        {
            "check": "compact_key_matches_implementation",
            "passed": compact_ok,
            "matrix_formula": compact_formula,
            "formula_ok": compact_formula_ok,
            "code_tokens_missing": compact_code_missing,
            "code_ref": "modules/模块0_核适配层/u0_http_bridge.py:385-413, 3601-3606",
        }
    )
    assert compact_ok, (
        "compact 内容边界键与冻结矩阵/实现不一致："
        f"formula={compact_formula!r} formula_ok={compact_formula_ok} "
        f"code_missing={compact_code_missing}"
        + (f"（红先证注入：{injection}）" if injection else "")
    )


    result = {
        "verdict": "PASS",
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "mode": "RED-INJECTED" if injection else "GREEN",
        "injection": injection,
        "counts": {
            "kernel_in_scope_unique_routes": len(in_scope),
            "matrix_rows": len(matrix_rows),
            "matrix_in_scope_rows": sum(1 for r in matrix_rows if r["scope"] == "in"),
            "capability_keys": len(module_caps),
            "capability_routes": len(route_caps),
            "kernel_inventory_routes": len(kernel_inventory),
            "kernel_out_scope_routes": len(out_scope),
            "c5_spec_items": len(SPEC_C5_ITEMS),
            "c5_matrix_rows": len(c5_rows),
        },
        "c5_f28_wiring": {
            row["item"]: {
                "capability": row["capability"],
                "cherry": row["cherry"],
                "f28_wiring": row["wiring"],
            }
            for row in c5_rows
        },
        "compact_key_formula": compact_formula,
        "checks": checks,
        "matrix_rows": matrix_rows,
        "kernel_in_scope": sorted(in_scope),
        "kernel_out_scope": {k: KERNEL_OUT_SCOPE[k] for k in sorted(out_scope)},
        "source_files": {
            "session_ts": os.path.relpath(SESSION_TS, ROOT).replace(os.sep, "/"),
            "menubar": os.path.relpath(MENUBAR_TSX, ROOT).replace(os.sep, "/"),
            "topics": os.path.relpath(TOPICS_TSX, ROOT).replace(os.sep, "/"),
            "session_item": os.path.relpath(SESSION_ITEM_TSX, ROOT).replace(os.sep, "/"),
            "menubar_registry": os.path.relpath(MENUBAR_REGISTRY, ROOT).replace(os.sep, "/"),
        },
    }
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)

    print("=== f28 C1 能力矩阵穷尽性真机判 ===")
    print(f"mode            : {result['mode']}")
    print(f"kernel in-scope : {len(in_scope)} unique routes")
    print(f"matrix rows     : {len(matrix_rows)} (in-scope)")
    print(f"CAPABILITIES    : {len(module_caps)}")
    print(f"CAPABILITY_ROUTES: {len(route_caps)}")
    print(f"kernel inventory: {len(kernel_inventory)} (out={len(out_scope)})")
    print(f"chatbox keys    : {len(buttons)} buttons / {len(dropdown)} dropdown keys")
    print(f"sessionbar keys : {len(topics_keys)}")
    print(f"eureka anchors  : {sorted(eureka_anchors)}")
    print(f"C5 rows         : {len(c5_rows)} (spec items {len(SPEC_C5_ITEMS)})")
    print(f"compact key     : {compact_formula}")
    print("VERDICT         : PASS")
    print(f"json            : {OUT_JSON}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print("=== f28 C1 能力矩阵穷尽性真机判 ===")
        if RED_MODE:
            print(f"RED-MODE        : {RED_MODE}（注入：{RED_MODE}）")
        print(f"AssertionError  : {exc}")
        raise SystemExit(1)
