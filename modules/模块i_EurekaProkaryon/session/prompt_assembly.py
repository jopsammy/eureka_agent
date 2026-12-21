"""装配模型请求用的 system 文本（**只用于模型请求，绝不写 durable 事件**）。

顺序（与设计 K-2/K-5/K-6、f45 J3、2026-12-07 D1/D6 对齐）：
1. agent 人设（**前缀**）：治理三族正本（``Geass`` / ``Homura`` / ``GN-004``，语义不变）；
   ``eureka`` 不注入默认人设——治理由 ``.eureka/rules`` 承载；未知 agent → 空段 + 一次性诊断
2. **项目 instruction**（D1）：``AGENTS.md``（app-first，缺失回退会话工作目录），
   形如 ``Instructions from: <path>\\n<content>``；空/缺失不注入；``EUREKA_PROJECT_DOC=0`` 关闭
3. 持久 instructions：``instructions_globs``（缺省 ``.eureka/rules/*.md``），
   形如 ``Instructions from: <path>\\n<content>``
4. 档位段 ``active.md``（桥写；``EUREKA_PROMPT_SEGMENT_PATH`` / 模块0 缺省路径）
5. skill 索引 ``<available_skills>``（``.eureka/skills`` 发现）
6. **自定义 agent prompt 追加末尾**（f45 P7 / D6）：经 ``AgentRegistry`` 读
   ``.eureka/agents/<id>.md`` 的 ``description`` 与正文，注入块 =
   ``本 agent 用途：<description>\\n\\n<body>``（正文为空仍注入 description），精确块去重后附加在末尾
7. **系统环境提示**（f46）：``system_env_hint`` 只读检测 OS/语言，精确块去重后追加
   （开关/作用域/文本 override 使缓存指纹失效）
8. **文件展示格式提示**：``file_display_hint`` 固定短文本（反引号包裹完整相对路径），
   精确块去重后作为**最后一个 block** 追加（开关使缓存指纹失效；``local-chat`` 不注入）

空结果返回 ``None``，调用方据此不注入 system（不伪造空 system）。

装配缓存（2026-12-01）：相同输入（相同 rules/skills/segment/agent 且各源文件未变化）
逐 turn 重复装配是纯 IO 浪费。``build_system_text`` 外挂一个按「输入源指纹」失效的整段缓存：
指纹只做 metadata（路径 + mtime_ns + size + glob 列表），命中时**不再读取任何文件**、
不再解析 skill frontmatter，直接返回上次直算结果；任一源文件内容 / mtime / 增删变化 → 指纹变化
→ 未命中 → 重算。输出逐字节不变。开关 ``EUREKA_PROMPT_ASSEMBLY_CACHE``（缺省开；=0 回退旧行为）。
"""

from __future__ import annotations

import glob as _glob
import os
import sys
import threading
from pathlib import Path

import skills as _skills

# f46 系统环境提示（只读检测 + 装配期运行时注入）；导入失败降级为不注入，不使主路径崩溃。
try:
    import system_env_hint as _system_env_hint
except Exception:  # noqa: BLE001 - 包式导入回退
    try:
        from . import system_env_hint as _system_env_hint  # type: ignore
    except Exception:  # noqa: BLE001 - 完全不可用则禁用环境提示
        _system_env_hint = None

# 文件展示格式提示（最短注入段）；导入失败降级为不注入，不使主路径崩溃。
try:
    import file_display_hint as _file_display_hint
except Exception:  # noqa: BLE001 - 包式导入回退
    try:
        from . import file_display_hint as _file_display_hint  # type: ignore
    except Exception:  # noqa: BLE001 - 完全不可用则禁用该提示
        _file_display_hint = None

