# R15.5c · 同栈 A/B harness（L2 叶交付 · 构建 + 冒烟，不做测量）

> 角色：R15.5c **L2 叶**（harness 构建）。上游组级契约 = `../CONTRACT.md`（已冻结）。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；红归因锚三件套；探测候选不写成结论。
> 证据根：`test_reports/r15_5c/arms/<arm>/**`；**E14 原件（`test_reports/r15/_harness/e14/**`）零改动**（本目录是复制改造件）。

---

## 0. 冻结参数（与 CONTRACT §4 一致，不得漂移）

| 项 | 值 |
|---|---|
| offset / tag | **65** / `dev-65` |
| 实例端口 | vite **5239**（2026-11-18 方案 A：5238 被第三方 `gsupservice.exe` Bound 占用、EACCES 10013；只改 vite）/ cdp **9398** · api **23398** |
| 专属桥 / 隔离核 | **8775** / **23335**（2026-11-18 中层批准：8773→8775，因 8773 被他支线 live 占用） |
| 共享面（只读 attach，绝不重启） | **8770 / 23336 / 23333 / 4096** |
| userData | `instances/dev-65/userData` = **junction** → `r15_5c/arms/<arm>/userData`（单份物理数据） |
| kernel-data | `r15_5c/arms/<arm>/kernel-data/**` |
| arms | `clean`（sessions 清空 + 新 truth DB + `EUREKA_F02R9B_INSTRUMENT=0`）· `storm`（原样复制：199 sessions + E14 truth DB + `=1`） |
| 两臂共同 | `EUREKA_F02_INSTRUMENT=on`（渲染层 marks 必须可用）· `EUREKA_F02R9B_SEQ=on` · E14 其余探针 flags 全部保留（`r11_defaults_r155c.json`） |
| 判据 | clean `D_DOM p50∈[36,100]` ⇒ 污染/仪器；`≥300` ⇒ 产品；storm `≥300` ⇒ 风暴复现；每臂 **≥5 valid** |
| 墙 | 单案 ≤120s / 整轮 ≤300s / step ≤30s / stall ≤30s；`--cases` 批内 215s 软截止；无 retry |
| 清理 | 只按自起 PID 树 `taskkill /PID <pid> /T /F`；桥 `--stop`；核 `--stop`（且**只杀实际占用 23335 的记录 PID**）；禁止按名杀 |

---

## 1. 产物清单（本目录）

| 文件 | 作用 |
|---|---|
| `provision_arm.py` | 生成 `arms/<arm>/{userData,kernel-data}`；写 `provision.json`（sessions 前后计数 + agents.db sha256，**不含密钥**）；建/重定向 `instances/dev-65/userData` junction |
| `run_r155c.py` | 唯一编排器：`--provision / --start / --preflight-only / --cases N [--case-start K] / --aggregate / --stop / --redfirst / --smoke` |
| `launch_dev65_r155c.py` | dev-65 启动（gate：avail / 端口 / 桥→23335 / 核 23335 / **userData 必须指向本臂**）；`--arm` 决定 `EUREKA_F02R9B_INSTRUMENT` |
| `kernel_launcher_r155c.py` | 隔离核 23335（`--arm` 选 kernel-data；`--stop` 有端口 owner 校验，防 stale PID 误杀） |
| `probe_r155c.py` | E14 探针的复制改造（ports/tag/`:8775`/`dev-65`）；`--instrument on` 由 runner 固定注入 |
| `f02deep_common_r155c.py` | 探针辅助库副本（端口/实例/chdb 参数化） |
| `trace_sidecar.py` | 采样侧车（原样复制） |
| `r11_defaults_r155c.json` | E14 探针 flags 原样（terminal-channel off / facts-store off / skip-terminal-probe off / stable-nodes off / mirror-wake on） |
| `redfirst_r155c.py` | 纯 Python 两跑制（RED 反事实 + GREEN 正向 + 缺失不得伪造 0）→ `redfirst.json` |
| `redfirst.json` | 红先证结果（`all_ok=true` 才允许测量） |

---

## 2. L3 / L4 准确命令行（逐条可复制，工作目录 = `D:\eureka_agent`）

> 每个 `--arm` 的完整生命周期 = **provision → start → preflight → cases（可分多批）→ aggregate → stop**。
> **切换臂必须先停旧臂、再对新臂 `--provision`**（provision 会把 `instances/dev-65/userData` junction 重定向到该臂）。

