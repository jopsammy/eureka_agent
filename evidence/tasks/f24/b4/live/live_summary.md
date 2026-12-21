# f24 · B4 Live 窗结果（A-08 L3–L5 + B-07a 13 案）

> **窗口**：2026-10-20 16:45–17:55（+08:00）｜**实例**：dev-11（offset 11；vite 5184 / CDP 9344 / API 23344）
> **共享面**：只 attach 核 4096（PID 10012）/ 桥 8770（PID 1312）；未重启、未杀、未清场。
> **写面**：只写 `test_reports/f24/b4/live/**`；未改既有 `channelA/**`、`channelB/**`、specs、modules、public、rules、AGENTS。
> **纪律**：单次命令 ≤300s；无窗（`creationflags=0x08000000`）；每次跑前资源门 ≥6144MB（实测最低 14685MB）；超时即停/拆，不挂跑。

---

## 一、A-08 Live（L3 / L4 / L5）

| 片 | 命令（要点） | rc | 墙钟 | 计数 | 判定 | 证据 |
|---|---|---|---:|---|---|---|
| **L3-a** | `pytest tests/integration/test_session_semantics.py -v` | 0 | 19.76s | 1 passed（in-test 18.21s） | **green** | `logs/L3-a.txt` |
| **L3-b** | `pytest tests/integration/test_gn004_chain.py -v` | 0 | 65.30s | 1 passed（63.81s） | **green**（W6） | `logs/L3-b.txt` |
| **L3-c（整文件）** | `pytest tests/integration/test_contract_anchor_chain.py -v` | — | **300.02s timeout** | geass PASSED；homura 未收口 | **超时→拆片** | `logs/L3-c.txt` |
| **L3-c-geass** | `... -k geass -v` | 0 | 33.66s | 1 passed / 2 deselected | **green** | `logs/L3-c-geass.txt` |
| **L3-c-homura** | `... -k homura -v` | 0 | 44.38s | 1 passed / 2 deselected | **green** | `logs/L3-c-homura.txt` |
| **L3-c-dual** | `... -k dual -v` | 0 | 101.13s | 1 passed / 2 deselected | **green** | `logs/L3-c-dual.txt` |
| **L3 合成** | 3 片（a / b / c 拆 3） | — | 总 ~264s（分片） | **5 passed / 0 failed** | **green（整文件片超时已拆解）** | `live_a08_L3.json` + `live_a08_L3split.json` |
| **L4** | B-01 黄金路径 g1/g2/g3（同源探针，一次执行双标签） | 0 | 34.2 / 20.9 / 45.4s（回合） | **g1 PASS / g2 PASS（UI 环待核）/ g3 PASS** | **green** | `live_a08_L4.json` + `logs/B07-G1..G3.txt` |
| **L5-a** | `pytest tests/integration/test_fault_injection.py -v` | 1 | 14.28s | **1 failed / 1 passed**（12.85s） | **red（已归因：reanchor×共享核）** | `logs/L5-a.txt` |
| **L5-b** | `pytest tests/integration/test_timing_injection.py -v` | 1 | 60.15s | **1 failed / 5 passed**（58.68s） | **red（已归因：reanchor×共享核）** | `logs/L5-b.txt` |
| **L5-c** | 未执行（共享面禁杀） | — | — | — | **当前不可判定** | `live_a08_L5.json`；SI 证据 `close_gap/cg_c3/summary.md` |

**L5 逐条归因**

- **L5-a `test_kernel_kill_and_restart_recovers` 失败**：杀私有核后 `KernelConnectionError` 未抛出——reanchor 扫描到共享核 4096 并把请求送达活核（A-CG-03/04 同族环境条件红）。**bridge_restart 已 W7 转绿（1 passed）**。
- **L5-b `test_i06_observer_fails_closed_after_kernel_kill` 失败**：reanchor 到 4096 返回 200，`fail_streak` 不增，30s 内未落 `execution_failed`（A-CG-18 同族）。**i01–i05 共 5 案 passed**。
- **L5-c**：本窗仅 attach 共享核/桥，按 `§4.15` 禁止单方杀；不执行、不报红/绿。CG-C3 已在 SI 私面（24096/28770）完成 F-KILL-KERNEL / F-KILL-BRIDGE 并转绿，作为**替代覆盖**，不计入本窗执行。

