from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
sys.path.insert(0, str(ROOT / "modules" / "模块i_EurekaProkaryon" / "session"))
import model_runner as mr

for n in ["X-Test", "X-Test\n", "X-Test\r", "X-Test\r\n", "X_Test", "X:Test", ""]:
    print(repr(n), bool(mr.CUSTOM_HEADER_NAME_RE.match(n)))
print("sanitize:", mr.sanitize_custom_headers({"X-Test\n": "v", "X-Ok": "ok"}))
runner = mr.ModelRunner(
    api_key="k",
    base_url="http://127.0.0.1:9/v1",
    model="m",
    headers={"X-Test\n": "v", "X-Ok": "ok"},
)
try:
    req = runner._build_request({"model": "m", "messages": []})
    print("req headers ok", list(req.header_items()))
except Exception as exc:  # noqa: BLE001
    print("build_request error:", type(exc).__name__, str(exc))
