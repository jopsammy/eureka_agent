"""链1：模型层黑盒复现——假 provider 接受连接+请求后永不返回响应头。

期望（当前代码，不改产品）：
  ModelRunner(stream=True, timeout_s=2.0).chat(...) -> ModelCallError
  code == "model_timeout"; http_status is None; latency_ms ≈ 2000 (±300);
  ttft_ms is None。
带代码级 deadline（120s，含 hard exit）与 finally 关闭（server.shutdown）。
"""
from __future__ import annotations

import http.server
import json
import os
import socketserver
import sys
import threading
import time

SESSION_DIR = os.path.join(
    r"D:\eureka_agent", "modules", "模块i_EurekaProkaryon", "session")
sys.path.insert(0, SESSION_DIR)

from model_runner import ModelCallError, ModelRunner  # noqa: E402

DEADLINE_S = 120.0
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chain1_output.json")


def _watchdog():
    print("[deadline] %.0fs exceeded -> hard exit(3)" % DEADLINE_S, flush=True)
    os._exit(3)


class _NeverRespondHandler(http.server.BaseHTTPRequestHandler):
    """读完请求（headers+body）后阻塞，绝不写任何响应字节。"""

    protocol_version = "HTTP/1.1"
    block_until = threading.Event()

    def log_message(self, fmt, *args):  # noqa: D401 - silence access log
        pass

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)
        # 永不返回响应头：模拟「连接/请求已建立，响应头迟迟不到」。
        self.block_until.wait(timeout=30.0)


class _Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main() -> int:
    timer = threading.Timer(DEADLINE_S, _watchdog)
    timer.daemon = True
    timer.start()
    server = _Server(("127.0.0.1", 0), _NeverRespondHandler)
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    result: dict = {"python": sys.version.split()[0], "port": port, "timeout_s": 2.0}
    try:
        runner = ModelRunner(api_key="probe-not-a-real-key",
                             base_url="http://127.0.0.1:%d" % port,
                             model="deepseek-flash", timeout_s=2.0, stream=True)
        started = time.monotonic()
        caught = None
        try:
            runner.chat([{"role": "user", "content": "hello"}])
        except ModelCallError as exc:
            caught = exc
        wall_ms = int((time.monotonic() - started) * 1000)
        result["wall_ms"] = wall_ms
        if caught is None:
            result["outcome"] = "NO_EXCEPTION (unexpected)"
            ok = False
        else:
            result["outcome"] = "ModelCallError"
            result["code"] = caught.code
            result["http_status"] = caught.http_status
            result["latency_ms"] = caught.latency_ms
            result["ttft_ms"] = caught.ttft_ms
            result["str"] = str(caught)
            ok = (
                caught.code == "model_timeout"
                and caught.http_status is None
                and isinstance(caught.latency_ms, int)
                and abs(caught.latency_ms - 2000) <= 300
                and caught.ttft_ms is None
            )
        result["assert_ok"] = ok
    finally:
        _NeverRespondHandler.block_until.set()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        timer.cancel()

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("assert_ok") else 1


if __name__ == "__main__":
    sys.exit(main())
