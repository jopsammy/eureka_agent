from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
old = '''            if failure_kind is not None:
                _state.settle_session(child_id, "failed", failure_kind)
                status = "failed"
            else:
                _state.settle_session(child_id, "unknown")
                status = "unknown"'''
new = '''            if failure_kind is not None:
                _state.settle_session(child_id, "failed", failure_kind)
                status = "failed"
            else:
                # 出生帧已 feed busy 的会话（注册表 running/spawning/settling）= 真实短任务：completed；
                # 仅注册表无运行证据（桥重启伪 idle）才 unknown，不冒充 completed。
                proj_state = _state.project_session(child_id).get("state")
                if proj_state in ("running", "spawning", "settling"):
                    _state.settle_session(child_id, "succeeded")
                    status = "completed"
                elif proj_state == "failed":
                    status = "failed"
                else:
                    _state.settle_session(child_id, "unknown")
                    status = "unknown"'''
assert old in s
s = s.replace(old, new)
p.write_text(s, encoding='utf-8')
print('status branch updated')
