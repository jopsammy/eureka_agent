# F20 B6-3 复跑汇总——G1 判定（MDLT 提示词注入 · CP-F20-3 四要件）

> **任务**：tasks 6.3（B6-3 复跑 → G1 绿）+ 协同 MD §5.2/§5.3/§5.4 + spec §5.1 P1' v3。
> **执行**：subagent（再派；首派网络中断零痕迹）。时点 2026-10-07 14:36~14:54（持 `cdp_run.lock`，owner=`f20_b6_3_rerun`，tag=b6-3，跑毕释放）。
> **探针**：`test_reports/f20_live/wave/w6_p1p2.py`（B6-3 修订版；w6 v3 原案原文保真 → `w6_p1p2.presnap_b63.py`）。复用 wlib/pw_e2lib 全部机械；本轮迭代修 7 处器械缺陷（见 §八），**判据口径零改动**。
> **证据根**：`test_reports/f20_live/wave/w6_p1p2_b63_20261007_143625.json`（全案）+ 逐轮 `w6_p1p2_b63_r{1,2,3}_20261007_143625.json` + 主日志 `app.2026-10-07.{7,8}.log` + 核日志 `opencode.log`。

---

## 一、三值结论（执行摘要）

| 项 | 判定 | 一句话依据 |
|---|---|---|
| **G1（P1' v3 收敛）** | **红** | MB-2 双计数器收敛 t_conv = 8.812 / 5.743 / **未收敛**（15s 窗）；worst > 3s ⇒ 按判绿归属（>3s ⇒ 红）判红 |
| **C1-3 停链 ≤1.8s** | **红** | 短路锚在场（路径确实走了）但每子停链实测 4.0~7.0s（P1 口径）/ 5.7~8.8s（click→failed 高精度腿）；无一 ≤1.8s |
| **停留下限判（5s 初值）** | **触发（红/告警）** | R1 7.564s、R3 14.985s 零终态进展 >5s（R2 2.045s 过线） |
| **MB-1 半终止态 ≤300ms** | **2/3 达标** | R1 350.1ms ✗ / R2 228.1ms ✓ / R3 44.7ms ✓（best=44.7ms；文案在场 ×3、点击前基线缺席 ×3） |
| **MB-4 三面一致** | **1/3** | 仅 R2 三面全绿；R1（gov unknown + 2 块 error 无 failureReason）/ R3（全 unknown + 块卡 writing） |
| **MB-5 三轮稳定** | **未达** | MB-2 无一轮 ≤3s；MB-1 2/3 |
| **MB-6 30s 零回退** | **2/3** | R1/R2 回退 0；R3 连续 30 个回退样本（writing+stopping 卡死至 47s+） |
| G2 / G3 / G4 | R2 全绿；G4（R1 子视图）**绿**（「已中止」徽章 + `data-subagent-terminal=aborted`）；R1/R3 G2/G3 红 | 见 §四 |
| CP-F20-3 | **未达（G1 红 ⇒ 跃迁不成立）** | 四要件 G1 缺席 |

**判绿归属执行**（任务书 #5 / GN-004 O-2 补注）：C1 复跑 ≤2s ⇒ 绿；2~3s ⇒ 呈报；>3s ⇒ 红。实测 worst = 未收敛（>15s）⇒ **G1 红**。

**外源污染声明（重大，影响归因分层）**：本轮全程（14:36:10~14:57:52）有 **F21 探针并发活动**（核日志 179 行 f21 痕迹，含 `test_reports\f21\r9\inv\h3_inject.py` 于 14:53:23 执行——恰在 R3 点击后 2s）；每轮点击窗口内核上有 **7~12 个活跃会话、其中仅 3~4 个属本探针**；`e35-errsem-invalid` invalid-session 错误风暴在 R3 窗口达 80+76 条/分（R1/R2 窗口 0~13 条/分）。任务书环境前提（CDP 锁空闲 / F17 灭 / 五端口对账）逐项成立，但未涵盖 F21 并发——**R3 的全链失败与 R1/R2 的时延数字须按 §六归因分层解读；排他窗口复验列为未闭合项 #1**。

