# -*- coding: utf-8 -*-
"""E59 活探针共享助手：从 runtime_ports.json 自动发现本实例实际端口/落点。

背景（F14d/SB8·L1）：端口与数据落点原散落硬编码（CDP / API / 桥 / 核各一固定口），
多开/dev 冲突时探针被迫排队等待固定口（E51-b 5h 预算耗尽即此因）。
本助手让探针读「主进程落盘的运行时实际口」，不再依赖硬编码。

真相源：
  - 端口谱：<projectRoot>/cherry-studio-v1.9/src/main/apiServer/port_spectrum.json
  - 运行时实际口：<projectRoot>/runtime/runtime_ports*.json（主进程 bind 成功后落盘）

解析顺序（端口）：
  1. 运行时文件（env EUREKA_RUNTIME_PORTS_FILE 显式文件 → 否则按本实例 tag 精确读
     `runtime_ports_<tag>.json` / dev-default 的 `runtime_ports.json`；**不 glob 合并
     `runtime_ports*.json`**，避免读到别的实例 / 陈旧投影——D4，2026-11-21）
  2. 端口谱 base + offset（运行时文件缺席时的回退，非主路径）

变更文档：.trae/documents/20261002_模块0_端口谱集中化与可偏移E59.md
"""
from __future__ import annotations

import json
import os
import sys

_THIS = os.path.abspath(__file__)
_LIB_DIR = os.path.dirname(_THIS)
_PROJECT_ROOT = os.path.dirname(_LIB_DIR)
_RUNTIME_DIR = os.path.join(_PROJECT_ROOT, "runtime")
# 兼容别名（旧名；语义 = runtime 根）
_TEST_REPORTS_DIR = _RUNTIME_DIR