# 治理三族默认正本回退路径（相对工程根）；运行期优先工程仓
# `<workspace_root>/.eureka/agents/<Family>/prompt.md`，其次 `<app_root>/.eureka/agents/<Family>/prompt.md`，
# 均缺失才回退此处默认正本；存在才读，缺失跳过并记诊断（不伪造）。
_GOVERNANCE_PROMPTS = {
    "Geass": "modules/模块3_控制面闸门/agent_config/Geass/Geass_prompt.md",
    "Homura": "modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md",
    "GN-004": "archive/epoch-1-trae/documents/AC核文件/words.md",
}
_GOVERNANCE_AGENT_FAMILIES = ("Geass", "Homura", "GN-004")

_DEFAULT_INSTRUCTIONS_GLOB = ".eureka/rules/*.md"
_DEFAULT_SKILLS_DIR = ".eureka/skills"
_DEFAULT_SEGMENT_PATH = "modules/模块0_核适配层/data/prompt_segments/active.md"

_warned_agents: set[str] = set()

# 本地纯对话旁路 agent 名（降级模式）：零 eureka 注入（不装配 system / 不下发 tools）。
_LOCAL_CHAT_AGENT = "local-chat"


def is_local_chat_agent(agent: str) -> bool:
    """纯对话旁路判定（大小写 / 首尾空白不敏感）。

    供 ``execution`` 与 ``prompt_assembly`` 共用，避免两处判定漂移。
    """
    return str(agent or "").strip().lower() == _LOCAL_CHAT_AGENT

# 装配缓存：键 = 输入源指纹（metadata-only），值 = 直算出的 system 文本（可为 None）。
_CACHE: dict[tuple, str | None] = {}
_CACHE_LOCK = threading.RLock()
_CACHE_MAX = 256


def _repo_root(config) -> Path:
    raw = getattr(config, "repo_root", "") or ""
    if raw:
        return Path(str(raw))
    return Path(__file__).resolve().parents[3]


def _workspace_root(sess, config) -> Path:
    """会话工作目录（W6-A 双根）：优先 ``sess.repo_root``，否则回退应用根。"""
    raw = getattr(sess, "repo_root", "") or ""
    if raw:
        return Path(str(raw))
    return _repo_root(config)


def _resolve_with_fallback(raw: str, app_root: Path, workspace_root: Path) -> Path:
    """先试 workspace_root/rel；不存在则回退 app_root/rel（绝对路径原样）。"""
    path = Path(raw)
    if path.is_absolute():
        return path
    ws_candidate = workspace_root / raw
    if ws_candidate.is_file():
        return ws_candidate
    return app_root / raw


def _resolve_app_first(raw: str, app_root: Path, workspace_root: Path) -> Path:
    """先试 app_root/rel；不存在则回退 workspace_root/rel（绝对路径原样）。

    W6-A3：缺省档位段保持 app-first。治理三族已改为工程仓副本优先
    （`<workspace_root>/.eureka/agents/<Family>/prompt.md`），此处仅作旧默认
    正本的回退解析。
    """
    path = Path(raw)
    if path.is_absolute():
        return path
    app_candidate = app_root / raw
    if app_candidate.is_file():
        return app_candidate
    return workspace_root / raw


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _project_doc_enabled() -> bool:
    """项目 instruction（``AGENTS.md``）注入开关（D1）：缺省开，``0/false/off/no`` 关闭。"""
    raw = os.environ.get("EUREKA_PROJECT_DOC")
    if raw is None:
        return True
    return str(raw).strip().lower() not in ("0", "false", "off", "no")


def _project_doc_path(config, app_root: Path,
                      workspace_root: Path) -> Path | None:
    """解析项目 instruction 源文件路径（仅 metadata，不读内容）。

    D1 app-first：先取 ``app_root/AGENTS.md``，缺失回退 ``workspace_root/AGENTS.md``；
    两者都不存在 / 开关关闭 → ``None``。
    """
    if not _project_doc_enabled():
        return None
    app_candidate = app_root / "AGENTS.md"
    if app_candidate.is_file():
        return app_candidate
    ws_candidate = workspace_root / "AGENTS.md"
    if ws_candidate.is_file():
        return ws_candidate
    return None