### 2.1 红先证（两臂共用，纯 Python，无 live）

```powershell
python test_reports\r15_5c\_harness\run_r155c.py --redfirst
```

### 2.2 L3 · A_clean（≤5 valid；单重栈，L3/L4 不得并行）

```powershell
python test_reports\r15_5c\_harness\run_r155c.py --arm clean --provision
python test_reports\r15_5c\_harness\run_r155c.py --arm clean --start
python test_reports\r15_5c\_harness\run_r155c.py --arm clean --preflight-only
python test_reports\r15_5c\_harness\run_r155c.py --arm clean --cases 3 --case-start 1
python test_reports\r15_5c\_harness\run_r155c.py --arm clean --cases 2 --case-start 4
python test_reports\r15_5c\_harness\run_r155c.py --arm clean --aggregate
python test_reports\r15_5c\_harness\run_r155c.py --arm clean --stop
```

> `--cases 5` 一次跑也可能被 215s 批截止提前截断；截断时日志有 `batch_wall_reached`，用 `--case-start` 续跑即可（不丢已有 case 证据）。

### 2.3 L4 · B_storm（仅当需分臂量化；先停 clean）

```powershell
python test_reports\r15_5c\_harness\run_r155c.py --arm storm --provision
python test_reports\r15_5c\_harness\run_r155c.py --arm storm --start
python test_reports\r15_5c\_harness\run_r155c.py --arm storm --preflight-only
python test_reports\r15_5c\_harness\run_r155c.py --arm storm --cases 3 --case-start 1
python test_reports\r15_5c\_harness\run_r155c.py --arm storm --cases 2 --case-start 4
python test_reports\r15_5c\_harness\run_r155c.py --arm storm --aggregate
python test_reports\r15_5c\_harness\run_r155c.py --arm storm --stop
```

### 2.4 两臂汇总（自动生成）

`--aggregate` 每次都会刷新 `test_reports/r15_5c/ab_summary.json`；两臂都聚合后 `comparable=true`。

---

## 3. 每案证据路径（F40 九件 + 原始）

```
test_reports/r15_5c/arms/<arm>/
├─ provision.json                     # sessions 前后、sha256、junction 模式（无密钥）
├─ preflight.json / gate/*.json       # 启动与三源 ownership 机判
├─ out/cNN/timeline.json              # 探针逐样本（r13_metrics / marks）
├─ raw/cNN.frame_delta.log            # 本 case 的 dev stdout 增量（帧/探针日志）
├─ trace/cNN/{kernel_status.jsonl,sse.jsonl,meta.json}
├─ cases/cNN/{case.json,instrument.json,truth.json,timeline.json,frames.jsonl}
├─ f40/cNN/summary.json + f40/cNN/01_probe_r155c.py/{result.json,time_wall.json,
│            preflight.json,cmd.json,stdout.log,stderr.log,progress.txt,
│            resources.json,orphans.json}   # 适配器每案九件（嵌套在脚本名下）
├─ aggregate.json                     # 本臂 D_DOM p50/p95 + 判据 + 逐案行
├─ cleanup.json / cleanup_kernel.json # 清场证据（端口 free / 共享面 owner 不变）
└─ smoke/**                           # L2 冒烟证据（owners_before / readiness / ownership /
                                      #   preflight / cleanup / smoke.json）
```

**读 D_DOM**：`cases/cNN/case.json → .metrics.D_DOM`（缺失必须是 `null`，原因在 `out/cNN/timeline.json → samples[0].r13_metrics.metrics.D_DOM.null_reason`）。
**器械自检 4 项**：`cases/cNN/instrument.json`（注入 needle 可检索 / DOM 锚点命中 / 三个实例端口 owner ∈ 自起树 / raw+stages 非空）。

---

## 4. 已知陷阱（D-T1..D-T5 标注）

