# f27 R8 E1 — 速度独立测量（响应 / 人类可见差距 / 日志归因）

- 叶：E1（speed，独立测量；**不宣称 R8/T3/全闭合**）
- 测量时刻：2026-10-26 00:53–02:35（本地 +08:00）
- 环境：dev `vite 5173 / CDP 9333 / api 23333`；共享核 `4096`、桥 `8770`（**只读，未重启/未 kill**）；**未重启 dev、未改产品代码**
- 产物：本文件 + `speed_r8.json`（原始 samples）+ `measure_rounds.py` / `measure_api.py` / `measure_log_io.py` / `measure_idle_ui.py` / `assemble.py` / `redgreen.py`
- 变更档：`.trae/documents/20261026_模块0_R8E1速度独立测量.md`

> 关键环境事实：测量期间 dev 页 `document.visibilityState = 'hidden'`（`Page.bringToFront` 未能改变）。因此 **UI 可见性时延是“隐藏窗上界”**，前台人类感知 → **当前不可判定**。其余核/API/DB 时间戳不受此影响。

---

## 0. 判定摘要

| 问题 | 判定 |
|---|---|
| 响应是否异常（系统层） | **否**：kernel `/session` p50 **36.52ms**、`/session/{id}/message` p50 **17.98ms**、bridge `/healthz` p50 **70.14ms**，15/15 全成功 |
| 提示词→核受理 | p50 **1318.6ms**（1197.0–1336.4）→ 约为裸 API 的 36×，但含 IPC/持久化/排队 |
| 核受理→子会话创建 | p50 **8068ms**（7500–8126）→ **父模型生成决定，非系统慢** |
| 子会话创建→首条 assistant | p50 **41ms**（35–43）→ 核侧 spawn 快 |
| 子会话创建→子首条文本输出 | p50 **31679ms**（29463–34082）→ 子自身 bash+模型运行 |
| **集群树节点可见** vs 核真值 | **落后 p50 1754.2ms**（1219.3–1799.6）→ **真实 UI 收敛差** |
| UI 首个可见变化（乐观更新） | p50 **338.8ms**（244.2–362.6） |
| 发送点击同步 handler 阻塞 | **688.4 / 755.4ms**（2 轮；同时段 longtask 587/688/755ms） |
| 子输出在 UI 可见 | **3 轮仅 1 轮可见**（R2：产生后 **21.9s**、父回合完成后 **12.3s** 才出现）；R3/R4 窗口内未出现 → 逐轮不可判定 |
| 2.31GB 日志是否产品级副作用 | **未确证**：当前空闲 **432 B/s**（历史均值 155KB/s，差 360×）；空闲 30s **0 longtask**；轮内日志 3.3–5.4KB/s 属微量 → **不改产品** |

---

## 1. 器械自检（先于结论）

| 项 | 证据 | 成立 |
|---|---|---|
| CDP page websocket | `/json/list` 选 vite 5173 页，`Runtime.evaluate` 返回真实值 | ✅ |
| 页面时钟 | `performance.timeOrigin` 可读；与 Python wall clock 偏差 ≤2s（红先证覆盖） | ✅ |
| store / DOM 锚点 | `window.store` 可读；切回 `当前` 场景后 `[data-cluster-node]` 命中 **2** | ✅ |
| 注入可检索 | 每轮 token 在 opencode DB `part` 命中 → 定位父会话；子会话 `parent_id` 命中；uuid marker 在子 assistant text 命中 | ✅ |
| 页面 reload | 3 个有效轮 `timeOrigin` 前后一致（`reload_detected=false`） | ✅ |
| 进程/端口 | 核 4096 / 桥 8770 仅 GET；dev 未重启；共享面未触碰 | ✅ |
| 观测开销对照 | 空闲 30s longtask **0**；v1 重观测器（扫描 addedNodes）与 v2 轻观测器 longtask 率同量级（1.5–1.9/10s）→ longtask 主要来自交互/共同活动，不是探针 | ✅ |