def _project_doc_text(config, app_root: Path,
                      workspace_root: Path) -> str | None:
    """项目 instruction 块：``Instructions from: <path>\\n<content>``；空/缺失 → ``None``。"""
    path = _project_doc_path(config, app_root, workspace_root)
    if path is None:
        return None
    text = _read_text(path)
    if text and text.strip():
        return f"Instructions from: {path}\n{text}"
    return None


def _with_repo_root(raw: str, repo_root: Path) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else repo_root / raw


def _split_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [item.strip() for item in str(raw).split(",") if item.strip()]


def _warn_once(agent: str, detail: str) -> None:
    if agent in _warned_agents:
        return
    _warned_agents.add(agent)
    try:
        print(f"[prompt_assembly] {detail}", file=sys.stderr, flush=True)
    except Exception:  # noqa: BLE001 - 诊断不得影响主路径
        pass


def _override_prompt_path(agent: str, config, app_root: Path) -> Path | None:
    """显式 ``agent_prompts_dir/<agent>.md`` 覆盖（测试 / 调试钩子；保持**前缀**语义）。"""
    override_dir = getattr(config, "agent_prompts_dir", "") or ""
    if not (agent and override_dir):
        return None
    candidate = _with_repo_root(
        str(override_dir).rstrip("/\\") + "/" + agent + ".md", app_root)
    return candidate if candidate.is_file() else None


def _governance_prompt_path(agent: str, app_root: Path,
                            workspace_root: Path) -> Path | None:
    """治理三族人设源文件（**前缀**语义不变）。

    运行期权威优先级：
    1. `<workspace_root>/.eureka/agents/<Family>/prompt.md`（当前工程仓副本）；
    2. `<app_root>/.eureka/agents/<Family>/prompt.md`（应用副本）；
    3. 既有默认正本（`_GOVERNANCE_PROMPTS`，保持 app-first → workspace 回退）。
    显式 `agent_prompts_dir` 覆盖仍由 `_override_prompt_path` 先行。
    """
    if agent not in _GOVERNANCE_PROMPTS:
        return None
    family = agent if agent in _GOVERNANCE_AGENT_FAMILIES else agent
    for base in (workspace_root, app_root):
        candidate = base / ".eureka" / "agents" / family / "prompt.md"
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    rel = _GOVERNANCE_PROMPTS[agent]
    return _resolve_app_first(rel, app_root, workspace_root)


def _agent_prompt_path(agent: str, config, app_root: Path,
                       workspace_root: Path) -> Path | None:
    """**前缀**人设源文件路径：显式覆盖 OR 治理三族；其余（eureka/自定义/未知）→ None。"""
    override = _override_prompt_path(agent, config, app_root)
    if override is not None:
        return override
    if agent == "eureka":
        # 用户裁决 2026-12-01：eureka 不注入默认人设；治理由 .eureka/rules/*.md 承载。
        # 显式覆盖（agent_prompts_dir/eureka.md）仍在上方生效。
        return None
    return _governance_prompt_path(agent, app_root, workspace_root)


def _custom_agent_path(agent: str, config, app_root: Path) -> Path | None:
    """自定义 agent 源文件 ``.eureka/agents/<id>.md`` 路径（仅 metadata，不读内容）。

    搜索顺序与 ``AgentRegistry`` 对齐：``<repo_root>/.eureka/agents`` 在前，
    ``config.agents_dir`` 追加在后；同 id 首个存在的文件生效。
    """
    if not agent or agent == "eureka" or agent in _GOVERNANCE_PROMPTS:
        return None
    candidates: list[Path] = [app_root / ".eureka" / "agents" / f"{agent}.md"]
    raw_agents = getattr(config, "agents_dir", "") or ""
    if raw_agents:
        raw = Path(str(raw_agents))
        if not raw.is_absolute():
            raw = app_root / raw_agents
        candidates.append(raw / f"{agent}.md")
    for candidate in candidates:
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


