# -*- coding: utf-8 -*-
"""f45 P4：provider 契约唯一写者（桥侧）。

职责（FC14 / V2=A）：
- 接收 GUI 有效供应商目录（providers / models / variants 描述），规范化为
  核可消费的 provider 契约；
- 目标契约形状::

      {"providers": {"<provider>": {
          "base_url": "<url>",
          "api_key_env": "<ENV_NAME>",
          "models": {"<ref>": "<providerModel>"},
          "variants": {"<variant>": {"<option>": <value>}},
          "default_variant": "<variant>" | null
      }}}

- **原子写**：进程内线程锁 + 跨进程文件锁 + 唯一 temp + flush + fsync +
  ``os.replace``；读者永远看不到半份 JSON；
- **非法内容不改原文件**：全部校验 + 序列化在任何落盘 IO 之前完成；校验失败
  直接抛 :class:`ProviderCatalogError`，目标文件保持原样；
- **绝不落密钥**：只复制白名单字段；``api_key`` / ``apiKey`` / ``token`` 等
  密钥字段一律不读取、不写盘，契约里只保存 **环境变量名**（``api_key_env``）；
  ``api_key_env`` 必须形如合法环境变量名，绝不把密钥值冒充 env 名写盘。

目标路径：``EUREKA_PROVIDER_CONTRACT``；缺省 =
``modules/模块i_EurekaProkaryon/contracts/provider_contract.json``。
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import time
from typing import Any, Iterator

ENV_CONTRACT_PATH = "EUREKA_PROVIDER_CONTRACT"
_DEFAULT_RELATIVE = ("模块i_EurekaProkaryon", "contracts", "provider_contract.json")

_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

# 密钥字段名（provider 级忽略、variant options 级剔除；绝不写盘）
_SECRET_FIELD_NAMES = frozenset({
    "api_key", "apikey", "api_secret", "apisecret", "secret",
    "password", "passwd", "authorization", "auth_token", "accesstoken",
    "access_token", "token",
})

_REPLACE_RETRIES = 12
_REPLACE_RETRY_SLEEP_S = 0.02
_LOCK_RETRY_SLEEP_S = 0.01
_DEFAULT_LOCK_TIMEOUT_S = 10.0

# 进程内按路径共享的线程锁（跨 ProviderCatalogLock 实例生效）
_PATH_LOCKS: dict[str, threading.Lock] = {}
_PATH_LOCKS_GUARD = threading.Lock()


class ProviderCatalogError(Exception):
    """provider 目录非法或写入失败（fail-closed）。

    ``code`` 为闭集字符串；``message`` 只含结构性信息（路径 / provider 名 /
    字段名），**绝不包含密钥值**。
    """

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


# ---------------------------------------------------------------------------
# 路径解析
# ---------------------------------------------------------------------------


def default_contract_path() -> str:
    """模块i 的 provider 契约缺省路径。"""
    module_dir = os.path.dirname(os.path.abspath(__file__))
    modules_root = os.path.dirname(module_dir)
    return os.path.join(modules_root, *_DEFAULT_RELATIVE)


def resolve_contract_path(env: dict | None = None,
                          explicit: str | None = None) -> str:
    """解析目标路径：显式参数 > ``EUREKA_PROVIDER_CONTRACT`` > 缺省。"""
    if explicit is not None and str(explicit).strip():
        return os.path.abspath(str(explicit).strip())
    source = os.environ if env is None else env
    raw = str(source.get(ENV_CONTRACT_PATH) or "").strip()
    if raw:
        return os.path.abspath(raw)
    return default_contract_path()


# ---------------------------------------------------------------------------
# 规范化 / 校验
# ---------------------------------------------------------------------------


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _pick(mapping: dict, keys: tuple[str, ...]) -> Any:
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


def _iter_provider_entries(raw: Any) -> Iterator[dict]:
    if isinstance(raw, list):
        for item in raw:
            if not isinstance(item, dict):
                raise ProviderCatalogError(
                    "provider_catalog_invalid_shape",
                    "providers 列表元素必须是 object")
            yield item
        return
    if isinstance(raw, dict):
        # 单 provider 描述（直接含 name/base_url 等）
        if any(key in raw for key in (
                "name", "id", "provider", "provider_id", "providerId",
                "base_url", "baseUrl", "apiHost", "api_host")):
            yield raw
            return
        for name, entry in raw.items():
            if not isinstance(entry, dict):
                raise ProviderCatalogError(
                    "provider_catalog_invalid_shape",
                    f"provider {name!r} 的定义必须是 object")
            merged = dict(entry)
            merged.setdefault("name", name)
            yield merged
        return
    raise ProviderCatalogError(
        "provider_catalog_invalid_shape",
        "providers 必须是 list 或 object")


def _provider_name(entry: dict) -> str:
    name = _text(_pick(entry, (
        "name", "id", "provider", "provider_id", "providerId")))
    if not name:
        raise ProviderCatalogError(
            "provider_catalog_provider_missing", "provider 缺少 name/id")
    return name


def _provider_base_url(entry: dict, name: str) -> str:
    base_url = _text(_pick(entry, (
        "base_url", "baseUrl", "baseURL", "apiHost", "api_host", "url")))
    if not base_url:
        raise ProviderCatalogError(
            "provider_catalog_base_missing", f"provider {name} 缺少 base_url")
    return base_url


def _provider_key_env(entry: dict, name: str) -> str:
    # 只认「环境变量名」字段；绝不以 api_key / apiKey 的值充当 env 名。
    key_env = _text(_pick(entry, (
        "api_key_env", "apiKeyEnv", "key_env", "keyEnv",
        "env_key", "envKey", "api_key_name", "apiKeyName")))
    if not key_env:
        raise ProviderCatalogError(
            "provider_catalog_key_env_missing",
            f"provider {name} 缺少 api_key_env（只写 env 名，不写密钥）")
    if not _ENV_NAME_RE.match(key_env):
        # 不回显 key_env 原值，防止把密钥写进异常文本
        raise ProviderCatalogError(
            "provider_catalog_api_key_env_invalid",
            f"provider {name} 的 api_key_env 不是合法环境变量名"
            "（必须只写 env 名，绝不写密钥值）")
    return key_env


# model 对象取值键（provider 真实模型名）：`{model|ref|provider_model|...: <str>}`。
_MODEL_NAME_KEYS = (
    "model", "ref", "provider_model", "providerModel",
    "target_model", "targetModel", "value", "mapped", "id", "name",
)


def _extract_model_name(raw_model: Any) -> str:
    """从 model 值（字符串或对象）抽取 provider 模型名；无有效值返回空串。"""
    if isinstance(raw_model, str):
        return raw_model.strip()
    if isinstance(raw_model, dict):
        for key in _MODEL_NAME_KEYS:
            value = raw_model.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return ""


def _normalize_limit(raw_model: Any, name: str, detail: str) -> dict | None:
    """对象形 ``limit`` 归一：仅保留合法正整数 ``context``。

    - 字符串 / 无 limit / ``context`` 缺失或 ``None`` → ``None``（未知，不伪造）；
    - ``limit`` 存在但非 object，或 ``context`` 存在但非 int / bool / 非正整数
      → :class:`ProviderCatalogError`（fail-closed，不静默丢弃）。
    """
    if not isinstance(raw_model, dict):
        return None
    if "limit" not in raw_model or raw_model.get("limit") is None:
        return None
    raw_limit = raw_model.get("limit")
    if not isinstance(raw_limit, dict):
        raise ProviderCatalogError(
            "provider_catalog_limit_invalid",
            f"provider {name} 的 {detail} limit 必须是 object")
    if "context" not in raw_limit or raw_limit.get("context") is None:
        return None
    context = raw_limit.get("context")
    if isinstance(context, bool) or not isinstance(context, int) or context <= 0:
        raise ProviderCatalogError(
            "provider_catalog_limit_invalid",
            f"provider {name} 的 {detail} limit.context 必须是正整数")
    return {"context": context}


def _normalize_model_capabilities(raw: Any, name: str,
                                  detail: str) -> dict | None:
    """校验并保留 model 级 capabilities 五键（未知键丢弃）。"""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ProviderCatalogError(
            "provider_catalog_capabilities_invalid",
            f"provider {name} 的 {detail} capabilities 必须是 object")

    capabilities: dict[str, Any] = {}
    if "supported" in raw:
        if not isinstance(raw["supported"], bool):
            raise ProviderCatalogError(
                "provider_catalog_capabilities_invalid",
                f"provider {name} 的 {detail} capabilities.supported 必须是 bool")
        capabilities["supported"] = raw["supported"]
    if "levels" in raw:
        levels = raw["levels"]
        if not isinstance(levels, list) or not all(
                isinstance(item, str) and item.strip() for item in levels):
            raise ProviderCatalogError(
                "provider_catalog_capabilities_invalid",
                f"provider {name} 的 {detail} capabilities.levels "
                "必须是非空字符串数组")
        capabilities["levels"] = [item.strip() for item in levels]
    if "closable" in raw:
        if not isinstance(raw["closable"], bool):
            raise ProviderCatalogError(
                "provider_catalog_capabilities_invalid",
                f"provider {name} 的 {detail} capabilities.closable 必须是 bool")
        capabilities["closable"] = raw["closable"]
    if "approximate" in raw:
        approximate = raw["approximate"]
        if not isinstance(approximate, dict) or not all(
                isinstance(key, str) and key.strip() and isinstance(value, str)
                for key, value in approximate.items()):
            raise ProviderCatalogError(
                "provider_catalog_capabilities_invalid",
                f"provider {name} 的 {detail} capabilities.approximate "
                "必须是 string -> string object")
        capabilities["approximate"] = {
            key.strip(): value for key, value in approximate.items()}
    if "source" in raw:
        if not isinstance(raw["source"], str) or not raw["source"].strip():
            raise ProviderCatalogError(
                "provider_catalog_capabilities_invalid",
                f"provider {name} 的 {detail} capabilities.source 必须是非空字符串")
        capabilities["source"] = raw["source"].strip()
    return capabilities


def _normalized_model_value(raw_model: dict, model: str, name: str,
                            detail: str,
                            provider_variants: dict[str, Any] | None = None) -> dict:
    """对象形 model 值：保留 model/limit/variants/default_variant/capabilities。"""
    value: dict[str, Any] = {"model": model}
    limit = _normalize_limit(raw_model, name, detail)
    if limit is not None:
        value["limit"] = limit

    raw_variants = raw_model.get("variants")
    variants: dict[str, dict[str, Any]] = {}
    if raw_variants is not None:
        if not isinstance(raw_variants, dict):
            raise ProviderCatalogError(
                "provider_catalog_variants_invalid",
                f"provider {name} 的 {detail} variants 必须是 object")
        for variant_name, options in raw_variants.items():
            variant = _text(variant_name)
            if not variant:
                raise ProviderCatalogError(
                    "provider_catalog_variants_invalid",
                    f"provider {name} 的 {detail} 存在空 variant 名")
            variants[variant] = _sanitize_options(options, name)
        value["variants"] = variants

    raw_default = raw_model.get("default_variant")
    if raw_default is not None:
        if not isinstance(raw_default, str) or not raw_default.strip():
            raise ProviderCatalogError(
                "provider_catalog_default_variant_invalid",
                f"provider {name} 的 {detail} default_variant 必须是非空字符串")
        default_variant = raw_default.strip()
        declared = dict(provider_variants or {})
        declared.update(variants)
        if default_variant not in declared:
            raise ProviderCatalogError(
                "provider_catalog_default_variant_invalid",
                f"provider {name} 的 {detail} default_variant 未定义："
                f"{default_variant}")
        value["default_variant"] = default_variant

    capabilities = _normalize_model_capabilities(
        raw_model.get("capabilities"), name, detail)
    if capabilities is not None:
        value["capabilities"] = capabilities
    return value


def _normalize_models(raw_models: Any, name: str,
                      provider_variants: dict[str, Any] | None = None
                      ) -> dict[str, Any]:
    if raw_models is None:
        raise ProviderCatalogError(
            "provider_catalog_models_missing", f"provider {name} 缺少 models")

    models: dict[str, Any] = {}
    if isinstance(raw_models, dict):
        for raw_ref, raw_model in raw_models.items():
            ref = _text(raw_ref)
            model = _extract_model_name(raw_model)
            if not ref or not model:
                raise ProviderCatalogError(
                    "provider_catalog_models_invalid",
                    f"provider {name} 存在非法模型映射")
            if isinstance(raw_model, dict):
                # 对象形：保留 provider 模型名 + limit + model 级思考字段
                models[ref] = _normalized_model_value(
                    raw_model, model, name, f"模型 {ref}", provider_variants)
            else:
                # 字符串形：保持字符串（向后兼容）
                models[ref] = model
    elif isinstance(raw_models, list):
        for index, item in enumerate(raw_models):
            if isinstance(item, str):
                ref = _text(item)
                model = ref
            elif isinstance(item, dict):
                ref = _text(_pick(item, (
                    "ref", "id", "name", "model_ref", "modelRef", "key")))
                model = _text(_pick(item, (
                    "provider_model", "providerModel", "target_model",
                    "targetModel", "model", "value", "mapped"))) or ref
            else:
                raise ProviderCatalogError(
                    "provider_catalog_models_invalid",
                    f"provider {name} 的 models[{index}] 非法")
            if not ref or not model:
                raise ProviderCatalogError(
                    "provider_catalog_models_invalid",
                    f"provider {name} 的 models[{index}] 缺少 ref/model")
            if isinstance(item, dict):
                value = _normalized_model_value(
                    item, model, name, f"models[{index}]", provider_variants)
                # 旧形状兼容：列表形对象若无 limit / 思考字段，仍输出字符串。
                models[ref] = model if set(value) == {"model"} else value
            else:
                models[ref] = model
    else:
        raise ProviderCatalogError(
            "provider_catalog_models_invalid",
            f"provider {name} 的 models 必须是 object 或 list")

    if not models:
        raise ProviderCatalogError(
            "provider_catalog_models_missing", f"provider {name} 的 models 不得为空")
    return models


def _sanitize_options(options: Any, name: str) -> dict[str, Any]:
    if options is None:
        return {}
    if not isinstance(options, dict):
        raise ProviderCatalogError(
            "provider_catalog_variants_invalid",
            f"provider {name} 的 variant options 必须是 object")
    cleaned: dict[str, Any] = {}
    for key, value in options.items():
        if not isinstance(key, str) or not key.strip():
            raise ProviderCatalogError(
                "provider_catalog_variants_invalid",
                f"provider {name} 的 variant option 名非法")
        if key.strip().lower() in _SECRET_FIELD_NAMES:
            # 密钥类选项绝不落盘（静默剔除，保证不泄漏）
            continue
        cleaned[key] = value
    return cleaned


def _normalize_variants(raw_variants: Any,
                        name: str) -> dict[str, dict[str, Any]]:
    if raw_variants is None:
        return {}
    variants: dict[str, dict[str, Any]] = {}

    if isinstance(raw_variants, dict):
        for raw_name, raw_options in raw_variants.items():
            variant = _text(raw_name)
            if not variant:
                raise ProviderCatalogError(
                    "provider_catalog_variants_invalid",
                    f"provider {name} 存在空 variant 名")
            variants[variant] = _sanitize_options(raw_options, name)
        return variants

    if isinstance(raw_variants, list):
        for index, item in enumerate(raw_variants):
            if isinstance(item, str):
                variant = _text(item)
                options: Any = {}
            elif isinstance(item, dict):
                variant = _text(_pick(item, (
                    "name", "id", "variant", "key")))
                options = item.get("options")
                if options is None:
                    options = item.get("option")
                if options is None:
                    leftovers = {
                        key: value for key, value in item.items()
                        if key not in ("name", "id", "variant", "key",
                                       "options", "option")
                    }
                    options = leftovers
            else:
                raise ProviderCatalogError(
                    "provider_catalog_variants_invalid",
                    f"provider {name} 的 variants[{index}] 非法")
            if not variant:
                raise ProviderCatalogError(
                    "provider_catalog_variants_invalid",
                    f"provider {name} 的 variants[{index}] 缺少 variant 名")
            variants[variant] = _sanitize_options(options, name)
        return variants

    raise ProviderCatalogError(
        "provider_catalog_variants_invalid",
        f"provider {name} 的 variants 必须是 object 或 list")


def _provider_default_variant(entry: dict, name: str,
                              variants: dict[str, Any]) -> str | None:
    raw = _pick(entry, ("default_variant", "defaultVariant", "default"))
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None
    if not isinstance(raw, str):
        raise ProviderCatalogError(
            "provider_catalog_default_variant_invalid",
            f"provider {name} 的 default_variant 必须是字符串")
    default_variant = raw.strip()
    if default_variant not in variants:
        raise ProviderCatalogError(
            "provider_catalog_default_variant_invalid",
            f"provider {name} 的 default_variant 未定义：{default_variant}")
    return default_variant


_HEADER_NAME_RE = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
_RESERVED_HEADERS = frozenset({
    "authorization", "proxy-authorization", "host", "content-length",
    "content-type", "transfer-encoding", "connection", "upgrade", "te", "trailer",
})


def _provider_headers(entry: dict, name: str) -> dict[str, str]:
    """规范化 provider 自定义请求头（``headers`` / ``extra_headers`` 别名）。

    非法形状（非 object，或 key/value 非 string）→ typed error（消息不含值）；
    非法名 / 值含 CR·LF·NUL / 保留头 → 丢弃；非空才由调用方写入契约。
    """
    raw: Any = None
    if entry.get("headers") is not None:
        raw = entry.get("headers")
    elif entry.get("extra_headers") is not None:
        raw = entry.get("extra_headers")
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ProviderCatalogError(
            "provider_catalog_invalid_shape",
            f"provider {name} 的 headers 必须是 object")
    for key, value in raw.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise ProviderCatalogError(
                "provider_catalog_invalid_shape",
                f"provider {name} 的 headers 必须是 string -> string object")
    cleaned: dict[str, str] = {}
    for key, value in raw.items():
        # fullmatch（非 `$`）：Python `$` 会匹配末尾 \n 之前，trailing-LF 名必须拒绝。
        if _HEADER_NAME_RE.fullmatch(key) is None:
            continue
        if "\r" in value or "\n" in value or "\x00" in value:
            continue
        if key.lower() in _RESERVED_HEADERS:
            continue
        cleaned[key] = value
    return cleaned


def normalize_catalog(catalog: Any) -> dict:
    """把 GUI 有效供应商目录规范化为 provider 契约（纯函数，无 IO）。"""
    if isinstance(catalog, (bytes, bytearray)):
        catalog = bytes(catalog).decode("utf-8", "replace")
    if isinstance(catalog, str):
        try:
            catalog = json.loads(catalog)
        except Exception:  # noqa: BLE001 - 非法 JSON 统一映射，不携带原文
            raise ProviderCatalogError(
                "provider_catalog_invalid_json",
                "provider 目录不是合法 JSON") from None
    if not isinstance(catalog, dict):
        raise ProviderCatalogError(
            "provider_catalog_invalid_shape", "provider 目录根必须是 object")

    raw_providers = catalog.get("providers")
    if raw_providers is None:
        raise ProviderCatalogError(
            "provider_catalog_invalid_shape", "provider 目录缺少 providers")

    providers: dict[str, dict] = {}
    for entry in _iter_provider_entries(raw_providers):
        name = _provider_name(entry)
        if name in providers:
            raise ProviderCatalogError(
                "provider_catalog_duplicate_provider",
                f"provider 名称重复：{name}")
        base_url = _provider_base_url(entry, name)
        key_env = _provider_key_env(entry, name)
        variants = _normalize_variants(entry.get("variants"), name)
        models = _normalize_models(entry.get("models"), name, variants)
        default_variant = _provider_default_variant(entry, name, variants)
        headers = _provider_headers(entry, name)
        entry_contract: dict[str, Any] = {
            "base_url": base_url,
            "api_key_env": key_env,
            "models": models,
            "variants": variants,
            "default_variant": default_variant,
        }
        if headers:
            entry_contract["headers"] = headers
        providers[name] = entry_contract

    if not providers:
        raise ProviderCatalogError(
            "provider_catalog_invalid_shape", "providers 不得为空")
    return {"providers": providers}


# ---------------------------------------------------------------------------
# 原子写：线程锁 + 跨进程文件锁 + temp + fsync + os.replace
# ---------------------------------------------------------------------------


def _thread_lock_for(path: str) -> threading.Lock:
    with _PATH_LOCKS_GUARD:
        lock = _PATH_LOCKS.get(path)
        if lock is None:
            lock = threading.Lock()
            _PATH_LOCKS[path] = lock
        return lock


def _lock_file(handle, blocking: bool) -> None:
    if os.name == "nt":
        import msvcrt

        mode = msvcrt.LK_LOCK if blocking else msvcrt.LK_NBLCK
        msvcrt.locking(handle.fileno(), mode, 1)
    else:
        import fcntl

        flags = fcntl.LOCK_EX
        if not blocking:
            flags |= fcntl.LOCK_NB
        fcntl.flock(handle.fileno(), flags)


def _unlock_file(handle) -> None:
    if os.name == "nt":
        import msvcrt

        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


class ProviderCatalogLock:
    """provider 契约写锁：进程内线程锁 + 跨进程文件锁（同路径串行）。"""

    def __init__(self, lock_path: str) -> None:
        self.path = os.path.abspath(lock_path)
        self._thread_lock = _thread_lock_for(self.path)
        self._thread_held = False
        self._handle: Any = None

    def acquire(self, timeout_s: float = _DEFAULT_LOCK_TIMEOUT_S) -> bool:
        """尝试获取锁；超时返回 ``False``（不抛），打开/写入错误抛 typed error。"""
        deadline = time.monotonic() + max(0.0, float(timeout_s))
        remaining = max(0.0, deadline - time.monotonic())
        if remaining > 0:
            held = self._thread_lock.acquire(timeout=remaining)
        else:
            held = self._thread_lock.acquire(blocking=False)
        if not held:
            return False
        self._thread_held = True

        try:
            parent = os.path.dirname(self.path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            handle = open(self.path, "a+", encoding="utf-8")
        except OSError as exc:
            self._release_thread()
            raise ProviderCatalogError(
                "provider_catalog_lock_failed",
                f"provider 契约写锁失败（{type(exc).__name__}）：{self.path}"
            ) from None

        try:
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(" ")
                handle.flush()
            handle.seek(0)
            while True:
                try:
                    _lock_file(handle, blocking=False)
                    self._handle = handle
                    return True
                except OSError:
                    if time.monotonic() >= deadline:
                        try:
                            handle.close()
                        except OSError:
                            pass
                        self._release_thread()
                        return False
                    time.sleep(_LOCK_RETRY_SLEEP_S)
        except OSError as exc:
            try:
                handle.close()
            except OSError:
                pass
            self._release_thread()
            raise ProviderCatalogError(
                "provider_catalog_lock_failed",
                f"provider 契约写锁失败（{type(exc).__name__}）：{self.path}"
            ) from None

    def release(self) -> None:
        handle = self._handle
        self._handle = None
        if handle is not None:
            try:
                _unlock_file(handle)
            except OSError:
                pass
            finally:
                try:
                    handle.close()
                except OSError:
                    pass
        self._release_thread()

    def _release_thread(self) -> None:
        if self._thread_held:
            self._thread_held = False
            try:
                self._thread_lock.release()
            except RuntimeError:  # pragma: no cover - 防御
                pass

    def __enter__(self) -> "ProviderCatalogLock":
        if not self.acquire():
            raise ProviderCatalogError(
                "provider_catalog_lock_timeout",
                f"provider 契约写锁超时：{self.path}")
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()


def _replace_with_retry(src: str, dst: str) -> None:
    last: BaseException | None = None
    for attempt in range(_REPLACE_RETRIES):
        try:
            os.replace(src, dst)
            return
        except PermissionError as exc:  # Windows 上读者可能短暂持有句柄
            last = exc
            if attempt == _REPLACE_RETRIES - 1:
                raise
            time.sleep(_REPLACE_RETRY_SLEEP_S)
    if last is not None:  # pragma: no cover - 防御
        raise last


def _fsync_dir(directory: str) -> None:
    """目录 fsync（POSIX 尽量；Windows 不支持则跳过）。"""
    if os.name == "nt":
        return
    try:
        fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:  # pragma: no cover - 尽力而为
        pass


def _dump(contract: dict) -> str:
    try:
        return json.dumps(
            contract, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    except (TypeError, ValueError):
        raise ProviderCatalogError(
            "provider_catalog_not_serializable",
            "provider 契约包含不可序列化内容") from None


def _atomic_write_text(path: str, text: str,
                       lock_timeout_s: float) -> None:
    target = os.path.abspath(path)
    directory = os.path.dirname(target)
    if directory:
        os.makedirs(directory, exist_ok=True)

    lock = ProviderCatalogLock(target + ".lock")
    if not lock.acquire(lock_timeout_s):
        raise ProviderCatalogError(
            "provider_catalog_lock_timeout",
            f"provider 契约写锁超时：{target}")
    try:
        fd, tmp = tempfile.mkstemp(
            prefix=os.path.basename(target) + ".", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            _replace_with_retry(tmp, target)
            tmp = ""
        finally:
            if tmp and os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:  # pragma: no cover - 清理尽力而为
                    pass
        _fsync_dir(directory)
    finally:
        lock.release()


def write_provider_contract(catalog: Any, path: str | None = None,
                            env: dict | None = None, *,
                            lock_timeout_s: float = _DEFAULT_LOCK_TIMEOUT_S
                            ) -> str:
    """校验并原子写入 provider 契约，返回目标绝对路径。

    校验 / 序列化全部在落盘前完成；任何一个环节失败都不会触碰原文件。
    """
    contract = normalize_catalog(catalog)
    payload = _dump(contract)
    target = resolve_contract_path(env=env, explicit=path)
    _atomic_write_text(target, payload, lock_timeout_s)
    return target


def load_provider_contract(path: str | None = None,
                           env: dict | None = None) -> dict:
    """读取 provider 契约（缺省路径同写者）；只读，不触发任何写。"""
    target = resolve_contract_path(env=env, explicit=path)
    try:
        with open(target, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        raise ProviderCatalogError(
            "provider_catalog_unreadable",
            f"provider 契约不存在：{target}") from None
    except (OSError, ValueError) as exc:
        raise ProviderCatalogError(
            "provider_catalog_unreadable",
            f"provider 契约不可读（{type(exc).__name__}）：{target}") from None
    if not isinstance(data, dict):
        raise ProviderCatalogError(
            "provider_catalog_invalid_shape",
            f"provider 契约根必须是 object：{target}")
    return data


__all__ = [
    "ENV_CONTRACT_PATH",
    "ProviderCatalogError",
    "ProviderCatalogLock",
    "default_contract_path",
    "resolve_contract_path",
    "normalize_catalog",
    "write_provider_contract",
    "load_provider_contract",
]