> 期间遇到的环境干扰（登记，不判产品红）：CDP `keepalive ping timeout`（页面 HMR/reload）、`send not accepted`（共享会话被其他叶的长回合占用时 UI 静默忽略发送）、集群树被其他叶切到「归档」场景（无 `[data-cluster-node]`）。脚本已加：`wait_for_ready` / 会话 idle 门 / `ensure_current_scene` / 重试。

---

## 2. T0–T6 时间线（3 个有效轮；同一轮真实交互，原始时间戳见 `speed_r8.json.rounds_raw`）

定义：T0=点击发送；T1=首个可见 DOM 变化；T2/T3=主进程 IPC 进入/返回；T4=核受理（父会话 user message `time.created`）；T5=子会话创建（`session.time_created`，`parent_id`=父）；T6a=集群树节点可见；T6b=子首条 assistant / 子首条文本输出（核真值）+ UI marker 可见。

| 轮 | T1−T0 | T4−T0 | T5−T0 | T5−T4 | **T6a−T5** | T6b asst−T5 | T6b text−T5 | 父回合完成−T0 | **T6b UI−T0** | T6b UI−text |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R2 | 244.2 | 1197.0 | 9265.0 | 8068 | **1219.3** | 35 | 31679 | 50697.0 | **62865.3** | 21921.3 |
| R3 | 362.6 | 1318.6 | 9444.6 | 8126 | **1799.6** | 41 | 34082 | 71057.6 | 未出现 | 未出现 |
| R4 | 338.8 | 1336.4 | 8836.4 | 7500 | **1754.2** | 43 | 29463 | 62693.4 | 未出现 | 未出现 |
| **p50 / max** | **338.8 / 362.6** | **1318.6 / 1336.4** | **9265.0 / 9444.6** | **8068 / 8126** | **1754.2 / 1799.6** | **41 / 43** | **31679 / 34082** | **62693.4 / 71057.6** | 62865.3（n=1） | 21921.3（n=1） |

补充：`T6a−T0` p50 **10590.6ms**；`父回合完成−子首条文本` p50 **24394ms**；`T0 同步 handler span` **688.4 / 755.4ms**（n=2）。

**不可判定**：T2/T3 —— `window.electron.ipcRenderer` 被 contextBridge 深度冻结（`Object.isFrozen=true`），页面世界无法插桩；未用非法重试绕过。T4 只到“核受理”，主进程 HTTP 发出时刻不可见。

---

## 3. 独立 API 基线（裸 API，不用 UI 结果代替）

| 目标 | n | 成功 | p50 | p95 | max | min |
|---|---:|---:|---:|---:|---:|---:|
| `GET :4096/session` | 15 | 15/15 | **36.52ms** | 54.58 | 67.52 | 23.44 |
| `GET :4096/session/{id}/message` | 15 | 15/15 | **17.98ms** | 33.11 | 38.00 | 10.26 |
| `GET :8770/healthz` | 15 | 15/15 | **70.14ms** | 100.45 | 111.25 | 48.10 |

**UI vs API 差值**：提示词受理 T4 = 1318.6ms ≈ **36.1×** 裸 `/session`；集群节点可见滞后 T6a−T5 = 1754.2ms ≈ **48×**。前者是完整发送链（IPC→主进程→核→持久化/排队），后者是渲染/投影/渲染层收敛，均不是“裸 API 慢”。

---

## 4. UI 卡顿（longtask / event timing）与 API 分离

> `PerformanceObserver('longtask')` 在页内采集；Event Timing（`durationThreshold=16`）因发送用合成 `.click()`（非 trusted）而 **n=0 → 输入延迟当前不可判定**；改为记录同步 handler span。

| 轮 | 时长 s | longtask n | max ms | sum ms | >50ms | **发送段 longtask** | per 10s |
|---|---:|---:|---:|---:|---:|---:|---:|
| R2 | 62.95 | 10 | 587 | 2224 | 10 | **587** | 1.59 |
| R3 | 120.00 | 22 | 688 | 3716 | 21 | **688** | 1.83 |
| R4 | 119.53 | 18 | 755 | 3068 | 18 | **755** | 1.51 |
| **空闲 30s** | 30.00 | **0** | 0 | 0 | 0 | — | 0 |

