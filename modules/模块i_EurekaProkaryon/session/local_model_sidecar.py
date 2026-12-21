"""本地试用模型端口 sidecar 读取（降级纯对话模式）。

契约 v1（唯一真相源：``.trae/documents/20261203_模块0_本地纯对话降级模式.md`` §2）：

- 路径：``EUREKA_LOCAL_MODEL_SIDECAR`` env 覆盖；否则
  ``<tempfile.gettempdir()>/eureka-local-model-<tag>.json``，
  ``tag = EUREKA_INSTANCE_TAG || 'default'``。
- JSON：``{"running":bool,"port":int|null,"base_url":str|null,"backend":str|null,
  "pid":int|null,"updated_at_ms":int}``；写者 = Cherry ``EurekaLocalModelService``。
- 读者（本模块）：仅当 env 缺 ``EUREKA_LOCAL_PORT`` 且 sidecar ``running is True``
  且 ``port`` 为正整数时补端口；``base_url`` 同理。``running !== true`` 不补，
  保持 fail-closed。

只读；任何异常（缺失 / 坏 JSON / IO）一律视为「无 sidecar」，不使主路径抛错。
"""

from __future__ import annotations

import json
import os
import tempfile

_DEFAULT_TAG = "default"


def sidecar_path(env: dict | None = None) -> str:
    """解析 sidecar 文件路径（``EUREKA_LOCAL_MODEL_SIDECAR`` 覆盖优先）。"""
    source = dict(os.environ if env is None else env)
    override = str(source.get("EUREKA_LOCAL_MODEL_SIDECAR") or "").strip()
    if override:
        return override
    tag = str(source.get("EUREKA_INSTANCE_TAG") or "").strip() or _DEFAULT_TAG
    return os.path.join(tempfile.gettempdir(), f"eureka-local-model-{tag}.json")


def read_sidecar(env: dict | None = None) -> dict | None:
    """读取 sidecar；缺失 / 坏 JSON / 非 object / 任何异常 → ``None``。"""
    try:
        with open(sidecar_path(env), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception:  # noqa: BLE001 - 缺失/坏 JSON/IO 一律视为无 sidecar
        return None
    return data if isinstance(data, dict) else None


def _positive_int(value) -> int | None:
    # ``bool`` 是 ``int`` 子类，需先排除（``True`` 不得当成端口 1）。
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value > 0:
        return value
    return None


def overlay_local_env(env: dict | None = None) -> dict:
    """返回 ``env`` 副本；按 sidecar 补齐缺失的本地端口 / base_url。"""
    source = dict(os.environ if env is None else env)
    data = read_sidecar(source)
    if data is None or data.get("running") is not True:
        return source

    if not str(source.get("EUREKA_LOCAL_PORT") or "").strip():
        port = _positive_int(data.get("port"))
        if port is not None:
            source["EUREKA_LOCAL_PORT"] = str(port)

    if not str(source.get("EUREKA_LOCAL_BASE_URL") or "").strip():
        base_url = data.get("base_url")
        if isinstance(base_url, str) and base_url.strip():
            source["EUREKA_LOCAL_BASE_URL"] = base_url

    return source


def sidecar_signature(env: dict | None = None) -> tuple | None:
    """sidecar 文件 ``(mtime_ns, size)``；文件不存在 / 不可读 → ``None``。"""
    try:
        st = os.stat(sidecar_path(env))
    except OSError:
        return None
    return (int(st.st_mtime_ns), int(st.st_size))
