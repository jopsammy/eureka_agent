# GB-A1 · 通道 A 静态叶（L0–L2）· 执行 brief

> **角色**：f24-golden-baseline · GB-A1 通道 A 静态叶（L0–L2）。
> **日期**：2026-11-07｜**写面**：`test_reports/f24gb/channelA/static/**` + 本文件。
> **唯一入口**：一切正式执行经 `test_reports/_harness/test_entry_adapter.py`（F40）。**未直接跑 vitest/tsgo 作为 PASS 证据**（仅作 `--script` 参数）。
> **未跑 live（A2）**、**未起 dev**、**未触碰共享核 4096 / 桥 8770**。
> **本 brief 不宣称 A2 / GB1 / C-GB-1 整体闭合。**

---

## 1. 六值总计（34 片/腿）

| 值 | 计数 |
|---|---:|
| PASS | 16 |
| FAIL | 4 |
| BLOCKED | 14 |
| UNDECIDABLE | 0 |
| STALL | 0 |
| TIMEOUT | 0 |

数字链：`test_reports/f24gb/channelA/static/numbers_a1.json`；缺陷登记：`defects.json`；器械自检：`selfcheck.json`；红先证：`red_first.json`（`all_pair_ok=true`）；差异：`known_diffs.md`。

---

## 2. 逐片结果

### L0（静态/契约）
| 片 | 六值 | 计数 | 备注 |
|---|---|---|---|
| L0-a contract | FAIL | 114c / 109P+5F | D-T5 schemaVersion 1.8.0 vs 1.9.0 |
| L0-b 三族名 | PASS | 6P | — |
| L0-c m9 depDag | PASS | 1F/4T | 939MB ≤ 门 |
| L0-c m10 depDag | BLOCKED | — | 1104.2MB |
| L0-d py guards | FAIL(flake) | 42c / 41P+1F | D-T4 WinError145；单文件重跑 PASS |
| L0-d m9 asserts | BLOCKED | — | 1087.2MB |
| L0-d cherry mock guard | BLOCKED | — | 1083.3MB |
| L0-e typecheck:node | BLOCKED | — | tsgo 1042.9MB；R7 不可复现 |
| L0-e typecheck:web | BLOCKED | — | tsgo 1320.5MB；1536 例外类（未批） |

### L1（进程内逻辑）
| 片 | 六值 | 计数 |
|---|---|---|
| L1-a-1 | FAIL | 281P+1F+14sub（路由冻结 38≠35，D-T5） |
| L1-a-2 | PASS | 59P |
| L1-a-3 | PASS | 101P |
| L1-a-4 | PASS | 72P |
| L1-a-5 | PASS | 16P |
| L1-a-6 | PASS | 162P |
| L1-a-7 | PASS | 572P+16S |
| L1-a-8 | PASS | 215P |
| L1-b-1 (m8) | BLOCKED | 1079.7MB |
| L1-c-1 (m9) | BLOCKED | 1033.1MB |
| L1-d-1 (m10) | BLOCKED | 1151.3MB |
| L1-e-1 (cherry main) | BLOCKED | 1280.1MB |
| L1-f-1 (scripts) | PASS | 4F/61T |
| L1-f-2 (aiCore) | BLOCKED | 1295.6MB |
| L1-f-3 (shared) | PASS | 6F/141T |
| L1-g renderer-browser ×81 | BLOCKED | slice 1:2 (1014.7MB)；2/81 代表，余 79 同因 |

### L2（跨进程契约）
| 片 | 六值 | 计数 |
|---|---|---|
| L2-a-1 | PASS | 59P |
| L2-a-2 | PASS | 101P |
| L2-a-3 | PASS | 72P |
| L2-a-4 | PASS | 16P |
| L2-b-1 | PASS | 84P |
| L2-c-1 | FAIL | 114c / 109P+5F（同 L0-a D-T5） |
| L2-c-2 | BLOCKED | 1073.1MB |
| L2-d-1 | BLOCKED | 1171.3MB |

### 残余承载（未重执行）
| 项 | 六值 | 说明 |
|---|---|---|
| R0*/Fva* 4 files/6 tests | BLOCKED | node/vitest 同门；known-red 残余（f27/f34 test owner） |

---

## 3. 关键失败与归因

- **FAIL 4**：2×D-T5 契约漂移（L0-a/L2-c-1，schemaVersion 1.9.0）+ 1×D-T5 路由冻结漂移（L1-a-1）+ 1×D-T4 flake（L0-d，重跑 PASS）。**均非产品红，不强行改绿**；owner/失效条件见 `known_diffs.md`。
- **BLOCKED 14 的系统根因**：F40 默认 `--rss-limit-mb 1024`，node/vitest 与 tsgo 腿峰值 1014–1320MB（仪器探针下 cherry mock 达 1568MB）→ `resource_rss_high`。**1536 重载例外仅 spec 允许 cherry renderer-browser / web typecheck 且须人类审批；委派明确「本轮不要用」→ 未启用**，BLOCKED 保留待裁决。

