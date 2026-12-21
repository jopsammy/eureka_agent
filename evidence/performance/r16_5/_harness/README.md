# R16.5 · N2 harness (R15.5g harness copy-modify; offset 68)

> 角色：R16.5 叶 N2（器械改造）。来源 = `test_reports/r15_5g/_harness/**`（**只读原件，未修改**）。
> 本目录是**复制改造件**：仅替换 instance identity / ports / arm root，并**新增 C3 测量层**。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；先布探针后判定、红先证、四值；F40 唯一入口。

## 0. 冻结参数（R16.5 N2）

| 项 | R15.5g（源） | R16.5（本目录） |
|---|---|---|
| offset / tag | 67 / `dev-67` | **68 / `dev-68`** |
| vite / cdp / api | 5240 / 9400 / 23400 | **5241 / 9401 / 23401**（api+1=23402 也须空闲） |
| 专属桥 / 隔离核 | 8777 / 23339 | **8778 / 23340** |
| 证据根 | `r15_5g/arms` | **`r16_5/arms`** |
| 实例目录 | `instances/dev-67` | **`instances/dev-68`** |
| 共享面（只读 attach） | 8770/23336/23333/4096 | 不变（R16.5 N1 已启：kernel 9568 / bridge 19076） |

## 1. 文件清单（本目录）

| 文件 | 作用 |
|---|---|
| `probe_r165.py` | E14 探针复制改造；**新增 C3 first-feedback observer**（`C3_FEEDBACK_ARM/READ`），写 `samples[].c3_feedback` |
| `run_r165.py` | 唯一编排器（`--provision/--start/--preflight-only/--cases/--aggregate/--stop/--redfirst/--smoke`）；**run_case 计算并落 `case.json.c3`**；aggregate 输出 C3 汇总 |
| `c3_metrics_r165.py` | **新增**：C3 三度量 + identity/counts + 器械自检 + C3 红先证 |
| `redfirst_r165.py` | 红先证 bundle（原判据 + 合并 C3 红先证） |
| `f02deep_common_r165.py` | 探针辅助库副本（端口/实例参数化） |
| `kernel_launcher_r165.py` | 隔离核 23340（per-arm kernel-data；`--stop` owner 校验） |
| `launch_dev68_r165.py` | dev-68 启动（junction gate / api 缓存端口 gate / bridge→23340 gate / arm 决定 `EUREKA_F02R9B_INSTRUMENT`） |
| `provision_arm_r165.py` | 生成 `arms/<arm>/{userData,kernel-data}` + `instances/dev-68/userData` junction |
| `trace_sidecar_r165.py` | 采样侧车（原样复制） |
| `selftest_r165_seg.py` | R15.5f seg/prof selftest 副本（可选诊断，非本轮闭合项） |
| `r11_defaults_r165.json` | E14 探针 flags 原样 |
| `redfirst.json` | 红先证结果（`ok=true` 才允许测量） |

## 2. C3 三度量（本轮关键新增）

| 指标 | 定义 | 来源 | 缺失行为 |
|---|---|---|---|
| `D_DOM_MO` | `t_ui - t_commit`（MO 看到终态属性；= 既有 `D_DOM` 双列） | `r13_metrics` / marks | `null + null_reason` |
| `D_DOM_paint` | `t_paint - t_commit`（commit 后下一帧 rAF） | 产品 `f02Mark('paint')`（`ClusterTreeTrigger.tsx:1612`，`EUREKA_F02_INSTRUMENT=on` 两臂共同开启） | `null + null_reason` |
| `t_first_feedback_visible` | 点击确认停止 → 停止键/spinner/消息区**首个可见变化**；记录 `surface` | 探针 `C3_FEEDBACK_ARM/READ`（rAF 逐帧签名比对） | `surface=none + null_reason` |

另记录（缺失一律 `null+null_reason`，**不 fail-open 读成 0**）：
`runId` / `terminalId` / `childSessionId(kernel+cherry)` / `commit_seq` / `notify_count` /
`root_commit_count` / `subtree_commit_count` / `layout_hash` / `label_count` / `node_count` /
`longtask{n,max_ms,entries}`；以及**逐样本** `D_total = A_main + B_render` 恒等式（`abs_err`，容差 2ms）。

### 2.1 已知不可用（如实登记，非 0）

- `commit_seq`：产品 `f02Seq` 仅看 `process.env.EUREKA_F02R9B_SEQ`，Electron 渲染层无 `process.env`
  ⇒ `__f02seq` 不落，`commit_seq=null`（`null_reason=f02seq_not_captured__...`）。
  器械自检以 **`commit` mark 存在** 作为「commit 观测已发生」的见证（`commit_observed=true`）。
- `root_commit_count` / `subtree_commit_count`：本轮无产品级 commit 计数插桩源 ⇒ `null + 明确原因`。
- `runId` / `terminalId`：prokaryon truth DB 无 terminal-record 表 ⇒ `null + 原因`（`frameId`/`record_info` 在 prokaryon 下不可得）。

## 3. 红先证（两跑制）

```powershell
python test_reports\r16_5\_harness\run_r165.py --redfirst
```
- 原判据 5 RED + 5 GREEN；C3 新增 4 RED（含「missing 不得读 0」×3）+ 5 GREEN。
- 每个新指标：RED = 反事实期望 → 必须 `AssertionError`；GREEN = 正向断言通过。
- `missing` 必须为 `None` 且带 `null_reason`；任何把缺失读成 `0` 的反事实都被 RED 捕获。

## 4. 运行（单实例串行；clean 臂示例）

```powershell
python test_reports\r16_5\_harness\run_r165.py --arm clean --provision
python test_reports\r16_5\_harness\run_r165.py --arm clean --start
python test_reports\r16_5\_harness\run_r165.py --arm clean --preflight-only
python test_reports\r16_5\_harness\run_r165.py --arm clean --cases 3 --case-start 1
python test_reports\r16_5\_harness\run_r165.py --arm clean --aggregate
python test_reports\r16_5\_harness\run_r165.py --arm clean --stop
```

## 5. 器械自检（每案）

`case.json.c3_selfcheck` 要求：`mo_hits_gt0`、`commit_observed`、`terminal_ingress_gt0`、
`owner_ok` 四项全真 → `PASS`；任一不成立 → `UNDECIDABLE`（不得报产品红/绿）。
`commit_seq_present` 仅信息登记（见 §2.1）。

## 6. 器械缺陷修复（D-T2，本轮）

- **residue 假阳性**：`cleanup()` 原谓词含裸 `"r16_5" in cl`，而 N1 的共享桥 guard 路径在
  `test_reports/r16_5/shared/**`，被误判为本栈 residue → cleanup 误判 FAIL（端口实际全 FREE、
  共享 owner 未变）。修复：只匹配本栈（`dev-68`/`kernel-r165`/`launch_dev68_r165`/`r16_5\arms`），
  并显式排除 `r16_5\shared`。修复后 `--stop` verdict **PASS**、`residue=[]`。
- 该修复是**器械缺陷修复**，不改变测量语义与判据口径；未转写为产品红/绿。
