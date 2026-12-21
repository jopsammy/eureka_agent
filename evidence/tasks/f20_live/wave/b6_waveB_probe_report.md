# F20 刺探 B 专项报告 —— ⑤ render 构成分解 + ③ interrupt 桥内占比

> **任务**：F20 支线刺探 B（只读观测）——把 t_conv 的 ⑤（render，0.280s）拆「产品帧翻转 vs 探针采样/量化」；把 ③ interrupt（0.301s）拆「客户端发出 → 桥收 → 转发核 → 核回」。
> **纪律**：显式调用 `popper-sword-coding`（器械自检 / 红先证 / 观测层先于判定层）；不改产品代码 / 桥 / 锚点；不重启栈；单次 ≤5min（§4.16 v32）。
> **环境**：vite 5173 / CDP 9333 / api 23334 / 核 4096 / 桥 8770（backlog 128），与 `runtime_ports.json` 一致。

---

## 0. 方法摘要

| 部分 | 观测面 | 判据 | 红先证 |
|------|--------|------|--------|
| **⑤ 分解** | in-page 高频 watcher（MutationObserver + setInterval 8ms，判据等价 `mb_converged`）+ dev stdout C2 帧锚 + 与 b63k2 同构的 Python 采样循环 | 产品翻转 = C2帧→DOM翻转；探针量化/口径 = DOM翻转↔t_conv 标签 | I8 #1/#2/#3 |
| **③ 桥内** | ① 桥路径内在 RTT（30 次非破坏请求 + `/healthz` counters 前后差）；② 三源日志锚（cherry main / bridge.log / opencode.log）；③ 独立桥路径对比核直连 | 桥内占比 = 桥 RTT 相对 ③ 总时长 + cancel 是否桥驱动 | I8 #4/#5 |

**观测动作发生性（器械自检）**：w11 watcher `evals` = 206 / 381 / 334（均 >0）；点击前 `pre.conv=False`；每轮 `marks` 含至少一条 `conv=true`；C2 帧每轮 2 条（2 子）。③ 三源日志扫描命中：bridge `/interrupt` 65114 行、kernel cancel 837 行、dev 短路块 146。

---

## 1. ⑤ render 构成分解

**场景**：复用 b63k2 场景 harness，2 个 background task 子（无 gov，简化）→ 就绪 → 点「终止」。3 轮（220513 / 220703 / 220823）。

| run | C2 末帧 rel(s) | DOM 实际翻转 rel(s)（watcher） | `t_conv` 标签 rel(s)（Python） | **产品帧翻转** = C2→DOM(s) | **标签偏移** = flip−label(s) | watcher 最大 tick 停滞(s) |
|-----|------|------|------|------|------|------|
| 220513 | 1.956 | 2.611 | 2.296 | **0.655** | +0.315 | — |
| 220703 | 1.880 | 2.382 | 1.920 | **0.502** | +0.462 | 0.201 |
| 220823 | 1.228 | 1.693 | 1.316 | **0.465** | +0.377 | 0.231 |
| **均值** | | | | **0.541** | **+0.385** | ~0.22 |

**报告口径的 ⑤**（= `t_conv` 标签 − C2 帧）= 0.340 / 0.040 / 0.088（均值 **0.156**）。

### 结论

1. **「产品帧翻转」（C2 帧 → DOM 实际翻转）≈ 0.47~0.66s（均 ~0.54s）** —— 显著大于 F17 估计的 ~0.1s。逐状态迁移时间线（run 220823）：C2 帧 1.228 → 首块 status→failed 1.472（+0.24s）→ 全收敛（blocks 全终态 ∧ stopping badge 清除）1.693（+0.47s）。**F17 的「~10ms/块」是 B3-P2 订阅收窄后的单块 *重渲工作*，不是「帧→DOM 收敛链」的端到端时长**，二者不矛盾但不可互代。
2. **探针 `t_conv` 标签系统性偏早 ~0.32~0.46s（均 +0.38s）**。根因：b63k2 采样循环先打 `dt` 时间戳 **再** `await ev(page, MB_JS)`；收敛恰逢渲染层主线程忙于提交（commit），该次 CDP eval 被拖到 ~0.4s 后才返回，故标签记在真实翻转之前。**这是「探针采样/量化」的实体，但方向为负**（标签早于真实翻转），与「量化上偏」的直觉相反。
3. **对 F17/F18 的判定**：
   - **F18 的「⑤ 主体属观测口径量化」成立**——观测口径分量（~0.38s）与产品分量同量级，且**即使换成 push 化观测（O8），提交期主线程停滞（watcher 自身 maxGap ~0.2s）仍在**，不能指望 push 化把 ⑤ 清零。
   - **F17 的「产品 ~0.1s」不成立（本场景）**——真实「帧→DOM 翻转」~0.5s。建议 F17 区分「B3-P2 单块重渲工作 ~10ms」与「帧→DOM 收敛链 ~0.5s」两个量。
   - 报告口径的 ⑤（0.04~0.34s）≈ 产品翻转（0.47~0.66）− 标签偏移（0.32~0.46）：**两个近半秒量相消**，故 ⑤ 数值本身既不等于产品时长、也不等于观测时长，**不宜单独作产品性能判据**。

