# -*- coding: utf-8 -*-
"""桥手术式追踪包装器（测试侧，零产品码改动）：

1) 导入桥模块（不启动），替换 _DroppingQueue 三方法为带追踪版本；
2) 包装 socketserver.StreamRequestHandler.setup，使得每个连接的 wfile 的
   write/flush 全程写轨迹到 trace 文件；
3) 启动 loop 存活探针线程（每 2s 向全局 loop 投递 trivial 协程）；
4) 调 mod.main() 启动桥。

轨迹文件 = env EUREKA_TRACE_FILE。
"""
import asyncio
import logging
import os
import socketserver
import sys
import threading
import time

TRACE = os.environ.get("EUREKA_TRACE_FILE", r"d:\eureka_agent\test_reports\f17_r5\diag\trace_default.log")
_tf = open(TRACE, "a", encoding="utf-8")
_tf_lock = threading.Lock()


def T(msg: str) -> None:
    with _tf_lock:
        _tf.write(f"{time.strftime('%H:%M:%S')}.{int(time.time()*1000)%1000:03d} [{threading.current_thread().name}] {msg}\n")
        _tf.flush()


logging.basicConfig(level=logging.DEBUG, format="%(asctime)s [%(levelname)s] %(message)s")

# 1) 导入模块（模块本身不 auto-run）
sys.path.insert(0, r"d:\eureka_agent")
sys.path.insert(0, r"d:\eureka_agent\modules")
import importlib
mod = importlib.import_module("modules.模块0_核适配层.u0_http_bridge")

# 2) 队列追踪
Q = mod._DroppingQueue
orig_put_t = Q.put_terminal
orig_put_d = Q.put_delta
orig_get = Q.get


def put_terminal(self, item):
    r = orig_put_t(self, item)
    T(f"QUEUE put_terminal len={len(self._items)}")
    return r


def put_delta(self, item):
    r = orig_put_d(self, item)
    T(f"QUEUE put_delta ok={r} len={len(self._items)}")
    return r


def get(self):
    r = orig_get(self)
    T(f"QUEUE get -> {'FRAME' if r is not None else 'None'} len_after={len(self._items)}")
    return r


Q.put_terminal = put_terminal
Q.put_delta = put_delta
Q.get = get

# 3) wfile 追踪
_orig_setup = socketserver.StreamRequestHandler.setup


def setup(self):
    _orig_setup(self)
    real = self.wfile

    class TW:
        def write(self, b):
            T(f"WFILE write {len(b)}B")
            return real.write(b)

        def flush(self):
            T("WFILE flush")
            return real.flush()

        def writelines(self, lines):
            T(f"WFILE writelines {len(lines)}")
            return real.writelines(lines)

        def __getattr__(self, k):
            return getattr(real, k)

    self.wfile = TW()


socketserver.StreamRequestHandler.setup = setup

# 4) loop 存活探针
def prober():
    time.sleep(2)
    try:
        loop = mod._get_global_loop()
    except Exception as e:
        T(f"PROBE loop get err {e}")
        return

    async def tick():
        return 1

    while True:
        try:
            fut = asyncio.run_coroutine_threadsafe(tick(), loop)
            fut.result(timeout=3)
            T("PROBE loop ALIVE")
        except Exception as e:
            T(f"PROBE loop STUCK: {type(e).__name__} {e}")
        time.sleep(2)


threading.Thread(target=prober, daemon=True, name="loop-prober").start()
T("=== wrapper armed ===")
mod.main()