---

## 二、场景达成（3 子 + 嵌套 ≥2）

三轮均：fresh eureka 会话 → 提示词注入（§4.13 原生 setter + input + Enter）建 **task 类 ×2**（其一 = nest 链构造：L1 再委派 L2 长 sleep）→ 主回合收口后桥上交 advisory（GN-004 + skip_human_review，免裁决通路）建 **治理类 ×1** → 场景门（busy≥3 ∧ 我方块≥3 ∧ 暂停钮在场）→ 真实点击「终止」。

- 就绪门通过（tail 样本：busy=3, blocks=3, items=3, pause=True）；三轮点击相位 = R1 +20s / R2 即点 / R3 +30s（MB-5 相位差）。
- **嵌套 ≥2 = 实际达成 ×3**：cascade 树每轮均含第 4 后代（R1 `vgri5e1k9` / R2 `wbft4uxi8`（L2） / R3 `u5tQRXFcBD0ukB`）——探针的 nest 探测器（只看 children[0]、200s 窗）三轮均报 None = **探针检出缺陷**（L2 迟到或挂在另一 task 子下），以 cascade 树为准修正结论，如实登记。
- 注入类 I7：needle 三轮均核侧可检索（persist_gate needle_landed=True）。

---

## 三、MB 判据逐轮数字

### MB-1（点击 → 停止锚上屏 ≤300ms；MutationObserver 首锚 + 文案在场 + 点击前基线缺席）

| 轮 | 首锚 dt | 组锚文案 | 块锚文案 | 基线缺席 | 判 |
|---|---|---|---|---|---|
| R1 | 350.1ms | 「1 终止中」 | 「终止命令传递中」 | ✓ | ✗（>300ms） |
| R2 | 228.1ms | 同上 | 同上 | ✓ | ✓ |
| R3 | 44.7ms | 同上 | 同上 | ✓ | ✓ |

注意：stopping 计数 = **1**（非 3）——根因见 §六-2（块状态提前退化 ⇒ runningChildren 缺员）。

### MB-2 双计数器（running==0 ∧ stopping==0（缺席⇒0）∧ 块全终态；块面 = childSessionId ∈ DB 映射集过滤）

| 轮 | t_conv（连续 2 拍首达） | 判（≤2s 绿线 / ≤3s 观测线） | 停留（零终态进展最长段） |
|---|---|---|---|
| R1 | 8.812s | >3s 红 | 7.564s **>5s 触发** |
| R2 | 5.743s | >3s 红 | 2.045s ✓ |
| R3 | 未收敛（15s 采样窗） | 红 | 14.985s **>5s 触发** |

R3 收敛失败形态：`data-delegation-stopping="1"` + 1 块 writing 从 ~4s 卡到采样尾（intent TTL 30s 后 stopping 徽标消失但块仍 writing ⇒ 组头将呈「1 运行中」滞留）。

### C1-3 停链实测（锚在场 + 多观测腿）

| 轮 | `F20 C1-3 stop short-circuit` | P1 req/done 行数 | P1 elapsed（秒级日志） | lifecycle click→failed（±250ms 轮询） | 核 cancel（ms 日志） |
|---|---|---|---|---|---|
| R1 | 2 | 1 / 1 | 7.0s | task 8.812 / 7.732；gov →unknown 未达 | task 6.793 / 5.602 |
| R2 | 3（含同子 cascade 重触发 1） | 2 / 2 | 5.0s | task 5.743 / 8.364；gov 2.277 | task 2.889 / 5.941；gov 1.124 |
| R3 | 1 | 1 / 1 | 4.0s（ok:false, state:unknown） | 全 None（三子全 →unknown） | **零 cancel** |

