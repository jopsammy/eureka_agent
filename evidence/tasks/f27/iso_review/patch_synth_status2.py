from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
# add helper after enabled property
needle = '''    @property
    def enabled(self) -> bool:
        return self._enabled
'''
helper = needle + '''
    @staticmethod
    def _finish_status(state: Any) -> str:
        if state == "succeeded":
            return "completed"
        if state in ("failed", "cancelled"):
            return "failed"
        return "unknown"
'''
assert needle in s
s = s.replace(needle, helper, 1)
start = s.index('        if child_id not in self._seen_busy:')
end = s.index('\n\n# ---- 模块级单例', start)
new = '''        if child_id not in self._seen_busy:
            # 首帧即 idle（短任务 / 桥重启丢 busy）：不能永久停在 settling。
            record = self._started.pop(child_id, None)
            if record is None:
                return []
            self._finished.add(record.get("parent") or "unknown", child_id)
            failure_kind = self._terminal_causes.pop(child_id, None)
            self._completed[child_id] = record
            if len(self._completed) > self._terminal_cause_limit:
                self._completed.pop(next(iter(self._completed)), None)
            proj_state = _state.project_session(child_id).get("state")
            if proj_state in ("succeeded", "failed", "cancelled"):
                # 预结算终态：不再 settle（避免无证据终态 no-op），finish 由投影派生。
                status = self._finish_status(proj_state)
            elif failure_kind is not None:
                settled = _state.settle_session(child_id, "failed", failure_kind)
                status = self._finish_status(settled.get("state"))
            elif proj_state in ("running", "spawning", "settling"):
                settled = _state.settle_session(child_id, "succeeded")
                status = self._finish_status(settled.get("state"))
            else:
                settled = _state.settle_session(child_id, "unknown")
                status = self._finish_status(settled.get("state"))
            return [
                {
                    "type": "subagent-finish",
                    "ref": record["ref"],
                    "childSessionId": child_id,
                    "parentSessionId": record["parent"],
                    "status": status,
                }
            ]
        record = self._started.pop(child_id, None)  # 出表防重复（首个有效 idle 即 finish，U-2）
        self._seen_busy.discard(child_id)
        if record is None:
            return []  # 未合成 start 的会话（治理/未知）→ 孤儿 finish 防护
        # 终态排除（按**父域 namespace**隔离，防后续 updated 复活；有界、不整体 clear）
        self._finished.add(record.get("parent") or "unknown", child_id)
        self._completed[child_id] = record
        if len(self._completed) > self._terminal_cause_limit:
            self._completed.pop(next(iter(self._completed)), None)
        # A（2026-10-21）：父 task part 已带 cancelReason ⇒ 终止；不得被 idle 洗成 succeeded。
        failure_kind = self._terminal_causes.pop(child_id, None)
        proj_state = _state.project_session(child_id).get("state")
        if proj_state in ("succeeded", "failed", "cancelled"):
            # 预结算终态：finish 由投影派生，不再发起无证据的终态重置。
            _finish_status = self._finish_status(proj_state)
        else:
            settled = _state.settle_session(
                child_id, "failed", failure_kind
            ) if failure_kind is not None else _state.settle_session(child_id, "succeeded")
            _finish_status = self._finish_status(settled.get("state"))
        return [
            {
                "type": "subagent-finish",
                "ref": record["ref"],
                "childSessionId": child_id,
                "parentSessionId": record["parent"],
                "status": _finish_status,
            }
        ]'''
s = s[:start] + new + s[end:]
p.write_text(s, encoding='utf-8')
print('synth status mapping complete')