---

## 4. 实际命令（模板）

```powershell
# 逐片（示例）；--script-arg 绑定 --script
python test_reports/_harness/test_entry_adapter.py \
  --script <runner_or_python> --script-arg <args...> \
  --case-id <shard> --cwd D:\eureka_agent \
  --case-timeout-s <120|300> --whole-timeout-s <120|300> \
  [--approved-overrun --approval-ref GB-A1-...] [--stall-s 0] \
  --evidence-dir test_reports/f24gb/channelA/static/evidence/<group>
# 审批门：>120s&≤300s → --approved-overrun --approval-ref；>300s → --human-approved（未用）
```

- L0 pytest：`--script python --script-arg -X --script-arg utf8 --script-arg -m --script-arg pytest <targets>`
- L1/L2 pytest 分片：`--script test_reports/f24gb/channelA/static/run_l1_gb.py --script-arg --only --script-arg <id>`（OUTDIR 已改写到本 static 区）
- 类型检查：`--script cmd.exe --script-arg /c --script-arg pnpm.cmd --script-arg run --script-arg typecheck:node|web --cwd cherry-studio-v1.9`

**器械调整（D-T2，留痕）**：f24 `run_l1/run_l2` 以 PIPE 缓冲、仅片末打印 → 心跳缺失会误触 30s STALL；本轮对分片运行用 `--stall-s 0`（硬 case/whole 墙保留），并以「删除 results 文件隔离」消除 merge-exit 导致的假 FAIL。

---

## 5. 未执行项（显式，不静默）

- **A2（L3–L5 live/SI）未执行**（本叶不负责；未起 dev/核/桥）。
- **L1-g 余 79 文件**未逐文件执行（同 node RSS 门；已 2/81 代表 + 系统归因）。
- **R0*/Fva* 4 文件/6 测试**未重执行（known-red 残余，node 门）。
- 所有 node/vitest/tsgo 腿的真实通过性**在本轮门内不可判定**（BLOCKED），需 1536 审批或人类对残余逐条裁决后才能复跑。

---

## 6. 边界事件（诚实披露）

- 首跑误用**未打补丁**的 `test_reports/f24/channelA/L0/run_l0.py`，其在本机写了 `f24/channelA/L0/L0-a.txt`、`L0-b.txt`（mtime 05:39）。**`summary.md`/`numbers.json`/`results.json`/`redproof.*` 未受影响**（脚本在写结果前被 RSS 门终止）。后续改用**写到本 static 区的 patched runner 副本**（`run_l1_gb.py`/`run_l2_gb.py`），未再写 f24。此为过程缺陷（D-T2 边界），如实登记。
- `public/**` 读取被治理层拦截，未算 schema SHA-256；本轮无复用，`reuse_gate=N/A`。

---

## 7. 是否满足 C-GB-1 静态部分？

**未闭合（不宣称）**。静态部分已建立可复跑入口 + 数字链 + 六值 + 器械自检 + 红先证 + 缺陷登记；但：
- C-GB-1 要求「L0–L2 全部入口可复跑 + 无未归因新产品红」。当前 4 FAIL 均已归因（D-T5/D-T4），无「未归因新产品红」；
- 但 **14 BLOCKED 未消解**（node/tsgo RSS 门），需人类决定是否批 1536 例外或接受为残余（V-GB-2 逐条）；
- 故 **静态部分 = 可交付但未闭合**；`C-GB-1` 需待 1536 决策 + A2 live 后由主线程/GN-004 综合判定。

**残余六值总表**：PASS 16 / FAIL 4 / BLOCKED 14 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0（详见 `numbers_a1.json`）。

---

## 8. 证据路径

- 数字链：`test_reports/f24gb/channelA/static/numbers_a1.json`
- 差异：`.../static/known_diffs.md`｜缺陷：`.../static/defects.json`
- 自检：`.../static/selfcheck.json`｜红先证：`.../static/red_first.json`
- 适配器逐案 10 件证据：`.../static/evidence/{L0,L0_pytest,L0_supervisor_rerun,L0node,L0e_typecheck,L1a_iso,L1node,L2a_iso,L2node}/<case>/`
- 环境指纹：`test_reports/f24/baseline/env_fingerprint_20261107.txt`（avail 15166MB，node v24.18.0，vitest 3.2.4/3.2.7）
