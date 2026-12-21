from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
old = '''        self._finished.add(record.get("parent") or "unknown", child_id)
        # A（2026-10-21）：父 task part 已带 cancelReason ⇒ 终止；不得被 idle 洗成 succeeded。'''
new = '''        self._finished.add(record.get("parent") or "unknown", child_id)
        self._completed[child_id] = record
        if len(self._completed) > self._terminal_cause_limit:
            self._completed.pop(next(iter(self._completed)), None)
        # A（2026-10-21）：父 task part 已带 cancelReason ⇒ 终止；不得被 idle 洗成 succeeded。'''
assert old in s
s = s.replace(old, new, 1)
p.write_text(s, encoding='utf-8')
print('normal completed record added')