**L3-c 整文件超时说明**：整文件 300s 硬杀时 geass 已 PASSED、homura 在跑；按 runbook §三 L3「超时先拆 `-k`」拆为 3 片后全部通过（33.66 / 44.38 / 101.13s）。整文件超时为**累计时长/瞬时慢回合**，拆片后无产品红；全量 A-08 runner 应固定使用拆片口径。

**L4 说明**：L4 与 B-07a B-01 为同一触发路径（A-05 先例：逐字节同源探针 + 独立层标签），本窗只执行一次以省 LLM 成本；g1/g2/g3 均 PASS，g2 的 PinnedTodoPanel UI 环仍为「待核」。

---

## 二、B-07a 13 案（5 组片）

| # | 案 | 命令 | rc | 墙钟 | 判定 | 证据 |
|---:|---|---|---:|---|---|---|
| 1 | G1（CS-01） | `b01_golden.py g1` | 0 | 39.84s | **PASS** | `logs/B07-G1.txt` |
| 2 | G2（CS-03） | `b01_golden.py g2` | 0 | 26.29s | **PASS（核侧绿；UI 环待核）** | `logs/B07-G2.txt` |
| 3 | G3（CS-02/19） | `b01_golden.py g3` | 0 | 50.95s | **PASS**（K2C_msg=6 design / unexpected=0） | `logs/B07-G3.txt` |
| 4 | V01 r1（CS-04） | `b02_governance.py r1` | 0 | 27.82s | **pass**（c1–c4 全 True） | `logs/B07-V01-r1.txt` |
| 5 | V01 r2（CS-04） | `b02_governance.py r2` | 0 | 27.75s | **pass**（c1–c4 全 True） | `logs/B07-V01-r2.txt` |
| 6 | D01 run1（CS-12） | `b03_delegation.py run1` | 0 | 40.30s | **green**（children=1 / K2C=0） | `logs/B07-D01-run1.txt` |
| 7 | D01 run2（CS-12） | `b03_delegation.py run2` | 0 | 37.06s | **green**（children=1 / K2C=0） | `logs/B07-D01-run2.txt` |
| 8 | F1（断连/重连） | `b04_fault.py f1` | 0 | 50.39s | **green**（A/B/C/D 全绿） | `logs/B07-F1.txt` |
| 9 | F2（重放/幂等） | `b04_fault.py f2` | 0 | 32.00s | **green** | `logs/B07-F2.txt` |
| 10 | F3（三方对账） | `b04_fault.py f3` | 0 | 11.86s | **green**（K2C=0 / C2K=0） | `logs/B07-F3.txt` |
| 11 | E1（长输入） | `b05_edge.py e1 run1` | 0 | 36.64s | **green** | `logs/B07-E1.txt` |
| 12 | E2（风暴 lite） | `b05_edge.py e2 run1` + `b05_e2_resubmit.py run1` | 1 | 65.08 + 19.73s | **undecidable**（M2 达 / M3 未达核；补发送达） | `logs/B07-E2*.txt` |
| 13 | E3（二次召回） | `b05_edge.py e3 run1` + `b05_e3_recheck.py run1` | 0 | 18.54 + 0.23s | **green** | `logs/B07-E3*.txt` |

**B-07a 小计**：**12 pass/green + 1 undecidable（E2）+ 0 red**。

**红先证（全部两跑制）**

| 组 | 命令 | 结果 |
|---|---|---|
| B-01 | `b01_redproof.py both` | **RED 6/6 + GREEN 6/6，both ok** |
| B-02 | `b02_redproof.py both` | **RED 12/12 + GREEN 12/12，both ok** |
| B-03 | `b03_redproof.py red/green run1、run2` | **run1/run2 各 RED 5/5 + GREEN 7/7，全 ok** |
| B-04 | `b04_redproof.py red / green` | **RED 27/27 + GREEN 27/27，both ok** |
| B-05 | `b05_redproof.py red / green` | **RED 19/19 + GREEN 19/19，both ok** |

