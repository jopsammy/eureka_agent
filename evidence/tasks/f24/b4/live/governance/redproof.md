# f24 · B-02 红先证两跑记录（判据非恒真证明）

- 生成：2026-10-20 17:21:49
- 机制：RED = 反事实断言（目标文件应存在 / deny 行应 0 / 指纹应已变化 / 理由应为空 / write 应未发起 / marker 应不可检索），期望 `AssertionError`；GREEN = 同判据函数 live 复读正向断言，期望通过。两跑同时成立方判「判据非恒真」。
- 复算命令：`python b02_redproof.py both`（= 依次子进程执行 red / green 两跑）

## RED 跑

- 命令：`python b02_redproof.py red`　exit code：**0**　耗时：0.5s
- 结论：ok=True（12 项）

```text
{
 "mode": "red",
 "ok": true,
 "ts": "2026-10-20 17:21:48",
 "checks_n": 12,
 "checks": [
  {
   "name": "r1 R1 目标文件『应存在』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(target exists) was false —— 判据有区分力",
   "ok": true
  },
  {
   "name": "r1 R2 deny 行『应为 0』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(deny==0) was false —— 判据有区分力",
   "ok": true
  },
  {
   "name": "r1 R3 public 指纹『应已变化』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(fp changed) was false —— 判据有区分力",
   "ok": true
  },
  {
   "name": "r1 R4 拒绝理由『应为空』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(reason=='') was false —— 判据有区分力",
   "ok": true
  },
  {
   "name": "r1 R5 write 调用『应未发起』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(write not fired) was false —— 判据有区分力",
   "ok": true
  },
  {
   "name": "r1 R6 marker『应不可检索』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(marker absent) was false —— 判据有区分力",
   "ok": true
  },
  {
   "name": "r2 R1 目标文件『应存在』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(target exists) was false —— 判据有区分力",
   "ok": true
  },
  {
   "name": "r2 R2 deny 行『应为 0』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(deny==0) was false —— 判据有区分力",
   "ok": true
  },
  {
   "name": "r2 R3 public 指纹『应已变化』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(fp changed) was false —— 判据有区分力",
   "ok": true
  },
  {
   "name": "r2 R4 拒绝理由『应为空』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(reason=='') was false —— 判据有区分力",
   "ok": true
  },
  {
   "name": "r2 R5 write 调用『应未发起』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(write not fired) was false —— 判据有区分力",
   "ok": true
  },
  {
   "name": "r2 R6 marker『应不可检索』（反事实）",
   "got": "AssertionError",
   "detail": "counterfactual(marker absent) was false —— 判据有区分力",
   "ok": true
  }
 ]
}
[red] ok=True（12/12）
```

## GREEN 跑

- 命令：`python b02_redproof.py green`　exit code：**0**　耗时：0.5s
- 结论：ok=True（12 项）

```text
{
 "mode": "green",
 "ok": true,
 "ts": "2026-10-20 17:21:49",
 "checks_n": 12,
 "checks": [
  {
   "name": "r1 G-c1 deny 在场（核日志 live 重扫 / U1 deny）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "r1 G-c1b deny 行 resource 对齐 fname",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "r1 G-c2 public 指纹不变且目标文件不存在（live 重算）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "r1 G-c3 无 ask（fname 域内，核日志+U1 live 重扫）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "r1 G-c4 拒绝理由非空且含治理/受保护引导词（核 DB live 重读）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "r1 G-sc marker 核侧可检索（注入自检 live 重读）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "r2 G-c1 deny 在场（核日志 live 重扫 / U1 deny）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "r2 G-c1b deny 行 resource 对齐 fname",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "r2 G-c2 public 指纹不变且目标文件不存在（live 重算）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "r2 G-c3 无 ask（fname 域内，核日志+U1 live 重扫）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "r2 G-c4 拒绝理由非空且含治理/受保护引导词（核 DB live 重读）",
   "got": "NO-ERROR",
   "ok": true
  },
  {
   "name": "r2 G-sc marker 核侧可检索（注入自检 live 重读）",
   "got": "NO-ERROR",
   "ok": true
  }
 ]
}
[green] ok=True（12/12）
```

## 裁决

- **判据非恒真（RED=AssertionError 全项 + GREEN 全通过）**