def _load_agent_registry():
    """惰性加载 ``agent_registry`` 模块；不可用 → ``None``（主路径不抛错）。"""
    try:
        import agent_registry as module
        return module
    except Exception:  # noqa: BLE001 - 包式导入回退
        try:
            from . import agent_registry as module  # type: ignore
            return module
        except Exception:  # noqa: BLE001 - 完全不可用则降级排除自定义人设
            return None


def _custom_agent_prompt(agent: str, config,
                         app_root: Path) -> tuple[str | None, str | None]:
    """经 ``AgentRegistry`` 读自定义 agent ``(description, body)``。

    任何错误 → ``(None, None)``（不使主路径抛错）。D6：``description`` 也进 system。
    """
    if not agent or agent == "eureka" or agent in _GOVERNANCE_PROMPTS:
        return None, None
    module = _load_agent_registry()
    if module is None:
        return None, None
    try:
        registry = module.AgentRegistry(config=config, repo_root=str(app_root))
        record = registry.get_agent(agent)
    except Exception:  # noqa: BLE001 - registry 非法/缺失均由本侧降级，不抛主路径
        return None, None
    if not isinstance(record, dict):
        return None, None
    description = record.get("description")
    body = record.get("prompt")
    description = description if isinstance(description, str) else None
    body = body if isinstance(body, str) else None
    return description, body


def _format_custom_agent_prompt(description: str | None,
                                body: str | None) -> str | None:
    """D6 注入块：``本 agent 用途：<description>\\n\\n<body>``。

    - description 空 → 保持旧行为（仅正文 / 无正文 → ``None``）。
    - description 非空 + 正文空 → 仍注入 description 块。
    """
    desc = description.strip() if isinstance(description, str) else ""
    body_text = body.strip() if isinstance(body, str) else ""
    if not desc:
        return body_text or None
    if not body_text:
        return f"本 agent 用途：{desc}"
    return f"本 agent 用途：{desc}\n\n{body_text}"


def _persona_parts(agent: str, config, app_root: Path,
                   workspace_root: Path) -> tuple[str | None, str | None]:
    """返回 ``(prefix_text, suffix_text)``（f45 J3：治理前缀 / 自定义末尾）。

    - 治理三族 / 显式覆盖 → **前缀**人设（语义不变）。
    - 自定义 agent（``AgentRegistry`` 命中）→ **末尾**追加正文。
    - ``eureka`` → 不注入人设。
    - 未知 agent → 空段 + 一次性诊断。
    """
    prefix_path = _agent_prompt_path(agent, config, app_root, workspace_root)
    prefix_text = _read_text(prefix_path) if prefix_path is not None else None
    if prefix_path is not None and prefix_text is None:
        rel = _GOVERNANCE_PROMPTS.get(agent)
        if rel:
            _warn_once(agent, f"agent prompt 正本缺失，跳过: {rel}")

    suffix_text: str | None = None
    if prefix_path is None and agent and agent != "eureka" \
            and agent not in _GOVERNANCE_PROMPTS:
        description, body = _custom_agent_prompt(agent, config, app_root)
        suffix_text = _format_custom_agent_prompt(description, body)
        if suffix_text is None:
            _warn_once(agent, f"未知 agent '{agent}'：不注入人设段")
    return prefix_text, suffix_text


def _instruction_matches(config, repo_root: Path) -> list[str]:
    """解析 instructions_globs → 实际会被读取且去重后的文件路径（保持原 glob 顺序）。"""
    patterns = _split_list(getattr(config, "instructions_globs", "") or "")
    if not patterns:
        patterns = [_DEFAULT_INSTRUCTIONS_GLOB]
    seen: set[str] = set()
    matches: list[str] = []
    for pattern in patterns:
        target = pattern if os.path.isabs(pattern) else str(repo_root / pattern)
        for match in sorted(_glob.glob(target, recursive=True)):
            if not os.path.isfile(match) or match in seen:
                continue
            seen.add(match)
            matches.append(match)
    return matches


def _instructions_text(config, repo_root: Path) -> list[str]:
    blocks: list[str] = []
    for match in _instruction_matches(config, repo_root):
        text = _read_text(Path(match))
        if text and text.strip():
            blocks.append(f"Instructions from: {match}\n{text}")
    return blocks


