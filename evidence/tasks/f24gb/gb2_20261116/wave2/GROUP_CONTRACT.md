# GB2 Wave2 · 组级契约（GROUP CONTRACT）

> 组：f24-golden-baseline / GB2 全量 live / **Wave2（解锁后重跑）**。日期：2026-11-18。
> Lead：主线程（GB2 lead）。叶：L-A（fixture/preflight 解锁）、L-B（query 面只读探测）、L-C（Wave2 live 执行）。
> 人类口径：**GB2 开；单实例不超内存门即可并行；CPU/内存 <80% 前尽量推进；WinMemoryCleaner / F40 `--mem-cleaner` 解内存；速度第一。**
> 性质：共享口径与证据契约。**不宣称** B2 / RT2 / A2 / GB1 / 136 / 基线可信闭合；六值原样，`BLOCKED/UNDECIDABLE` 不得写成 PASS。

## 1. 一致性口径（所有叶必须一致）

| 项 | 取值 |
|---|---|
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py`（正式执行/复跑/取证）；直跑探针只能作为 `--script` |
| 执行判定 | F40 六值 `PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；`SKIP` 不计 verdict |
| 交接状态 | 三值 `已闭合 / 未闭合 / 当前不可判定` |
| 时间墙 | 单步 ≤30s；MDLT 单案 ≤120s；整轮/分片 ≤300s；stall 30s；动作-读回 10s 无变化 = `step_timeout` 早停 |
| 资源门 | spawn 前 `avail ≥6144MB`；本进程 RSS <1024MB（A2 重载 = 2048，见 §4）；**CPU/内存 <80%**；每 30s 采样一次 |
| 内存纾困 | `D:\机械化内存整理\tools\WinMemoryCleaner\WinMemoryCleaner.exe`（静默，非管理员跳过）或 F40 `--mem-cleaner`；清理结果不替代资源门 |
| 前置门 | **15 项** = live_prep 14 项 + 新增 `instance_agent_model`（空 → `BLOCKED(instance_agent_model_unbound)`）；**不过门不注入** |
| 清理 | 只按本实例 launcher/runtime PID 树 `taskkill /PID <pid> /T /F`；**禁按名/端口模糊杀**；`finally` 落 `orphans.json` |
| 共享面 | 共享核 23336 / 桥 8770 / 人类 Cherry 23333 只读 attach；**不重启、不 kill、不替换**；dev-58 / dev-64 不触碰 |
| 模型 | 真实 provider 模型 ID 固定 **`deepseek:deepseek-flash`**；不得改用其他模型 |
| 红线 | 不改产品码 / `public/**` / `.eureka/**` / rules / 根 `AGENTS.md` / `current-note.md`；不覆写既有证据（append-only） |

## 2. 目录与证据落点（append-only，不覆写）

```
test_reports/f24gb/gb2_20261116/wave2/
  GROUP_CONTRACT.md            本文件
  GROUP_LEDGER.md              组账（task_id 链 / 逐案 / 资源 / 缺口）
  WAVE2_SUMMARY.md             收口（lead 写）
  unlock/                      L-A：fixture / preflight / 红先证
    model_bind_dev{45,46,47}.json + agents.db.before_* 备份
    preflight_runtime.py, preflight_runtime_<offset>.json, preflight_red_first.json
    nonce_pair_dev45.json      live 红先证（未绑定→0 / 绑定→≥1）
  query/                       L-B：prokaryon 查询面清单
    probe_inventory.json, probe_raw/**, adapter/**（若有可用端点）
  live/                        L-C：Wave2 执行
    adapter_runs/**, evidence/**, resources_samples.jsonl, orphans.json, ledger.json
```

## 3. 解锁项（按杠杆顺序）

