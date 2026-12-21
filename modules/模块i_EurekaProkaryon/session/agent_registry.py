"""自定义 agent registry（f45 P1 / FC1）。

唯一真相源 = ``.eureka/agents/<id>.md``（YAML frontmatter + 正文 prompt）。

- 发现：**扁平** ``*.md``；跳过治理三族子目录（``Geass/`` / ``Homura/`` /
  ``GN-004/``）与非 ``.md`` 文件。搜索顺序 = app-root（``config.repo_root``
  派生的 ``<repo_root>/.eureka/agents``）在前，``config.agents_dir`` 追加在后；
  同 id 首个有效来源生效。
- 校验：fail-loud。非法条目进入 ``errors[]``（``{id,file,code,message,field}``），
  并从可运行清单排除；不静默降级。
- CRUD：``list_agents`` / ``get_agent`` / ``read_prompt`` / ``create`` /
  ``update`` / ``delete`` / ``errors``。
- 原子写：进程内锁 + 同目录 temp + flush + fsync + ``os.replace``；
  先校验后写，失败清 temp、原文件不动；路径穿越拒绝。
"""

from __future__ import annotations

import os
import re
import tempfile
import threading
from pathlib import Path

try:  # pyyaml 可选：缺失时退化为最小单层解析（不阻断能力）
    import yaml as _yaml
except Exception:  # noqa: BLE001
    _yaml = None

try:  # 既支持 `from agent_registry import ...`，也支持包式导入
    from errors import AgentRegistryError
except ImportError:  # pragma: no cover - 包式导入回退
    from .errors import AgentRegistryError

try:
    from config import default_repo_root
except ImportError:  # pragma: no cover - 包式导入回退
    from .config import default_repo_root


# agent id：小写字母/数字开头，后续小写字母/数字/点/下划线/连字符，总长 ≤64。
AGENT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
RESERVED_AGENT_IDS = frozenset({"eureka", "general", "geass", "homura", "gn-004"})
VALID_MODES = frozenset({"primary", "subagent", "all"})

_KNOWN_FIELDS = frozenset({
    "description", "mode", "model", "variant", "temperature", "top_p",
    "steps", "hidden", "color", "permission", "eureka",
})

# 进程级写锁：同目录/跨实例的单写者保证（temp + replace 解决崩溃原子性，
# 锁解决「检查存在 -> 写」与并发 CRUD 的竞态）。
_WRITE_LOCK = threading.RLock()


def _autodetect_repo_root() -> Path:
    return Path(default_repo_root())


def _cfg(config, name: str, default: str = "") -> str:
    if config is None:
        return default
    value = getattr(config, name, default)
    return default if value is None else value


def _resolve_dir(raw: str, base: Path) -> Path:
    path = Path(str(raw))
    return path if path.is_absolute() else base / path


def _err(agent_id: str, file: Path | str, code: str, message: str,
         field: str) -> dict:
    return {
        "id": agent_id,
        "file": str(file),
        "code": code,
        "message": message,
        "field": field,
    }


def _split_frontmatter(text: str) -> tuple[str | None, str]:
    """切出 YAML frontmatter 与正文；无合法 frontmatter 返回 ``(None, text)``。"""
    raw = text.lstrip("\ufeff")
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, raw
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return "\n".join(lines[1:index]), "\n".join(lines[index + 1:])
    return None, raw


def _minimal_frontmatter(block: str) -> dict:
    """pyyaml 缺失时的最小回退：只解析顶层 ``key: value``（嵌套不支持）。"""
    out: dict = {}
    for line in block.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if line[:1].isspace():
            raise ValueError("嵌套 frontmatter 需要 pyyaml")
        key, sep, value = line.partition(":")
        if not sep or not key.strip():
            raise ValueError(f"非法 frontmatter 行: {line!r}")
        raw = value.strip()
        if raw in ("true", "false"):
            out[key.strip()] = raw == "true"
        elif raw == "":
            out[key.strip()] = None
        elif (raw.startswith('"') and raw.endswith('"')) or \
                (raw.startswith("'") and raw.endswith("'")):
            out[key.strip()] = raw[1:-1]
        else:
            out[key.strip()] = raw
    return out