> **诚实边界**：本分解仅 3 轮、每轮 2 子（report 的 0.280s 为 3 子临界路径）；「多块连续终态帧叠加」边界的最终形态需 3 子复验。观察者本身受主线程停滞影响（已如实记录）。

---

## 2. ③ interrupt 桥内占比

### 2.1 桥路径内在 RTT（只读、非破坏；N=30/项，warm）

| 路径 | 端点 | median | p90 | 对照 |
|------|------|--------|-----|------|
| 桥→核（status） | `GET 8770 /api/session/status` | **154.5ms** | 198ms | — |
| 桥→核（interrupt） | `POST 8770 /api/session/<bogus>/interrupt` | **174.5ms** | 211ms | — |
| 桥基线（无 touch/INFO） | `GET 8770 /healthz` | 46.0ms | 74ms | — |
| 桥基线（INFO 业务无核调用） | `GET 8770 /api/governance/cross-section` | 102.5ms | 134ms | — |
| **核直连**（status） | `GET 4096 /session/status` | **2.54ms** | 31.6ms | — |
| **核直连**（abort） | `POST 4096 /session/<bogus>/abort` | **12.5ms** | 30.9ms | — |

`/healthz` bridgeCounters 前后差：`accepted +109 / rejected 0 / queueDepth 0 / queueDepthMax 0`；运行期 `rejected=0, workerBusy 2~3/24, listenBacklog 128`。

**解读**：桥对每个业务请求加约 **150ms 固定开销**（其中 ~46ms 桥基线 threading/GIL、~50ms `touch_unit("U0")`+INFO 落盘、~65ms 核调用等待窗口），而核直连仅 ~2.5~12.5ms。**该开销是逐请求固定成本，非容量瓶颈**（rejected=0 / queueDepth=0 / backlog 128 / worker 空闲）。

### 2.2 ③ 日志锚分解（8 干净轮；task 子 n=17）

| 量 | 定义 | median | 说明 |
|----|------|--------|------|
| `③_total` | `t_sc`(短路落盘) → `t_cancel`(核 cancel) | **0.302s** | 与报告 0.301 一致（口径闭合） |
| `emit→bridge_resp` | `t_sc` → bridge `/interrupt` 访问行（完成） | 0.86s | 桥 interrupt 完成远晚于 ③ 终点 |
| `bridge_resp − cancel` | bridge 完成 − 核 cancel | **−0.54s** | **桥 interrupt 完成晚于核 cancel ~0.54s** |

**原始时序实证（例 191916，rel click）**：`Eureka invocation aborted by client` +0.24s（主会话 prompt AbortController）→ 子核 cancel +0.80~1.02s（含主 cancel +0.93s）→ **首条桥 `/interrupt` 行 +1.25s**（晚于全部 cancel）→ 主 `/interrupt` 行 +1.62s。192036 / 192247 同构。

### 结论（F21 的「桥内占比无分段实测」回应）

1. **③ 的核 cancel 不是由子会话桥 `/interrupt` 驱动**。子核 cancel 发生时，对应子会话的桥 `/interrupt` 行**尚未出现**（首次出现晚 0.45~0.7s）。cancel 与**主会话 invocation abort（点停止 → 主进程 AbortController，click+0.24s）+ 核原生级联**同步；短路路径逐子发的 `/interrupt` 是**迟到、对已 idle 会话的 no-op 重打**。
2. 因此 **`③ = sc → cancel` 是一段「残余间隙」，不是 interrupt 往返**：它是「该子预检完成时刻」到「主级联 cancel 时刻」的差（故出现负值轮同报告 §5）。**对「cancel 效果」而言，桥内占比 ≈ 0**——cancel 由主 abort/核级联决定，且核 cancel 先于桥 interrupt 完成。
3. **桥不是 cancel 延迟的瓶颈**（rejected=0 / queueDepth=0 / backlog=128 / worker 空闲）；但桥的 **~150ms/请求固定开销** 是**桥驱动腿**（② preflight 的 gov-status/busy GET、④ confirm 的 status 轮询、interrupt 确认）的真实放大器，建议 F21 关注该固定开销（非容量）。
4. **「客户端发出 → 桥收 → 转发核 → 核回」精确四段**：只读不可分——桥 access 日志为**完成时刻**（uvicorn completion），无接收时刻；**该细分当前不可判定**，属 F21 桥侧打点域。可给界的量：桥路径 RTT 上界 ~174ms（interrupt 端点），核 cancel 常先于桥完成。

