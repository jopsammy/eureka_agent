# -*- coding: utf-8 -*-
"""Batch 2 集成 harness（2026-08-26 策略文档 §八 Batch 2 = B/C）。

真核（opencode serve 子进程，随机端口）+ 进程内真桥接（create_bridge_server）
+ 真 Python 治理模块（Madoka 文件账本 / U5 真实结论路由）。

运行方式（工程根下）：
    python -m pytest tests/integration -v
（conftest 已把 modules/ 注入 sys.path，无需手动 PYTHONPATH。）

与单测的分界：本目录是唯一允许起真实外部进程、真实 LLM 调用的测试集，
不进 modules/ 单测回归（目录在 modules/ 之外，默认不收编）。
隔离边界：submission 账本 / 锚点目录 / U1 落盘用临时目录与内存替身
（U1 协议已由模块1 单测覆盖）；核 HTTP、桥接 HTTP、事务状态机、权限求值全真。
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time

import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODULES_DIR = os.path.join(REPO_ROOT, "modules")
if MODULES_DIR not in sys.path:
    sys.path.insert(0, MODULES_DIR)

KERNEL_BIN = os.path.join(
    REPO_ROOT, "opencode", "packages", "opencode", "dist",
    "opencode-windows-x64", "bin", "opencode.exe",
)
OPENCODE_CONFIG = os.path.expanduser("~/.config/opencode/opencode.json")
KERNEL_LOG = os.path.join(tempfile.gettempdir(), "eureka_itest_kernel.log")


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _wait_health(url: str, timeout: float = 30.0) -> None:
    import httpx

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            r = httpx.get(url, timeout=2.0, trust_env=False)
            if r.status_code < 500:
                return
        except Exception:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"核健康检查超时: {url}（日志: {KERNEL_LOG}）")


def _require_kernel_prerequisites() -> None:
    """核子进程门控（skip 条件仅两条硬环境依赖，LLM 不可达不 skip——那是真信号）：

    1. 核二进制存在；2. gn004 权限已编译进核配置（Cherry dev 跑过即满足）。
    """
    if not os.path.exists(KERNEL_BIN):
        pytest.skip(f"核二进制不存在: {KERNEL_BIN}")
    if not os.path.exists(OPENCODE_CONFIG):
        pytest.skip("核配置不存在（~/.config/opencode/opencode.json）——先跑 Cherry dev 或 madoka production-apply")
    with open(OPENCODE_CONFIG, encoding="utf-8") as f:
        cfg = json.load(f)
    perm = (cfg.get("agent") or {}).get("GN-004", {}).get("permission")
    if not perm:
        pytest.skip("gn004 权限未编译进核配置——先跑 madoka_compiler --production-apply 或 Cherry dev")


def _spawn_kernel_process(port: int, log_mode: str = "w"):
    """拉起真核子进程并等待健康；返回 (proc, log_handle, url)。失败已清理。"""
    env = {k: v for k, v in os.environ.items() if k.upper() not in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY")}
    env["NO_PROXY"] = "*"
    log = open(KERNEL_LOG, log_mode, encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [KERNEL_BIN, "serve", "--port", str(port)],
        cwd=REPO_ROOT,  # 必须工程根：sandbox/** 等权限模式按 cwd 解析
        env=env, stdout=log, stderr=subprocess.STDOUT,
     creationflags=(0x08000000 if os.name == "nt" else 0))
    url = f"http://127.0.0.1:{port}"
    try:
        _wait_health(f"{url}/api/health", timeout=30.0)
    except Exception:
        proc.terminate()
        log.close()
        raise
    return proc, log, url


@pytest.fixture(scope="session")
def kernel_url():
    """真实 opencode 核子进程（门控见 _require_kernel_prerequisites）。"""
    _require_kernel_prerequisites()
    port = _free_port()
    proc, log, url = _spawn_kernel_process(port)
    yield url
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except Exception:
        proc.kill()
    log.close()


@pytest.fixture(scope="session")
def bridge(kernel_url):
    """进程内真桥接 + 真治理消费者接线（账本/锚点/U1 落盘隔离到临时目录与内存）。

    不注入 spawn_fn/send_prompt_fn——gn004 拉起走真实核 HTTP，终态观察器自动
    推进 execution_* 终态（注入 mock 时观察器不启动，那是单测模式）。
    """
    import httpx
    from 模块0_核适配层 import u0_governance_consumer as gov
    from 模块0_核适配层 import u0_http_bridge as bridge_mod
    from 模块0_核适配层 import u0_kernel_adapter as kernel
    from 模块5_独立评测调度 import u5_review_scheduler as u5

    class _MemoryLedger:
        """内存 U1（鸭子类型 append + replay；U1 协议已由模块1 单测覆盖）。"""

        def __init__(self) -> None:
            self.events: list = []

        def replay(self, checkpoint_ref: str) -> list:
            return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]

        def append(self, event: dict) -> None:
            self.events.append(event)

    class _ConclusionSink:
        def __init__(self) -> None:
            self.received: list = []

        def __call__(self, conclusion: dict) -> None:
            self.received.append(conclusion)

    old_base = kernel.KERNEL_BASE_URL
    kernel.KERNEL_BASE_URL = kernel_url

    tmp = tempfile.TemporaryDirectory()
    store_path = os.path.join(tmp.name, "submission_events.jsonl")
    # 2026-09-26 适配（变更档 模块0-20260926-03）：anchors_dir 从 tmp 域外迁到工程根
    # sandbox/ 下——核权限模型按 cwd(REPO_ROOT) 解析，tmp 域外写入需权限请示，而本
    # fixture 未注入 signal_gateway（question_card 降级跳过）→ 请示被吞 → Homura
    # 执行死等 busy（anchor 用例 420s 超时红的根因，红归因锚=t8_recon/anchor_solo.txt：
    # assistant tool 调用后 busy 至终）。sandbox/** 在核 allow 域（④b 实证）无需请示。
    anchors_dir = os.path.join(REPO_ROOT, "sandbox", "itest-anchors")
    ledger = _MemoryLedger()
    sink = _ConclusionSink()

    gov.configure(
        stage_id="ITEST",
        anchors_dir=anchors_dir,
        homura_mode="real",
        route_conclusion_fn=u5.route_conclusion,
    )
    gov._STATE["ledger"] = ledger
    gov._STATE["ready"] = False
    u5.set_ledger(ledger)
    u5.set_conclusion_sink(sink)
    gov.reset_submission_store(store_path)
    assert gov._ensure_ready(), "治理消费者接线失败"

    server = bridge_mod.create_bridge_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}"
    client = httpx.Client(trust_env=False, timeout=30.0)

    yield {
        "url": url,
        "client": client,
        "kernel_url": kernel_url,
        "store_path": store_path,
        "ledger": ledger,
        "sink": sink,
    }

    client.close()
    server.shutdown()
    server.server_close()
    kernel.KERNEL_BASE_URL = old_base
    gov._STATE["route_conclusion_fn"] = None
    gov._STATE["ready"] = False
    gov._STATE["ledger"] = None
    u5.set_ledger(None)
    u5.set_conclusion_sink(None)
    gov.reset_submission_store(None)
    gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")
    tmp.cleanup()


# ---- Batch 3 harness 扩展（GN-004 O-5，2026-08-27 时序故障注入测试族） -------------
# session 作用域 fixture 无法表达「测试内杀核/重启核、测试内局部重建桥接、
# 跨重建共享 store_path/U1 落盘文件」——以下两件补齐该扩展点：
# - KernelProc / kernel_proc：可杀可重启的真核子进程（固定端口重启 = 生产同端口语义）；
# - bridge_stack_factory：测试内局部桥接栈工厂，每次调用新建桥接 server 并按生产
#   路径重接线治理消费者，多次调用共享同一临时目录（store_path/U1 文件），
#   等价于桥接进程内重建（重启恢复）语义。


class KernelProc:
    """可杀可重启的真核子进程管理器（Batch 3 故障注入用）。

    固定在初次分配的随机端口上重启——对齐生产「核同端口（4096）重启」语义：
    桥接/适配层经 KERNEL_BASE_URL 持有地址，核恢复后无需改指即可重连。
    """

    def __init__(self) -> None:
        self.port = _free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        self.proc: Optional[subprocess.Popen] = None
        self.log = None
        self._spawn()

    def _spawn(self) -> None:
        self.proc, self.log, _ = _spawn_kernel_process(self.port, log_mode="a")

    def kill(self) -> None:
        """硬杀核进程（故障注入注入点）；随后可 restart() 同端口恢复。"""
        if self.proc is not None and self.proc.poll() is None:
            self.proc.kill()
            try:
                self.proc.wait(timeout=10)
            except Exception:
                pass
        if self.log is not None:
            self.log.close()
            self.log = None

    def restart(self) -> None:
        """同端口重新拉起核并等待健康（上限 30s，与既有 harness 一致）。"""
        self._spawn()

    def stop(self) -> None:
        """收尾：活着则优雅终止，失败强杀；日志句柄必关。"""
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except Exception:
                self.proc.kill()
        if self.log is not None:
            self.log.close()
            self.log = None


@pytest.fixture
def kernel_proc():
    """函数级真核（可杀可重启）；门控与 session 级 kernel_url 完全一致。"""
    _require_kernel_prerequisites()
    proc = KernelProc()
    try:
        yield proc
    finally:
        proc.stop()


@pytest.fixture
def bridge_stack_factory():
    """测试内局部桥接栈工厂（Batch 3 / O-5）。

    每次调用：新建桥接 server（随机端口）+ 按生产路径重接线治理消费者
    （bus_publish_fn 绑定 _sse_bus_publish，与 run_bridge 一致），落盘隔离到
    本测试专属临时目录。多次调用共享同一 store_path/U1 文件 = 桥接进程内
    重建（重启恢复）语义。kernel_url 非空时把适配层指到该核。
    u1_file_backed=True 时 U1 落盘到本测试临时文件（供投影冷重建用例跨
    「重启」共享账本）；否则用内存 U1（鸭子类型，协议已由模块1 单测覆盖）。
    """
    import httpx
    from 模块0_核适配层 import u0_governance_consumer as gov
    from 模块0_核适配层 import u0_http_bridge as bridge_mod
    from 模块0_核适配层 import u0_kernel_adapter as kernel
    from 模块5_独立评测调度 import u5_review_scheduler as u5

    class _MemoryLedger:
        """内存 U1（鸭子类型 append + replay；U1 协议已由模块1 单测覆盖）。"""

        def __init__(self) -> None:
            self.events: list = []

        def replay(self, checkpoint_ref: str) -> list:
            return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]

        def append(self, event: dict) -> None:
            self.events.append(event)

    tmp = tempfile.TemporaryDirectory()
    servers: list = []
    clients: list = []
    old_base = kernel.KERNEL_BASE_URL
    old_bus = gov._STATE.get("bus_publish_fn")
    u1_data_file_old: list = []

    def _create(
        kernel_url: str = "",
        store_name: str = "submission_events.jsonl",
        u1_file_backed: bool = False,
        homura_mode: str = "real",
    ) -> dict:
        if kernel_url:
            kernel.KERNEL_BASE_URL = kernel_url
        store_path = os.path.join(tmp.name, store_name)
        anchors_dir = os.path.join(tmp.name, ".anchors")
        if u1_file_backed:
            import 模块1_治理事件日志.u1_governance_ledger as u1

            if not u1_data_file_old:
                u1_data_file_old.append(u1._DATA_FILE)
            u1._DATA_FILE = os.path.join(tmp.name, "u1_events.jsonl")
            ledger = u1
        else:
            ledger = _MemoryLedger()
        gov.configure(
            stage_id="ITEST",
            anchors_dir=anchors_dir,
            homura_mode=homura_mode,
            bus_publish_fn=bridge_mod._sse_bus_publish,
            route_conclusion_fn=u5.route_conclusion,
        )
        gov._STATE["ledger"] = ledger
        gov._STATE["ready"] = False
        u5.set_ledger(ledger)
        gov.reset_submission_store(store_path)
        assert gov._ensure_ready(), "治理消费者接线失败"
        server = bridge_mod.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        client = httpx.Client(trust_env=False, timeout=30.0)
        clients.append(client)
        return {
            "url": f"http://127.0.0.1:{server.server_address[1]}",
            "server": server,
            "client": client,
            "store_path": store_path,
            "anchors_dir": anchors_dir,
            "ledger": ledger,
            "tmp_dir": tmp.name,
        }

    yield _create

    for client in clients:
        try:
            client.close()
        except Exception:
            pass
    for server in servers:
        try:
            server.shutdown()
            server.server_close()
        except Exception:
            pass
    kernel.KERNEL_BASE_URL = old_base
    gov._STATE["bus_publish_fn"] = old_bus
    gov._STATE["route_conclusion_fn"] = None
    gov._STATE["ready"] = False
    gov._STATE["ledger"] = None
    u5.set_ledger(None)
    u5.set_conclusion_sink(None)
    gov.reset_submission_store(None)
    gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")
    if u1_data_file_old:
        import 模块1_治理事件日志.u1_governance_ledger as u1

        u1._DATA_FILE = u1_data_file_old[0]
    tmp.cleanup()