| 类别 | 陷阱 | 本 harness 的处置 |
|---|---|---|
| **D-T1 oracle** | 把缺失 marks 的 D_DOM 当成 0 参与 p50（fail-open，能把「不可测」算成「很快」） | 探针 `_metric` 缺失→`null+null_reason`；`redfirst_r155c.py` 两条 RED 断言「missing 不得读成 0」 |
| **D-T2 器械** | 忘开 `--instrument on` → `__f02m.commit` 缺失 → **D_commit / D_DOM 全 null**；或 `EUREKA_F02_INSTRUMENT` 被臂差异带掉 | runner 固定注入 `--instrument on`；launcher 两臂都保留 `EUREKA_F02_INSTRUMENT=on`；**只有** `EUREKA_F02R9B_INSTRUMENT` 随臂变（clean=0 / storm=1） |
| **D-T3 fixture/env** | dev 读到的不是本臂数据（junction 指向另一臂 / 未 provision） | launcher gate 机判 `instances/dev-65/userData` 必须 resolve 到 `arms/<arm>/userData`，否则 `BLOCKED(user_data_not_linked_to_arm)`；provision 断言 clean sessions=0、storm sessions=199 |
| **D-T4 flake/负载** | 单批超过 215s 被判 `batch_wall_reached`，样本不足 5；把「批次截断」误读成产品慢 | 批截止写日志 + 已落盘 case 不丢；用 `--case-start` 续跑；每条 case 自带 120s 硬墙，**无 retry** |
| **D-T5 stale/契约** | storm 复制的 `kernel_pid.json` 里的旧 PID 在 PID 复用后误杀他人进程；旧 bridge sidecar 指向旧核 | provision **排除** `kernel_pid.json`；`kernel_launcher --stop` **只在记录 PID 实际占用 23335 时才 kill**；桥每次由 `--start` 用本臂 gate/sidecar 重新拉起 |
| **D-T2b 端口占用** | 专属桥口被他支线占用时不得抢占/按名杀 | `--smoke`/start 先做无副作用 pre-gate：专属桥口上的桥若不指向 23335 → `BLOCKED(dedicated_bridge_port_busy_foreign)`，不启动任何进程（2026-11-18 因此把端口 8773→**8775**） |

---

## 5. 三段交接

### (1) 工程过程（按顺序）

1. 端口方案 A：vite **5238→5239**（`EUREKA_VITE_PORT` env 一行 + runner/`f02deep`/provision 的端口常量与期望 + README/CONTRACT 引用）。
2. 数据预置：clean sessions 199→0、agents 保留 1；junction → `arms/clean/userData`。
3. 冒烟里发现并修复三处 harness 缺陷（均非产品）：
   - `arms/<arm>/logs` 不存在 → spawn 前建齐全 log/gate/sidecar 父目录；
   - `start_dev()` 未给 launcher 传 `--arm` → 补齐；dev 等待受整轮剩余墙约束；超时先抓子 PID 树；
   - **api 端口漂移**：复制的 `api-server-config-cache.json` 带源实例 api 端口 23397，Electron 在 Redux store 就绪前回退到该缓存 → 绑定错误端口。provision 现**只改 port/host**（保留 apiKey、不打印）→ 23398；launcher gate 增加 `api_config_cache_port_mismatch` 前置检查。
4. 冒烟 PASS（18:27–18:30，180.3s：kernel 4.8 / bridge 15.3 / dev 32.5 / readiness 98.6 / ownership 1.4 / preflight 2.5）。
5. 重新 provision（smoke 期间 UI 自建 1 个会话，重置为 0）→ `--start` PASS（readiness 104.3s，8/8 checks true）→ 5 批 case（c01–c11）→ `--revalidate` → `--aggregate` → `--stop` PASS。
6. **A_clean 有效性规则修正**（必须记录）：A_clean 定义 `EUREKA_F02R9B_INSTRUMENT=0`，因此 F02R9B 的 mirror stage 线不存在、`post_idle/branch` **天然缺失**。E14 的 valid 规则（要求 `post_idle` 非空）会把所有 clean 样本误判 invalid。现行 valid = 五分量齐 + 器械 4 项（DOM 命中 / 注入可检索 / 端口 owner ∈ 自起树 / raw>0 且（stages>0 或五分量齐））；`post_idle=null` 记 `null_reason=f02r9b_instrument_off`。旧 case 用 `--revalidate` 重算并保留 `valid_before_harness_fix`。

### (2) 交接状态（三值）

