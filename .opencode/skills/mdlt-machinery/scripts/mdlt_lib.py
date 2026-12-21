# -*- coding: utf-8 -*-
"""F41 · G-B · WP-1.1 —— MDLT 预制件库（离线可测 / 导入期零副作用）。

冻结接口（签名不得变更）：
    resolve_target_identity(offset: int) -> dict
    bootstrap_provider(model: str = "deepseek-flash") -> dict
    run_preflight(target: dict) -> dict

纪律要点：
- 导入期不发请求、不起线程；全部 IO 经模块级函数（便于 monkeypatch）。
- 密钥只判存在性：不打印 / 不落盘 / 不回显（异常消息亦不含）。
- 不得猜测：不可得即 None + undecidable_reason。
- 代码级时间墙：run_preflight 内置 deadline，逐项检查前判定；超时项记
  ``time_wall_exceeded``，不省略后续检查项。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

VITE_BASE = 5173
CDP_BASE = 9333
API_BASE = 23333

DEFAULT_MODEL = "deepseek-flash"
DEFAULT_ROUTE = "#/agents"
DEFAULT_AVAIL_FLOOR_MB = 6144
DEFAULT_RSS_LIMIT_MB = 1024
DEFAULT_WALL_S = 100.0
HTTP_TIMEOUT_S = 5.0

# .../.opencode/skills/mdlt-machinery/scripts/mdlt_lib.py -> parents[4] = 工程根
_REPO_ROOT = Path(__file__).resolve().parents[4]

_PROVIDER_FILE_NAME = "deepseekapi.md"

_CHECK_ORDER = (
    "target_identity",
    "port_reconcile",
    "agent_api",
    "route_agents",
    "provider_model_input",
    "resource",
)

_CHECK_CODES = {
    "target_identity": "target_unidentified",
    "port_reconcile": "port_mismatch",
    "agent_api": "agent_api",
    "route_agents": "route_agents",
    "provider_model_input": "provider_model_input",
    "resource": "resource",
}

_KEY_LINE_RE = re.compile(r"^\s*(?:api[_-]?key|key)\s*[:=]\s*(\S+)\s*$", re.IGNORECASE)
_MODEL_LINE_RE = re.compile(r"^\s*model[_]?id\s*[:=]\s*(\S+)\s*$", re.IGNORECASE)


# --------------------------------------------------------------------------
# 模块级 IO / 观测函数（唯一 monkeypatch 面）
# --------------------------------------------------------------------------
def _repo_root() -> Path:
    override = os.environ.get("EUREKA_MDLT_REPO_ROOT")
    if override:
        return Path(override)
    return _REPO_ROOT


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def _read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except Exception:
        return None


def _sha256_file(path):
    try:
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except Exception:
        return None


def _listen_owners(port):
    """返回该端口的全部 LISTEN owner PID（IPv4/IPv6 双栈去重，sorted）。

    不可得 -> []。禁止单取第一个。
    """
    if not isinstance(port, int) or isinstance(port, bool):
        return []
    owners = set()
    try:
        import psutil
    except Exception:
        return []
    try:
        for conn in psutil.net_connections(kind="inet"):
            laddr = getattr(conn, "laddr", None)
            if not laddr or getattr(laddr, "port", None) != port:
                continue
            if getattr(conn, "status", None) != psutil.CONN_LISTEN:
                continue
            pid = getattr(conn, "pid", None)
            if pid:
                owners.add(int(pid))
    except Exception:
        return []
    return sorted(owners)


def _http_get_json(url, timeout=HTTP_TIMEOUT_S, headers=None):
    """只读 GET（带 timeout，finally 关闭）。

    返回 {"status": int|None, "body": str, "json": obj|None, "error": str|None}。
    不抛出：无实例 / 拒连 -> status=None + error。
    """
    result = {"status": None, "body": "", "json": None, "error": None}
    resp = None
    try:
        req = urllib.request.Request(url, headers=dict(headers or {}))
        resp = urllib.request.urlopen(req, timeout=timeout)
        result["status"] = int(getattr(resp, "status", 0) or 0)
        body = resp.read().decode("utf-8", "replace")
        result["body"] = body[:2000]
        try:
            result["json"] = json.loads(body)
        except Exception:
            result["json"] = None
    except urllib.error.HTTPError as exc:
        result["status"] = int(getattr(exc, "code", 0) or 0)
        result["error"] = "HTTPError"
        try:
            result["body"] = exc.read().decode("utf-8", "replace")[:2000]
        except Exception:
            pass
        try:
            exc.close()
        except Exception:
            pass
    except Exception as exc:
        result["error"] = type(exc).__name__
    finally:
        if resp is not None:
            try:
                resp.close()
            except Exception:
                pass
    return result


def _probe_route(offset):
    """渲染层路由读回入口（需真实 UI 读回）。

    离线库不自动连 CDP：默认 None（未提供），调用方应自行读回后经
    target["route"] 注入；测试可 monkeypatch 本函数。
    """
    return None


def _probe_input(offset):
    """输入口读回入口（textarea / 发送按钮）。

    离线库不自动连 CDP：默认 None（未提供），调用方应经 target["input"] 注入；
    测试可 monkeypatch 本函数。
    """
    return None


def _avail_mb():
    try:
        import psutil

        return int(psutil.virtual_memory().available // (1024 * 1024))
    except Exception:
        pass
    try:
        import ctypes

        class _MemoryStatusEx(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = _MemoryStatusEx()
        stat.dwLength = ctypes.sizeof(_MemoryStatusEx)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return int(stat.ullAvailPhys // (1024 * 1024))
    except Exception:
        pass
    return None


def _self_rss_mb():
    try:
        import psutil

        return round(psutil.Process().memory_info().rss / 1048576.0, 1)
    except Exception:
        return None


# --------------------------------------------------------------------------
# 内部辅助（端口谱 / runtime_ports / provider 文件）
# --------------------------------------------------------------------------
def _validate_offset(offset):
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise ValueError("offset must be a non-negative int")


def _expected_ports(offset):
    _validate_offset(offset)
    return {
        "vite_port": VITE_BASE + offset,
        "cdp_port": CDP_BASE + offset,
        "api_port": API_BASE + offset,
    }


def _resolve_offset(target):
    """确定 run_preflight 使用的 offset。

    返回 (offset, source)：
    - 显式 ``target["offset"]``（非 bool 的 int）优先级最高 -> "explicit"；
    - 否则按端口谱反推（api-23333 / vite-5173 / cdp-9333，仅非 bool 的 int 参与），
      要求全部候选一致且 >=0 -> "inferred"；
    - 缺失 / 矛盾 / 为负 -> (None, "missing")。
    """
    explicit = target.get("offset")
    if isinstance(explicit, int) and not isinstance(explicit, bool):
        return explicit, "explicit"
    candidates = []
    for key, base in (("api_port", API_BASE), ("vite_port", VITE_BASE), ("cdp_port", CDP_BASE)):
        value = target.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            candidates.append(value - base)
    if candidates and len(set(candidates)) == 1 and candidates[0] >= 0:
        return candidates[0], "inferred"
    return None, "missing"


def _find_runtime_ports(offset):
    base = _repo_root() / "runtime"
    preferred = base / ("runtime_ports_dev-%d.json" % offset)
    if preferred.is_file():
        return preferred
    if not base.is_dir():
        return None
    for path in sorted(base.glob("runtime_ports*.json")):
        data = _read_json(path)
        if isinstance(data, dict) and data.get("spectrumOffset") == offset:
            return path
    return None


def _runtime_ports_for_offset(offset):
    """返回该 offset 的 runtime_ports 记录（附 _path）；无 -> None。"""
    path = _find_runtime_ports(offset)
    if path is None:
        return None
    data = _read_json(path)
    if not isinstance(data, dict):
        return None
    record = dict(data)
    record["_path"] = str(path)
    return record


def _provider_file_path():
    return _repo_root() / _PROVIDER_FILE_NAME


def _resolve_api_key(target):
    """解析桥 API 的 x-api-key —— 只从调用方注入源读取。

    来源（按优先级）：
      1. target["api_key"] / target["apiKey"]（驱动侧从 `apiServer.getStatus().config.apiKey` 注入）
      2. target["api_server_config"]["apiKey"]（getStatus 的 config 子对象原样注入）
    不可得 -> (None, "missing")。本函数不读密钥文件、不打印、不落盘。
    """
    if isinstance(target, dict):
        for name in ("api_key", "apiKey"):
            value = target.get(name)
            if isinstance(value, str) and value.strip():
                return value.strip(), "target.%s" % name
        config = target.get("api_server_config")
        if isinstance(config, dict):
            for name in ("apiKey", "api_key"):
                value = config.get(name)
                if isinstance(value, str) and value.strip():
                    return value.strip(), "target.api_server_config.%s" % name
    return None, "missing"


# --------------------------------------------------------------------------
# provider/model 绑定判定（L1 seed / L2 运行期 / L3 probe）
# --------------------------------------------------------------------------
SEED_FILE_NAME = "eureka_config_seed.json"
SEED_SCHEMA_VERSION = 1


def _seed_path(user_data_dir):
    if not user_data_dir:
        return None
    return os.path.join(str(user_data_dir), SEED_FILE_NAME)


def _read_seed(path):
    """只读解析 seed；不打印任何 key。返回 dict 或 None。"""
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _seed_binding(seed, provider_target):
    """L1：seed 存在性 + providers 计数/命中（只报 present/len，不回显 key）。"""
    out = {
        "seed_present": bool(seed),
        "seed_schema_version": None,
        "providers_count": 0,
        "provider_hit": False,
        "provider_target": provider_target,
        "default_model": None,
    }
    if not isinstance(seed, dict):
        return out
    out["seed_schema_version"] = seed.get("schemaVersion")
    llm = seed.get("llm") if isinstance(seed.get("llm"), dict) else {}
    providers = llm.get("providers") if isinstance(llm.get("providers"), list) else []
    out["providers_count"] = len(providers)
    ids = []
    for entry in providers:
        if isinstance(entry, dict):
            pid = entry.get("id") or entry.get("provider") or entry.get("name")
            if isinstance(pid, str):
                ids.append(pid)
    out["provider_ids"] = sorted(ids)
    out["provider_hit"] = any(str(provider_target).lower() in pid.lower() for pid in ids)
    default_model = llm.get("defaultModel")
    if isinstance(default_model, dict):
        out["default_model"] = default_model.get("model") or default_model.get("id")
    elif isinstance(default_model, str):
        out["default_model"] = default_model
    return out


def _seed_generator_available():
    """检测 start_dev.py 是否已提供 seed 生成能力（G-A 面）。只读探测，不自造第二套逻辑。"""
    path = os.path.join(str(_repo_root()), "start_dev.py")
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return SEED_FILE_NAME in fh.read()
    except Exception:
        return False


def _normalize_instance(instance):
    if isinstance(instance, int) and not isinstance(instance, bool):
        instance = {"offset": instance}
    if not isinstance(instance, dict):
        instance = {}
    out = dict(instance)
    user_data = out.get("user_data_dir")
    if not user_data and isinstance(out.get("offset"), int):
        try:
            resolved = resolve_target_identity(out["offset"])
            user_data = resolved.get("user_data_dir")
            out.setdefault("ports", {})
            out["ports"].setdefault("api", resolved.get("api_port"))
        except Exception:
            pass
    out["user_data_dir"] = user_data
    return out


def _validate_seed_payload(payload):
    if not isinstance(payload, dict):
        return "seed_payload_not_object"
    if payload.get("schemaVersion") != SEED_SCHEMA_VERSION:
        return "seed_schema_mismatch"
    llm = payload.get("llm")
    if not isinstance(llm, dict) or not isinstance(llm.get("providers"), list):
        return "seed_providers_missing"
    return None


def _runtime_binding(inst):
    """L2：运行期 agent.model 绑定（只读 HTTP；不可得则 reachable=False）。

    支持 inst["binding_probe"]（测试/离线注入）：
      {"health_status":200,"agents":[{"type":"eureka","model":"..."}],"ok":bool,"error":str}
    """
    provider_target = inst.get("provider") or inst.get("provider_id") or "deepseek"
    out = {
        "reachable": False,
        "agent_model_bound": False,
        "model_id": None,
        "agents": [],
        "provider_target": provider_target,
        "provider_match": False,
        "provider_derived": None,
        "source": "unavailable",
    }
    probe = inst.get("binding_probe")
    if isinstance(probe, dict):
        out["source"] = "binding_probe"
        out["reachable"] = True
        if probe.get("ok") is False and probe.get("error"):
            out["reachable"] = True
            out["error"] = str(probe.get("error"))[:120]
            return out
        agents = probe.get("agents") if isinstance(probe.get("agents"), list) else []
    else:
        ports = inst.get("ports") if isinstance(inst.get("ports"), dict) else {}
        api_port = inst.get("api_port") or ports.get("api")
        if not (isinstance(api_port, int) and not isinstance(api_port, bool) and api_port > 0):
            return out
        api_key, _key_source = _resolve_api_key(inst)
        headers = {"x-api-key": api_key} if api_key else None
        base = "http://127.0.0.1:%d" % api_port
        health = _http_get_json(base + "/health")
        agents_resp = _http_get_json(base + "/v1/agents", headers=headers)
        if health.get("status") is None and agents_resp.get("status") is None:
            return out
        out["reachable"] = True
        out["source"] = "/v1/agents"
        payload = agents_resp.get("json")
        agents = payload.get("data") if isinstance(payload, dict) and isinstance(payload.get("data"), list) else []
    models = [
        a.get("model") for a in agents
        if isinstance(a, dict) and a.get("type") == "eureka"
    ]
    out["agents"] = models
    bound_models = [m for m in models if isinstance(m, str) and m.strip()]
    out["agent_model_bound"] = bool(bound_models)
    if bound_models:
        model_id = bound_models[0]
        out["model_id"] = model_id
        derived = model_id.split(":", 1)[0] if ":" in model_id else model_id
        out["provider_derived"] = derived
        out["provider_match"] = (str(provider_target).lower() in derived.lower()) or (
            str(provider_target).lower() in model_id.lower()
        )
    return out


def ensure_provider_binding(instance):
    """开跑前绑定自检（不启实例、不造第二套 seed 逻辑）。

    判定顺序：**L2 运行期优先**（agent.model 非空 + provider 命中）→ L1 seed → 失败码。
    seed 已被首启消费删除但 L2 成立 → ok / action=bound_via_runtime（不得报 seed_missing）。

    返回 {"ok","action","blocked_code","remediation","seed_path","generator_available","binding"}。
    action ∈ {bound_via_runtime, bound, seed_present, seed_written, blocked}。
    """
    inst = _normalize_instance(instance)
    user_data = inst.get("user_data_dir")
    path = _seed_path(user_data)
    provider_target = inst.get("provider") or inst.get("provider_id") or "deepseek"
    result = {
        "ok": False,
        "action": "blocked",
        "blocked_code": None,
        "remediation": None,
        "seed_path": path,
        "generator_available": _seed_generator_available(),
        "binding": None,
    }

    existing = _read_seed(path)
    l1 = _seed_binding(existing, provider_target)
    l1["seed_path"] = path
    l2 = _runtime_binding(inst)
    binding = dict(l1)
    binding.update({
        "agent_model_bound": l2["agent_model_bound"],
        "model_id": l2["model_id"],
        "l2_source": l2["source"],
        "l2_reachable": l2["reachable"],
        "provider_match": l2["provider_match"],
        "provider_derived": l2["provider_derived"],
        "probe": "not_probed",
    })
    result["binding"] = binding

    # ---- L2 成立：最终 ok 以运行期绑定为准（seed 在不在都不影响）----
    if l2["agent_model_bound"]:
        if l2["provider_match"]:
            result["ok"] = True
            result["action"] = "bound" if l1["seed_present"] else "bound_via_runtime"
            return result
        result["blocked_code"] = "provider_absent"
        result["remediation"] = (
            "agent 已绑定模型 `%s`，但 provider 与目标 `%s` 不符：在 UI 改选目标 provider 的模型后复跑"
            % (l2["model_id"], provider_target)
        )
        return result

    # ---- L2 可达但不成立：按 L1 归因 ----
    if l2["reachable"]:
        if l2.get("error"):
            result["blocked_code"] = "probe_failed"
            result["remediation"] = "L2 查询失败（%s）：修器械后复跑，不得据此判产品红绿" % l2["error"]
        elif l1["seed_present"] and (l1["providers_count"] == 0 or not l1["provider_hit"]):
            result["blocked_code"] = "provider_absent"
            result["remediation"] = (
                "seed.llm.providers 未含目标 provider `%s`（当前 %d 条）：父实例配置后重播种，或 UI 内添加并启用"
                % (provider_target, l1["providers_count"])
            )
        else:
            result["blocked_code"] = "agent_unbound"
            result["remediation"] = (
                "eureka agent.model 为空（UI 弹「未绑定模型」）：在 #/agents 选择模型，"
                "或确保 seed.llm.defaultModel 指向已启用 provider 的模型后重启"
            )
        return result

    # ---- L2 不可达（实例未起）：只能按 L1 seed 前置 ----
    if existing is not None:
        result["ok"] = True
        result["action"] = "seed_present"
        return result

    payload = inst.get("seed_payload")
    problem = _validate_seed_payload(payload)
    if problem is None:
        if not (user_data and os.path.isdir(str(user_data))):
            result["blocked_code"] = "seed_missing"
            result["remediation"] = "userData 目录不可得（%s）；先确认实例路径" % (user_data or "None")
            return result
        try:
            tmp = str(path) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False)
            os.replace(tmp, path)
        except Exception as exc:  # noqa: BLE001
            result["blocked_code"] = "seed_missing"
            result["remediation"] = "seed 写入失败（%s）；检查 userData 目录权限" % type(exc).__name__
            return result
        result["ok"] = True
        result["action"] = "seed_written"
        result["binding"] = _seed_binding(payload, provider_target)
        return result

    result["blocked_code"] = "seed_missing"
    if result["generator_available"]:
        result["remediation"] = (
            "start_dev.py 已内建 seed 写入（spawn 时自动写 %s）：直接经 start_dev 起实例后复跑；"
            "或由调用方注入合法 seed_payload" % path
        )
    else:
        result["remediation"] = (
            "当前 start_dev.py 未提供 seed 生成（G-A 修复面）：实例须由 UI/EurekaInstanceLauncher spawn，"
            "或由调用方注入 schemaVersion=1 + llm.providers 的 seed_payload；不自行造第二套 seed 逻辑"
        )
    return result


# --------------------------------------------------------------------------
# 冻结接口 1：resolve_target_identity
# --------------------------------------------------------------------------
def resolve_target_identity(offset: int) -> dict:
    ports = _expected_ports(offset)
    vite_port = ports["vite_port"]
    cdp_port = ports["cdp_port"]
    api_port = ports["api_port"]

    reasons = []
    record = _runtime_ports_for_offset(offset)

    user_data_dir = None
    if isinstance(record, dict):
        raw = record.get("userData")
        paths = record.get("paths")
        if not raw and isinstance(paths, dict):
            raw = paths.get("userData")
        if raw:
            cand = Path(str(raw))
            if not cand.is_absolute():
                cand = _repo_root() / cand
            if cand.is_dir():
                user_data_dir = str(cand)
    if user_data_dir is None:
        convention = (
            _repo_root() / "runtime" / "instances" / ("dev-%d" % offset) / "userData"
        )
        if convention.is_dir():
            user_data_dir = str(convention)
    if user_data_dir is None:
        reasons.append("user_data_dir_unresolved")

    owners = _listen_owners(api_port)
    pid_owner = owners if owners else None
    if pid_owner is None:
        reasons.append("listen_owner_unavailable")

    runtime_sha = None
    if isinstance(record, dict) and record.get("_path"):
        runtime_sha = _sha256_file(record["_path"])
    if runtime_sha is None:
        reasons.append("runtime_ports_unavailable")

    payload = {
        "offset": offset,
        "vite_port": vite_port,
        "cdp_port": cdp_port,
        "api_port": api_port,
        "runtime_ports_sha256": runtime_sha,
        "user_data_dir": user_data_dir,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]

    result = {
        "vite_port": vite_port,
        "cdp_port": cdp_port,
        "api_port": api_port,
        "user_data_dir": user_data_dir,
        "pid_owner": pid_owner,
        "config_fingerprint": fingerprint,
    }
    if reasons:
        result["undecidable_reason"] = ";".join(reasons)
    return result


# --------------------------------------------------------------------------
# 冻结接口 2：bootstrap_provider
# --------------------------------------------------------------------------
def bootstrap_provider(model: str = DEFAULT_MODEL) -> dict:
    path = _provider_file_path()
    result = {
        "model": model,
        "api_key_present": False,
        "source_path": str(path),
        "model_matches": False,
    }

    text = _read_text(path)
    if text is None:
        result["undecidable_reason"] = "provider_file_missing"
        return result

    api_key_present = False
    file_model = None
    for line in text.splitlines():
        if not api_key_present:
            key_match = _KEY_LINE_RE.match(line)
            if key_match and key_match.group(1) and not key_match.group(1).startswith("<"):
                api_key_present = True
        model_match = _MODEL_LINE_RE.match(line)
        if model_match and model_match.group(1):
            file_model = model_match.group(1).strip().strip("\"'")

    result["api_key_present"] = bool(api_key_present)

    reasons = []
    if not api_key_present:
        reasons.append("api_key_missing")
    if file_model is None:
        reasons.append("modelid_unparsed")
    else:
        result["model_matches"] = (file_model == model)
        if not result["model_matches"]:
            reasons.append("model_mismatch:%s" % file_model)
    if reasons:
        result["undecidable_reason"] = ";".join(reasons)
    return result


# --------------------------------------------------------------------------
# 冻结接口 3：run_preflight
# --------------------------------------------------------------------------
def _extract_agent_models(agents_json):
    models = []
    if isinstance(agents_json, dict):
        for agent in agents_json.get("data") or []:
            if isinstance(agent, dict) and agent.get("type") == "eureka":
                models.append(agent.get("model") or "")
    return models


def run_preflight(target: dict) -> dict:
    if not isinstance(target, dict):
        target = {}

    wall_s = target.get("wall_s")
    if wall_s is None:
        wall_s = DEFAULT_WALL_S
    deadline = time.monotonic() + float(wall_s)

    checks = []
    ctx = {"agents_json": None}

    def _add(name, ok, detail):
        code = detail.get("blocked_code") if isinstance(detail, dict) else None
        checks.append({"name": name, "pass": bool(ok), "detail": detail, "blocked_code": code})

    offset, offset_source = _resolve_offset(target)
    api_port = target.get("api_port")

    def _check_target_identity():
        detail = {
            "offset": offset,
            "offset_source": offset_source,
            "offset_inferred": offset if offset_source == "inferred" else None,
        }
        if offset is None:
            detail["offset_inferred"] = None
            detail["reason"] = "offset_missing_or_inconsistent"
            return False, detail
        try:
            expected = _expected_ports(offset)
        except ValueError:
            detail["error"] = "invalid_offset"
            detail["reason"] = "offset_missing_or_inconsistent"
            return False, detail
        got = {
            "vite_port": target.get("vite_port"),
            "cdp_port": target.get("cdp_port"),
            "api_port": target.get("api_port"),
        }
        detail["expected"] = expected
        detail["target"] = got
        ok = True
        for key, expected_value in expected.items():
            value = got.get(key)
            if isinstance(value, bool) or not isinstance(value, int) or value != expected_value:
                ok = False
        return ok, detail

    def _check_port_reconcile():
        detail = {}
        ok = True
        if isinstance(offset, int) and not isinstance(offset, bool):
            try:
                record = _runtime_ports_for_offset(offset)
            except ValueError:
                record = None
        else:
            record = None
        record_ports = record.get("ports") if isinstance(record, dict) else None
        expected_triplet = {
            "vite": target.get("vite_port"),
            "cdp": target.get("cdp_port"),
            "api": target.get("api_port"),
        }
        projected = {
            key: (record_ports.get(key) if isinstance(record_ports, dict) else None)
            for key in ("vite", "cdp", "api")
        }
        missing = [key for key, value in projected.items() if value is None]
        conflicts = [
            key for key, value in projected.items()
            if value is not None and value != expected_triplet.get(key)
        ]
        detail["runtime_ports"] = projected if isinstance(record_ports, dict) else None
        detail["expected"] = expected_triplet
        detail["source_missing"] = missing
        detail["projection_complete"] = bool(isinstance(record_ports, dict) and not missing)
        detail["runtime_ports_match"] = bool(
            isinstance(record_ports, dict) and not missing and not conflicts
        )

        # 驱动侧二源（可选，显式注入）：渲染层 apiServerActualPort / 主进程 getStatus 口
        driver_sources = {}
        for label, key in (
            ("renderer_api_port", "api_server_actual_port"),
            ("main_getstatus_port", "main_getstatus_port"),
        ):
            value = target.get(key)
            if isinstance(value, int) and not isinstance(value, bool):
                driver_sources[label] = value
                if value != expected_triplet.get("api"):
                    conflicts.append("api:" + label)
        if driver_sources:
            detail["driver_sources"] = driver_sources
        if conflicts:
            detail["conflicts"] = conflicts

        owners = {}
        for key in ("vite_port", "cdp_port", "api_port"):
            port = target.get(key)
            owners[key] = _listen_owners(port) if isinstance(port, int) and not isinstance(port, bool) else []
        detail["listen_owners"] = owners

        if not isinstance(record_ports, dict):
            # 投影源整体缺失：无法对账（不是「cdp 单源缺失」）
            ok = False
        elif conflicts:
            ok = False
        # 缺失源不再单独判失配；只对「必须可得的源」要求 LISTEN owner
        owner_required = ["api_port"] + [
            key + "_port" for key in ("vite", "cdp") if projected.get(key) is not None
        ]
        owner_missing = [key for key in owner_required if not owners.get(key)]
        if owner_missing:
            detail["owner_missing"] = owner_missing
            ok = False
        return ok, detail

    def _check_agent_api():
        if not (isinstance(api_port, int) and not isinstance(api_port, bool) and api_port > 0):
            return False, {"error": "api_port_missing", "api_port": api_port, "blocked_code": "agent_api"}
        base = "http://127.0.0.1:%d" % api_port
        api_key, key_source = _resolve_api_key(target)
        headers = {"x-api-key": api_key} if api_key else None
        health = _http_get_json(base + "/health")
        agents = _http_get_json(base + "/v1/agents", headers=headers)
        ctx["agents_json"] = agents.get("json")
        agents_status = agents.get("status")
        agents_count = None
        if isinstance(agents.get("json"), dict):
            payload = agents["json"].get("data")
            agents_count = len(payload) if isinstance(payload, list) else None
        detail = {
            "health_status": health.get("status"),
            "health_error": health.get("error"),
            "agents_status": agents_status,
            "agents_error": agents.get("error"),
            "agents_count": agents_count,
            "auth_header_sent": bool(api_key),
            "key_source": key_source,
        }
        if agents_status in (401, 403):
            detail["blocked_code"] = (
                "agent_api_unauthorized" if api_key else "agent_api_key_missing"
            )
        elif api_key is None and health.get("status") == 200 and agents_status != 200:
            detail["blocked_code"] = "agent_api_key_missing"
        return (health.get("status") == 200 and agents_status == 200), detail

    def _check_route_agents():
        expected_route = target.get("route_expected") or DEFAULT_ROUTE
        route = target.get("route") or target.get("current_route")
        source = "target"
        if route is None:
            source = "probe"
            try:
                route = _probe_route(offset if isinstance(offset, int) else None)
            except Exception:
                route = None
        ok = isinstance(route, str) and expected_route in route
        return ok, {"route": route, "expected": expected_route, "source": source}

    def _check_provider_model_input():
        model = target.get("model") or DEFAULT_MODEL
        provider = bootstrap_provider(model)          # 兼容字段（不作为 ok 判据）
        inp = target.get("input")
        input_source = "target"
        if not isinstance(inp, dict):
            input_source = "probe"
            try:
                inp = _probe_input(offset if isinstance(offset, int) else None)
            except Exception:
                inp = None
        agent_models = _extract_agent_models(ctx.get("agents_json"))
        agent_model_bound = bool(agent_models) and all(bool(m) for m in agent_models)
        model_id = next((m for m in agent_models if m), None)

        provider_target = target.get("provider") or target.get("provider_id") or "deepseek"
        seed_path = _seed_path(target.get("user_data_dir"))
        if seed_path is None and isinstance(offset, int) and not isinstance(offset, bool):
            try:
                seed_path = _seed_path(resolve_target_identity(offset).get("user_data_dir"))
            except Exception:
                seed_path = None
        l1 = _seed_binding(_read_seed(seed_path), provider_target)
        l1["seed_path"] = seed_path

        probe = target.get("model_probe") or "not_probed"
        probe_ok = None
        if isinstance(probe, dict):
            probe_ok = bool(probe.get("ok"))
        elif probe not in ("not_probed", None):
            probe_ok = False

        textareas = 0
        send_enabled = 0
        if isinstance(inp, dict):
            try:
                textareas = int(inp.get("textareas_visible") or 0)
            except Exception:
                textareas = 0
            try:
                send_enabled = int(inp.get("send_enabled", inp.get("send_buttons_enabled")) or 0)
            except Exception:
                send_enabled = 0
        input_ok = textareas > 0 and send_enabled > 0

        blocked_code = None
        remediation = None
        if agent_model_bound:
            blocked_code = None
        elif probe_ok is False:
            blocked_code = "probe_failed"
            remediation = "model 探活失败：检查 provider key/网络后重试，或移除 target['model_probe'] 改由 L2 判定"
        elif not l1["seed_present"]:
            blocked_code = "seed_missing"
            remediation = (
                "实例 userData 缺 eureka_config_seed.json：由 start_dev spawn 前播种（G-A 修复面），"
                "或调用 mdlt_lib.ensure_provider_binding(instance) 并注入 seed_payload；"
                "已起实例也可在 UI #/agents 手动选模型后复跑"
            )
        elif l1["providers_count"] == 0 or not l1["provider_hit"]:
            blocked_code = "provider_absent"
            remediation = (
                "seed.llm.providers 未含目标 provider `%s`（当前 %d 条）：在父实例配置该 provider 后重播种，"
                "或 UI 内添加并启用该 provider" % (provider_target, l1["providers_count"])
            )
        else:
            blocked_code = "agent_unbound"
            remediation = (
                "seed 有 provider 但 eureka agent.model 为空（UI 弹「未绑定模型」）：在 #/agents 选择模型，"
                "或确保 seed.llm.defaultModel 指向已启用 provider 的模型后重启本实例"
            )

        binding = {
            "seed_present": l1["seed_present"],
            "seed_path": seed_path,
            "seed_schema_version": l1.get("seed_schema_version"),
            "providers_count": l1["providers_count"],
            "provider_hit": l1["provider_hit"],
            "provider_target": provider_target,
            "provider_ids": l1.get("provider_ids") or [],
            "default_model": l1.get("default_model"),
            "agent_model_bound": agent_model_bound,
            "model_id": model_id,
            "l2_source": "/v1/agents",
            "probe": probe if isinstance(probe, dict) else "not_probed",
            "probe_ok": probe_ok,
        }
        detail = {
            # 兼容键（既有调用方/断言继续可用）
            "api_key_present": bool(provider.get("api_key_present")),
            "model": model,
            "model_matches": bool(provider.get("model_matches")),
            "agent_models": agent_models,
            "agent_model_bound": agent_model_bound,
            "textareas_visible": textareas,
            "send_enabled": send_enabled,
            "input_source": input_source,
            "source_path": provider.get("source_path"),
            # 真绑定结构（新）
            "binding": binding,
            "blocked_code": blocked_code,
            "remediation": remediation,
            "fallback_used": None if agent_model_bound else "provider_file_modelid",
        }
        if provider.get("undecidable_reason"):
            detail["provider_reason"] = provider.get("undecidable_reason")
        return (agent_model_bound and input_ok), detail

    def _check_resource():
        try:
            avail_floor = int(target.get("avail_floor_mb", DEFAULT_AVAIL_FLOOR_MB))
        except Exception:
            avail_floor = DEFAULT_AVAIL_FLOOR_MB
        try:
            rss_limit = int(target.get("rss_limit_mb", DEFAULT_RSS_LIMIT_MB))
        except Exception:
            rss_limit = DEFAULT_RSS_LIMIT_MB
        avail = _avail_mb()
        rss = _self_rss_mb()
        ok = (
            avail is not None
            and rss is not None
            and avail >= avail_floor
            and rss < rss_limit
        )
        return ok, {
            "avail_mb": avail,
            "avail_floor_mb": avail_floor,
            "self_rss_mb": rss,
            "rss_limit_mb": rss_limit,
        }

    runners = {
        "target_identity": _check_target_identity,
        "port_reconcile": _check_port_reconcile,
        "agent_api": _check_agent_api,
        "route_agents": _check_route_agents,
        "provider_model_input": _check_provider_model_input,
        "resource": _check_resource,
    }

    for name in _CHECK_ORDER:
        if time.monotonic() > deadline:
            _add(name, False, {"error": "time_wall_exceeded"})
            continue
        try:
            ok, detail = runners[name]()
        except Exception as exc:  # 单检查异常不得炸整轮
            ok, detail = False, {"error": "check_exception:%s" % type(exc).__name__}
        _add(name, ok, detail)

    blocked_reason = None
    for check in checks:
        if not check["pass"]:
            blocked_reason = check.get("blocked_code") or _CHECK_CODES.get(check["name"], check["name"])
            break

    return {
        "ok": blocked_reason is None,
        "blocked_reason": blocked_reason,
        "checks": checks,
    }