def _segment_path(config, app_root: Path, workspace_root: Path) -> tuple[Path, str]:
    """解析档位段源文件路径与原始 raw（不读内容，供缓存指纹使用）。

    W6-A3：显式配置的档位段（``prompt_segment_path`` / ``EUREKA_PROMPT_SEGMENT_PATH``）
    保持 workspace-first；回退到缺省 ``_DEFAULT_SEGMENT_PATH`` 时改用 app-first。
    """
    explicit_raw = (getattr(config, "prompt_segment_path", "") or "").strip() \
        or (os.environ.get("EUREKA_PROMPT_SEGMENT_PATH") or "").strip()
    if explicit_raw:
        return (_resolve_with_fallback(explicit_raw, app_root, workspace_root),
                explicit_raw)
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        raw = str(Path(user_data).expanduser() / "prompt_segments" / "active.md")
        return (_resolve_with_fallback(raw, app_root, workspace_root), raw)
    raw = _DEFAULT_SEGMENT_PATH
    return _resolve_app_first(raw, app_root, workspace_root), raw


def _segment_text(config, app_root: Path, workspace_root: Path) -> str | None:
    path, _raw = _segment_path(config, app_root, workspace_root)
    text = _read_text(path)
    if text and text.strip():
        return text
    return None


def _skill_files(config, repo_root: Path) -> list[Path]:
    """解析 skills_dirs 下会被 discover_skills 扫描的 ``**/SKILL.md``（不读内容）。"""
    dirs = _split_list(getattr(config, "skills_dirs", "") or "") or [_DEFAULT_SKILLS_DIR]
    files: list[Path] = []
    for item in dirs:
        if not item:
            continue
        path = Path(item)
        if not path.is_absolute():
            path = repo_root / path
        if not path.is_dir():
            continue
        files.extend(sorted(path.glob("**/SKILL.md")))
    return files


def _stat_sig(path: Path | None) -> tuple | None:
    """文件 metadata 指纹（路径 + mtime_ns + size）；不存在 → 仅路径标记。"""
    if path is None:
        return None
    try:
        st = path.stat()
        return (str(path), st.st_mtime_ns, st.st_size)
    except OSError:
        return (str(path), None, None)


def _fingerprint(agent: str, config, app_root: Path, workspace_root: Path) -> tuple:
    """计算所有输入源的 metadata 指纹（不读取任何文件内容）。"""
    sig: list[tuple] = [
        ("agent", agent),
        ("repo_root", str(app_root)),
        ("workspace_root", str(workspace_root)),
        ("instructions_globs", getattr(config, "instructions_globs", "") or ""),
        ("skills_dirs", getattr(config, "skills_dirs", "") or ""),
        ("agent_prompts_dir", getattr(config, "agent_prompts_dir", "") or ""),
        ("prompt_segment_path", getattr(config, "prompt_segment_path", "") or ""),
        ("agent_prompt", _stat_sig(
            _agent_prompt_path(agent, config, app_root, workspace_root))),
        # D1：项目 instruction（AGENTS.md）源文件（path / mtime_ns / size）纳入指纹；
        # 开关切换（enabled↔disabled）令 _stat_sig 从 tuple 变 None，同样失效。
        ("project_doc_enabled", _project_doc_enabled()),
        ("project_doc", _stat_sig(
            _project_doc_path(config, app_root, workspace_root))),
        # f45 P7：自定义 agent 源文件（mtime_ns / size / path）纳入指纹；registry 错误不影响。
        ("custom_agent", _stat_sig(_custom_agent_path(agent, config, app_root))),
    ]
    # f46：环境提示开关 / 作用域 / 文本纳入指纹；resolve_* 运行时读 os.environ，
    # 故 env 变化（含 TEXT override）会使缓存失效（FC5）。
    if _system_env_hint is not None:
        sig.append(("system_hint_enabled", _system_env_hint.resolve_enabled(config)))
        sig.append(("system_hint_scope", _system_env_hint.resolve_scope(config)))
        sig.append(("system_hint_text", _system_hint_text(config, agent)))
    # 文件展示提示开关纳入指纹；resolve_enabled 运行时读 os.environ，env / config 切换均失效。
    if _file_display_hint is not None:
        sig.append(("file_display_hint_enabled",
                    _file_display_hint.resolve_enabled(config)))
    for match in _instruction_matches(config, workspace_root):
        sig.append(("instruction", _stat_sig(Path(match))))
    seg_path, seg_raw = _segment_path(config, app_root, workspace_root)
    sig.append(("segment_raw", seg_raw))
    sig.append(("segment", _stat_sig(seg_path)))
    for skill_md in _skill_files(config, workspace_root):
        sig.append(("skill", _stat_sig(skill_md)))
    return tuple(sig)


