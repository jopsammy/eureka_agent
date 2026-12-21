from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(r"D:\eureka_agent")
sys.path.insert(0, str(ROOT / "modules" / "模块i_EurekaProkaryon" / "session"))
import model_runner as mr  # noqa: E402


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)
        self.server.received = True  # type: ignore[attr-defined]
        self.server.received_headers = list(self.headers.items())  # type: ignore[attr-defined]
        body = json.dumps({
            "choices": [{"index": 0, "message": {"role": "assistant", "content": "OK"},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
httpd.received = False  # type: ignore[attr-defined]
httpd.received_headers = []  # type: ignore[attr-defined]
thread = threading.Thread(target=httpd.serve_forever, daemon=True)
thread.start()
base = f"http://127.0.0.1:{httpd.server_address[1]}/v1"
runner = mr.ModelRunner(api_key="k", base_url=base, model="m",
                        headers={"X-Bad\n": "v", "X-Ok": "ok"})
result = {
    "expected": "invalid trailing-LF header name dropped; request succeeds with X-Ok only",
    "received": False,
    "http_status": None,
    "error": None,
}
try:
    response = runner.chat([{"role": "user", "content": "hi"}])
    result["http_status"] = int(response.http_status)
    result["error"] = None
except Exception as exc:  # noqa: BLE001
    result["error"] = f"{type(exc).__name__}: {exc}"
finally:
    try:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)
    except Exception:
        pass
result["received"] = bool(httpd.received)  # type: ignore[attr-defined]
result["passed"] = bool(result["http_status"] == 200 and result["received"])
(HERE / "bad_header_send_result.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
sys.exit(0 if result["passed"] else 1)
