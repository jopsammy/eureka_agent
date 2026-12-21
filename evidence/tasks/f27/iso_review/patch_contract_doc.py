from pathlib import Path
p = Path(r'D:\eureka_agent\.trae\documents\20261021_模块0_subagent_state_110动作收据契约.md')
s = p.read_text(encoding='utf-8')
old = '''- 状态：**影响面已冻结，可执行**。
- 下一步：写 schema 1.1.0 + 三侧镜像；完成后跑 `pytest test_u0_subagent_state.py
  test_u0_task_subagent_synthesizer.py` 与 renderer/main 状态机套件。'''
new = '''- 状态：**影响面已冻结，主体已落地；待 GN-004 复审**。
- 已跑：Python state 26 / synth 19 / renderer state 41 / main state 11 / hook+callbacks 18 / 主进程 mapper 4 / typecheck web+node 0。
- 下一步：真实 UI 复验 + GN-004 复审；残余见 A+C 文档 §六。'''
assert old in s
p.write_text(s.replace(old, new), encoding='utf-8')
print('contract doc updated')
