# -*- coding: utf-8 -*-
"""E33 聚焦实验：B2（小帧稀疏流）上 requests 0 帧静默的字节级定位。

四案并排（同一 mini server 形态，popper-sword 观测先行——不再猜测 http.client
内部实现，直接观测 socket 字节与应用层产出）：
  F1: requests(iter_content 64) 经 TCP 代理 tap → proxy 记录 server→client 字节
      到达时刻；对照 requests 应用层帧数（字节到而应用层无产出 = 客户端库缓冲）
  F2: requests(iter_content 1) 直连 → 判别 chunk_size 语义
  F3: requests 直连 + raw._fp 手动 read(64) 循环 → 每次返回时刻/长度
  F4: 元信息：requests/urllib3 版本 + 响应头 + http.client 判定（length/will_close）
"""
import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests

OUT = Path(r"d:/eureka_agent/evidence/T9N/e33/e33_focus_result.json")
res = {"cases": {}}


class MiniHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    mode = "b2"

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(b'data: {"type":"server.connected"}\n\n')
        self.wfile.flush()
        for n in range(1, 13):
            time.sleep(3.0)
            payload = {"type": "mini.tick", "n": n}
            try:
                self.wfile.write(("data: " + json.dumps(payload) + "\n\n").encode())
                self.wfile.flush()
            except OSError:
                return


def start_server(port):
    srv = ThreadingHTTPServer(("127.0.0.1", port), MiniHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


# ---- TCP 代理 tap（F1 观测面）------------------------------------------------
class TapProxy:
    """127.0.0.1:listen_port -> 127.0.0.1:target_port；双向字节 + 时间戳落内存。"""

    def __init__(self, listen_port, target_port):
        self.events = []
        self._target = ("127.0.0.1", target_port)
        self._srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._srv.bind(("127.0.0.1", listen_port))
        self._srv.listen(4)
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def _accept_loop(self):
        while True:
            try:
                cs, _ = self._srv.accept()
            except OSError:
                return
            ts = socket.create_connection(self._target, timeout=5)
            threading.Thread(target=self._pipe, args=(cs, ts, "c2s"), daemon=True).start()
            threading.Thread(target=self._pipe, args=(ts, cs, "s2c"), daemon=True).start()

    def _pipe(self, src, dst, direction):
        try:
            while True:
                data = src.recv(4096)
                if not data:
                    break
                self.events.append({"t": round(time.time(), 3), "dir": direction, "n": len(data),
                                    "head": data[:60].decode("utf-8", "replace")})
                dst.sendall(data)
        except OSError:
            pass
        finally:
            try:
                dst.shutdown(socket.SHUT_WR)
            except OSError:
                pass


# ---- 客户端案 -----------------------------------------------------------------
def f1_requests_via_tap(url, t0):
    frames = []
    err = None
    try:
        r = requests.get(url, stream=True, timeout=(5, 5))
        buf = ""
        with r:
            for chunk in r.iter_content(chunk_size=64, decode_unicode=True):
                if time.time() - t0 > 24:
                    break
                buf += chunk
                while "\n\n" in buf:
                    fr, buf = buf.split("\n\n", 1)
                    for line in fr.splitlines():
                        if line.startswith("data:"):
                            frames.append({"dt": round(time.time() - t0, 3),
                                           "ev": line[5:60]})
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {exc}"
    return frames, err


def f2_requests_chunk1(url, t0):
    frames = []
    err = None
    try:
        r = requests.get(url, stream=True, timeout=(5, 5))
        buf = ""
        with r:
            for chunk in r.iter_content(chunk_size=1, decode_unicode=True):
                if time.time() - t0 > 24:
                    break
                buf += chunk
                while "\n\n" in buf:
                    fr, buf = buf.split("\n\n", 1)
                    for line in fr.splitlines():
                        if line.startswith("data:"):
                            frames.append({"dt": round(time.time() - t0, 3),
                                           "ev": line[5:60]})
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {exc}"
    return frames, err


def f3_raw_read64(url, t0):
    reads = []
    err = None
    try:
        r = requests.get(url, stream=True, timeout=(5, 5))
        raw = r.raw._fp  # http.client HTTPResponse
        while time.time() - t0 < 24:
            data = raw.read(64)  # 直接 fp.read —— 绕过 iter_content
            if not data:
                reads.append({"dt": round(time.time() - t0, 3), "n": 0, "eof": True})
                break
            reads.append({"dt": round(time.time() - t0, 3), "n": len(data),
                          "head": data[:50].decode("utf-8", "replace")})
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {exc}"
    finally:
        try:
            r.close()
        except Exception:  # noqa: BLE001
            pass
    return reads, err


def f4_meta(url):
    out = {}
    try:
        import urllib3
        out["requests"] = requests.__version__
        out["urllib3"] = urllib3.__version__
        r = requests.get(url, stream=True, timeout=(5, 5))
        out["status"] = r.status_code
        out["headers"] = dict(r.headers)
        out["raw_will_close"] = getattr(r.raw, "will_close", None)
        out["raw_length"] = getattr(r.raw, "length", None)
        out["raw_chunked"] = getattr(r.raw, "chunked", None)
        out["raw_readable_repr"] = repr(getattr(r.raw, "readable", None))
        r.close()
    except Exception as exc:  # noqa: BLE001
        out["err"] = f"{type(exc).__name__}: {exc}"
    return out


def main():
    srv = start_server(18780)
    time.sleep(0.2)

    # F4 元信息（独立短连接）
    res["cases"]["F4_meta"] = f4_meta("http://127.0.0.1:18780/api/event")

    # F1：tap proxy 18781 -> 18780
    tap = TapProxy(18781, 18780)
    t0 = time.time()
    f1_frames, f1_err = f1_requests_via_tap("http://127.0.0.1:18781/api/event", t0)
    time.sleep(0.5)
    res["cases"]["F1"] = {"frames_n": len(f1_frames), "frames": f1_frames, "err": f1_err,
                          "tap_s2c_events": [e for e in tap.events if e["dir"] == "s2c"],
                          "tap_c2s_events": [e for e in tap.events if e["dir"] == "c2s"]}

    # F2：chunk=1 直连
    t0 = time.time()
    f2_frames, f2_err = f2_requests_chunk1("http://127.0.0.1:18780/api/event", t0)
    res["cases"]["F2"] = {"frames_n": len(f2_frames), "frames": f2_frames, "err": f2_err}

    # F3：raw read(64)
    t0 = time.time()
    f3_reads, f3_err = f3_raw_read64("http://127.0.0.1:18780/api/event", t0)
    res["cases"]["F3"] = {"reads_n": len(f3_reads), "reads": f3_reads, "err": f3_err}

    srv.shutdown(); srv.server_close()
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({
        "F4": res["cases"]["F4_meta"],
        "F1": {"frames_n": len(f1_frames), "err": f1_err,
               "tap_s2c_count": len([e for e in tap.events if e["dir"] == "s2c"])},
        "F2": {"frames_n": len(f2_frames), "err": f2_err},
        "F3": {"reads_n": len(f3_reads), "err": f3_err,
               "first3": f3_reads[:3]},
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
