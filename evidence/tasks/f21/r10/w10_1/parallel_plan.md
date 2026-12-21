# W10-3 并行实测配方（供执行批直接采用）

> 输入：W10-1 实测（`test_reports/f21/r10/w10_1/`：`w10_1_report.md` / `budget.json` / `attribution.json` / `snapshots/**`）。
> 目标：证明「多开可用」——≥3 实例并发在场 + ≥2 实例并发真实回合（提示词注入范式），且与 F17 live（若在场）互不打断。
> 纪律承 R9/R10：不 kill 他进程（仅受控关闭本批实例树）、subprocess 必带 `creationflags=0x08000000`、PowerShell 5.1、红先证两跑、器械自检先行、证据落 `test_reports/f21/r10/w10_3/`。

## 一、环境前置（Gate A：物理门）

| # | 检查 | 命令/口径 | 不满足时 |
|---|------|-----------|---------|
| 1 | 空闲内存 | `avail >= 6144MB`（硬）；目标 `>= 8192MB`（软，采 budget.json） | 等待/退冗余实例 |
| 2 | 目标端口空闲 | offset-N 对应 vite=5173+N、cdp=9333+N、api=23333+N 全空 | 换 offset |
| 3 | 共享核在场 | `GET http://127.0.0.1:4096/api/health` == 200 且 config agents 含 eureka；起核须带 `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true` | 先起核（真回合必需）或挂起 |
| 4 | 共享桥健康 | `GET http://127.0.0.1:8770/healthz` == 200（首实例会自起桥，共享复用） | 由首实例自起 |
| 5 | F17 在场性 | 读 `test_reports/f17_r4/d/r6/b2/p4/P4_RUNS_STATUS.md` 尾部 + 监听 4100/5175-5183 等 | 记录「在场/不在场」，决定并存观测项是否可观测 |

**offset 选取**：≥3 实例建议 `320 / 340 / 360`（避开 F17 保留段：offset 1~10 会撞 5175-5183/9334-9343/23335-23344；避开 100/180 等近期用过的诊断槽；220 已被 W10-1 出具证据、可复用但建议换新减少混淆）。核/桥为共享资源，不随 offset。

## 二、实例编排（启动与就绪）

- 启动：每实例 `python start_dev.py --no-kill`，env `EUREKA_SPECTRUM_OFFSET=<N>`；**串行启动**（单实例启动峰值 ~2.9GB / 80s），逐台等就绪。
- 就绪判据（每实例）：vite 端口 LISTENING + 日志出现 `里程碑：渲染层可交互` + cdp 端口 LISTENING。
- 就绪后自检：`GET http://127.0.0.1:<cdp>/json/version` 200；`curl http://127.0.0.1:<vite>/` 200。
- 全实例就绪后静置 ≥60s（稳态），快照 `procs/ports/memory`（前/中/后至少三份）。

## 三、真实回合注入（通道 B 主体；复用既有探针）

**脚本选型（复制到 `w10_3/scripts/` 后参数化，不改动原资产）**：

| 用途 | 复用资产 | 参数化点 |
|------|---------|---------|
| CDP 唤醒（attach 前置） | `test_reports/f16_live/pw_probe/pw_prewarm.py` | endpoint=`http://127.0.0.1:9333+N` |
| 注入真实回合（TRUSTED：真实键入+Enter；核 DB 验 needle） | `test_reports/f21/r9/console/t6c10_turn.py` | `CDP=9333+N`、`VITE=<5173+N>`、needle 唯一化（`W10-3-<N>-<hhmmss>`） |
| 会话级探测（DOM/状态） | `test_reports/f21/r9/console/t6c5*_probe.py` | 按实例页面替换选择器入口（探针须先做锚点命中自检） |
| 关闭 | `test_reports/f21/r9/console/t6d_shutdown.py`（或自写） | 仅关本批实例树 |

**剧本（Step 1：≥2 实例并发回合）**：实例 A（offset 320）与 B（offset 340）**同时**注入各一条真实回合（两个进程并行，同一秒窗口内 Enter）：
- `t6cA`: `请用 bash 执行: echo W10-3-A-<ts> 并原样回报` → 核 DB 检索 needle-A。
- `t6cB`: 同 needle-B。
- 断言链（逐环机判，全环通过才算绿）：
  1. **注入环**：kernel DB（`~/.local/share/opencode/opencode-dev.db`）出现 user part 含 needle（=观测动作确实发生）；
  2. **执行环**：assistant part / tool part 出现 needle 的 echo 输出（回合真实完成）；
  3. **事件环**：该会话 message part 序列含 tool-call 与终态（计数/等值断言）；U1/桥帧可用桥日志或事件面交叉（可选加强）；
  4. **呈现环（各归其位）**：实例 A 的 DOM 含 needle-A 且**不含** needle-B；实例 B 反之（跨实例不串证）。
