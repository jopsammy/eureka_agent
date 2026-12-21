from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\u0_subagent_state.py')
s = p.read_text(encoding='utf-8')
s = s.replace(
    'FAILURE_KINDS: List[str] = ["error", "human_aborted", "timeout"]',
    'FAILURE_KINDS: List[str] = ["error", "human_aborted", "timeout"]\nEVIDENCE_KINDS: List[str] = ["action_receipt", "cancel_reason"]'
)
s = s.replace(
    '    {"from": ["unknown"], "to": ["succeeded", "failed", "cancelled"]},\n]',
    '''    {"from": ["unknown"], "to": ["succeeded", "failed", "cancelled"]},
    {
        "from": ["succeeded", "failed", "cancelled"],
        "to": ["failed"],
        "failureKind": ["human_aborted", "timeout", "error"],
        "evidence": ["action_receipt", "cancel_reason"],
    },
]'''
)
s = s.replace(
    'def is_legal_transition(frm: Any, to: Any, failure_kind: Optional[str] = None) -> bool:',
    'def is_legal_transition(frm: Any, to: Any, failure_kind: Optional[str] = None,\n                        evidence_kind: Optional[str] = None) -> bool:'
)
s = s.replace(
    '''        if to not in t["to"]:
            continue
        if to != "failed":
            return True''',
    '''        if to not in t["to"]:
            continue
        evidence = t.get("evidence")
        if evidence and (not evidence_kind or evidence_kind not in evidence):
            continue
        if to != "failed":
            return True'''
)
s = s.replace(
    'def assert_legal_transition(frm: Any, to: Any, failure_kind: Optional[str] = None) -> None:',
    'def assert_legal_transition(frm: Any, to: Any, failure_kind: Optional[str] = None,\n                            evidence_kind: Optional[str] = None) -> None:'
)
s = s.replace(
    '    if not is_legal_transition(frm, to, failure_kind):',
    '    if not is_legal_transition(frm, to, failure_kind, evidence_kind):'
)
s = s.replace(
    '        suffix = "(%s)" % failure_kind if failure_kind else ""',
    '        suffix = "(%s%s)" % (failure_kind or "", ("[%s]" % evidence_kind) if evidence_kind else "")'
)
s = s.replace(
    '''    def apply(self, session_id: str, to: str, failure_kind: Optional[str] = None,
              at: Optional[int] = None) -> Dict[str, Any]:
        cur = self.get(session_id)
        if cur["state"] == to and cur.get("failureKind") == failure_kind:
            return cur
        assert_legal_transition(cur["state"], to, failure_kind)
        nxt = {
            "sessionId": session_id,
            "state": to,
            "failureKind": failure_kind if to == "failed" else None,
            "stateVersion": STATE_VERSION,
            "asOf": at if at is not None else self._now(),
        }''',
    '''    def apply(self, session_id: str, to: str, failure_kind: Optional[str] = None,
              at: Optional[int] = None, evidence: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        cur = self.get(session_id)
        if cur["state"] == to and cur.get("failureKind") == failure_kind:
            return cur
        evidence_kind = evidence.get("kind") if isinstance(evidence, dict) else None
        assert_legal_transition(cur["state"], to, failure_kind, evidence_kind)
        timestamp = at if at is not None else self._now()
        nxt = {
            "sessionId": session_id,
            "state": to,
            "failureKind": failure_kind if to == "failed" else None,
            "stateVersion": STATE_VERSION,
            "asOf": timestamp,
        }
        if isinstance(evidence, dict):
            audit_entry = dict(evidence)
            audit_entry["priorState"] = cur["state"]
            audit_entry["at"] = timestamp
            nxt["lastEvidence"] = audit_entry
            nxt["audit"] = (list(cur.get("audit") or []) + [audit_entry])[-16:]'''
)
s = s.replace(
    '''    def drive_to(self, session_id: str, to: str, failure_kind: Optional[str] = None,
                 at: Optional[int] = None) -> Dict[str, Any]:
        cur = self.get(session_id)
        if cur["state"] == to:
            return cur
        if is_terminal_state(cur["state"]):
            if cur["state"] == "unknown" and to in ("succeeded", "failed", "cancelled"):
                pass
            else:
                return cur''',
    '''    def drive_to(self, session_id: str, to: str, failure_kind: Optional[str] = None,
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
)
s = s.replace(
    '''            last = self.apply(session_id, step_state, failure_kind if is_last else None, at)''',
    '''            last = self.apply(session_id, step_state, failure_kind if is_last else None, at,
                               evidence if is_last else None)'''
)
s = s.replace(
    '''    def settle_from_evidence(self, session_id: str, to: str,
                             failure_kind: Optional[str] = None, at: Optional[int] = None) -> Dict[str, Any]:
        return self.drive_to(session_id, to, failure_kind, at)''',
    '''    def settle_from_evidence(self, session_id: str, to: str,
                             failure_kind: Optional[str] = None, at: Optional[int] = None,
                             evidence: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self.drive_to(session_id, to, failure_kind, at, evidence)

    def reconcile_terminal(self, session_id: str, failure_kind: str,
                           evidence: Dict[str, Any], at: Optional[int] = None) -> Dict[str, Any]:
        """终态重置入口：仅 main action receipt / late cancel_reason 证据。"""
        cur = self.get(session_id)
        if cur["state"] == "failed" and cur.get("failureKind") == failure_kind:
            return cur
        if is_terminal_state(cur["state"]):
            return self.apply(session_id, "failed", failure_kind, at, evidence)
        return self.drive_to(session_id, "failed", failure_kind, at, evidence)'''
)
s = s.replace(
    '''def settle_session(session_id: str, to: str, failure_kind: Optional[str] = None,
                   at: Optional[int] = None) -> Dict[str, Any]:
    """凭证据对账收口（**写面**；终态不可逆，unknown 除外）。"""
    return _PRODUCTION_REGISTRY.settle_from_evidence(session_id, to, failure_kind, at)''',
    '''def settle_session(session_id: str, to: str, failure_kind: Optional[str] = None,
                   at: Optional[int] = None, evidence: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """凭证据对账收口（**写面**；终态不可逆，unknown 除外；终态重置须证据）。"""
    return _PRODUCTION_REGISTRY.settle_from_evidence(session_id, to, failure_kind, at, evidence)


def reconcile_terminal(session_id: str, failure_kind: str, evidence: Dict[str, Any],
                       at: Optional[int] = None) -> Dict[str, Any]:
    """终态重置生产入口（action_receipt / cancel_reason 证据门）。"""
    return _PRODUCTION_REGISTRY.reconcile_terminal(session_id, failure_kind, evidence, at)'''
)
p.write_text(s, encoding='utf-8')
print('python state updated')