- **短路锚在场 ✓**（每轮 ≥1；C1-3 代码路径确实装载且触发）。
- **P1 行缺员（1~2 条 ≠ 预期 3 条）**：根因 = §六-2 块状态提前退化（bg task 子块提前 error/unknown ⇒ 不进 runningChildren ⇒ 渲染层逐子停止循环跳过它们）。
- **≤1.8s 未达**：即便取全案最快的真实停达（R2 gov：click→cancel 1.124s → failed 2.277s），确认尾（cancel→failed ≈ 1.2~2.9s，500ms 轮询 × 次数）+ 短路前预检三腿（P2 invoked → 短路锚 1~4s/子）已结构性超出 1.8s 预算；并发负载（6~9 外来会话）进一步放大。
- R3 **零核 cancel = 全链失败**：短路锚 14:53:25 在场后 interrupt 双发（含 250ms 退避重试）均失败 ⇒ P1 ok:false/unknown ⇒ cascade 四子全 unknown。窗口内恰有 F21 `h3_inject.py` 执行 + invalid-session 错误风暴 80/分（§六-3）。

### MB-4 三面一致 / G2 / G3 / MB-6 / G4

| 轮 | 核全 idle（G2） | 协调器全 failed/human_aborted（G3） | 块全终态 | MB-4 | MB-6（30s 回退数） |
|---|---|---|---|---|---|
| R1 | ✗（gov+L2 未 idle） | ✗（gov unknown） | ✗（2 块 error、failureReason=null） | ✗ | ✓（0） |
| R2 | ✓ | ✓（lifecycle + cascade 双源） | ✓（2 failed/human_aborted + 1 error*） | ✓ | ✓（0） |
| R3 | ✗（三子至终采仍 busy） | ✗（全 unknown） | ✗（1 writing + 2 unknown 卡死） | ✗ | ✗（30 连续） |

*R2 的 error 块 = 提前退化的 bg task 子块（终态但非 FAILED/无 failureReason）——MB-2/MB-4 的「块全终态」判读因它提前满足，已在 §六-2 登记为判读污染（MB-2 R2 的 5.743s 实为「真实收口块最后翻转到 5.743s」，未等 qs6wE2XD lifecycle 8.364s）。
G4（R1 子视图双面）：进入 ✓ + 只读徽章 ✓ + 终态 chip `aborted`（「已中止」）✓ ⇒ **绿**。

---

## 四、红先证两跑（I8，四案全做）

| 案 | RED（反事实，期望 AssertionError） | GREEN（正向） | 判据有效？ |
|---|---|---|---|
| MB1-anchor-300ms | 合成 812ms ≤300 断言 → AssertionError ✓ | best 44.7ms ≤300 ∧ 文案 ∧ 基线缺席 → 过 | **✓（RED✓+GREEN✓）** |
| MB2-dual-counter-3s | 旧 12.329s 样本（w6_p1p2_fixed_2315.json）喂 judge_mb2 → 返 12.4 → AssertionError ✓ | worst >3s → AssertionError（**正向未达 = 红**） | ✓（判据有效；判红） |
| C13-stop-chain-1.8s | 旧 3.4s（B6-1 实测下界）≤1.8 断言 → AssertionError ✓ | 实测 4~8s 未达 + P1 行缺员 → AssertionError（**红**） | ✓（判据有效；判红） |
| stall-lower-bound-5s | 合成 8.2s 零进展 → judge_stall 返 8.0 → AssertionError ✓ | worst 14.985s >5s → AssertionError（**触发**） | ✓（判据有效；判红） |

复算（判据函数干跑，不依赖实机）：
`python -X utf8 -c "…judge_mb2/judge_stall 喂 RED 样本…"`（脚本头部至「场景与轮次」节可 exec；本案卷 §i8 已含两跑原始输出）。

---

## 五、I7 器械自检（每案先自检后判）

