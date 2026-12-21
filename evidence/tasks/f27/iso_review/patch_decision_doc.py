from pathlib import Path
p = Path(r'D:\eureka_agent\.trae\documents\20261021_模块0_A+C_GN004阻断与再裁.md')
s = p.read_text(encoding='utf-8')
s = s.replace('status: "待裁决"', 'status: "修复中"')
add = '''

## 六、裁决与执行回执（2026-10-21）

- 人类批准 **A 方案并授权契约化**。
- 已落 `subagent_state` **1.0.0 → 1.1.0（MINOR）**：`evidenceKinds` + 受控终态→failed 证据门；三侧镜像同步。
- HARD-1：晚到 cancelReason 发 correction finish；no-busy idle 按注册表证据收口（真实短任务 completed / 伪 idle unknown）；engine interrupted 归 error。
- HARD-2：`reconcileTerminalFromAction` 去 `remove`，改证据化 apply；记录 `lastEvidence`（含 priorState）与有界 `audit`。
- 测试：state 41 / main 11 / synth 17 / Python state 26 / f27 hook+callbacks 17；typecheck web/node 0。
- 未闭合：F4 真实留言、F6/WP-E、F34 root/主进程真实链、subtree 后代动作收据覆盖、真实 UI 复验、GN-004 重跑；f27/W1-β 仍不闭合。
'''
if '裁决与执行回执' not in s:
    s = s.rstrip() + add
    p.write_text(s, encoding='utf-8')
    print('decision doc updated')
else:
    print('exists')
