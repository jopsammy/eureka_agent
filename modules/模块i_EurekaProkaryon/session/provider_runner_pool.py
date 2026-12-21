"""P5：provider runner 池（多 provider 隔离 + variant→options + 热更新）。

职责（fc4）：
- 解析 provider 契约 ``providers.<p>.{base_url, api_key_env, models, variants,
  default_variant}``；契约形状非法 / 缺件 → :class:`ProviderContractError`
  （fail-closed，**绝不**回落 env 或其它 provider）；
- 按 provider 池化 :class:`ModelRunner`：同一 ``(provider, model_ref)`` 复用同一实例；
- ``resolve(provider, model_ref, variant)`` 返回 ``(runner, options)``（见
  :class:`ResolvedRunner`）：variant 映射为 provider 请求选项；
- 契约文件按 ``mtime_ns + size`` 热更新；重载原子换快照，**在途请求保留旧 runner**
  （调用方已持有的 runner 对象不受影响）；
- 密钥只从 env 读取（契约里的 ``api_key`` 一律忽略）；不写盘、不写日志、不回显；
- app 运行时写入的 key 覆盖文件（``<tempdir>/eureka-provider-keys-<tag>.json``，
  ``EUREKA_PROVIDER_KEYS_PATH`` 可覆盖）按 ``mtime_ns + size`` 热 overlay 到 env：
  文件变化即重建 runner，缺文件 / 坏 JSON fail-open，绝不打印 key。

错误语义复用 ``model_runner``：
- 契约缺件 / 未映射 → ``ProviderContractError``（逐条 typed code）；
- 未知 variant → 按 provider ``unknown_variant_policy``：``strict`` 抛
  ``provider_contract_variant_missing``；``fallback``（默认）降级到 ``default_variant``
  并留痕；``ignore`` 不套用 options；
- 缺密钥 → ``ModelBlockedError('model_credential_missing')``（发起任何请求前）。
"""

from __future__ import annotations

import copy
import json
import logging
import os
import tempfile
import threading
from dataclasses import dataclass, field
from typing import Any, Iterator

from local_model_sidecar import sidecar_signature
from provider_dialects import (
    CANONICAL_LEVELS,
    build_model_variants,
    capabilities as dialect_capabilities,
)
from model_runner import (
    DEFAULT_STREAM,
    DEFAULT_STREAM_IDLE_TIMEOUT_S,
    DEFAULT_TIMEOUT_S,
    DEFAULT_TTFT_TIMEOUT_S,
    ENV_ENABLED,
    ENV_STREAM,
    ENV_STREAM_IDLE_S,
    ENV_TIMEOUT_S,
    ENV_TTFT_S,
    ModelBlockedError,
    ModelRunner,
    ProviderContractError,
    _as_bool,
    _as_float,
    _extract_provider_model,
    _load_provider_contract,
    _parse_contract_custom_headers,
    _split_model_ref,
    expand_env_placeholders,
)


@dataclass(frozen=True)
class _ProviderSpec:
    """单个 provider 的**无密钥**结构快照（密钥始终只在 env）。"""

    name: str
    base_url: str
    api_key_env: str
    models: dict[str, str]
    variants: dict[str, dict[str, Any]] = field(default_factory=dict)
    default_variant: str | None = None
    # 未知 variant 策略：strict（抛错）/ fallback（默认，降级到 default_variant）/
    # ignore（不套用 options）。缺省 fallback——契约是单一真相源，但 agent 里的
    # 游离 variant 不应直接阻断启动。
    unknown_variant_policy: str = "fallback"
    # model 级覆盖（按契约 ref 索引）：model 级 > provider 级 > 内置方言表惰性补齐。
    model_variants: dict[str, dict[str, dict[str, Any]]] = field(default_factory=dict)
    model_default_variant: dict[str, str] = field(default_factory=dict)
    model_capabilities: dict[str, dict[str, Any]] = field(default_factory=dict)
    # 每模型合法上下文窗口（``limit.context``；仅正 int 收录，缺失/非法不收录→None）。
    model_context_limit: dict[str, int] = field(default_factory=dict)
    # 契约级方言开关（``dialect: false`` 可回退到旧行为）。
    dialect_enabled: bool = True
    # 传输通道：``chat``（默认，OpenAI 兼容 /chat/completions）/
    # ``responses``（OpenAI /responses；内置 openai-response provider）。
    # 旧契约缺省视为 chat，add-only 向后兼容。
    api: str = "chat"
    # 自定义请求头（已清洗/过滤保留头；add-only，缺省空）。
    headers: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ResolvedRunner:
    """``ProviderRunnerPool.resolve`` 的返回值；迭代时等价于 ``(runner, options)``。"""

    runner: ModelRunner
    options: dict[str, Any]
    provider: str
    model_ref: str
    variant: str | None = None  # = variant_applied（向后兼容）
    variant_requested: str | None = None
    variant_applied: str | None = None
    variant_fallback: dict[str, Any] | None = None
    # add-only：解析来源（model/provider/dialect/default/auto/none/fallback/ignore）、
    # 该档位近似理由、以及该 model 的能力声明（供 UI/诊断消费）。
    variant_source: str | None = None
    variant_approximate: str | None = None
    capabilities: dict[str, Any] = field(default_factory=dict)

    def __iter__(self) -> Iterator[Any]:
        yield self.runner
        yield self.options