| 类 | 项 | 结果 |
|---|---|---|
| 进程类 | 四端口 owner（Get-NetTCPConnection Listen 全 owner 去重）：renderer 5173→30588 / cdp 9333→23196 / core 4096→8412 / bridge 8770→3160；bridge /healthz=200；core /api/health=200 | **PASS ×3 轮** |
| 端口对账 | runtime_ports.json（13:27 版）vs 实探（CDP /json/version、核 health、桥 healthz、vite）| 全 200 一致（首轮 vite 探针器械缺陷误报已修，见 §八-①） |
| DOM 类 | 就绪门尾样本 delegatedItems=3 ∧ 我方块=3 ∧ 暂停钮 True（三轮） | PASS |
| 注入类 | needle 核侧可检索（persist_gate）三轮 | PASS |
| reload 类 | timeOrigin 点击前后不变（三轮） | PASS |
| 观测发生性 | MB-1 看守基线缺席 + 首锚时刻戳、MB-2 采样 60+ 拍/轮、P1/P2/cascade 日志行、lifecycle 轮询 timeline | 观测确实发生 ⇒ 红/绿判定有效 |

---

## 六、归因分层（红的三层来源）

1. **结构性（产品，与负载无关）——C1-3 停链未达 ≤1.8s**：短路省掉了治理首停 round-trip，但 (a) 短路判定三腿预检（readChildOriginKind + 桥 /child/:id/status + settleTaskChildFromKernelTruth）在 P2 invoked → 短路锚之间耗时 **1~4s/子**；(b) 停止确认轮询尾 cancel→failed ≈ **1.2~2.9s**。两段相加结构性超 1.8s（预检腿成为新瓶颈——变更档预估 ~1.0~1.5s 未含预检耗时实测）。归因锚：主日志 P2/短路锚时间差（14:41:41→14:41:45 等，§证据）。
2. **呈现层（产品，真实红候选）——bg task 子块状态提前退化**：三轮一致形态 = 3 块中 2 块在子会话 kernel-busy 期间即呈 `error`/`unknown`（14:19 诊断轮同形态）⇒ 状态机投影判非运行 ⇒ 渲染层停止循环（runningChildren）只含 1~2 子 ⇒ 停止意图只标 1（「1 终止中」）、P1 行缺员、停后无 reconcile 回填（failureReason=null）。**MB-2 计数器语义因此降级**（部分块未经停止即「终态」）。归因锚：pre_click_mb blocks（writing/error/error 等）+ R1 mb4 block_status。
3. **外源（环境，非 C1 代码）——F21 并发 + invalid-session 风暴**：F21 r9/inv 探针全程并发（179 行；`h3_inject.py` 14:53:23 执行）；R3 窗口错误风暴 80+76/分 ⇒ R3 零核 cancel、四子全 unknown、块卡死。R1/R2 的 6~9 外来活跃会话对预检腿/cancel 时延（2.9~6.8s）有放大贡献。**R3 不能单独给 C1 定罪也不能豁免——排他复验待做**。归因锚：核日志窗口计数（§一污染声明）+ `f21` 路径行。
4. 附带登记：R3 三会话点击后至今仍 busy（sleep 600s 自清路径，预计 ~15:05 前自然收敛）——**停止失败后无自动兜底重试**（P1 unknown 后渲染层 toast「停止失败」即止），此为「失败关闭」形态（未静默假绿），但用户侧无恢复路径。

---

## 七、未闭合项（显式，不沉默）

1. **排他窗口复验（最高优先）**：F21 并发批结束 + 无 invalid-session 风暴窗口内复跑本探针（`--rounds 1,2,3`）——分离「负载放大」与「结构性 4~8s」对 C1-3 的贡献；R3 形态需确认是否纯外源。
2. **bg task 子块提前 error/unknown 归因**（§六-2）：属 F19 呈现层/F20 状态投影域（restored 块保守投影候选），须 file:line 级定位后定红——本批只证实现象（三轮一致），未定位根因。
3. **e35-errsem-invalid 风暴源**：F21 h3_inject 或桥/SSE 订阅缺陷——移交 F21 线/主线程核查（非本批边界）。
4. **nest 探测器缺陷**（children[0]-only + 200s 窗三轮全漏，cascade 树为准）——探针侧已登记，下次修订改「全 task 子并集 + 窗 400s」。
5. C1-3 判据的两处口径张力（呈主线程裁决）：(a) P1 行「三行」预期在块退化形态下结构性不可达（1~2 行）；(b) ≤1.8s 的计时口径（P1 elapsed vs click→failed vs cancel→failed）在秒级主日志下需以高精度腿为准——本批已双轨记录。

