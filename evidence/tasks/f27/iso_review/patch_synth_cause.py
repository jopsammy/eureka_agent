from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
start = s.index('    def _note_terminal_cause')
end = s.index('    def _consume_birth', start)
new = '''    def _note_terminal_cause(self, event: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从父 task part 的 cancelReason 提取子会话终止原因（A）。

        返回需要补发的 correction finish：仅当该子会话已经以 completed/unknown 收口、
        且此前未纠正时；否则只缓存 cause，供随后 idle 结算使用。只读同流事件，零 I/O。
        """
        corrections: List[Dict[str, Any]] = []
        for item in self._walk_dicts(event):
            cause = item.get("cancelReason")
            if not isinstance(cause, dict):
                continue
            child_id = cause.get("sessionId") or item.get("sessionId")
            if not isinstance(child_id, str) or not child_id:
                continue
            reason = str(cause.get("reason") or "").lower()
            source = str(cause.get("source") or "")
            if reason == "interrupted":
                failure_kind = "error" if source == "engine" else "human_aborted"
            elif reason in ("hung", "timeout", "timed_out"):
                failure_kind = "timeout"
            else:
                failure_kind = "error"
            self._remember_cause(child_id, failure_kind)
            record = self._completed.get(child_id)
            if record is None or child_id in self._corrected:
                continue
            evidence = {
                "kind": "cancel_reason",
                "id": str(event.get("id") or ("cancel:" + child_id)),
                "source": source or "bridge_task_part",
                "at": int(time.time() * 1000),
            }
            try:
                _state.reconcile_terminal(child_id, failure_kind, evidence)
            except _state.SubagentStateError:
                continue
            self._corrected.add(child_id)
            corrections.append(
                {
                    "type": "subagent-finish",
                    "ref": record["ref"],
                    "childSessionId": child_id,
                    "parentSessionId": record["parent"],
                    "status": "failed",
                    "correction": True,
                    "cause": cause,
                }
            )
        return corrections

    def _remember_cause(self, child_id: str, failure_kind: str) -> None:
        if len(self._terminal_causes) >= self._terminal_cause_limit:
            self._terminal_causes.pop(next(iter(self._terminal_causes)), None)
        self._terminal_causes[child_id] = failure_kind

'''
p.write_text(s[:start] + new + s[end:], encoding='utf-8')
print('method replaced')
