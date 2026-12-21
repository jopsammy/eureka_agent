from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
old = '''            if failure_kind is not None:
                _state.settle_session(child_id, "failed", failure_kind)
                status = "failed"'''
new = '''            if failure_kind is not None:
                settled = _state.settle_session(child_id, "failed", failure_kind)
                settled_state = settled.get("state")
                status = "failed" if settled_state == "failed" else ("completed" if settled_state == "succeeded" else "unknown")'''
assert old in s
s = s.replace(old, new, 1)
old2 = '''        if failure_kind is not None:
            _state.settle_session(child_id, "failed", failure_kind)
            _finish_status = "failed"'''
new2 = '''        if failure_kind is not None:
            settled = _state.settle_session(child_id, "failed", failure_kind)
            settled_state = settled.get("state")
            # finish 状态必须由状态机投影派生：预结算 succeeded 时不得硬编码 failed。
            _finish_status = (
                "failed" if settled_state == "failed" else ("completed" if settled_state == "succeeded" else "unknown")
            )'''
assert old2 in s
s = s.replace(old2, new2, 1)
p.write_text(s, encoding='utf-8')
print('failure branch projection-derived')