---

## 3. 红先证 / 器械自检（5/5 判据有效）

`f20_b3_redfirst.py`（RED=反事实断言期望 `AssertionError`；GREEN=正向断言）：

| 判据 | RED | GREEN | 有效 |
|------|-----|-------|------|
| `w11-watcher-observed` | 断言 evals==0 → 失败 | evals>0 且 pre.conv=False 且有 conv 标记 | ✅ |
| `w11-tconv-label-early` | 断言 label_offset≤0 → 失败 | 3/3 label_offset>0 | ✅ |
| `w11-product-flip-nontrivial` | 断言 product_flip≤0.05 → 失败 | 3/3 product_flip>0.1 | ✅ |
| `b3-bridge-overhead-real` | 断言桥 RTT≤核 RTT → 失败 | 桥 interrupt RTT > 3×核直连 ∧ rejected=0 | ✅ |
| `b3-cancel-not-bridge-driven` | 断言 `emit→bridge_resp`≤0 → 失败 | ≥60% 样本 `bridge_resp−cancel<0` | ✅ |

**器械自检证据**：watcher `evals`/`marks`/`pre` 三态齐全；C2 帧锚与 task cherry id 精确匹配；采样循环 `n_samples`=13~17（观测发生）；桥 counters 快照前后差闭合；三源日志时钟统一本地时（opencode UTC→本地 +8 已换算）。

---

## 4. 产物清单 + SHA256

| 产物 | 路径 | SHA256 |
|------|------|--------|
| ⑤ 探针 | `test_reports/f20_live/wave/w11_render_decomp.py` | `ED4A1F949BA6DC078D9F240FE45D2534C5AD946395A235ABEA3086B165E49988` |
| ⑤ 证据 run1 | `.../w11_render_decomp_20261009_220513.json` | `A9DACF03CAB0D3B90417E1ECAFA52D5424DBBBF486041C9C8A85CDD357E4D56C` |
| ⑤ 证据 run2 | `.../w11_render_decomp_20261009_220703.json` | `527C0A3EC687968AB01EF21861ECF66C020476269BC5139D064AEEA504B7C538` |
| ⑤ 证据 run3 | `.../w11_render_decomp_20261009_220823.json` | `2CE57E135659F08712D8312A1FA934CED79D4263781FFE4E3377E7221E02F0C1` |
| ③ 桥RTT 探针 | `.../f20_b3_bridge_rtt.py` | `C6DB89FF3221620BBFBB5D0FBA31AFB057EB2A4A8CE42B22178929E771A9CFF4` |
| ③ 桥RTT 证据 | `.../f20_b3_bridge_rtt_out.json` | `6542E146F89A1D77EF49A1AFEBE8F4086311B409BFC8236763073E3379D45387` |
| ③ 日志锚分析 | `.../f20_b3_decomp.py` | `3E11326840962AA4AC74EACC6F8EB06CDBDB600C0B2C650662A3DB71DE1D0326` |
| ③ 日志锚证据 | `.../f20_b3_decomp_out.json` | `AAAC72573AF36EE50A57AE019D3A84D59D90240441AF1EE1211912CEA64222A5` |
| 红先证 | `.../f20_b3_redfirst.py` | `0EAD877A0C007CC2BC8A41293BFC0D616BBFBAFC647C397BC3CCF64D1F9E717E` |
| 红先证证据 | `.../f20_b3_redfirst_out.json` | `3BBC46E66C1EE092335488224628905AEAB892097A25C1EBE1E43E7AA0A57A1F` |
| 本报告 | `test_reports/f20_live/wave/b6_waveB_probe_report.md` | （本文件） |

---

## 5. 不确定项 / 当前不可判定

1. **⑤ 样本量小**（3 轮 × 2 子，非报告 3 子临界路径）；「多块连续终态帧叠加」终态形态待 3 子复验。
2. **③ 四段精确细分当前不可判定**（桥无接收时刻日志，属 F21 打点域）；已给可界量（桥 RTT ~150ms、核 cancel 先于桥完成）。
3. **桥 ~150ms/请求开销的成因分解**（threading/GIL vs `touch_unit` vs INFO 落盘 vs 核调用等待）为**独立对照测量**（healthz/cross-section/直连核），非逐请求域内插桩；精确归属需桥侧打点（F21 域）。
4. **主 abort vs 核原生级联**对 cancel 的贡献比未完全分离（两者时间高度重合）；但「子桥 `/interrupt` 不驱动 cancel」这一结论由「首次桥 interrupt 行晚于全部 cancel」直接坐实，不受该不确定性影响。
5. w11 场景**未含 gov 子**（简化）；gov 腿（桥 10×200ms busy 轮询）非本次 ③/⑤ 目标。