| 项 | 状态 | 说明 |
|---|---|---|
| harness（含 5239 + api 缓存修正 + valid 规则） | **已闭合** | `py_compile` 全绿；smoke PASS |
| 红先证 | **已闭合** | `_harness/redfirst.json` `ok=true` |
| A_clean 实测 | **已闭合（n=6 valid / 11 attempted）** | `arms/clean/**` + `ab_clean_summary.{json,md}` |
| D_DOM 判读（A/B） | **clean 415.5 / storm 430.4，均 ≥300** | clean 双峰（1/6≈50.8，5/6 411–492）；storm 5/5 312–526 |
| B_storm 实测 | **已闭合（n=5 valid / 7 attempted）** | `arms/storm/**` + `ab_storm_summary.{json,md}`；**STORM_REPRODUCED** |

### (3) 最终结果（可复核）

- `D_DOM`（clean，6 valid）：**50.8 / 491.9 / 411.3 / 418.6 / 460.0 / 412.4** → p50 **415.5**，p95 **483.9**，min 50.8，max 491.9。
- `D_DOM`（storm，5 valid）：**525.9 / 432.1 / 417.6 / 430.4 / 312.8** → p50 **430.4**，p95 **507.1**，min 312.8，max 525.9 ⇒ **STORM_REPRODUCED**；Δp50(storm−clean)=**+14.9ms**。
- 同分量 p50（6 valid）：`D_total 867.2 / A_main 313.3 / B_render 592.3 / D_commit 172.8`（见 `ab_clean_summary.md`）。
- 器械自检：6/6 valid 全部 DOM 命中 1、注入 needle_found=2、端口 owner ∈ 自起树、raw>0 且五分量齐；identity（A_main+B_render≈D_total）6/6 `abs_err=0.0`。
- 逐样本表 / invalid 明细 / 自检矩阵 / 长任务相关性 → `test_reports/r15_5c/ab_clean_summary.{json,md}`。
- cleanup：verdict **PASS**；`5239/9398/23398/8775/23335` 全 free；共享面 `8770[28480]/23336[9712]/23333[19856]/4096[]` 前后不变；`residue=[]`。

---

## 6. 执行记录（clean 臂，2026-11-18）

### 6.1 冒烟（清理前）

| # | 结果 | 归因 | 处置 |
|---|---|---|---|
| 1 | `BLOCKED(…8773 foreign…)` | 他支线占用（D-T2b） | 中层批准 → 8775 |
| 2 | `BLOCKED(bridge_guard_stdout.log 缺失)` | harness：日志父目录未建 | 修 |
| 3 | `BLOCKED(dev_launch_timeout)` | harness：launcher 缺 `--arm` + dev 等待无整轮墙 | 修 |
| 4 | `BLOCKED(instance_port_not_bindable:['5238'])` | 环境：`gsupservice.exe` Bound 持有（EACCES） | 中层批准方案 A → **5239** |
| 5 | `BLOCKED(dev_launch_timeout)`（5239 后） | harness：api 缓存端口 23397 导致 app 绑错口 | 修（provision 改写缓存 port→23398 + gate 前置校验） |
| 6 | **PASS**（180.3s） | readiness/preflight/ownership/cleanup/共享面全 green | 进入测量 |

### 6.2 样本（同一实例，不 retry 同一 case）

| case | 结果 | 备注 |
|---|---|---|
| c01 | **valid** | D_DOM 50.8 @ sessions@decide=2 |
| c02 | **valid** | 491.9 @ 4 |
| c03 | STALL | F40 `stall_no_heartbeat:30s` |
| c04 | STALL | 同上 |
| c05 | UNDECIDABLE | `ui_anchor_zero_no_render_defect_claim`（dom_hits=0；不判渲染缺陷） |
| c06 | TIMEOUT | `sample_wall_55.0s` |
| c07 | **valid** | 411.3 @ 10 |
| c08 | **valid** | 418.6 @ 12 |
| c09 | UNDECIDABLE | `route_mismatch:None!=chunk` |
| c10 | **valid** | 460.0 @ 16 |
| c11 | **valid** | 412.4 @ 18 |

- 墙：batch1 225.9s / batch2 254.8s / batch3 147.8s / batch4 72.2s / batch5 143.1s（均 <300s；单案 ≤120s）。
- 会话增长：provision 0 → 本轮 end 43（agents.db）；每案起点（truth `session.created`）见 `ab_clean_summary.md §2/§7`。

### 6.3 长任务相关性（仅候选）

