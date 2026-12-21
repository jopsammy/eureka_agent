p = r'D:\eureka_agent\modules\模块0_核适配层\u0_task_subagent_synthesizer.py'
s = open(p, encoding='utf-8').read()
s = s.replace(
    '        self._terminal_causes: Dict[str, str] = {}\n        self._terminal_cause_limit = 4096\n',
    '        self._terminal_causes: Dict[str, str] = {}\n        self._terminal_cause_limit = 4096\n'
    '        # 2026-10-21：只对「见过 busy」的子会话在 idle 时收口；避免 spawn 初始 idle\n'
    '        # 或桥重启后的伪 idle 被误判为完成（真实运行态仍由后续 busy/idle 收敛）。\n'
    '        self._seen_busy: set[str] = set()\n',
)
old_status = """        if data.get("status") != "idle":
            return []  # busy/其他态不 finish
        record = self._started.pop(child_id, None)  # 出表防重复（首 idle 即 finish，U-2）
"""
new_status = """        if data.get("status") == "busy":
            self._seen_busy.add(child_id)
            return []
        if data.get("status") != "idle":
            return []  # 其他态不 finish
        if child_id not in self._seen_busy:
            return []  # 未见 busy：spawn 初始 idle / 桥重启伪 idle，不收口
        record = self._started.pop(child_id, None)  # 出表防重复（首个有效 idle 即 finish，U-2）
        self._seen_busy.discard(child_id)
"""
assert old_status in s
s = s.replace(old_status, new_status)
open(p, 'w', encoding='utf-8').write(s)
print('busy guard added')
