from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
old = '            child_id = cause.get("sessionId") or item.get("sessionId")'
new = '''            # 父形 cancelReason（F34 arbiter）: cause.sessionId = 父会话；task part metadata.sessionId = 子会话。
            child_id = item.get("sessionId") or cause.get("sessionId")'''
assert old in s
s = s.replace(old, new, 1)
p.write_text(s, encoding='utf-8')
print('cause child id fixed')