- 卡顿集中在 **交互时刻**：发送点击（587–755ms）、节点出现（R2 265ms）、节点完成（R2 306ms）、结果渲染（R2 328ms）。空闲无 longtask。
- 这是**渲染/主线程计算**形态（点击 → 乐观消息 + Markdown/React），不是 API 往返：同轮 API 全程 p50 18–70ms。
- 环境注记：R3 `node_cpu_max=95.2%` 来自 electron-vite dev 进程，归属为**共享 dev 活动**（HMR/构建/他路），非本叶交互；未做消融，故只作环境注记。共享页的 longtask 计数同样含他路活动成分，故只作上界。

---

## 5. 日志 / IO / CPU 归因（2.31GB 到底由什么构成）

全量扫描（`measure_log_io.py`，19.9s 扫完 23.6M 行）：

| 指标 | 值 |
|---|---|
| 文件大小 | **2,324,133,030 B（2.32GB）** |
| 总行数 | **23,588,095** |
| 最长行 / >4KB 行 | 28,107 B / **41 行**（无巨型单行） |
| dev 运行时长 | ≈ **14,952s（4.15h）**（日志末尾 `(+14952.5s)`） |
| **历史平均增长** | **155,434 B/s**（含早期重活测突发） |
| **当前空闲窗口（30s）** | **432 B/s**（12,990 B / 76 行；`isRunning` 74 行 ≈ 2.47/s） |
| 轮内增长 | R2 5,435 B/s（63s）/ R3 3,264 B/s（120s）/ R4 3,446 B/s（120s） |
| 主进程写 | 空闲 0.12MB/30s；轮内 14.3–16.4MB/轮（≈0.23MB/s） |
| 整盘写 | 24.8MB/30s（≈0.83MB/s） |

组成（按行）：

| 类别 | 行数 | 占全部行 |
|---|---:|---:|
| `<DEBUG>` | 3,078,671 | 13.05% |
| `isRunning check` | 2,585,079 | **10.96%** |
| `ApiServer` 标签 | 2,772,744 | 11.76% |
| `Eureka kernel event` | 400,882 | 1.70% |
| `session.next.text.delta` | 83,941 | 0.36% |
| `API request completed` | 63,116 | 0.27% |
| `Listing child sessions` | 44,171 | 0.19% |
| `Missing key:`（I18N） | 225,426 | **0.96%** |
| `<ERROR>` | 229,920 | **0.98%** |

> 其余 ~70% 是结构化对象的多行续行（`{` / 字段 / `}`）。**2.32GB = 4.15h 重活测期的高频 DEBUG/多行 dump 累积，不是当前稳态洪泛**：当前空闲 432 B/s（≈37MB/天），比历史均值低 **360×**。

### 5.1 日志增长与 longtask 的关系（同窗口）

| 轮 | Pearson(logΔ, longtask) | longtask 秒的 logΔ 均值 | 非 longtask 秒的 logΔ 均值 |
|---|---:|---:|---:|
| R2 | 0.56 | 22.3 KB/s | 0.54 KB/s |
| R3 | 0.40 | 12.3 KB/s | 0.48 KB/s |
| R4 | 0.50 | 18.5 KB/s | 0.57 KB/s |

- **有时间相关性**：两者都由同一活动流驱动（SSE 事件 → 渲染 + debug 日志）。
- **但不是 IO 因果**：longtask 秒的日志量绝对值仅 **12–22KB/s**（≈0.02MB/s），而单次 longtask 是 **300–755ms 主线程阻塞**——这个体量的磁盘写不可能造成该阻塞；空闲期持续写日志时 longtask 为 **0**。
- 结论：**未确证日志洪泛造成可见延迟/产品级 IO 副作用** → **不改产品代码**（`server.ts:162` 未改）。若后续要做因果消融，需要 group lead 授权临时调 logger 级别或重启 dev（E1 未重启）。

---

## 6. 结论（问题 1）