_DEFAULT_INSTANCE_TAG = "default"


def provider_keys_path(env: dict | None = None) -> str:
    """解析 key 覆盖文件路径（``EUREKA_PROVIDER_KEYS_PATH`` 覆盖优先）。

    默认 ``<tempfile.gettempdir()>/eureka-provider-keys-<tag>.json``，
    ``tag = EUREKA_INSTANCE_TAG || 'default'``（与 app 侧同口径）。
    """
    source = dict(os.environ if env is None else env)
    override = str(source.get("EUREKA_PROVIDER_KEYS_PATH") or "").strip()
    if override:
        return override
    tag = str(source.get("EUREKA_INSTANCE_TAG") or "").strip() or _DEFAULT_INSTANCE_TAG
    return os.path.join(tempfile.gettempdir(), f"eureka-provider-keys-{tag}.json")


_CAPABILITY_KEYS = ("supported", "levels", "closable", "approximate", "source")


def _parse_variants(raw_variants: Any, provider_name: str,
                    scope: str) -> dict[str, dict[str, Any]]:
    """解析 provider / model 级 variants（对象形：档位名 -> options）。"""
    variants: dict[str, dict[str, Any]] = {}
    if raw_variants is None:
        return variants
    if not isinstance(raw_variants, dict):
        raise ProviderContractError(
            "provider_contract_invalid_shape",
            f"provider {provider_name} 的 {scope} variants 必须是 object")
    for variant_name, options in raw_variants.items():
        variant_key = str(variant_name).strip()
        if not variant_key or not isinstance(options, dict):
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {provider_name} 的 {scope} 存在非法 variant："
                f"{variant_name!r}")
        variants[variant_key] = dict(options)
    return variants


def _parse_capabilities(raw: Any, provider_name: str,
                        scope: str) -> dict[str, Any]:
    """解析可选的 capabilities 对象；未知键丢弃，已知键严格校验。"""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ProviderContractError(
            "provider_contract_invalid_shape",
            f"provider {provider_name} 的 {scope} capabilities 必须是 object")

    parsed: dict[str, Any] = {}
    if "supported" in raw:
        if not isinstance(raw["supported"], bool):
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {provider_name} 的 {scope} capabilities.supported "
                "必须是 bool")
        parsed["supported"] = raw["supported"]
    if "levels" in raw:
        levels = raw["levels"]
        if not isinstance(levels, list) or not all(
                isinstance(item, str) and item.strip() for item in levels):
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {provider_name} 的 {scope} capabilities.levels "
                "必须是非空字符串数组")
        parsed["levels"] = [item.strip() for item in levels]
    if "closable" in raw:
        if not isinstance(raw["closable"], bool):
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {provider_name} 的 {scope} capabilities.closable "
                "必须是 bool")
        parsed["closable"] = raw["closable"]
    if "approximate" in raw:
        approximate = raw["approximate"]
        if not isinstance(approximate, dict) or not all(
                isinstance(key, str) and key.strip() and isinstance(value, str)
                for key, value in approximate.items()):
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {provider_name} 的 {scope} capabilities.approximate "
                "必须是 string -> string object")
        parsed["approximate"] = {
            key.strip(): value for key, value in approximate.items()}
    if "source" in raw:
        if not isinstance(raw["source"], str) or not raw["source"].strip():
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {provider_name} 的 {scope} capabilities.source "
                "必须是非空字符串")
        parsed["source"] = raw["source"].strip()
    return parsed


