# desc 升级 · GN-004 观察项处置补记（pollution_addendum_gn004）

> 来源：轻量 GN-004（会话 `ses_ee8550f86ffeLf6pAQ3ZDZ39tu`，2026-10-08）= **警示放行（无 `[SOFT_BLOCK]`）**；本档为 OBS-1~6 的处置补记（补入 desc_upgrade 污染登记/协变量）。

## OBS-1（中·实质）— NT-03 越界只读探索 → 补记协变量

- 事实（GN 独立核 DB）：`red_NT-03` 会话 9 次、`green_NT-03` 会话 15 次**对 evidence 树的边界外只读探索**（含 `evals_desc_upgrade.json`（带红/绿期望注记）、`red_newcases/results.json`、`live_runner.py`、`results_red.json`、sentinel 等）；其余 4 个 NT 会话 0 次；全部 6 会话写入越界 = 0。
- **协变量登记**：NT-03 的 live 读数在解读时须加注「该样本存在期望信息暴露可能」；**结论稳健性**：红先证阴性由 (i) 无该通道的代理层 9/9 双向 + (ii) 其余会话 0 探索 共同佐证——单样本污染不改变「旧 desc 同召回」结论；NT-03 单样本解读从「独立证据」降级为「附注样本」。
- 本项同步登记于 round-2 取证协变量清单（污染审计附页）。

## OBS-2（低）— 痕迹档 mtime 表述更正

- `desc_upgrade_trace.md` §8-1 括号「mtime 2026-10-07 16:07 系统时」为笔误/时区错转；**实际写入时间 = 2026-10-08 02:07:08**（执行者自身 Get-Item + DB 复算一致）。归属结论（外部并行 F20 会话）不受影响。

## OBS-3（低）— 白名单登记完整性补记

- 设计档 §4.5 言 A2 白名单「登记于 manifest_v3 + 污染审计附页」；实测 `manifest_v3.json` 未含 → **本附注补登记**：A2 白名单「`skill（技能）`×1」已在 ① `build_evidence/scan_pollution_run1.json` ② `run2.json` ③ 设计档 §4.5 ④ `env_build_trace.md` 四（原文三）处登记在案。

## OBS-4（低）— red-1 评测集 v1 留痕说明

- red-1 所用 eval 集 v1 未另存全文（仅 SHA `20c7180f…` 留痕于其 meta/run.log；盘面留存 = v2 `5c3791e0…`）。登记备查；不影响「旧 desc 9/9 触发」结论（v1/v2 双跑一致）。

## OBS-5（提示）— window 批越界标记误读防护

- `window_live` 的 `writes_outside_ws` 标记 = runner 归类 artifact（case id `SN-08-w1` → 目录 `sn08w1` 命名不匹配所致），实为自身工作区内写入；**后续读者勿误读为越界**。

## OBS-6（提示）— launch_checklist A14

- 「round-1 保持原位」已由 GN 实证（27 件/11 threads/mtime 全 < 02:00）→ A14 可在启动当刻勾选（本附注代记）。

—— 主线程处置，2026-10-08