- `D_DOM ~ longtask_max r=-0.749`、`~ sum r=-0.720`、`~ n r=-0.414`（n=6）。
- “覆盖 t_ui 的那一个 longtask”**无法精确对齐**：`entries[].start` 相对 timeOrigin，timeOrigin 未持久化 ⇒ `UNDECIDABLE(D-T2)`；上述只是样本窗统计的粗相关，**不作为结论**。

### 6.4 判读（不超出证据）

- 按 CONTRACT §2：`D_DOM p50=415.5 ≥300` ⇒ **PRODUCT_PATH**（渲染器侧 commit→DOM 仍系统性偏大）。
- 但分布双峰：**c01=50.8（2 sessions）vs c02=491.9（4 sessions）** ⇒ 高 D_DOM **不是会话数单调驱动**，也不是不可压缩常数（与 R15.5b 的 c03=36/c20=71 同向）。
- 因此下一步应是“commit→DOM 路径定位 + 红先绿修复”（Q-L2 已授权方向），而不是先降载。

### 6.5 是否继续 B_storm

**建议：可选、低优先。** clean 已 5/6 落在 411–492（非 [36,100]），无需靠 storm 才能判“产品路径”；storm 只剩两个用途：①放大确认（359→是否更高）；②给 R16 分臂要求提供对照。若时间紧，可跳过 B_storm 直接进机制定位；若要做，按同一 harness `--arm storm --provision/--start/--cases/--aggregate/--stop`，预计 ~15 分钟。**不做也不会改变本轮 PRODUCT_PATH 判读。**

### 6.6 残余（显式）

1. clean 同实例累计到 43 sessions，已偏离“1–2 会话”的严格定义；但早期 c01/c02 已横跨两态，结论不依赖后期高会话数（候选，待分臂复核）。
2. `seq` 全为 null（`__f02seq` 未捕获）⇒ “二次 commit”假设仍 `UNDECIDABLE`；需 R16 的 seq/trace 支撑。
3. 6 例中 5 例 invalid（2 STALL / 2 UNDECIDABLE / 1 TIMEOUT）是 UI/器械侧失败，**未计入 valid**，也未重试同号。
4. 长任务窗内对齐不可做（timeOrigin 未持久化，D-T2）。
5. `registry` 行仍写历史 8773/5238 语义（append-only），本 README §6 与 CONTRACT §4 为准。

### 6.7 B_storm（2026-11-18 19:53–20:04，同实例 5 valid）

- 预置：agents.db **199 sessions** 原样、truth **575 events / 90 session.created**（含 -wal/-shm）、api 缓存 port→23398；`EUREKA_F02R9B_INSTRUMENT=1`。
- 启动：kernel 4.6s / bridge 15.7s / dev **30.4s READY**；readiness 8/8 true；preflight PASS（桥 8775→核 23335、模型 `deepseek:deepseek-flash`、agent API 200、owner ∈ 自起树、avail≥6144）。
- 样本：c01 525.9 / c02 432.1 / c03 417.6 / c05 430.4 / c07 312.8（p50 **430.4**，p95 **507.1**）；c04 STALL、c06 UNDECIDABLE(`route_mismatch:None!=chunk`) ⇒ 5 valid / 7 attempted。
- 与 clean 同判据对照：**430.4 vs 415.5 ⇒ +14.9ms（+3.6%）**。⇒ 风暴/仪器放大**存在但小**；clean 本身已在 ≥300 区间 ⇒ **主因不在 storm 负载**。E14 359.5 仅方向参考。
- 负载观测：agents.db 199→227；truth events 575→657；truth session.created 90→103；bridge accepted 82→470；**SSE ≈56.9 frames/s**（10s 空闲窗；E14 约 ~52 evt/s 同量级）。
- 强相关（候选，n=5，不作结论）：`D_DOM~longtask_max r=0.897 / ~sum r=0.976 / ~n r=0.947`；`D_DOM~sessions@decide r=-0.903` ⇒ 后样本更快的“warm-up/状态”混淆可能，需 R16 的 seq/trace 分离。
- 墙：batch1 214.6s / batch2 150.5s / batch3 71.9s / batch4 71.1s；cleanup **PASS**（五口全 free、共享面 owner 不变、residue=[]）。
- `post_idle` 在 storm 可用（44–64ms，branch fresh-confirm/bounded-fresh）；`seq` 仍全 null。