1. **响应异常？** 系统层：**未见异常**。裸 API 36.5/18.0/70.1ms 全绿；核受理 1.2–1.3s；子会话创建→首条 assistant **41ms**。
2. **人类看到与响应的差距异常？** **差距存在，且不在 API 层**：
   - 乐观更新 **0.24–0.36s**（可见“已发送”）；
   - 核真相（子会话 created）之后，**集群树节点再晚 1.2–1.8s** 才可见；
   - 子输出在 UI 的可见性**不稳定**（3 轮仅 1 轮出现；出现时距子产生 21.9s、距父回合完成 12.3s）；
   - 发送点击本身造成 **0.59–0.76s** 主线程阻塞。
   这些是**渲染/投影/收敛**差，不是 API 慢；前台人类感知因隐藏窗 **当前不可判定**。
3. **日志洪泛？** 历史 2.32GB 已确认为累计 DEBUG 洪泛（含 2.59M 条 isRunning、229,920 条 I18N missing key），但**当前不构成产品级可见副作用**；**不改产品**。
4. **终止响应**：E1 未跑终止轮（终止写面归 E2/E4）；引用 R7：confirmed→terminal p50 **342ms**；**请求→confirmed 仍不可判定**。

### 需 group lead 重启后复测的项

- **无**（E1 未改产品、未改主进程 bundle）。若 group lead 后续采纳“日志采样/限流”修复（本叶**未**实施），才需要重启 dev 并按同一 `task_id` 续接复测。

---

## 7. 红先证（新增判据，两跑制）

命令：`python d:/eureka_agent/test_reports/f27/r8/speed/redgreen.py`
结果（`redgreen.json`）：**red_all_distinguishing = true / green_all_pass = true**（有效轮 2/3/4）。

| 判据 | RED（反事实，期望 AssertionError） | GREEN（真实轮） |
|---|---|---|
| 页面时钟 vs Python 墙钟 ≤2s | 偏移 +5000ms → AssertionError ✅ | 3 轮通过 |
| 子会话创建 ≥ 发送 | 置为 T0−5000 → AssertionError ✅ | 3 轮通过 |
| 集群节点可见 ≥ 子会话创建 | 置为 T5−5000 → AssertionError ✅ | 3 轮通过 |
| 核受理 ≥ 发送−1s | 置为 T0−5000 → AssertionError ✅ | 3 轮通过 |
| 首个 DOM 变化 ≥ 发送−50ms | 置为 T0−1000 → AssertionError ✅ | 3 轮通过 |
| UI marker ≥ 子文本产生 | （R2 有 marker） | 通过 |
| API 15/15 全成功 | — | 通过 |
| 空闲 30s 无 >50ms longtask | — | 通过 |

明细与复算命令：`speed/redgreen.json`。

---

## 8. 复算命令

```powershell
python d:/eureka_agent/test_reports/f27/r8/speed/measure_api.py
python d:/eureka_agent/test_reports/f27/r8/speed/measure_rounds.py --rounds 3 --idx-start 2 --force
python d:/eureka_agent/test_reports/f27/r8/speed/measure_log_io.py
python d:/eureka_agent/test_reports/f27/r8/speed/measure_idle_ui.py
python d:/eureka_agent/test_reports/f27/r8/speed/redgreen.py
python d:/eureka_agent/test_reports/f27/r8/speed/assemble.py
```

> 全部只读（HTTP GET / SQLite `mode=ro` / 日志读取）；写面仅 `test_reports/f27/r8/speed/**` 与本叶变更档。

---

## 9. 不可判定项（显式）

1. **T2/T3**：`contextBridge` 冻结，IPC 进入/返回时刻无法从页面世界捕获。
2. **T4 socket 发出**：只能取核受理时间；主进程 HTTP 发出时刻不可见。
3. **前台人类感知**：dev 页 `visibilityState='hidden'` 且 `Page.bringToFront` 无效；UI 时延是隐藏窗上界。
4. **子输出可见性（逐轮）**：R3/R4 窗口内未出现 runtime marker；依赖父/块是否转述，不能判“永不显示”。
5. **输入延迟（Event Timing）**：合成点击非 trusted → n=0；仅有同步 handler span。
6. **终止 request→confirmed**：E1 未跑；R7 只给 confirmed→terminal。
7. **日志因果消融**：未做（需重启/改日志级别）；结论为“无证据 + 量级不合理”，非受控对照证明。