| # | 项 | Wave1 根因 | Wave2 处置 | owner |
|---|---|---|---|---|
| U-1 | fixture 模型绑定 | dev-45/46/47 `agents.model=''`（type=eureka）→ UI 会话继承空 model → agent turn 不发生 | 备份后在**测试实例** `userData/Data/agents.db` 单行 `UPDATE agents SET model='deepseek:deepseek-flash' WHERE type='eureka' AND (model IS NULL OR model='')`；绑定后重启实例 | L-A |
| U-2 | preflight stale | `live_ports.resolve` 期望 kernel=4096，遇 23336 整体回退 | 新增 `preflight_runtime.py`：逐键 runtime_ports + 实际 LISTEN owner；14 判据不变 + 新增 `instance_agent_model`；红先证 | L-A |
| U-3 | prokaryon 查询面 | record/undo/HSG/idempotency/cluster-tree 双源 404 | 只读探测实际端点；有 → adapter/probe；无 → 逐条 `PRODUCT_GAP` 清单，**不伪造、不新增产品端点** | L-B |
| U-4 | A2 资源类 | L3-b/c、L5-b child RSS 1.0–1.1GB >1024 | 人类已永久批准：`--rss-limit-mb 2048 --approval-ref f24-GB2-2048-PERMANENT-20261116`；单片 ≤300s；`BLOCKED` 不得改写 PASS | L-C |
| U-5 | L5-a FAIL(caveated) | kernel kill/restart PASS；bridge 投影重建 FAIL；断言形态与基线不同 | 复跑归因，分 D-T5 / D-T2 / 产品红三类登记，**不合并** | L-C |
| U-6 | L5-c SI | 24096/28770 未配给 | 维持 `BLOCKED(si_not_provisioned)`；不擅配给、不杀共享面 | L-C |

## 4. A2 重载资源例外

- 适用范围：**仅 L3-b / L3-c / L5-b**（cherry 私有核栈 child 树已实测 1.0–1.1GB）。
- 参数：`--rss-limit-mb 2048 --approval-ref f24-GB2-2048-PERMANENT-20261116`；`avail ≥6144MB` 仍须满足；实际 RSS 必录。
- 失败语义：超 2048 仍 `BLOCKED(resource_rss_high)`；不得再升、不得改写。

## 5. Wave2 执行范围（L-C）

| 组 | 目标 | 必跑 | 验收 |
|---|---|---|---|
| B2 抽样 | 10–20 点（Wave1 仅 6） | 优先 Wave1 UND/FAIL：session-core、todo-g2、d10-delegate；再补 7–14 个 agent-turn 点 | 每点五段链：点→路径→证据→自检→红先证；六值 |
| RT2 续跑 | Wave1 的 19 案 UND（fixture 解锁后） | 按 `rt2/ledger.json` UND 清单逐案；查询面缺口按 L-B 结论：可用则跑、不可用则 `PRODUCT_GAP` 记 UND（不伪造） | 每案 10+3 件；oracle 来源与双真值 |
| A2 资源类 | L3-b / L3-c / L5-b | 2048 口径复跑；L5-a 归因复跑 | 六值 + RSS + 归因分类 |

- 并行：允许 **2 个 offset**（46/47）同时开跑（L-A 先释放 45）；每个实例 boot 后单实例内存须 <门限，总 CPU/内存 <80%；每 30s 采样；接近 80% → `--mem-cleaner` 或降为单实例。
- 同实例内 chunk 串行；`--parallel` 仅在同实例内且 CPU/内存 <80% 时 ≤2。

## 6. 回退点

- L-A 失败（DB 绑定不可用）：回退 = 恢复 `agents.db.before_*` 备份；B2 改用 `fixture_prepare.ensure_model_bound_session` 显式 model 会话（Wave1 的 D10 已证路径）。
- L-B 无端点：RT2 相关案维持 `UNDECIDABLE(PRODUCT_GAP)`，不判红/绿。
- L-C 实例起不来：释放该 offset → 退单实例；不得占用他支线 offset。
- 任一叶超墙 / P0：立即停手、保留 partial 证据、上报 lead。

## 7. 交付回传（叶 → lead）

1. 前置门逐项（15 项）；2. 逐案表（case_id / 六值 / adapter status / wall_s / 关键读数 / 证据路径）；
3. 资源峰值（avail_min / child RSS max / CPU max / 采样数 / mem-cleaner 使用）；4. 共享面 owner 前后；
5. 清理与 orphans；6. 未执行/阻塞逐条（owner + 最小下一步）；7. `task_id`（被再委派则登记链）；
8. 状态声明：未宣称 B2/RT2/A2/GB1/136/基线闭合。