def _load_frontmatter(text: str) -> tuple[dict | None, str, str | None]:
    block, body = _split_frontmatter(text)
    if block is None:
        return None, body, "缺少 YAML frontmatter（首行须为 '---' 且有闭合 '---'）"
    try:
        if _yaml is not None:
            data = _yaml.safe_load(block)
        else:
            data = _minimal_frontmatter(block)
    except Exception as exc:  # noqa: BLE001 - 解析错误转为 fail-loud 记录
        return None, body, f"frontmatter YAML 解析失败: {exc}"
    if data is None:
        data = {}
    if not isinstance(data, dict):
        return None, body, "frontmatter 必须是映射（mapping）"
    return data, body, None


class AgentRegistry:
    """``.eureka/agents/*.md`` 的发现、校验与 CRUD（唯一写者）。"""

    def __init__(self, config=None, *, repo_root: str | os.PathLike | None = None,
                 agents_dir: str | os.PathLike | None = None,
                 write_dir: str | os.PathLike | None = None) -> None:
        raw_root = repo_root if repo_root is not None else _cfg(config, "repo_root")
        self.repo_root = Path(str(raw_root)) if raw_root else _autodetect_repo_root()
        raw_agents = agents_dir if agents_dir is not None else _cfg(config, "agents_dir")
        self.app_agents_dir = (self.repo_root / ".eureka" / "agents").resolve()
        self.agents_dir = (_resolve_dir(raw_agents, self.repo_root).resolve()
                           if raw_agents else None)

        search: list[Path] = []
        for candidate in (self.app_agents_dir, self.agents_dir):
            if candidate is not None and candidate not in search:
                search.append(candidate)

        if write_dir is not None:
            resolved_write = Path(str(write_dir)).resolve()
            if resolved_write not in search:
                search.append(resolved_write)
        else:
            user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
            if not raw_agents and user_data:
                resolved_write = Path(user_data).expanduser() / "agents"
                if resolved_write not in search:
                    search.append(resolved_write)
            else:
                resolved_write = self.agents_dir or self.app_agents_dir

        self.search_dirs = search
        self.write_dir = resolved_write
        self._errors: list[dict] = []

    # ------------------------------------------------------------------ 发现
    def _scan(self) -> tuple[dict[str, dict], list[dict]]:
        records: dict[str, dict] = {}
        errors: list[dict] = []
        seen: set[str] = set()
        for directory in self.search_dirs:
            try:
                if not directory.is_dir():
                    continue
                candidates = sorted(directory.iterdir(), key=lambda item: item.name)
            except OSError as exc:
                errors.append(_err("", directory, "agent_invalid",
                                   f"无法列出 agent 目录: {exc}", "directory"))
                continue
            for path in candidates:
                try:
                    if not path.is_file() or path.suffix.lower() != ".md":
                        continue
                except OSError:
                    continue
                if path.name.startswith("."):
                    continue
                agent_id = path.stem
                if agent_id in seen:
                    continue
                seen.add(agent_id)
                try:
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError as exc:
                    errors.append(_err(agent_id, path, "agent_invalid",
                                       f"无法读取 agent 文件: {exc}", "file"))
                    continue
                record, item_errors = self._parse(agent_id, path, text)
                if item_errors:
                    errors.extend(item_errors)
                elif record is not None:
                    records[agent_id] = record
        return records, errors

    @staticmethod
    def _parse(agent_id: str, path: Path,
               text: str) -> tuple[dict | None, list[dict]]:
        errors: list[dict] = []

        def add(code: str, message: str, field: str) -> None:
            errors.append(_err(agent_id, path, code, message, field))

        if agent_id.strip().lower() in RESERVED_AGENT_IDS:
            add("agent_reserved", f"agent id {agent_id!r} 为保留名", "id")
            return None, errors
        if not AGENT_ID_RE.fullmatch(agent_id):
            add("agent_invalid", f"非法 agent id {agent_id!r}", "id")
            return None, errors

        meta, body, yaml_error = _load_frontmatter(text)
        if yaml_error:
            add("agent_invalid", yaml_error, "frontmatter")
            return None, errors
        assert meta is not None

        description = meta.get("description")
        if not isinstance(description, str) or not description.strip():
            add("agent_invalid", "description 必填且须为非空字符串", "description")
        else:
            description = description.strip()

        mode_raw = meta.get("mode", "all")
        if mode_raw is None or (isinstance(mode_raw, str) and not mode_raw.strip()):
            mode = "all"
        elif not isinstance(mode_raw, str) or mode_raw.strip() not in VALID_MODES:
            add("agent_invalid", f"mode 须为 primary/subagent/all，得到 {mode_raw!r}",
                "mode")
            mode = None
        else:
            mode = mode_raw.strip()

        def opt_text(field: str) -> str | None:
            if field not in meta or meta[field] is None:
                return None
            value = meta[field]
            if not isinstance(value, str):
                add("agent_invalid", f"{field} 须为字符串", field)
                return None
            value = value.strip()
            return value or None

        def opt_number(field: str, *, low: float | None = None,
                       high: float | None = None) -> float | None:
            if field not in meta or meta[field] is None:
                return None
            value = meta[field]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                add("agent_invalid", f"{field} 须为数字", field)
                return None
            number = float(value)
            if low is not None and number < low:
                add("agent_invalid", f"{field} 不得小于 {low}", field)
                return None
            if high is not None and number > high:
                add("agent_invalid", f"{field} 不得大于 {high}", field)
                return None
            return number

        model = opt_text("model")
        variant = opt_text("variant")
        color = opt_text("color")
        temperature = opt_number("temperature", low=0.0)
        top_p = opt_number("top_p", low=0.0, high=1.0)

        steps: int | None = None
        if "steps" in meta and meta["steps"] is not None:
            value = meta["steps"]
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                add("agent_invalid", "steps 须为非负整数", "steps")
            else:
                steps = value

        hidden = False
        if "hidden" in meta and meta["hidden"] is not None:
            if not isinstance(meta["hidden"], bool):
                add("agent_invalid", "hidden 须为布尔值", "hidden")
            else:
                hidden = meta["hidden"]

        permission = meta.get("permission")
        if permission is None:
            permission = {}
        elif not isinstance(permission, dict):
            add("agent_invalid", "permission 须为映射（mapping）", "permission")
            permission = {}

        eureka_raw = meta.get("eureka")
        if eureka_raw is None:
            eureka_raw = {}
        elif not isinstance(eureka_raw, dict):
            add("agent_invalid", "eureka 须为映射（mapping）", "eureka")
            eureka_raw = {}

        def eureka_bool(key: str) -> bool:
            if key not in eureka_raw or eureka_raw[key] is None:
                return False
            value = eureka_raw[key]
            if not isinstance(value, bool):
                add("agent_invalid", f"eureka.{key} 须为布尔值", f"eureka.{key}")
                return False
            return value

        allowed_tools: list[str] = []
        raw_tools = eureka_raw.get("allowed_tools")
        if raw_tools is not None:
            if not isinstance(raw_tools, list):
                add("agent_invalid", "eureka.allowed_tools 须为字符串列表",
                    "eureka.allowed_tools")
            else:
                for index, item in enumerate(raw_tools):
                    if not isinstance(item, str) or not item.strip():
                        add("agent_invalid",
                            "eureka.allowed_tools 的每个元素须为非空字符串",
                            f"eureka.allowed_tools[{index}]")
                        continue
                    allowed_tools.append(item.strip())

        eureka = {
            "lock_model": eureka_bool("lock_model"),
            "lock_variant": eureka_bool("lock_variant"),
            "restrict_tools": eureka_bool("restrict_tools"),
            "allowed_tools": allowed_tools,
        }
        if eureka["lock_model"] and not model:
            add("agent_invalid", "lock_model=true 须声明 model（不回落会话）", "model")
        if eureka["lock_variant"] and not variant:
            add("agent_invalid", "lock_variant=true 须声明 variant（不回落会话）", "variant")
        extra = {key: value for key, value in meta.items()
                 if key not in _KNOWN_FIELDS}

        if errors:
            return None, errors

        return {
            "id": agent_id,
            "file": str(path),
            "description": description,
            "mode": mode,
            "model": model,
            "variant": variant,
            "temperature": temperature,
            "top_p": top_p,
            "steps": steps,
            "hidden": hidden,
            "color": color,
            "permission": dict(permission),
            "eureka": eureka,
            "prompt": body.strip(),
            "extra": extra,
        }, errors

    @staticmethod
    def _copy_record(record: dict) -> dict:
        out = dict(record)
        out["permission"] = dict(record.get("permission") or {})
        eureka = dict(record.get("eureka") or {})
        eureka["allowed_tools"] = list(eureka.get("allowed_tools") or [])
        out["eureka"] = eureka
        out["extra"] = dict(record.get("extra") or {})
        return out

    # ------------------------------------------------------------------ 查询
    def list_agents(self) -> list[dict]:
        """返回可运行（已通过校验）的 agent 清单，按 id 升序。"""
        records, errors = self._scan()
        self._errors = list(errors)
        return [self._copy_record(records[key]) for key in sorted(records)]

    def errors(self) -> list[dict]:
        """返回当前扫描的 fail-loud 错误清单（``{id,file,code,message,field}``）。"""
        _records, errors = self._scan()
        self._errors = list(errors)
        return [dict(item) for item in errors]

    @staticmethod
    def _validate_id(agent_id: str) -> None:
        if not isinstance(agent_id, str) or agent_id != agent_id.strip() \
                or not AGENT_ID_RE.fullmatch(agent_id):
            raise AgentRegistryError(
                "agent_invalid", f"非法 agent id: {agent_id!r}",
                agent_id=str(agent_id), field="id")

    @staticmethod
    def _check_writable_id(agent_id: str) -> None:
        if isinstance(agent_id, str) and agent_id.strip().lower() in RESERVED_AGENT_IDS:
            raise AgentRegistryError(
                "agent_reserved", f"agent id {agent_id!r} 为保留名，拒绝创建/覆盖/删除",
                agent_id=str(agent_id), field="id")
        AgentRegistry._validate_id(agent_id)

    def get_agent(self, agent_id: str) -> dict:
        self._validate_id(agent_id)
        if agent_id in RESERVED_AGENT_IDS:
            raise AgentRegistryError(
                "agent_not_found", f"保留名 {agent_id!r} 不是自定义 agent",
                agent_id=agent_id, field="id")
        records, errors = self._scan()
        self._errors = list(errors)
        record = records.get(agent_id)
        if record is not None:
            return self._copy_record(record)
        item_errors = [item for item in errors if item.get("id") == agent_id]
        if item_errors:
            raise AgentRegistryError(
                "agent_invalid", f"agent {agent_id!r} 校验失败",
                agent_id=agent_id, field=item_errors[0].get("field"),
                details={"errors": [dict(item) for item in item_errors]})
        raise AgentRegistryError(
            "agent_not_found", f"agent {agent_id!r} 不存在", agent_id=agent_id,
            field="id")

    def read_prompt(self, agent_id: str) -> str:
        return self.get_agent(agent_id)["prompt"]

    # ------------------------------------------------------------------ 写入
    def _target_path(self, agent_id: str, directory: Path) -> Path:
        # id 正则已禁止路径分隔符；这里只做一次目录归属校验（避免 target.resolve()
        # 在「父目录尚不存在 / 并发创建」时的 Windows 规范化抖动）。
        base = directory.resolve()
        target = base / f"{agent_id}.md"
        if os.path.normcase(os.path.dirname(str(target))) != os.path.normcase(str(base)):
            raise AgentRegistryError(
                "agent_invalid", f"agent id {agent_id!r} 解析路径越界",
                agent_id=agent_id, field="id")
        return target

    @staticmethod
    def _atomic_write(target: Path, content: str) -> None:
        parent = target.parent
        tmp_path: str | None = None
        try:
            parent.mkdir(parents=True, exist_ok=True)
            data = content.encode("utf-8")
            fd, tmp_path = tempfile.mkstemp(
                prefix=f".{target.name}.", suffix=".tmp", dir=str(parent))
        except (OSError, UnicodeError, ValueError) as exc:
            raise AgentRegistryError(
                "agent_write_failed", f"创建临时文件失败: {exc}",
                file=str(target)) from exc
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, target)
        except OSError as exc:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise AgentRegistryError(
                "agent_write_failed", f"原子写入失败: {exc}",
                file=str(target)) from exc
        except BaseException:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    def create(self, agent_id: str, content: str) -> dict:
        self._check_writable_id(agent_id)
        if not isinstance(content, str):
            raise AgentRegistryError(
                "agent_invalid", "content 须为字符串", agent_id=agent_id,
                field="content")
        target = self._target_path(agent_id, self.write_dir)
        record, errors = self._parse(agent_id, target, content)
        if errors:
            raise AgentRegistryError(
                "agent_invalid", f"agent {agent_id!r} 校验失败",
                agent_id=agent_id, file=str(target),
                field=errors[0].get("field"),
                details={"errors": errors})
        with _WRITE_LOCK:
            if target.exists():
                raise AgentRegistryError(
                    "agent_exists", f"agent {agent_id!r} 已存在",
                    agent_id=agent_id, file=str(target), field="id")
            self._atomic_write(target, content)
        assert record is not None
        return self._copy_record(record)

    def update(self, agent_id: str, content: str) -> dict:
        self._check_writable_id(agent_id)
        if not isinstance(content, str):
            raise AgentRegistryError(
                "agent_invalid", "content 须为字符串", agent_id=agent_id,
                field="content")
        with _WRITE_LOCK:
            records, errors = self._scan()
            record = records.get(agent_id)
            if record is None:
                item_errors = [item for item in errors
                               if item.get("id") == agent_id]
                if item_errors:
                    raise AgentRegistryError(
                        "agent_invalid", f"agent {agent_id!r} 校验失败",
                        agent_id=agent_id,
                        field=item_errors[0].get("field"),
                        details={"errors": [dict(item) for item in item_errors]})
                raise AgentRegistryError(
                    "agent_not_found", f"agent {agent_id!r} 不存在",
                    agent_id=agent_id, field="id")
            target = Path(record["file"])
            new_record, item_errors = self._parse(agent_id, target, content)
            if item_errors:
                raise AgentRegistryError(
                    "agent_invalid", f"agent {agent_id!r} 校验失败",
                    agent_id=agent_id, file=str(target),
                    field=item_errors[0].get("field"),
                    details={"errors": item_errors})
            self._atomic_write(target, content)
        assert new_record is not None
        return self._copy_record(new_record)

    def delete(self, agent_id: str) -> None:
        self._check_writable_id(agent_id)
        with _WRITE_LOCK:
            records, errors = self._scan()
            record = records.get(agent_id)
            if record is None:
                item_errors = [item for item in errors
                               if item.get("id") == agent_id]
                if item_errors:
                    raise AgentRegistryError(
                        "agent_invalid", f"agent {agent_id!r} 校验失败",
                        agent_id=agent_id,
                        field=item_errors[0].get("field"),
                        details={"errors": [dict(item) for item in item_errors]})
                raise AgentRegistryError(
                    "agent_not_found", f"agent {agent_id!r} 不存在",
                    agent_id=agent_id, field="id")
            try:
                os.unlink(record["file"])
            except OSError as exc:
                raise AgentRegistryError(
                    "agent_write_failed", f"删除 agent 文件失败: {exc}",
                    agent_id=agent_id, file=record["file"]) from exc