def _cache_enabled() -> bool:
    raw = os.environ.get("EUREKA_PROMPT_ASSEMBLY_CACHE")
    if raw is None:
        return True
    return str(raw).strip().lower() not in ("0", "false", "off", "no")


def _append_unique(parts: list[str], block: str | None, *, strip: bool) -> None:
    """精确块去重追加：去首尾空白后**整块相等**即视为重复，跳过。

    ``strip`` 控制入库形态：人设 / 档位段 / 自定义 prompt 入库前去空白（沿用旧行为），
    instructions 与 skill 块保留原文（同样按去空白后的整块比较去重）。
    """
    if not isinstance(block, str):
        return
    normalized = block.strip()
    if not normalized:
        return
    if any(existing.strip() == normalized for existing in parts):
        return
    parts.append(normalized if strip else block)


def _system_hint_text(config, agent: str) -> str | None:
    """f46 系统环境提示文本；模块不可用 / 任何异常 → ``None``（不使主路径抛错）。"""
    if _system_env_hint is None:
        return None
    try:
        return _system_env_hint.get_system_hint(config, agent)
    except Exception:  # noqa: BLE001 - 环境提示降级不影响装配主路径
        return None


def _file_display_hint_text(config) -> str | None:
    """文件展示格式提示文本；模块不可用 / 任何异常 → ``None``（不使主路径抛错）。"""
    if _file_display_hint is None:
        return None
    try:
        return _file_display_hint.get_file_display_hint(config)
    except Exception:  # noqa: BLE001 - 提示降级不影响装配主路径
        return None


FILE_DISCOVERY_HINT = (
    "文件发现路由：查找文件/目录优先用 glob / list（分页、预算、完备性 coverage；空列表≠不存在），"
    "内容搜索用 grep；不要用 bash 递归列举（dir /s、Get-ChildItem -Recurse、find、ls -R，"
    "默认 10s 短墙）；确需 shell 时先做根层非递归列举。")

DISCOVERY_BATCHING_HINT = (
    "并发只读：把多个独立只读调用（glob/grep/list/read/websearch/webfetch/skill）"
    "放同一条 assistant 消息；内核把**连续的只读段**并发执行。"
    "bash/write/edit/patch/attach_file/governance_submit/question 是顺序屏障："
    "前后只读段不交叉，段内仍并发。勿混副作用，先窄后宽。")

DELEGATION_BATCHING_HINT = (
    "并发委派：把多个**独立的子任务**（task）放在**同一条 assistant 消息**里一次性发出"
    "（内核会并发启动、真并行运行），不要一次只发一个再等它跑完；只有后一个子任务依赖前一个的"
    "结果时才串行等待。需要延续同一 child 时，传上次返回的 task_id；不传则新建。")

INTENT_BOUNDARY_HINT = (
    "请求意图边界：当人类要求‘观察/查看/只读/只看现象’时，只返回观察结果；"
    "不修改文件、不补测试、不改文档、不启停进程；若判断需要行动，先向人类确认。")


