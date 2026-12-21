# W6-07 器械自检模板（观测动作发生性）

> 用途：任何「红/绿」结论在报出前，必须先证明**观测动作确实发生**（checklist §3.1）。
> 任一自检不成立 ⇒ 该案 **当前不可判定**，不得报红/绿（AGENTS §4.13）。
> 本项目已实证器械假红：**D-B5-1**（selector 永不匹配）、**D-3a'**（reload 被静默吞掉）。

## 1. 按观测类型取项（至少取适用项）

| 观测类型 | 必取自检项 | 判据 | 不成立时 |
|---|---|---|---|
| 文件/语料类 | 目标文件存在；`bytes>0`；行数 == 期望；sha256 已记录 | 数值可复算 | 不得报完整性红/绿 |
| 注入类 | 注入点真的到达（异常/日志里有该点标记） | 记录崩溃点/注入串 | 不得报绿 |
| 读/写并发类 | 读写两线程都真的启动并结束（join 超时内） | 线程计数 + 快照数 > 1 | 不得报并发结论 |
| 进程类 | 目标 PID / 端口 owner 与预期一致（IPv4/IPv6 双栈去重） | 记录 PID/owner | 不得报红/绿 |
| 时序/性能类 | 样本数 ≥ 阈值；样本非退化（stdev>0）；标注「负载敏感」 | 分布可复算 | 不得报性能结论 |
| 校验器类 | 校验器对**合规输入**通过 + 对**故意破坏输入**拒绝 | 两向都记录 | 不得报契约绿 |
| 命令执行类 | 命令真被执行（stdout 有标记）；非 0 退出被判失败 | rc + stdout tail | 不得报回归绿 |

## 2. 证据字段（JSON 必含）

```json
{
  "case_id": "...",
  "evidence_kind": "harness-self-test | product-case",
  "target_cases": ["A-L1-01"],
  "status": "绿 | 红 | 当前不可判定",
  "status_reason": "...",
  "self_checks": [
    {"name": "语料行数一致", "ok": true, "detail": "rows=10000 期望=10000"}
  ],
  "red_first": {"red_ok": true, "green_ok": true, "ok": true,
                "red_detail": "...", "green_detail": "...", "commands": ["..."]},
  "deadline": {"limit_s": 180, "elapsed_s": 1.2, "remaining_s": 178.8}
}
```

## 3. 反面记录（必须写进 note，不得省略）

- **锚点/选择器命中数为 0** ⇒ 不得报「渲染缺陷」，只能报「当前不可判定」。
- **只统计到 1 个快照** ⇒ 不得报「读中写已覆盖」。
- **样本数 < 50** ⇒ 不得报性能分布。
- **自检项为空数组** ⇒ 汇总器直接判该案「当前不可判定」。

## 4. 复算入口

```powershell
python test_reports/f37/w6/redgreen/check_redgreen.py
```

输出 `redgreen/evidence/redgreen_summary.json`：逐案形状校验 + 43 条 checklist 用例矩阵
（产品证据缺失时一律记「未执行」，不静默变绿）。