def project_root() -> str:
    """项目根：env EUREKA_PROJECT_ROOT 优先；否则自本文件向上找含 modules/ 与 public/ 的目录。"""
    env_root = os.environ.get("EUREKA_PROJECT_ROOT")
    if env_root:
        return env_root
    d = _PROJECT_ROOT
    for _ in range(8):
        if os.path.isdir(os.path.join(d, "modules")) and os.path.isdir(os.path.join(d, "public")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return _PROJECT_ROOT


def spectrum() -> dict:
    """读端口谱（唯一真相源）。"""
    path = os.path.join(
        project_root(), "cherry-studio-v1.9", "src", "main", "apiServer", "port_spectrum.json"
    )
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _offset(spec: dict) -> int:
    raw = os.environ.get(spec.get("offset_env", "EUREKA_SPECTRUM_OFFSET"))
    if raw is not None and raw != "":
        try:
            return int(raw)
        except ValueError:
            pass
    si = spec.get("self_iteration", {})
    if os.environ.get(si.get("env", "EUREKA_SELF_ITERATION")) == "1":
        try:
            suffix = int(os.environ.get(si.get("suffix_env", ""), "0") or "0")
        except ValueError:
            suffix = 0
        return int(si.get("offset", 20000)) + suffix * 100
    return int(spec.get("default_offset", 0))


def offset() -> int:
    """本实例整体偏移。"""
    return _offset(spectrum())


def instance_tag() -> str:
    """本实例标签：env EUREKA_INSTANCE_TAG 优先；否则按自迭代 / 偏移推导。"""
    env_tag = os.environ.get("EUREKA_INSTANCE_TAG")
    if env_tag:
        return env_tag
    off = offset()
    si_env = spectrum().get("self_iteration", {}).get("env", "EUREKA_SELF_ITERATION")
    if os.environ.get(si_env) == "1":
        return f"self-iteration-{off}"
    return "dev-default" if off == 0 else f"dev-{off}"


def runtime_ports_path() -> str:
    """本实例 runtime_ports.json 落点（env 优先）。"""
    env_path = os.environ.get("EUREKA_RUNTIME_PORTS_FILE")
    if env_path:
        return env_path
    tag = instance_tag()
    name = "runtime_ports.json" if tag == "dev-default" else f"runtime_ports_{tag}.json"
    return os.path.join(_RUNTIME_DIR, name)


def _runtime_files() -> list[str]:
    """运行时文件候选（**单文件**语义，不合并他实例投影）。

    - env `EUREKA_RUNTIME_PORTS_FILE`：显式文件，唯一候选（即便暂不存在也不回退扫描）；
    - 否则：本实例 tag 投影点（`runtime_ports_path()`）。
    """
    env_path = os.environ.get("EUREKA_RUNTIME_PORTS_FILE")
    if env_path:
        return [env_path]
    return [runtime_ports_path()]


def load_runtime(instance: str | None = None, path: str | None = None) -> dict:
    """读运行时实际口文件（单文件；instance 指定时按 instanceTag 过滤）。

    文件优先级：`path` 显式参数 > env `EUREKA_RUNTIME_PORTS_FILE` > 本 tag 投影。
    文件缺席 / 损坏 → 空 dict（**不**回退读取他实例投影）。
    """
    files = [path] if path else _runtime_files()
    merged: dict = {}
    for fp in files:
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        if instance and data.get("instanceTag") != instance:
            continue
        ports = dict(merged.get("ports") or {})
        ports.update(data.get("ports") or {})
        merged.update(data)
        merged["ports"] = ports
    return merged


def discover(name: str, instance: str | None = None):
    """运行时实际口；缺席返回 None（不伪造）。"""
    ports = load_runtime(instance).get("ports") or {}
    return ports.get(name)


def base(name: str) -> int:
    """端口谱解析值（env > offset + base）；运行时文件缺席时的回退。"""
    spec = spectrum()
    svc = spec["services"][name]
    env_val = os.environ.get(svc["env"])
    if env_val not in (None, ""):
        try:
            return int(env_val)
        except ValueError:
            pass
    return int(svc["base"]) + _offset(spec)


def base_no_offset(name: str) -> int:
    """端口谱 base 解析值（**不含 offset**）；env 专用值仍优先。

    U-4（人类 2026-10-02，F14d/SB8·F-1 批4 补正）：普通多开（shared）模式的**共享资源**
    （桥）期望口须**钉 base**（不随 `EUREKA_SPECTRUM_OFFSET` 偏移），使所有普通实例期望
    同一桥口 → `probe_shared_bridge` 命中他实例已健康桥并 attach 复用；offset 仅作用于
    per-instance 服务（vite/cdp/api/kernel）与数据落点。与 `base()` 的唯一差别 = 不加 offset
    （env 优先级一致）。
    """
    spec = spectrum()
    svc = spec["services"][name]
    env_val = os.environ.get(svc["env"])
    if env_val not in (None, ""):
        try:
            return int(env_val)
        except ValueError:
            pass
    return int(svc["base"])


def port(name: str, instance: str | None = None) -> int:
    """优先运行时实际口，回退端口谱解析值。"""
    got = discover(name, instance)
    if got:
        return int(got)
    return base(name)


def cdp_url(path_suffix: str = "") -> str:
    return f"http://127.0.0.1:{port('cdp')}{path_suffix}"


def api_base() -> str:
    return f"http://127.0.0.1:{port('api')}"


def bridge_sidecar_path() -> str:
    """桥 sidecar（bridge_instance.json）路径——与写方/TS 读方共读同一 env（绝对路径）。

    env EUREKA_BRIDGE_SIDECAR_PATH 优先；否则 <EUREKA_BRIDGE_LOG_DIR or
    <projectRoot>/modules/模块0_核适配层/data/logs>/bridge_instance.json。
    """
    env_path = os.environ.get("EUREKA_BRIDGE_SIDECAR_PATH")
    if env_path:
        return env_path
    log_dir = os.environ.get("EUREKA_BRIDGE_LOG_DIR")
    if log_dir:
        return os.path.join(log_dir, "bridge_instance.json")
    return os.path.join(
        project_root(), "modules", "模块0_核适配层", "data", "logs", "bridge_instance.json"
    )


def read_bridge_sidecar() -> dict | None:
    """读桥 sidecar；缺席 / 损坏 / 非对象 = None（不伪造）。"""
    try:
        with open(bridge_sidecar_path(), "r", encoding="utf-8") as f:
            obj = json.load(f)
    except (OSError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def discover_bridge() -> int | None:
    """桥**实际**口（sidecar 权威）；未就绪/无口 → None（不伪造、不回退 base+1）。"""
    sc = read_bridge_sidecar()
    if not sc or sc.get("ready") is not True:
        return None
    port_val = sc.get("bridgePort")
    if isinstance(port_val, bool):
        return None
    if isinstance(port_val, int):
        return port_val
    if isinstance(port_val, str) and port_val.isdigit():
        return int(port_val)
    return None


def bridge_base() -> str:
    """桥 base URL（F14d/SB8·F-1·D4）。

    **优先 sidecar 实际口**（同实例权威，`discover_bridge()`）；host 取 sidecar.bridgeHost
    （缺省 127.0.0.1）。sidecar 缺席/未就绪 → 回退运行时文件/谱期望口（经 `port('bridge')`，
    非主路径）。与 TS 侧 `resolveBridgeActualBase()` 同源，消除「记录口 base+1 → 探针寻址错误」。
    """
    sc = read_bridge_sidecar()
    host = "127.0.0.1"
    if sc and isinstance(sc.get("bridgeHost"), str) and sc.get("bridgeHost"):
        host = str(sc["bridgeHost"])
    actual = discover_bridge()
    if actual is not None:
        return f"http://{host}:{actual}"
    return f"http://127.0.0.1:{port('bridge')}"


def kernel_base() -> str:
    return f"http://127.0.0.1:{port('kernel')}"


def _default_user_data_base() -> str:
    """Electron 默认 userData 根（产品名 EurekaAgent；跨平台）。"""
    home = os.path.expanduser("~")
    if os.name == "nt":
        appdata = (os.environ.get("APPDATA") or "").strip() or os.path.join(home, "AppData", "Roaming")
        return os.path.join(appdata, "EurekaAgent")
    if sys.platform == "darwin":
        return os.path.join(home, "Library", "Application Support", "EurekaAgent")
    xdg_config = (os.environ.get("XDG_CONFIG_HOME") or "").strip() or os.path.join(home, ".config")
    return os.path.join(xdg_config, "EurekaAgent")


def data_root(key: str) -> str:
    """数据落点：专用 env > default（支持 ~ / <home> / <userData> / <projectRoot> / 相对项目根）。"""
    spec = spectrum()["data_roots"][key]
    env_val = os.environ.get(spec["env"])
    if env_val:
        return env_val
    tpl = spec["default"]
    if tpl.startswith("<home>/") or tpl.startswith("~/"):
        return os.path.join(os.path.expanduser("~"), tpl.split("/", 1)[1])
    if tpl.startswith("<userData>"):
        base_dir = os.environ.get("EUREKA_DEV_USER_DATA") or _default_user_data_base()
        return base_dir + tpl[len("<userData>"):]
    if tpl.startswith("<projectRoot>/"):
        return os.path.join(project_root(), tpl[len("<projectRoot>/"):])
    if os.path.isabs(tpl):
        return tpl
    return os.path.join(project_root(), tpl)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        key = sys.argv[1]
        try:
            print(port(key))
        except KeyError:
            print(data_root(key))
    else:
        print(json.dumps({"project_root": project_root(), "runtime": load_runtime()}, ensure_ascii=False, indent=2))