def _merge_capabilities(base: dict[str, Any],
                        override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key in _CAPABILITY_KEYS:
        if key in override:
            merged[key] = (dict(override[key]) if key == "approximate"
                           else list(override[key]) if key == "levels"
                           else override[key])
    merged.setdefault("supported", False)
    merged.setdefault("levels", ["auto"])
    merged.setdefault("closable", False)
    merged.setdefault("approximate", {})
    merged.setdefault("source", "unknown")
    return merged


def _parse_dialect_enabled(raw: dict, provider_name: str) -> bool:
    value = raw.get("dialect", raw.get("dialect_enabled", True))
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("auto", "on", "enabled", "true"):
            return True
        if text in ("off", "disabled", "false", "none"):
            return False
    raise ProviderContractError(
        "provider_contract_invalid_shape",
        f"provider {provider_name} 的 dialect 非法：{value!r}"
        "（允许 bool 或 auto/on/enabled/off/disabled）")


def _effective_variants(spec: _ProviderSpec, ref_model: str,
                        provider_model: str) -> dict[str, dict[str, Any]]:
    """四层来源逐档 overlay：方言补缺 < provider 级 < model 级。"""
    variants: dict[str, dict[str, Any]] = {}
    if spec.dialect_enabled:
        variants.update(build_model_variants(spec.name, provider_model))
    variants.update(spec.variants)
    variants.update(spec.model_variants.get(ref_model, {}))
    return variants


def _capabilities_for(spec: _ProviderSpec, ref_model: str, provider_model: str,
                      effective: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """合并方言 / 契约 capabilities，并只保留实际可解析的 canonical 档位。"""
    if spec.dialect_enabled:
        base = dialect_capabilities(spec.name, provider_model)
    else:
        base = {
            "supported": False,
            "levels": ["auto"],
            "closable": False,
            "approximate": {},
            "source": "unknown",
        }
    merged = _merge_capabilities(base, spec.model_capabilities.get(ref_model, {}))
    explicit = [level for level in CANONICAL_LEVELS if level in effective]
    merged["levels"] = ["auto"] + explicit
    merged["supported"] = bool(explicit)
    merged["closable"] = bool(merged.get("closable")) and "off" in explicit
    approximate = merged.get("approximate") or {}
    merged["approximate"] = {
        level: reason for level, reason in approximate.items() if level in explicit}
    if not explicit:
        merged["levels"] = ["auto"]
        if merged.get("source") in (None, "", "unknown"):
            merged["source"] = "unknown"
    elif merged.get("source") in (None, "", "unknown"):
        merged["source"] = "contract"
    return merged


def _parse_context_limit(meta: Any) -> int | None:
    """解析 model 对象形 meta 的 ``limit.context``；仅合法正整数，否则 None。"""
    if not isinstance(meta, dict):
        return None
    limit = meta.get("limit")
    if not isinstance(limit, dict):
        return None
    value = limit.get("context")
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None
    return int(value)


def _parse_provider_specs(contract: dict) -> dict[str, _ProviderSpec]:
    """把契约根解析为按 provider 名索引的结构快照（不读取任何密钥）。"""
    providers = contract.get("providers")
    if not isinstance(providers, dict) or not providers:
        raise ProviderContractError(
            "provider_contract_invalid_shape",
            "provider 契约 providers 必须是非空 object")

    specs: dict[str, _ProviderSpec] = {}
    for raw_name, raw in providers.items():
        name = str(raw_name).strip()
        if not name:
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                "provider 契约 provider 名不得为空")
        if not isinstance(raw, dict):
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {name} 的定义必须是 object")

        base_url = raw.get("base_url")
        if not isinstance(base_url, str) or not base_url.strip():
            raise ProviderContractError(
                "provider_contract_base_missing",
                f"provider {name} 缺 base_url")

        key_env = raw.get("api_key_env")
        if not isinstance(key_env, str) or not key_env.strip():
            raise ProviderContractError(
                "provider_contract_key_env_missing",
                f"provider {name} 缺 api_key_env")

        models_raw = raw.get("models")
        if not isinstance(models_raw, dict):
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {name} 的 models 必须是 object")
        models: dict[str, str] = {}
        model_meta: dict[str, dict[str, Any]] = {}
        for ref_model, provider_model in models_raw.items():
            ref = str(ref_model).strip()
            resolved_model = _extract_provider_model(provider_model)
            if not ref or not resolved_model:
                raise ProviderContractError(
                    "provider_contract_invalid_shape",
                    f"provider {name} 存在非法模型映射：{ref_model!r}")
            models[ref] = resolved_model
            model_meta[ref] = provider_model \
                if isinstance(provider_model, dict) else {}
        if not models:
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {name} 的 models 不得为空")

        variants = _parse_variants(raw.get("variants"), name, "provider")

        default_variant_raw = raw.get("default_variant")
        default_variant: str | None = None
        if default_variant_raw is not None:
            if not isinstance(default_variant_raw, str) \
                    or not default_variant_raw.strip():
                raise ProviderContractError(
                    "provider_contract_invalid_shape",
                    f"provider {name} 的 default_variant 必须是非空字符串")
            default_variant = default_variant_raw.strip()
            if default_variant not in variants:
                raise ProviderContractError(
                    "provider_contract_variant_missing",
                    f"provider {name} 的 default_variant 未定义：{default_variant}")

        policy_raw = raw.get("unknown_variant_policy")
        if policy_raw is None:
            unknown_variant_policy = "fallback"
        else:
            if not isinstance(policy_raw, str) \
                    or policy_raw.strip() not in ("strict", "fallback", "ignore"):
                raise ProviderContractError(
                    "provider_contract_invalid_shape",
                    f"provider {name} 的 unknown_variant_policy 非法：{policy_raw!r}"
                    "（允许 strict|fallback|ignore）")
            unknown_variant_policy = policy_raw.strip()

        dialect_enabled = _parse_dialect_enabled(raw, name)

        api_raw = raw.get("api")
        if api_raw is None:
            api = "chat"
        elif isinstance(api_raw, str) and api_raw.strip() in ("chat", "responses"):
            api = api_raw.strip()
        else:
            raise ProviderContractError(
                "provider_contract_invalid_shape",
                f"provider {name} 的 api 非法：{api_raw!r}（允许 chat|responses）")

        custom_headers = _parse_contract_custom_headers(
            raw.get("headers"), name)

        model_variants: dict[str, dict[str, dict[str, Any]]] = {}
        model_default_variant: dict[str, str] = {}
        model_capabilities: dict[str, dict[str, Any]] = {}
        model_context_limit: dict[str, int] = {}
        for ref, meta in model_meta.items():
            context_limit = _parse_context_limit(meta)
            if context_limit is not None:
                model_context_limit[ref] = context_limit
            parsed_variants = _parse_variants(
                meta.get("variants"), name, f"模型 {ref}")
            if parsed_variants:
                model_variants[ref] = parsed_variants

            raw_model_default = meta.get("default_variant")
            if raw_model_default is not None:
                if not isinstance(raw_model_default, str) \
                        or not raw_model_default.strip():
                    raise ProviderContractError(
                        "provider_contract_invalid_shape",
                        f"provider {name} 的模型 {ref} default_variant "
                        "必须是非空字符串")
                model_default = raw_model_default.strip()
                own_variants = model_variants.get(ref, {})
                if model_default not in variants and model_default not in own_variants:
                    raise ProviderContractError(
                        "provider_contract_variant_missing",
                        f"provider {name} 的模型 {ref} default_variant 未定义："
                        f"{model_default}")
                model_default_variant[ref] = model_default

            parsed_capabilities = _parse_capabilities(
                meta.get("capabilities"), name, f"模型 {ref}")
            if parsed_capabilities:
                model_capabilities[ref] = parsed_capabilities

        specs[name] = _ProviderSpec(
            name=name,
            base_url=base_url.strip(),
            api_key_env=key_env.strip(),
            models=models,
            variants=variants,
            default_variant=default_variant,
            unknown_variant_policy=unknown_variant_policy,
            model_variants=model_variants,
            model_default_variant=model_default_variant,
            model_capabilities=model_capabilities,
            model_context_limit=model_context_limit,
            dialect_enabled=dialect_enabled,
            api=api,
            headers=custom_headers,
        )
    return specs


class ProviderRunnerPool:
    """按 provider 池化 ``ModelRunner``，并把 variant 解析为请求 options。"""

    def __init__(self, contract_path: str, env: dict | None = None) -> None:
        path = str(contract_path or "").strip()
        if not path:
            raise ProviderContractError("provider_contract_unreadable",
                                        "provider 契约路径为空")
        self.contract_path = path
        # ``None`` ⇒ 每次重载读取实时 os.environ；显式 dict 作为固定环境快照来源。
        self._env_source = env
        self._lock = threading.RLock()
        self._specs: dict[str, _ProviderSpec] | None = None
        self._runners: dict[tuple[str, str], ModelRunner] = {}
        self._signature: tuple | None = None
        self._generation = 0
        # key 覆盖文件：路径在构造期按 env 解析；签名/mtime 缓存供热 overlay。
        self.keys_path = provider_keys_path(self._env_source)
        self._keys_signature: tuple | None = None
        self._keys_overlay: dict[str, str] = {}

    # ------------------------------------------------------------- env / io
    def _key_file_signature(self) -> tuple | None:
        """key 覆盖文件 ``(mtime_ns, size)``；文件不存在 / 不可读 → ``None``。"""
        try:
            stat = os.stat(self.keys_path)
        except OSError:
            return None
        return (int(stat.st_mtime_ns), int(stat.st_size))

    def _keys_overlay_cached(self) -> dict[str, str]:
        """按 mtime/size 缓存 key overlay；缺失 / 坏 JSON / IO 异常一律 fail-open。"""
        signature = self._key_file_signature()
        if signature == self._keys_signature:
            return self._keys_overlay
        overlay: dict[str, str] = {}
        if signature is not None:
            try:
                with open(self.keys_path, "r", encoding="utf-8") as handle:
                    data = json.load(handle)
                if isinstance(data, dict):
                    for key, value in data.items():
                        if isinstance(key, str) and isinstance(value, str) and value:
                            overlay[key] = value
            except Exception:  # noqa: BLE001 - 缺失/坏 JSON/IO 一律忽略 overlay
                overlay = {}
        self._keys_signature = signature
        self._keys_overlay = overlay
        return overlay

    def _current_env(self) -> dict:
        env = dict(os.environ if self._env_source is None else self._env_source)
        overlay = self._keys_overlay_cached()
        if overlay:
            env.update(overlay)
        return env

    def _stat_signature(self) -> tuple:
        """契约 mtime/size + 本地端口 sidecar 签名 + key 覆盖文件签名。"""
        try:
            stat = os.stat(self.contract_path)
        except OSError as exc:
            raise ProviderContractError(
                "provider_contract_unreadable",
                f"provider 契约不可读：{self.contract_path}"
                f"（{type(exc).__name__}）") from None
        return (int(stat.st_mtime_ns), int(stat.st_size),
                sidecar_signature(self._current_env()),
                self._key_file_signature())

    # -------------------------------------------------------------- reload
    def _snapshot(self) -> dict[str, _ProviderSpec]:
        """按 mtime/size 判断是否重载；返回当前 provider 结构快照。"""
        with self._lock:
            signature = self._stat_signature()
            if self._specs is None or signature != self._signature:
                # 解析失败直接抛 typed error，不换快照（在途旧 runner 仍有效）。
                specs = _parse_provider_specs(
                    _load_provider_contract(self.contract_path))
                # 原子换快照：旧 runner 对象已发给调用方，其引用不受此处回收影响。
                self._specs = specs
                self._runners = {}
                self._signature = signature
                self._generation += 1
            return self._specs

    # --------------------------------------------------------------- runner
    def _runner_for(self, spec: _ProviderSpec, ref_model: str,
                    provider_model: str) -> ModelRunner:
        key = (spec.name, ref_model)
        with self._lock:
            existing = self._runners.get(key)
            if existing is not None:
                return existing
            env = self._current_env()
            runner = ModelRunner(
                api_key=env.get(spec.api_key_env) or "",
                base_url=expand_env_placeholders(spec.base_url, env),
                model=provider_model,
                timeout_s=_as_float(env.get(ENV_TIMEOUT_S), DEFAULT_TIMEOUT_S),
                ttft_timeout_s=_as_float(env.get(ENV_TTFT_S), DEFAULT_TTFT_TIMEOUT_S),
                stream_idle_timeout_s=_as_float(
                    env.get(ENV_STREAM_IDLE_S), DEFAULT_STREAM_IDLE_TIMEOUT_S),
                enabled=_as_bool(env.get(ENV_ENABLED), True),
                stream=_as_bool(env.get(ENV_STREAM), DEFAULT_STREAM),
                provider=spec.name,
                api=spec.api,
                headers=spec.headers,
            )
            self._runners[key] = runner
            return runner

    # -------------------------------------------------------- context limit
    def context_limit(self, provider: str, model_ref: str) -> int | None:
        """只读读取 ``(provider, model_ref)`` 的合法 ``limit.context``。

        ``model_ref`` 归一与 :meth:`resolve` 一致（裸 ref / ``provider/model`` /
        ``provider:model``）；缺失 / 非法 / provider 不匹配 / 契约不可读 → ``None``
        （**不默认兜底**、不硬编码窗口表）。不检查密钥、不创建 runner。
        """
        provider_name = str(provider or "").strip()
        text = str(model_ref or "").strip()
        if not provider_name or not text:
            return None
        try:
            specs = self._snapshot()
        except ProviderContractError:
            return None
        spec = specs.get(provider_name)
        if spec is None:
            return None
        if ":" in text or "/" in text:
            try:
                ref_provider, ref_model = _split_model_ref(text)
            except ProviderContractError:
                return None
            if ref_provider != provider_name:
                return None
            text = ref_model
        value = spec.model_context_limit.get(text)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            return None
        return int(value)

    # -------------------------------------------------------------- resolve
    def resolve(self, provider: str, model_ref: str,
                variant: str | None = None) -> ResolvedRunner:
        """解析 ``provider`` + ``model_ref`` + ``variant`` → runner + options。

        ``model_ref`` 允许裸 ref（``deepseek-v4-flash``）或全形（``provider/model``、
        ``provider:model``）；全形前缀必须与 ``provider`` 一致，**不回落其它 provider**。

        ``variant`` 的解析优先级（四层 + auto）：

        - 显式 ``"auto"`` ⇒ 空 options，**跳过** ``default_variant``；
        - 空（``None`` / ``""``）⇒ model ``default_variant`` > provider
          ``default_variant`` > 空（旧行为保留）；
        - model 级 variants > provider 级 variants > ``provider_dialects`` 惰性补齐；
        - 未知 variant 的行为由 provider ``unknown_variant_policy`` 决定：
          ``strict``（抛 typed error）/ ``fallback``（默认，降级到 model/provider
          default 或 ``{}`` 并留痕）/ ``ignore``（不套用 options）。

        缺密钥在**此处**即抛 :class:`ModelBlockedError`（fail-closed，零请求）。
        """
        provider_name = str(provider or "").strip()
        if not provider_name:
            raise ProviderContractError(
                "provider_contract_ref_invalid", "provider 不得为空")

        specs = self._snapshot()
        spec = specs.get(provider_name)
        if spec is None:
            raise ProviderContractError(
                "provider_contract_provider_missing",
                f"provider 契约中不存在 provider：{provider_name}")

        text = str(model_ref or "").strip()
        if not text:
            raise ProviderContractError(
                "provider_contract_ref_invalid", "model_ref 不得为空")
        if ":" in text or "/" in text:
            ref_provider, ref_model = _split_model_ref(text)
            if ref_provider != provider_name:
                raise ProviderContractError(
                    "provider_contract_ref_invalid",
                    f"model_ref 的 provider 前缀（{ref_provider}）"
                    f"与请求 provider（{provider_name}）不一致")
            text = ref_model

        provider_model = spec.models.get(text)
        if not isinstance(provider_model, str) or not provider_model.strip():
            raise ProviderContractError(
                "provider_contract_model_missing",
                f"provider {provider_name} 未映射模型：{text}")

        provider_model = provider_model.strip()
        raw_requested = "" if variant is None else str(variant).strip()
        effective = _effective_variants(spec, text, provider_model)
        capabilities = _capabilities_for(spec, text, provider_model, effective)
        (options, applied_variant, fallback_info,
         variant_source, variant_approximate) = self._resolve_variant(
            spec, text, provider_model, variant, effective, capabilities)
        if isinstance(fallback_info, dict) and fallback_info.get("policy") == "fallback":
            logging.getLogger(__name__).warning(
                "provider variant fallback: provider=%s model=%s requested=%s"
                " applied=%s policy=%s",
                provider_name, text, fallback_info.get("requested"),
                fallback_info.get("applied"), fallback_info.get("policy"))

        runner = self._runner_for(spec, text, provider_model)
        if runner.blocked_reason is not None:
            raise ModelBlockedError(
                runner.blocked_reason,
                f"provider {provider_name} 模型面被阻断；不得伪造模型结果")

        return ResolvedRunner(
            runner=runner,
            options=options,
            provider=provider_name,
            model_ref=text,
            variant=applied_variant,
            variant_requested=(raw_requested or None),
            variant_applied=applied_variant,
            variant_fallback=fallback_info,
            variant_source=variant_source,
            variant_approximate=variant_approximate,
            capabilities=capabilities,
        )

    @staticmethod
    def _resolve_variant(spec: _ProviderSpec, ref_model: str, provider_model: str,
                         variant: str | None,
                         effective: dict[str, dict[str, Any]],
                         capabilities: dict[str, Any]) \
            -> tuple[dict[str, Any], str | None, dict[str, Any] | None,
                     str, str | None]:
        """把 variant 解析为五元组：

        ``(options, applied_variant, fallback_info, variant_source,
        variant_approximate)``。

        优先级：显式 ``auto``（空 options，跳过 default_variant）> 空 variant 走
        model/provider ``default_variant`` > model 级 > provider 级 > 方言惰性补齐 >
        未知 variant 策略。``effective`` 已由调用方按四层 overlay 计算。
        """
        requested = "" if variant is None else str(variant).strip()
        if requested == "auto":
            return {}, "auto", None, "auto", None
        if not requested:
            model_default = spec.model_default_variant.get(ref_model)
            if model_default is not None:
                requested = model_default
            elif spec.default_variant is not None:
                requested = spec.default_variant
            else:
                return {}, None, None, "none", None

        options = effective.get(requested)
        if options is not None:
            if requested in spec.model_variants.get(ref_model, {}):
                source = "model"
            elif requested in spec.variants:
                source = "provider"
            else:
                source = "dialect"
            approximate = (capabilities.get("approximate") or {}).get(requested)
            return copy.deepcopy(options), requested, None, source, approximate

        # 未知 variant（四层均未命中）
        policy = spec.unknown_variant_policy
        if policy == "strict":
            raise ProviderContractError(
                "provider_contract_variant_missing",
                f"provider {spec.name} 未定义 variant：{requested}")
        if policy == "ignore":
            return {}, None, {"requested": requested, "applied": None,
                              "policy": "ignore"}, "ignore", None
        # fallback（默认）：降级到 model / provider default（可能 None）
        applied = (spec.model_default_variant.get(ref_model)
                   or spec.default_variant)
        applied_options = effective.get(applied) if applied is not None else None
        return (
            copy.deepcopy(applied_options) if applied_options is not None else {},
            applied,
            {"requested": requested, "applied": applied, "policy": "fallback"},
            "fallback",
            None,
        )

    # --------------------------------------------------------------- status
    def status(self) -> dict:
        """可观测状态（**绝不含**密钥/密钥长度/指纹）。"""
        with self._lock:
            specs = self._snapshot()
            generation = self._generation
        env = self._current_env()
        providers: dict[str, dict] = {}
        for name, spec in specs.items():
            try:
                displayed_base_url = expand_env_placeholders(spec.base_url, env)
            except ProviderContractError:
                # 占位符未注入时状态面仍可读（显示原文），不因观测面抛错。
                displayed_base_url = spec.base_url
            providers[name] = {
                "base_url": displayed_base_url,
                "models": sorted(spec.models),
                "variants": sorted(spec.variants),
                "default_variant": spec.default_variant,
                "unknown_variant_policy": spec.unknown_variant_policy,
                "dialect_enabled": spec.dialect_enabled,
                "model_variants": {
                    ref: [level for level in CANONICAL_LEVELS
                          if level in model_variants]
                    for ref, model_variants in sorted(spec.model_variants.items())
                    if model_variants
                },
                "model_default_variant": dict(spec.model_default_variant),
                "model_capabilities": {
                    ref: _capabilities_for(
                        spec, ref, spec.models[ref],
                        _effective_variants(spec, ref, spec.models[ref]))
                    for ref in sorted(spec.models)
                },
                "credential_present": bool(env.get(spec.api_key_env)),
            }
        return {
            "contract_path": self.contract_path,
            "generation": generation,
            "providers": providers,
        }
