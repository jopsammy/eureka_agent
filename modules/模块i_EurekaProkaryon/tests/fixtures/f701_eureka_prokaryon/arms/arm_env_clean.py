"""F701 E2-CLEAN-BASELINE · 纯净基线臂装配（pristine opencode 1.19.0，npm 全局二进制）。

E1 的 baseline 使用 dev 树（``D:\\eureka_agent\\opencode``）产物，该树 HEAD=1882c33 且
worktree **dirty=39**，不能作为 E2 的对照基线。E2 必须使用 **pristine 预编译二进制**：
npm 全局安装的 ``opencode-ai@1.19.0``（``...\\node_modules\\opencode-ai\\bin\\opencode.exe``）。

与 ``arm_env.start_baseline`` / ``arm_env_real.start_baseline_real`` 的差异**只有二进制解析与
provenance 记录**：

  - 二进制**强制**解析到 npm 全局布局（``.../node_modules/opencode-ai/bin/opencode.exe``）；
  - **拒绝**任何位于 ``D:\\eureka_agent\\opencode`` 下的二进制（含 dev 树的 ``node_modules/.bin``
    shim；环境变量 ``F701_OPENCODE_EXE`` / ``OPENCODE_EXE`` **不被采信**，仅记录）；
  - state 增加 provenance：``baseline_kind`` / ``binary_path`` / ``binary_sha256`` /
    ``binary_size`` / ``binary_mtime`` / ``opencode_version`` / ``dev_tree_dirty_lines``
    （dev 树脏行数**只作 provenance**，不参与判定）；
  - 其余（隔离 XDG / catalog seed / 真实 provider key 只读注入 / fake provider / mirror /
    baseline_adapter canonical 面 / 停止清理语义）**与 E1 完全一致**，便于同一探针复用。

纪律：一切子进程无窗（``creationflags=0x08000000``）；``stop()`` 只按记录 PID 精确终止，
并断言端口释放；不按进程名/端口模糊杀；不触碰共享核 4096 / 桥 8770 / Cherry 23333。
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from typing import Any

from arm_env import (
    NOWIN,
    _assert_ports_released,
    _candidate_ports,
    _cleanup_files,
    _pid_alive,
    _read_json_line,
    _terminate_pid,
    _wait_http_ok,
    _wait_port,
)

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))))  # D:\eureka_agent
DEV_TREE = os.path.join(REPO_ROOT, "opencode")
METRICS_DIR = os.path.join(os.path.dirname(HERE), "metrics")
FAKE_SERVER = os.path.join(HERE, "fake_openai_server.py")
AUTH_PATH = os.path.expanduser("~/.local/share/opencode/auth.json")
CATALOG_PATH = os.path.expanduser("~/.cache/opencode/models.json")

BASELINE_KIND = "pristine_opencode_npm"
EXPECTED_VERSION = "1.19.0"
DEFAULT_MODEL = "deepseek/deepseek-flash"
DEFAULT_SMALL_MODEL = "deepseek/deepseek-flash"
NPM_LAYOUT_SUFFIX = os.path.join("node_modules", "opencode-ai", "bin", "opencode.exe")

DENY_PERMISSION = {
    "bash": "deny",
    "edit": "deny",
    "write": "deny",
    "webfetch": "deny",
    "task": "deny",
}


# ---------------------------------------------------------------- path guards
def _norm(path: str) -> str:
    return os.path.normcase(os.path.abspath(path))


def is_under(path: str, root: str) -> bool:
    """path 是否在 root 之下（按 normcase + 绝对路径；防 .. / 大小写绕过）。"""
    try:
        target = _norm(path)
        base = _norm(root)
        return os.path.commonpath([target, base]) == base
    except (ValueError, OSError):
        return False


def assert_not_dev_tree_binary(path: str) -> None:
    """拒绝 dev 树（D:\\eureka_agent\\opencode）下的任何二进制。"""
    if is_under(path, DEV_TREE):
        raise RuntimeError(f"refused_dev_tree_binary: {path}")


def _npm_global_candidates() -> list[str]:
    appdata = os.environ.get("APPDATA") or os.path.expanduser(r"~\AppData\Roaming")
    localappdata = os.environ.get("LOCALAPPDATA") or os.path.expanduser(r"~\AppData\Local")
    program_files = os.environ.get("ProgramFiles") or r"C:\Program Files"
    prefix = os.environ.get("NPM_CONFIG_PREFIX") or ""
    roots = [
        os.path.join(appdata, "npm", "node_global"),
        os.path.join(appdata, "npm"),
        os.path.join(localappdata, "npm"),
        os.path.join(program_files, "nodejs"),
        prefix,
    ]
    out: list[str] = []
    for root in roots:
        if not root:
            continue
        cand = os.path.join(root, NPM_LAYOUT_SUFFIX)
        if cand not in out:
            out.append(cand)
    return out


def resolve_pristine_exe() -> dict[str, Any]:
    """解析 pristine 二进制（强制 npm 全局布局；环境变量仅记录、不采信）。

    返回：``{"path": ..., "resolution": ..., "env_override": ..., "env_override_ignored": bool}``。
    """
    override = os.environ.get("F701_OPENCODE_EXE") or os.environ.get("OPENCODE_EXE") or ""
    if override:
        # 即便 override 指向 dev 树也不采信；此处主动断言以留证。
        if is_under(override, DEV_TREE):
            raise RuntimeError(f"refused_dev_tree_binary_override: {override}")
    for cand in _npm_global_candidates():
        if not is_under(cand, DEV_TREE) and os.path.isfile(cand) and os.path.getsize(cand) > 0:
            return {
                "path": os.path.abspath(cand),
                "resolution": "npm_global_layout",
                "candidates_tried": _npm_global_candidates(),
                "env_override": override,
                "env_override_ignored": bool(override),
            }
    raise RuntimeError(
        "pristine_opencode_binary_not_found: " + json.dumps(_npm_global_candidates(), ensure_ascii=False)
    )


# ----------------------------------------------------------------- fingerprint
def sha256_file(path: str, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            blob = fh.read(chunk)
            if not blob:
                break
            digest.update(blob)
    return digest.hexdigest()


def _iso(ts: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(ts))


def binary_fingerprint(path: str) -> dict[str, Any]:
    st = os.stat(path)
    assert_not_dev_tree_binary(path)
    return {
        "path": os.path.abspath(path),
        "sha256": sha256_file(path),
        "size": int(st.st_size),
        "mtime": _iso(st.st_mtime),
        "mtime_epoch": float(st.st_mtime),
        "under_dev_tree": is_under(path, DEV_TREE),
    }


def opencode_version(path: str, timeout_s: float = 20.0) -> str:
    """``<exe> --version``（短命令；代码级超时；无窗）。"""
    proc = subprocess.run(
        [path, "--version"],
        capture_output=True, text=True, timeout=timeout_s,
        creationflags=NOWIN, check=False,
    )
    return (proc.stdout or proc.stderr or "").strip()


def hardlink_list(path: str, timeout_s: float = 15.0) -> dict[str, Any]:
    """``fsutil hardlink list``（证据用；失败不阻断）。"""
    try:
        proc = subprocess.run(
            ["fsutil", "hardlink", "list", path],
            capture_output=True, text=True, timeout=timeout_s,
            creationflags=NOWIN, check=False,
        )
        raw = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip()]
        drive = os.path.splitdrive(os.path.abspath(path))[0]
        links = [drive + line if line.startswith("\\") else line for line in raw]
        return {
            "ok": proc.returncode == 0 and bool(links),
            "returncode": int(proc.returncode),
            "links": links,
            "all_outside_dev_tree": all(not is_under(link, DEV_TREE) for link in links),
        }
    except (OSError, subprocess.SubprocessError) as exc:  # noqa: BLE001
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}", "links": []}


def dev_tree_provenance(timeout_s: float = 20.0) -> dict[str, Any]:
    """dev 树 HEAD / dirty 行数（**只作 provenance**，不参与 E2 判定）。"""
    out: dict[str, Any] = {
        "path": DEV_TREE,
        "available": os.path.isdir(DEV_TREE),
        "head": None,
        "dirty_lines": None,
        "is_provenance_only": True,
    }
    if not out["available"]:
        out["error"] = "dev_tree_missing"
        return out
    try:
        head = subprocess.run(
            ["git", "-C", DEV_TREE, "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=timeout_s,
            creationflags=NOWIN, check=False,
        )
        if head.returncode == 0:
            out["head"] = (head.stdout or "").strip()
        status = subprocess.run(
            ["git", "-C", DEV_TREE, "status", "--porcelain"],
            capture_output=True, text=True, timeout=timeout_s,
            creationflags=NOWIN, check=False,
        )
        if status.returncode == 0:
            lines = [line for line in (status.stdout or "").splitlines() if line.strip()]
            out["dirty_lines"] = len(lines)
            out["dirty_entries"] = lines
        else:
            out["error"] = f"git_status_rc={status.returncode}"
    except (OSError, subprocess.SubprocessError) as exc:  # noqa: BLE001
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


def dev_tree_binaries() -> list[dict[str, Any]]:
    """dev 树下已知的二进制位置（存在则记录，用于「未采信」证据）。"""
    probes = [
        os.path.join(DEV_TREE, "packages", "web", "node_modules", ".bin", "opencode.exe"),
        os.path.join(DEV_TREE, "packages", "opencode", "dist", "opencode.exe"),
        os.path.join(DEV_TREE, "node_modules", ".bin", "opencode.exe"),
    ]
    found: list[dict[str, Any]] = []
    for path in probes:
        if os.path.isfile(path):
            found.append({"path": os.path.abspath(path), "size": int(os.path.getsize(path))})
    return found


# --------------------------------------------------------------------- secrets
def read_deepseek_key() -> str:
    """只读 auth.json 内存取值；不打印、不落盘。"""
    with open(AUTH_PATH, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    entry = data.get("deepseek") or {}
    if entry.get("type") != "api":
        return ""
    return str(entry.get("key") or "")


def auth_json_copies(root: str) -> dict[str, Any]:
    """隔离 root 内 ``auth.json`` 副本计数（只报路径，不报内容）。"""
    hits: list[str] = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            if name.lower() == "auth.json":
                hits.append(os.path.join(dirpath, name))
    return {"auth_json_files": hits, "auth_json_copy_count": len(hits),
            "ok": not hits}


# -------------------------------------------------------------------- baseline
def probe_port_owner_pids(port: int) -> set[int]:
    """端口 owner PID（优先 ``metrics/probe_lib.port_owner_pids``，失败回退 arm_env）。

    过滤 PID 0：netstat/ctypes 回退会把 TIME_WAIT 条目报成 pid=0，那不是真实监听者。
    """
    owners: set[int] = set()
    try:
        if METRICS_DIR not in sys.path:
            sys.path.append(METRICS_DIR)
        import probe_lib  # type: ignore

        owners = {int(p) for p in probe_lib.port_owner_pids(int(port))}
    except Exception:  # noqa: BLE001
        from arm_env import port_owner_pids as _fallback

        owners = {int(p) for p in _fallback(int(port))}
    return {p for p in owners if p > 0}


def _can_connect(port: int, timeout_s: float = 0.25) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=timeout_s):
            return True
    except OSError:
        return False


def _port_in_use(port: int) -> bool:
    return bool(probe_port_owner_pids(port)) or _can_connect(port)


def _process_create_time(pid: int) -> float | None:
    try:
        import psutil  # type: ignore

        return float(psutil.Process(int(pid)).create_time())
    except Exception:  # noqa: BLE001
        return None


def _wait_port_owners(port: int, timeout_s: float = 3.0) -> set[int]:
    deadline = time.monotonic() + float(timeout_s)
    owners: set[int] = set()
    while time.monotonic() < deadline:
        owners = probe_port_owner_pids(port)
        if owners:
            return owners
        time.sleep(0.05)
    return owners


def _db_probe(root: str) -> dict[str, Any]:
    db_dir = os.path.join(root, "data", "opencode")
    entries: list[dict[str, Any]] = []
    if os.path.isdir(db_dir):
        for name in sorted(os.listdir(db_dir)):
            path = os.path.join(db_dir, name)
            if os.path.isfile(path) and name.lower().endswith((".db", ".db-wal", ".db-shm")):
                try:
                    entries.append({"name": name, "size": int(os.path.getsize(path))})
                except OSError:
                    continue
    return {"dir": db_dir, "exists": os.path.isdir(db_dir), "entries": entries}


def wait_source_db(root: str, timeout_s: float = 15.0) -> tuple[str | None, dict[str, Any]]:
    """等 opencode DB 真实出现（≤15s）再确定 ``source_db``；附带目录探测证据。"""
    db_dir = os.path.join(root, "data", "opencode")
    primary = os.path.join(db_dir, "opencode.db")
    deadline = time.monotonic() + float(timeout_s)
    while time.monotonic() < deadline:
        if os.path.isfile(primary) and os.path.getsize(primary) > 0:
            return primary, _db_probe(root)
        time.sleep(0.05)
    probe = _db_probe(root)
    for entry in probe["entries"]:
        if entry["name"].lower().endswith(".db"):
            return os.path.join(db_dir, entry["name"]), probe
    return None, probe


class _PidHandle:
    """仅承载 ``.pid`` 的轻量句柄（供 ``arm_env.stop`` 按 owner PID 精确清理）。"""

    def __init__(self, pid: int) -> None:
        self.pid = int(pid)

    def poll(self) -> int | None:
        return None if _pid_alive(self.pid) else 0


def start_clean_baseline(
    run_dir: str,
    offset: int = 51,
    provider: str = "fake",
    model: str = DEFAULT_MODEL,
    port: int = 0,
    small_model: str = DEFAULT_SMALL_MODEL,
    fake_chunks: int = 15,
    fake_chunk_delay_ms: int = 60,
    start_timeout_s: float = 90.0,
) -> dict[str, Any]:
    """起 pristine 基线臂：隔离 XDG opencode serve + adapter + mirror（fake / real 双通道）。"""
    if provider not in ("fake", "real"):
        raise ValueError(f"unsupported_provider: {provider}")
    started_at = time.monotonic()
    deadline = started_at + float(start_timeout_s)

    run_dir = os.path.abspath(run_dir)
    os.makedirs(run_dir, exist_ok=True)
    root = os.path.join(run_dir, "clean_baseline_root")
    for sub in ("data", "config", "state", "cache", "work"):
        os.makedirs(os.path.join(root, sub), exist_ok=True)
    cfg_dir = os.path.join(root, "config", "opencode")
    os.makedirs(cfg_dir, exist_ok=True)

    resolved = resolve_pristine_exe()
    exe = resolved["path"]
    fingerprint = binary_fingerprint(exe)
    version = opencode_version(exe)
    if version != EXPECTED_VERSION:
        raise RuntimeError(f"unexpected_opencode_version: {version!r} != {EXPECTED_VERSION!r}")
    provenance = dev_tree_provenance()
    links = hardlink_list(exe)

    fake_proc = None
    oc_proc = None
    mirror = None
    adapter = None
    log_handles: list[Any] = []
    fake_info: dict[str, Any] = {}
    try:
        # 1) provider 面（fake = 本地确定性 SSE；real = 只读 key + catalog seed）
        if provider == "fake":
            env_fake = dict(os.environ)
            env_fake.update({
                "FAKE_PORT": "0",
                "FAKE_CHUNKS": str(int(fake_chunks)),
                "FAKE_CHUNK_DELAY_MS": str(int(fake_chunk_delay_ms)),
            })
            fake_out = os.path.join(root, "fake.out.log")
            fake_err = os.path.join(root, "fake.err.log")
            fh_out = open(fake_out, "w", encoding="utf-8")
            fh_err = open(fake_err, "w", encoding="utf-8")
            log_handles.extend([fh_out, fh_err])
            fake_proc = subprocess.Popen(
                [sys.executable, FAKE_SERVER], env=env_fake, cwd=root,
                stdin=subprocess.DEVNULL, stdout=fh_out, stderr=fh_err,
                creationflags=NOWIN,
            )
            fake_info = _read_json_line(fake_out, 20.0) or {}
            if not fake_info.get("port"):
                raise RuntimeError("fake_provider_not_ready")
            cfg = {
                "$schema": "https://opencode.ai/config.json",
                "model": "f701-fake/fake-1",
                "small_model": "f701-fake/fake-title",
                "provider": {
                    "f701-fake": {
                        "npm": "@ai-sdk/openai-compatible",
                        "name": "F701 Fake",
                        "options": {"baseURL": fake_info["base_url"],
                                    "apiKey": "f701-local-no-secret"},
                        "models": {
                            "fake-1": {"name": "fake-1"},
                            "fake-title": {"name": "fake-title"},
                        },
                    }
                },
                "permission": dict(DENY_PERMISSION),
            }
        else:
            key = read_deepseek_key()
            if not key:
                raise RuntimeError("deepseek_api_key_missing_in_auth_json")
            if not os.path.isfile(CATALOG_PATH):
                raise RuntimeError(f"models_catalog_missing: {CATALOG_PATH}")
            os.makedirs(os.path.join(root, "cache", "opencode"), exist_ok=True)
            shutil.copyfile(CATALOG_PATH, os.path.join(root, "cache", "opencode", "models.json"))
            cfg = {
                "$schema": "https://opencode.ai/config.json",
                "model": model,
                "small_model": small_model,
                "permission": dict(DENY_PERMISSION),
            }
            if os.environ.get("F701_DISABLE_TITLE", "1") == "1":
                cfg["agent"] = {"title": {"disable": True}}

        with open(os.path.join(cfg_dir, "opencode.json"), "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=2)

        # 2) 隔离 XDG（data/config/state/cache 全在 root 内）
        env_oc = dict(os.environ)
        env_oc.update({
            "XDG_DATA_HOME": os.path.join(root, "data"),
            "XDG_CONFIG_HOME": os.path.join(root, "config"),
            "XDG_STATE_HOME": os.path.join(root, "state"),
            "XDG_CACHE_HOME": os.path.join(root, "cache"),
            "OPENCODE_DISABLE_PROJECT_CONFIG": "true",
        })
        if provider == "real":
            env_oc["DEEPSEEK_API_KEY"] = read_deepseek_key()

        # 3) opencode serve（多候选端口；启动方式与 arm_env.start_baseline 逐字一致：
        #    直接 Popen([exe, "serve", ...]) + NOWIN + cwd=<root>/work + stdout/stderr 文件重定向）
        oc_port = int(port) if port else None
        candidates = [oc_port] if oc_port else _candidate_ports(offset)
        oc_out = os.path.join(root, "opencode.out.log")
        oc_err = os.path.join(root, "opencode.err.log")
        oc_fh_out = open(oc_out, "w", encoding="utf-8")
        oc_fh_err = open(oc_err, "w", encoding="utf-8")
        log_handles.extend([oc_fh_out, oc_fh_err])
        spawned_pid: int | None = None
        opencode_pid: int | None = None
        owner_pids: set[int] = set()
        adopted_owner = False
        candidates_log: list[dict[str, Any]] = []
        oc_port = None
        for candidate in candidates:
            if time.monotonic() > deadline:
                raise RuntimeError("opencode_start_deadline_exceeded")
            # 3a) 候选口已被他人占用 ⇒ 跳过（否则 socket+HTTP 会把他人实例误判成自己就绪）
            pre_owners = probe_port_owner_pids(candidate)
            if pre_owners or _can_connect(candidate):
                candidates_log.append({"port": candidate, "accepted": False,
                                       "reason": "port_in_use_before_spawn",
                                       "owners": sorted(pre_owners)})
                continue
            spawn_wall = time.time()
            oc_proc = subprocess.Popen(
                [exe, "serve", "--port", str(candidate), "--hostname", "127.0.0.1", "--pure"],
                env=env_oc, cwd=os.path.join(root, "work"),
                stdin=subprocess.DEVNULL, stdout=oc_fh_out, stderr=oc_fh_err,
                creationflags=NOWIN,
            )
            spawned_pid = oc_proc.pid
            if not _wait_port(candidate, 30.0):
                _terminate_pid(spawned_pid, 5.0)
                candidates_log.append({"port": candidate, "accepted": False,
                                       "reason": "port_not_open", "spawned_pid": spawned_pid})
                oc_proc = None
                continue
            # 3b) 端口 owner 校验：owner 必须是本次 spawn 的进程（或它 re-exec 后的同一实例）
            owners = _wait_port_owners(candidate, 3.0)
            alive = _pid_alive(spawned_pid)
            if not alive:
                _terminate_pid(spawned_pid, 5.0)
                candidates_log.append({"port": candidate, "accepted": False,
                                       "reason": "spawned_exited", "spawned_pid": spawned_pid,
                                       "owners": sorted(owners)})
                oc_proc = None
                continue
            if owners and spawned_pid in owners:
                opencode_pid = spawned_pid
            elif len(owners) == 1:
                owner = next(iter(owners))
                owner_ct = _process_create_time(owner)
                if owner_ct is not None and owner_ct >= (spawn_wall - 1.0):
                    # opencode 自身 re-exec / 子进程持有监听口：采用 owner，保留 spawned_pid
                    opencode_pid = owner
                    adopted_owner = True
                    _terminate_pid(spawned_pid, 5.0)
                else:
                    _terminate_pid(spawned_pid, 5.0)
                    candidates_log.append({"port": candidate, "accepted": False,
                                           "reason": "port_owner_is_foreign",
                                           "spawned_pid": spawned_pid,
                                           "owners": sorted(owners),
                                           "owner_create_time": owner_ct,
                                           "spawn_wall": spawn_wall})
                    oc_proc = None
                    continue
            elif not owners:
                # psutil/netstat 均不可用 → 仅在 spawned 存活时接受，并如实记录 owner 不可判定
                opencode_pid = spawned_pid
            else:
                _terminate_pid(spawned_pid, 5.0)
                candidates_log.append({"port": candidate, "accepted": False,
                                       "reason": "port_owner_ambiguous",
                                       "spawned_pid": spawned_pid,
                                       "owners": sorted(owners)})
                oc_proc = None
                continue
            # 3c) HTTP 就绪（owner 已确认；不会把他人实例当自己）
            if not _wait_http_ok(
                f"http://127.0.0.1:{candidate}/session", 15.0,
                predicate=lambda body: isinstance(body, list),
            ):
                _terminate_pid(int(opencode_pid), 5.0)
                if spawned_pid and spawned_pid != opencode_pid:
                    _terminate_pid(spawned_pid, 5.0)
                candidates_log.append({"port": candidate, "accepted": False,
                                       "reason": "http_not_ready", "spawned_pid": spawned_pid,
                                       "opencode_pid": opencode_pid})
                oc_proc = None
                opencode_pid = None
                continue
            oc_port = candidate
            owner_pids = set(owners)
            candidates_log.append({"port": candidate, "accepted": True,
                                   "spawned_pid": spawned_pid,
                                   "opencode_pid": opencode_pid,
                                   "owner_pids": sorted(owners),
                                   "adopted_owner": adopted_owner})
            break
        if oc_port is None or opencode_pid is None:
            raise RuntimeError("opencode_not_ready: " + json.dumps(candidates_log, ensure_ascii=False))
        if int(opencode_pid) != int(spawned_pid or -1):
            # 以 owner 作为唯一清理目标（arm_env.stop 只读 .pid）
            oc_proc = _PidHandle(int(opencode_pid))

        # 4) source_db 必须等 opencode DB 出现（≤15s）后再确定；mirror 在其后启动
        source_db, source_db_probe = wait_source_db(root, 15.0)
        if source_db is None:
            raise RuntimeError("opencode_db_not_found: "
                               + json.dumps(source_db_probe, ensure_ascii=False))
        from mirror import Mirror

        sidecar_db = os.path.join(run_dir, "arm.db")
        mirror = Mirror(source_db, sidecar_db).start()

        # 5) canonical adapter（既有实现，不改语义；与 E1 完全一致）
        from baseline_adapter import BaselineAdapter

        adapter = BaselineAdapter(
            opencode_base_url=f"http://127.0.0.1:{oc_port}",
            mirror=mirror,
            offset=int(offset) if offset is not None else None,
            opencode_pid=int(opencode_pid),
            opencode_port=oc_port,
        ).start()
        mirror.resolver = adapter.canonical_of_opencode

        health = _wait_http_ok(f"{adapter.base_url}/healthz", 15.0,
                               predicate=lambda body: isinstance(body, dict) and body.get("ok") is True)
        if health is None:
            raise RuntimeError("baseline_adapter_not_ready")

        return {
            # kind 必须为 "baseline"（run_case 的 stop / 模型标注 / M4 shim 均按此分派）；
            # pristine 身份由 baseline_kind 承载，不改既有语义。
            "kind": "baseline",
            "arm": "baseline",
            "provider": provider,
            "baseline_kind": BASELINE_KIND,
            "model": model if provider == "real" else "f701-fake/fake-1",
            "small_model": small_model if provider == "real" else "f701-fake/fake-title",
            "root": root,
            "source_db": source_db,
            "source_db_probe": source_db_probe,
            "db": sidecar_db,
            "base_url": adapter.base_url,
            "offset": int(offset) if offset is not None else None,
            "ports": {
                "adapter": adapter.port,
                "opencode": oc_port,
                **({"fake": int(fake_info["port"])} if fake_info.get("port") else {}),
            },
            "pids": {
                "opencode": int(opencode_pid),
                "adapter": os.getpid(),
                **({"fake": fake_proc.pid} if fake_proc is not None else {}),
            },
            "opencode_pid": int(opencode_pid),
            "spawned_pid": int(spawned_pid) if spawned_pid else None,
            "opencode_pid_is_port_owner": bool(
                not owner_pids or int(opencode_pid) in owner_pids
            ),
            "opencode_port_owner_pids": sorted(owner_pids),
            "opencode_owner_adopted": bool(adopted_owner),
            "opencode_candidates_log": candidates_log,
            "adapter_pid": os.getpid(),
            "fake_pid": fake_proc.pid if fake_proc is not None else None,
            # ---- provenance（E2 核心：证明未用 dev 树）----
            "binary_path": fingerprint["path"],
            "binary_sha256": fingerprint["sha256"],
            "binary_size": fingerprint["size"],
            "binary_mtime": fingerprint["mtime"],
            "binary_mtime_epoch": fingerprint["mtime_epoch"],
            "binary_under_dev_tree": fingerprint["under_dev_tree"],
            "binary_resolution": resolved,
            "binary_hardlinks": links,
            "opencode_version": version,
            "dev_tree_dirty_lines": provenance.get("dirty_lines"),
            "dev_tree_head": provenance.get("head"),
            "dev_tree_provenance": provenance,
            "dev_tree_binaries_present": dev_tree_binaries(),
            "start_elapsed_s": round(time.monotonic() - started_at, 3),
            "_handles": {
                "fake_proc": fake_proc,
                "oc_proc": oc_proc,
                "mirror": mirror,
                "adapter": adapter,
                "logs": log_handles,
            },
        }
    except Exception:
        try:
            if adapter is not None:
                adapter.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            if mirror is not None:
                mirror.stop()
        except Exception:  # noqa: BLE001
            pass
        for proc in (oc_proc, fake_proc):
            if proc is not None:
                _terminate_pid(proc.pid, 5.0)
        _cleanup_files(log_handles)
        raise


def stop(state: dict[str, Any] | None) -> dict[str, Any]:
    """精确清理本实例：先 adapter/mirror，再按 PID 精确 terminate opencode（owner）/ fake。幂等。"""
    if not state:
        return {"stopped": False, "reason": "no_state"}
    handles = state.get("_handles") or {}
    cleanup: dict[str, Any] = {
        "kind": state.get("kind"),
        "kills": [],
        "kill_errors": [],
        "alive_after": [],
        "ports_released": {},
    }
    try:
        adapter = handles.get("adapter")
        if adapter is not None:
            adapter.stop()
    except Exception as exc:  # noqa: BLE001
        cleanup.setdefault("errors", []).append(f"adapter_stop:{exc}")
    try:
        mirror = handles.get("mirror")
        if mirror is not None:
            mirror.stop()
    except Exception as exc:  # noqa: BLE001
        cleanup.setdefault("errors", []).append(f"mirror_stop:{exc}")

    # opencode：优先 owner（state.opencode_pid），另清 spawned（若不同且仍存活）
    targets: list[int] = []
    for pid in (state.get("opencode_pid"), state.get("spawned_pid")):
        if pid and int(pid) not in targets:
            targets.append(int(pid))
    if not targets:
        proc = handles.get("oc_proc")
        if proc is not None and getattr(proc, "pid", None):
            targets.append(int(proc.pid))
    for pid in targets:
        result = _terminate_pid(pid, 8.0)
        cleanup["kills"].append(result)
        if not result.get("ok"):
            cleanup["kill_errors"].append({
                "pid": pid,
                "error": result.get("error") or "terminate_failed",
                "method": result.get("method"),
            })
    fake_proc = handles.get("fake_proc")
    if fake_proc is not None:
        result = _terminate_pid(fake_proc.pid, 8.0)
        cleanup["kills"].append(result)
        if not result.get("ok"):
            cleanup["kill_errors"].append({
                "pid": fake_proc.pid,
                "error": result.get("error") or "terminate_failed",
                "method": result.get("method"),
            })
    _cleanup_files(handles.get("logs") or [])
    ports = [int(p) for p in (state.get("ports") or {}).values() if p]
    cleanup["ports_released"] = _assert_ports_released(ports)
    recorded = [state.get("opencode_pid"), state.get("spawned_pid"), state.get("fake_pid")]
    cleanup["alive_after"] = [{"pid": pid, "alive": _pid_alive(pid)}
                              for pid in dict.fromkeys(p for p in recorded if p)]
    cleanup["stopped"] = True
    return cleanup
