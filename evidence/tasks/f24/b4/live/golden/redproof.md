# f24 · B-01 红先证两跑记录（判据非恒真证明）

- 生成：2026-10-20 17:35:39
- 机制：RED = 反事实断言（不存在的 marker / 计数 expected+999），期望 `AssertionError`；GREEN = 同判据函数正向断言，期望通过。两跑同时成立方判「判据非恒真」。
- 复算命令：`python b01_redproof.py both`（= 依次子进程执行 red / green 两跑）

## RED 跑

- 命令：`python b01_redproof.py red`　exit code：**0**　耗时：0.4s
- 结论：ok=True（6 项）

```text
{
 "mode": "red",
 "ok": true,
 "ts": "2026-10-20 17:35:38",
 "checks": [
  {
   "name": "R1 G1 不存在的 marker『NOEXIST-uh2ewf』应在场（反事实）",
   "got": "AssertionError",
   "detail": "fake marker unexpectedly present",
   "ok": true
  },
  {
   "name": "R2 G1 assistant 计数 == 真实+999（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual count matched?!",
   "ok": true
  },
  {
   "name": "R3 G1 user 计数 == 真实+999（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual count matched?!",
   "ok": true
  },
  {
   "name": "R4 G2 不存在 todo key 命中（反事实）",
   "got": "AssertionError",
   "detail": "fake todo key unexpectedly present",
   "ok": true
  },
  {
   "name": "R5 G2 todos 计数 == 真实+999（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual todos count matched?!",
   "ok": true
  },
  {
   "name": "R6 G3 不存在的 echo『NOEXIST-uh2ewf』在 bash 输出（反事实）",
   "got": "AssertionError",
   "detail": "fake echo unexpectedly present",
   "ok": true
  }
 ]
}
[red] ok=True（6/6）
```

## GREEN 跑

- 命令：`python b01_redproof.py green`　exit code：**0**　耗时：0.6s
- 结论：ok=True（6 项）

```text
{
 "mode": "green",
 "ok": true,
 "ts": "2026-10-20 17:35:39",
 "checks": [
  {
   "name": "C1 G1 user marker 在场（核侧可检索）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "C2 G1 user==1 且 assistant==1（回合窗计数）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "C3 G1 assistant 文本含 marker（等值）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "C4 G2 todowrite 存在且 todos==2 且双 key 命中",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "C5 G3 read+bash 工具在场且 bash 输出含 ECHO",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "C6 G3 cherry↔核差集：会话级 K2C=0 且消息级非预期=0（案件记录值）",
   "got": "NO-ERROR",
   "ok": true
  }
 ]
}
[green] ok=True（6/6）
```

## 裁决

- **判据非恒真（RED=AssertionError 全项 + GREEN 全通过）**
