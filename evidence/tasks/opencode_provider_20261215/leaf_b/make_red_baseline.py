"""Build a pristine pre-fix baseline copy of model_runner.py for RED evidence.

Copies the current (fixed) model_runner.py into red_baseline/ and surgically
removes the opencode session-header changes so the new test file can be run
against the pre-fix behavior without touching repository production files.
"""
from __future__ import annotations

import os
import shutil

ROOT = r"D:\eureka_agent"
SESSION = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session")
OUT = os.path.join(ROOT, "test_reports", "opencode_provider_20261215", "leaf_b",
                   "red_baseline")


def undo(text: str) -> str:
    pairs = [
        (
            'DEFAULT_USER_AGENT = "ai-sdk/openai-compatible/1.0.0"\n'
            "# opencode（Zen / Go）网关要求携带会话标识头；缺失会 HTTP 400 MissingSessionID。\n"
            'OPENCODE_SESSION_HEADER = "x-opencode-session"\n',
            'DEFAULT_USER_AGENT = "ai-sdk/openai-compatible/1.0.0"\n',
        ),
        (
            '        self.stream = bool(stream)\n'
            "        # opencode 家族会话头默认值：每 runner 稳定非空（不含密钥）；\n"
            "        # 调用方经 ``chat(session_id=...)`` 传入时优先使用传入值。\n"
            '        self._default_session_id = f"eureka-{uuid.uuid4().hex}"\n'
            "\n"
            "    def _now(self) -> float:\n"
            "        return self._clock()\n"
            "\n"
            "    def _is_opencode_family(self) -> bool:\n"
            '        """provider 家族判定：provider 前缀 opencode 或 base_url host 属 opencode.ai。"""\n'
            '        provider = str(self.provider or "").strip().lower()\n'
            '        if provider.startswith("opencode"):\n'
            "            return True\n"
            "        try:\n"
            '            host = (urllib.parse.urlparse(self.base_url).hostname or "").strip().lower()\n'
            "        except Exception:  # noqa: BLE001 - 解析失败按非家族处理\n"
            '            host = ""\n'
            '        return host == "opencode.ai" or host.endswith(".opencode.ai")\n',
            "        self.stream = bool(stream)\n"
            "\n"
            "    def _now(self) -> float:\n"
            "        return self._clock()\n",
        ),
        (
            "             on_tool_call: Any = None,\n"
            "             options: dict | None = None,\n"
            "             session_id: str | None = None) -> ModelResponse:\n",
            "             on_tool_call: Any = None,\n"
            "             options: dict | None = None) -> ModelResponse:\n",
        ),
        (
            "            request = self._build_request(payload, session_id=session_id)\n"
            "            return self._chat_stream(request, cancel, on_delta, on_reasoning,\n",
            "            request = self._build_request(payload)\n"
            "            return self._chat_stream(request, cancel, on_delta, on_reasoning,\n",
        ),
        (
            "        request = self._build_request(payload, session_id=session_id)\n"
            "        if self.stream:\n",
            "        request = self._build_request(payload)\n"
            "        if self.stream:\n",
        ),
        (
            "    def _build_request(self, payload: dict,\n"
            "                       session_id: str | None = None) -> urllib.request.Request:\n"
            '        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")\n'
            "        headers = {\n"
            '            "Content-Type": "application/json; charset=utf-8",\n'
            '            "Authorization": f"Bearer {self._api_key}",\n'
            '            "User-Agent": DEFAULT_USER_AGENT,\n'
            "        }\n"
            "        if self._is_opencode_family():\n"
            '            requested = session_id.strip() if isinstance(session_id, str) else ""\n'
            "            headers[OPENCODE_SESSION_HEADER] = requested or self._default_session_id\n"
            "        return urllib.request.Request(\n"
            '            self._endpoint(), data=body, method="POST", headers=headers,\n'
            "        )\n",
            "    def _build_request(self, payload: dict) -> urllib.request.Request:\n"
            '        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")\n'
            "        return urllib.request.Request(\n"
            '            self._endpoint(), data=body, method="POST",\n'
            "            headers={\n"
            '                "Content-Type": "application/json; charset=utf-8",\n'
            '                "Authorization": f"Bearer {self._api_key}",\n'
            '                "User-Agent": DEFAULT_USER_AGENT,\n'
            "            },\n"
            "        )\n",
        ),
    ]
    for new, old in pairs:
        assert new in text, f"expected fixed snippet not found: {new[:80]!r}"
        text = text.replace(new, old, 1)
    return text


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    src = os.path.join(SESSION, "model_runner.py")
    with open(src, "r", encoding="utf-8") as fh:
        fixed = fh.read()
    baseline = undo(fixed)
    with open(os.path.join(OUT, "model_runner.py"), "w", encoding="utf-8") as fh:
        fh.write(baseline)
    shutil.copyfile(
        os.path.join(SESSION, "test_model_runner_opencode_session_header.py"),
        os.path.join(OUT, "test_model_runner_opencode_session_header.py"))
    shutil.copyfile(
        os.path.join(SESSION, "conftest.py"),
        os.path.join(OUT, "conftest.py"))
    print(f"baseline written: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