---

## 八、探针迭代留痕（本轮 7 处器械修正，判据零改动）

① 端口探针改原始状态码（vite=HTML，http_json JSON 解析误报 -1）；② vite 探针 15s+重试（首跳瞬时 >6s）；③ cascade outcomes 顶层 list 分形提取（原表达式 AttributeError）；④ 崩溃保底改 upsert（R 即时入 REC；14:31 崩溃丢 R1 部分数据教训）；⑤ keeper 移至 fire 前（14:19 跑 R2 needle 漂移根因；w6 先例复位）；⑥ 块过滤改 childSessionId ∈ DB 映射集（topic 过滤对委派块恒空——topicId 可为 null）；⑦ sleep 240→600s（gov 构造期吃光 busy 窗）+ nest 等待并入主 idle 段。另：终判逻辑修正「判据有效+正向未达 ⇒ 红」（w6 先例口径；本 JSON 原 verdict 字段为保守旧口径「不可判定」，以本汇总为准）。

---

## 九、复算命令

```powershell
# 全案复跑（前置：五端口对账 + CDP 锁空闲 + 无并发探针窗口）
python -X utf8 D:\eureka_agent\test_reports\f20_live\wave\w6_p1p2.py --rounds 1,2,3

# 证据读取
python -X utf8 -c "import json; d=json.load(open(r'...\w6_p1p2_b63_20261007_143625.json',encoding='utf-8')); print(d['verdict'], [r.get('verdicts') for r in d['rounds']])"

# 主日志锚复算（P1/P2/C1-3/cascade 时间线）
#   %APPDATA%\cherrystudioDev\logs\app.2026-10-07.7.log（R1+R2）/ .8.log（R3）
#   grep: 'F20 C1-3 stop short-circuit' / 'P1 governance child interrupt IPC' / 'P2 stopGovernanceChild invoked' / 'F20-E1 cascade stop'

# 核 cancel ms 腿复算
#   ~/.local/share/opencode/log/opencode.log: 'message=cancel session.id=<核子id>'（timestamp= ISO ms）

# 污染复算（F21 并发 + 错误风暴）
#   opencode.log 窗口 06:36~06:58Z: 计数 'f21' 行 / 'e35-errsem-invalid' 行 / distinct session.id
```

---

## 十、证据清单

| 件 | 路径 |
|---|---|
| 全案 JSON（含 I7/I8/三轮全量/聚合） | `test_reports/f20_live/wave/w6_p1p2_b63_20261007_143625.json` |
| 逐轮崩溃保底 JSON | `test_reports/f20_live/wave/w6_p1p2_b63_r{1,2,3}_20261007_143625.json` |
| 探针（B6-3 修订版） | `test_reports/f20_live/wave/w6_p1p2.py` |
| w6 v3 原案快照 | `test_reports/f20_live/wave/w6_p1p2.presnap_b63.py` |
| 主日志（轮转） | `%APPDATA%\cherrystudioDev\logs\app.2026-10-07.{7,8}.log` |
| 核日志 | `~/.local/share/opencode/log/opencode.log`（06:36~06:58Z 窗） |
| CDP 锁 | 已按协议释放（owner=f20_b6_3_rerun） |

> 主线程回填提示：tasks 6.3 勾选状态 / note R6 台账 / F21 并发事实通报 —— 均在主线程边界（本 subagent 未触碰 `.trae/specs/`）。