- **器械自检（每案必附）**：
  - 注入类：needle 在核侧可检索（否则「不可判定」，不得报产品红/绿）；
  - DOM 类：断言前先 `querySelector` 命中数 >0（锚点在场）；输出命中数；
  - 进程类：CDP/Vite 端口 owner 与本实例树 PID 一致（含 IPv4/IPv6 owner 去重，禁 `Select -First 1`）；
  - **红先证（两跑制）**：每新增判据先证明可红——如「neg-A：实例 A DOM 不含 needle-B」须伴随正锚存在（needle-A 命中>0）后的反事实验证（伪造 needle-B 期望命中→`AssertionError`），留存两跑证据。

**剧本（Step 2：≥3 实例并发在场）**：C（offset 360）加入——三实例同时在场，A/B 各跑第 2 回合、C 跑首回合（可错峰 ≤30s），重复断言链。同时记录：
- 桥面：`/healthz` 200 持续；桥日志 SSE 生命周期无堆积（W8 后判据：客户端关闭后桥→核连接数回落）；
- 内存：三实例 + 核 + 背景 avail = `budget.json` 表对照（N=3 预期余 ~9.5GB 边际口径）。

## 四、与 F17 live 并存的观测项（只读，勿干预）

- **在场判定**：`P4_RUNS_STATUS.md` 尾行时间戳 > 10min 前 ⇒ 不在场（当前状态），并存项**不可观测**，如实登记并在 W10-3 报告注明「缺席，用其最近一次同型轮做基线参考」。
- **若在场**：每 ~2min 只读采样：
  1. `P4_RUNS_STATUS.md` 新增行（轮次开始/完成/守卫 OK/runtime-timeout/ENV-UNOBSERVABLE）；
  2. `runs/_dual/dual_*.json` 的 `guard` 与 valid_rounds（与本轮自身前值对比）；
  3. 其 `gate_wait_log.jsonl`（若出现新增 blocked：其 reasons 大概率含「同机编排/dev 进程 x<N>」= 本批实例被其策略门禁计入——**这本身就是「策略因阻塞」的现场复现证据**，登记之）。
- **判据（不打扰前提下的「是否被打断」）**：F17 自身 `guard=OK` 保持 + 无新增 `runtime-timeout`/`ENV-UNOBSERVABLE`（相对其近轮基线）；若其门禁因本批在场而推迟其下一轮 ⇒ 记录为策略因案例（预期发生，不视为产品缺陷）。
- **禁止**：kill/重启 F17 任何进程；读写 f17 目录（只读采样除外）；抢占其槽位口段（4100-4113/8772-8779/5175-5183/9334-9343/23335-23344）。

## 五、阻塞判定收窄（建议口径，提交 W10-2/主控）

**真阻塞（任一命中才可推迟）**：① avail<6144MB；② 目标实例端口段被占；③ 共享核/桥不可用或核缺 bg env；④ 显式独占锁（仅 baseline 目标测试）；⑤ 本实例自管槽位口段被占。
**降级为观察项（不应再作阻塞）**：他路 dev 进程存在本身；他路文件 mtime 活动（quiet-gate 既过严又漏检同核会话——F20 实证「文件静默≠同核会话静默」）；他路常规 CPU 活动（时序敏感测量改为等待空闲相位/加重复数，不做全机独占）。

## 六、清理（零残留）

1. 逐实例受控关闭（仅本批实例树：CTRL_BREAK 尝试 → `taskkill /PID <root> /T /F`；树外零触碰）；
2. 快照核对：本批端口 0 占用、无 `out-offset-320/340/360` 残留进程；
3. 实例数据目录（`test_reports/instances/dev-3xx/`）保留为证据；`runtime_ports_dev-3xx.json` 保留（与既有 dev-100/120/... 同口径）；
4. 桥归属核对：若本批首起共享桥，关闭后 8770 应释放；若 attach 他实例桥则不动（禁杀）。

## 七、证据落点（建议文件清单）

```
test_reports/f21/r10/w10_3/
  scripts/ (参数化副本：t6c*_turn_320.py 等)
  snapshots/ (pre/mid/steady/post ×N)
  rounds/ (每实例每回合 JSON：needle、DB 命中、DOM 断言、器械自检)
  redfirst/ (新增判据两跑证据)
  bridge/ (healthz 采样 + 连接数回落)
  f17_obs/ (若在场：只读采样时间线)
  w10_3_report.md
```