**器械自检**：13 案均有注入类 / DOM 类 / 进程类或 reload 类证据；E2 的 M3 腿仍为「观测未发生」→ 按纪律判 undecidable；G2 的 PinnedTodoPanel UI 环 0 命中 → 登记待核（不判产品红）。

---

## 三、装置适配与偏差登记（全部留痕，不改既有探针）

1. **端口事实面校正**：首次启动时 start_dev/TS 侧把 kernel 写成/解析为 **4097**，Electron（PID 24516）实际另起了私有核 `opencode serve --port 4097`（PID 28656/28584），导致 UI 与探针的核口不一致。处置：在 `live/runtime_ports_dev-11.json` 生成**校正副本**（kernel=4096），受控停止本实例 PID 树后，以 `EUREKA_KERNEL_PORT=4096` + 校正副本重启；此后 UI 与探针均使用 4096，4097 不再出现。**共享核 4096（10012）与共享桥 8770（1312）全程未启停**。
2. **探针副本**：`live/{golden,governance,delegation,fault,edge}/` 下为既有探针的**副本**；仅做三类最小适配：① `ROOT` 硬编码为工程根（副本深度变化）；② 主输入框按 placeholder「在这里输入消息」选取（避免误选“补充”textarea）；③ F1/F2 在 reload 后若应用恢复到空草稿，则重新选中 eureka 会话（前置态校正，不改断言）。**既有 `channelB/**` 探针零改动**。
3. **B-01 G3 旧会话初跑失败归因**：旧会话 `ses_eb5645…` 含 2026-10-19 close_gap/CG-C1 **直连核注入**的 11 条消息（非 cherry UI 驱动，无 `kernel_message_map` 行），被 G3 的锚点期望判为 unexpected=11。证据：`live/evidence/old_session_outofband.json`。在干净 UI 会话 `ses_ea75a5b39…` 复跑 G1/G2/G3 → **G3 PASS（K2C_msg=6 design / unexpected=0）**；初跑失败为**探针口径对离轨注入过敏**，非产品红。
4. **L3-c 整文件超时**：见 §一；拆片后全绿。
5. **未执行项**：`L1-g` 81 片、`m9` 全量按指令不跑；`L5-c` 共享面受限不执行。

---

## 四、实例清理回执

| 阶段 | 5184 | 9344 | 23344 | 4097 | 4096（共享） | 8770（共享） |
|---|---|---|---|---|---|---|
| 清理前 | 13132 | 27056 | 27056 | 28584 | **10012** | **1312** |
| 清理后 | **关闭** | **关闭** | **关闭** | **关闭** | **10012 LISTENING** | **1312 LISTENING** |

- 清理方式：`taskkill /PID 28640 /T /F`（start_dev 树）+ `taskkill /PID 13132 /T /F`（vite 树）；**未按进程名清场**，未触碰共享 4096/8770。
- 结果：dev-11 端口全关闭；共享核/桥仍 LISTENING（PID 不变）；本实例无残留 PID。

---

## 五、未闭合 / 待后续

1. **C-f24-2 未闭合**：L5-a/L5-b 为共享核在场时的 reanchor 环境红（非产品红）；L5-c 共享面受限不可判定；L1-g 81 片与 m9 全量未跑。
2. **B-07a E2 undecidable**：M3 风暴窗未达核（草稿保留、空闲补发送达）——机制特征化，保持三值，不硬判产品红。
3. **G2 UI 环待核**：PinnedTodoPanel 0 命中；核侧 todo 绿。
4. **L3-c 全量 runner 应固定拆片**（geass/homura/dual），避免累计 300s 超限。
5. **L5-c 替代覆盖**：CG-C3 SI 私面已绿；本窗未执行，不得写成通过。
6. 既有残差不变：P4（治理红线不放行）、B-06 执行面 28/136、A-07 未覆盖 OB-15/22/24。

---

*文件：`test_reports/f24/b4/live/live_summary.md`｜产出：f24 B4 Live 窗（2026-10-20）｜状态：A-08 L3/L4 绿、L5 2 红已归因+1 不可判定；B-07a 12 绿+1 不可判定；C-f24-2 未闭合*
