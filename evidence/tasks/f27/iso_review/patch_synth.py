from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
s = s.replace('import os\nimport re\n', 'import os\nimport re\nimport time\n')
s = s.replace(
'''        self._terminal_causes: Dict[str, str] = {}
        self._terminal_cause_limit = 4096
        # 2026-10-21：只对「见�?busy」的子会话在 idle 时收口；避免 spawn 初始 idle
        # 或桥重启后的�?idle 被误判为完成（真实运行态仍由后�?busy/idle 收敛）�?
        self._seen_busy: set[str] = set()''',
'''        self._terminal_causes: Dict[str, str] = {}
        self._terminal_cause_limit = 4096
        # 2026-10-21（A 晚到证据）：已 finish 的记录留存，供 idle 之后到达的 cancelReason
        # 发 correction finish（终态重置须 cancel_reason 证据；不 remove/不重造历史）�?
        self._completed: Dict[str, Dict[str, str]] = {}
        self._corrected: set[str] = set()
        # 2026-10-21：只对「见�?busy」的子会话在 idle 时收口；避免 spawn 初始 idle
        # 或桥重启后的�?idle 被误判为完成（真实运行态仍由后�?busy/idle 收敛）�?
        self._seen_busy: set[str] = set()'''
)
s = s.replace(
'''        self._note_terminal_cause(event)
        if etype == "session.created" or etype == "session.updated":
            return self._consume_birth(event)
        if etype == "session.status":
            return self._consume_status(event)
        return []''',
'''        corrections = self._note_terminal_cause(event)
        if etype == "session.created" or etype == "session.updated":
            return corrections + self._consume_birth(event)
        if etype == "session.status":
            return corrections + self._consume_status(event)
        return corrections'''
)
s = s.replace(
'''    def _note_terminal_cause(self, event: Dict[str, Any]) -> None:
        """从父 task part 的 cancelReason 提取子会话终止原因（A）�?
        只读同流事件，不发额外请求；找不到 cancelReason 时零副作用�?
        reason 映射：interrupted -> human_aborted；hung/timeout -> timeout；其余 -> error�?
        """
        for item in self._walk_dicts(event):
            cause = item.get("cancelReason")
            if not isinstance(cause, dict):
                continue
            child_id = cause.get("sessionId") or item.get("sessionId")
            if not isinstance(child_id, str) or not child_id:
                continue
            reason = str(cause.get("reason") or "").lower()
            if reason == "interrupted":
                failure_kind = "human_aborted"
            elif reason in ("hung", "timeout", "timed_out"):
                failure_kind = "timeout"
            else:
                failure_kind = "error"
            if len(self._terminal_causes) >= self._terminal_cause_limit:
                # 仅淘汰最老一条；不整�?clear（防丢新证据）�?
                self._terminal_causes.pop(next(iter(self._terminal_causes)), None)
            self._terminal_causes[child_id] = failure_kind''',
'''    def _note_terminal_cause(self, event: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从父 task part 的 cancelReason 提取子会话终止原因（A）�?

        返回需要补发的 correction finish：仅当该子会话已经以 completed/unknown 收口、
        且此前未纠正时；否则只缓存 cause，供随后 idle 结算使用。只读同流事件，零 I/O�?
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
                # engine 中断不等于人类中止；仅 human/arbiter/interrupted 来源算 human_aborted�?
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
                # 状态机未在可重置位（如 running）时，由后续 idle 正常结算；不伪造 correction�?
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
            # 仅淘汰最老一条；不整�?clear（防丢新证据）�?
            self._terminal_causes.pop(next(iter(self._terminal_causes)), None)
        self._terminal_causes[child_id] = failure_kind'''
)
s = s.replace(
'''        if child_id not in self._seen_busy:
            return []  # 未见 busy：spawn 初始 idle / 桥重启伪 idle，不收口''',
'''        if child_id not in self._seen_busy:
            # 首帧即 idle（短任务 / 桥重启丢 busy）：不能永久停在 settling；
            # 无 cause 时以 unknown 显式收口（不冒充 completed），有 cause 时由下方 failed 分支处理�?
            record = self._started.pop(child_id, None)
            if record is None:
                return []
            self._finished.add(record.get("parent") or "unknown", child_id)
            failure_kind = self._terminal_causes.pop(child_id, None)
            self._completed[child_id] = record
            if len(self._completed) > self._terminal_cause_limit:
                self._completed.pop(next(iter(self._completed)), None)
            if failure_kind is not None:
                _state.settle_session(child_id, "failed", failure_kind)
                status = "failed"
            else:
                _state.settle_session(child_id, "unknown")
                status = "unknown"
            return [
                {
                    "type": "subagent-finish",
                    "ref": record["ref"],
                    "childSessionId": child_id,
                    "parentSessionId": record["parent"],
                    "status": status,
                }
            ]'''
)
s = s.replace(
'''        _finished.add(record.get("parent") or "unknown", child_id)
        # A�?026-10-21）：从 task part 已带 cancelReason 时终止；不得被 idle 洗成 succeeded�?
        failure_kind = self._terminal_causes.pop(child_id, None)''',
'''        _finished.add(record.get("parent") or "unknown", child_id)
        self._completed[child_id] = record
        if len(self._completed) > self._terminal_cause_limit:
            self._completed.pop(next(iter(self._completed)), None)
        # A�?026-10-21）：从 task part 已带 cancelReason 时终止；不得被 idle 洗成 succeeded�?
        failure_kind = self._terminal_causes.pop(child_id, None)'''
)
p.write_text(s, encoding='utf-8')
print('synth updated')