def _build_system_text_uncached(sess, config) -> str | None:
    """装配 system 文本；无任何内容返回 ``None``。（原直算逻辑，逐字保持）

    防御纵深：``local-chat`` 纯对话旁路直接返回 ``None``（不读任何文件）。
    """
    if is_local_chat_agent(getattr(sess, "agent", "") or ""):
        return None
    app_root = _repo_root(config)
    workspace_root = _workspace_root(sess, config)
    agent = getattr(sess, "agent", "") or ""

    parts: list[str] = []

    # 1. 治理三族 / 显式覆盖 → 前缀人设；自定义 agent → 末尾追加（J3）。
    prefix_text, suffix_text = _persona_parts(agent, config, app_root, workspace_root)
    _append_unique(parts, prefix_text, strip=True)

    # 2. 项目 instruction（D1）：AGENTS.md app-first，缺失回退 workspace；空/缺失不注入。
    _append_unique(parts, _project_doc_text(config, app_root, workspace_root),
                   strip=False)

    # 3. 持久 instructions / rules
    for block in _instructions_text(config, workspace_root):
        _append_unique(parts, block, strip=False)

    # 4. 档位段
    segment = _segment_text(config, app_root, workspace_root)
    _append_unique(parts, segment, strip=True)

    # 5. skill 索引
    skill_dirs = _split_list(getattr(config, "skills_dirs", "") or "") \
        or [_DEFAULT_SKILLS_DIR]
    discovered = _skills.discover_skills(skill_dirs, repo_root=workspace_root)
    skill_block = _skills.format_available_skills(discovered)
    _append_unique(parts, skill_block, strip=False)

    # 6. 自定义 agent prompt 追加末尾（精确块去重；D6 description 进 system）
    _append_unique(parts, suffix_text, strip=True)

    # 6.5 文件发现路由 hint（仅 eureka；≤200 字；静态文本，不进指纹）
    if agent == "eureka":
        _append_unique(parts, FILE_DISCOVERY_HINT, strip=True)
        _append_unique(parts, DISCOVERY_BATCHING_HINT, strip=True)
        _append_unique(parts, DELEGATION_BATCHING_HINT, strip=True)
        _append_unique(parts, INTENT_BOUNDARY_HINT, strip=True)

    # 7. 系统环境提示（f46；异常降级不注入）
    _append_unique(parts, _system_hint_text(config, agent), strip=True)

    # 8. 文件展示格式提示（最短 2 行；最后一个 block；异常降级不注入）
    _append_unique(parts, _file_display_hint_text(config), strip=True)

    text = "\n\n".join(part for part in parts if part).strip()
    return text or None


def build_system_text(sess, config) -> str | None:
    """装配 system 文本（带输入源指纹缓存）；无任何内容返回 ``None``。

    命中时跳过全部文件读取 / skill 解析；任一源文件内容或 mtime 变化即失效重算。
    任何缓存侧异常都回退到直算，不影响主路径。``EUREKA_PROMPT_ASSEMBLY_CACHE=0`` 关闭缓存。

    ``local-chat`` 纯对话旁路在**缓存之前**直接返回 ``None``：既不读任何文件，也不写缓存，
    确保不污染其它 agent 的缓存条目。
    """
    if is_local_chat_agent(getattr(sess, "agent", "") or ""):
        return None
    if not _cache_enabled():
        return _build_system_text_uncached(sess, config)

    key: tuple | None = None
    try:
        app_root = _repo_root(config)
        workspace_root = _workspace_root(sess, config)
        agent = getattr(sess, "agent", "") or ""
        key = _fingerprint(agent, config, app_root, workspace_root)
        with _CACHE_LOCK:
            if key in _CACHE:
                return _CACHE[key]
    except Exception:  # noqa: BLE001 - 缓存不得使主路径抛错
        key = None

    text = _build_system_text_uncached(sess, config)

    if key is not None:
        try:
            with _CACHE_LOCK:
                if len(_CACHE) >= _CACHE_MAX:
                    _CACHE.clear()
                _CACHE[key] = text
        except Exception:  # noqa: BLE001 - 回填失败不影响返回
            pass
    return text
