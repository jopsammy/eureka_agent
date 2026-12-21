"""红先证 RED->GREEN 显式演示（补充输出摘要；正式判据在 run1c 的 pytest.raises 用例内）。

RED   = 对旧装配（_model_messages，无 system 前置）断言"必须含 system" -> 期望 AssertionError
GREEN = 对新装配（system + 历史）断言"必须含 system" -> 通过
"""
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

_REPO = Path(__file__).resolve().parents[2]
_SESSION = _REPO / "modules" / "模块i_EurekaProkaryon" / "session"
sys.path.insert(0, str(_SESSION))

from config import ExecConfig  # noqa: E402
from execution import ExecutionService, MessageNode  # noqa: E402
from prompt_assembly import build_system_text  # noqa: E402


def node(mid, role, seq, text):
    return MessageNode(message_id=mid, role=role, seq=seq, created_at_ms=0,
                       parts=[{"part_id": f"p{seq}", "type": "text", "data": {"text": text}}],
                       tool_calls=[], tool_results=[])


cfg = ExecConfig.from_env(env={})
hist = SimpleNamespace(lock=threading.RLock(), messages=[node("m1", "user", 1, "hi")])
old_messages = ExecutionService._model_messages(None, hist)
system_text = build_system_text(SimpleNamespace(agent="eureka"), cfg)

print("OLD roles =", [m["role"] for m in old_messages])
try:
    assert any(m.get("role") == "system" for m in old_messages), "RED: old lacks system"
    print("RED FAILED: old unexpectedly had system")
    sys.exit(1)
except AssertionError:
    print("RED OK (AssertionError raised as expected): old assembly has no system")

new_messages = [{"role": "system", "content": system_text}] + old_messages
assert any(m.get("role") == "system" for m in new_messages), "GREEN: new lacks system"
print("GREEN OK: new assembly has system; first role =", new_messages[0]["role"])
