from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\u0_subagent_state.py')
s = p.read_text(encoding='utf-8')
old = '''    def drive_to(self, session_id: str, to: str, failure_kind: Optional[str] = None,
                 at: Optional[int] = None, evidence: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        cur = self.get(session_id)
        if cur["state"] == to:
            return cur
        if is_terminal_state(cur["state"]):
            if cur["state"] == "unknown" and to in ("succeeded", "failed", "cancelled"):
                pass
            elif to == "failed" and evidence:
                return self.apply(session_id, "failed", failure_kind, at, evidence)
            else:
                return cur'''
new = '''    def drive_to(self, session_id: str, to: str, failure_kind: Optional[str] = None,
                 at: Optional[int] = None, evidence: Optional[Dict[str, Any]] = None,
                 allow_terminal_noop: bool = False) -> Dict[str, Any]:
        cur = self.get(session_id)
        if cur["state"] == to:
            return cur
        if is_terminal_state(cur["state"]):
            if cur["state"] == "unknown" and to in ("succeeded", "failed", "cancelled"):
                pass
            elif to == "failed" and evidence:
                return self.apply(session_id, "failed", failure_kind, at, evidence)
            elif to == "failed" and cur["state"] != "failed" and not allow_terminal_noop:
                raise SubagentStateError(
                    "终态重置缺少证据：%s → failed（须 action_receipt / cancel_reason）" % cur["state"]
                )
            else:
                return cur'''
assert old in s
s = s.replace(old, new, 1)
old2 = '''    def settle_from_evidence(self, session_id: str, to: str,
                             failure_kind: Optional[str] = None, at: Optional[int] = None,
                             evidence: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self.drive_to(session_id, to, failure_kind, at, evidence)'''
new2 = '''    def settle_from_evidence(self, session_id: str, to: str,
                             failure_kind: Optional[str] = None, at: Optional[int] = None,
                             evidence: Optional[Dict[str, Any]] = None,
                             allow_terminal_noop: bool = False) -> Dict[str, Any]:
        return self.drive_to(session_id, to, failure_kind, at, evidence, allow_terminal_noop)'''
assert old2 in s
s = s.replace(old2, new2, 1)
old3 = '''def settle_session(session_id: str, to: str, failure_kind: Optional[str] = None,
                   at: Optional[int] = None, evidence: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """凭证据对账收口（**写面**；终态不可逆，unknown 除外；终态重置须证据）。"""
    return _PRODUCTION_REGISTRY.settle_from_evidence(session_id, to, failure_kind, at, evidence)'''
new3 = '''def settle_session(session_id: str, to: str, failure_kind: Optional[str] = None,
                   at: Optional[int] = None, evidence: Optional[Dict[str, Any]] = None,
                   allow_terminal_noop: bool = False) -> Dict[str, Any]:
    """凭证据对账收口（**写面**；终态不可逆，unknown 除外；终态重置须证据）。"""
    return _PRODUCTION_REGISTRY.settle_from_evidence(
        session_id, to, failure_kind, at, evidence, allow_terminal_noop
    )'''
assert old3 in s
s = s.replace(old3, new3, 1)
p.write_text(s, encoding='utf-8')
print('python strict terminal no-op')
