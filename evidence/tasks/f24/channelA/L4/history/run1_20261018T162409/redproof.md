# f24 · 通道 A · L4 红先证两跑记录（判据非恒真证明）

- 生成：2026-10-18T16:25:40
- 机制：RED = 反事实断言（不存在的 marker / 计数 expected+999），期望 `AssertionError`；GREEN = 同判据函数正向断言，期望通过。两跑同时成立方判「判据非恒真」（AGENTS.md §4.13 两跑制）。
- 复用：B-01 `b01_redproof.py` 逐字节副本（落点=L4；数据=本层新案卷 cases/g1,g2,g3.json）。
- 复算命令：`python test_reports/f24/channelA/L4/b01_redproof.py red` 与 `... green`

## RED 跑

- 命令：`D:\miniconda3\python.exe -X utf8 D:\eureka_agent\test_reports\f24\channelA\L4\b01_redproof.py red`　exit code：**0**　耗时：0.48s　status：OK
- 结论：ok=True（6 项）

| 检查 | got | ok |
|---|---|---|
| R1 G1 不存在的 marker『NOEXIST-jdthgp』应在场（反事实） | AssertionError | True |
| R2 G1 assistant 计数 == 真实+999（反事实） | AssertionError | True |
| R3 G1 user 计数 == 真实+999（反事实） | AssertionError | True |
| R4 G2 不存在 todo key 命中（反事实） | AssertionError | True |
| R5 G2 todos 计数 == 真实+999（反事实） | AssertionError | True |
| R6 G3 不存在的 echo『NOEXIST-jdthgp』在 bash 输出（反事实） | AssertionError | True |

- 原始输出：[redproof_red.txt](redproof_red.txt)（stdout 原文）

## GREEN 跑

- 命令：`D:\miniconda3\python.exe -X utf8 D:\eureka_agent\test_reports\f24\channelA\L4\b01_redproof.py green`　exit code：**1**　耗时：0.6s　status：RC=1
- 结论：ok=False（6 项）

| 检查 | got | ok |
|---|---|---|
| C1 G1 user marker 在场（核侧可检索） | NO-ERROR | True |
| C2 G1 user==1 且 assistant==1（回合窗计数） | AssertionError | False |
| C3 G1 assistant 文本含 marker（等值） | AssertionError | False |
| C4 G2 todowrite 存在且 todos==2 且双 key 命中 | NO-ERROR | True |
| C5 G3 read+bash 工具在场且 bash 输出含 ECHO | NO-ERROR | True |
| C6 G3 cherry↔核差集：会话级 K2C=0 且消息级非预期=0（案件记录值） | AssertionError | False |

- 原始输出：[redproof_green.txt](redproof_green.txt)（stdout 原文）

## 裁决

- **红先证未闭合——见两跑明细（恒真嫌疑或输入异常）**
