# B2-P4 STATUS —— 双通道 + 多实例复验（R6-B2 批 · 完整判据轮）

> 2026-10-07 · subagent `ses_eee5ae215ffe0yH82C59PoqElA`（R5/R6 同会话续接）
> 变更档 = `.trae/documents/20261007_模块0_F17R6B2P4双通道与多实例复验.md`（先写后改；本轮**零产品码改动**）
> 状态：**未闭合 —— live 全链被他路资源竞争阻塞（当前不可判定，非产品缺陷）；非 live 项全收 + 档案级 prelim 判据落档**
> **续轮（2026-10-08 00:01 收）**：轮询静机窗口 5 检（23:25~00:01，~36min）**全 rc=3**——他路 dev 树潮汐活跃（21→6→6→11→6）；内存全程 ≥6755（后期 >10G）、候选口段全空 ⇒ 阻塞唯因 = 门禁进程口径（任一 dev 实例在场即锁）。live 维持挂起；证据追加 = gate_blocked_evidence.json §poll_session_20261008。
> 器械：`B2P4_PREP_STATUS.md`（14 件，另一会话预置；本会话执行）

## 1. 做到哪了（七字段精简）

- **首日过门 = 未过（rc=3 ×3，23:07/23:12/23:21）**：竞争 = 他路 `start_dev.py` 多开（4 棵 dev 树：主实例 + out-offset-300/400/20100）；终检 23:24 内存已回 7400MB——唯一余因即 dev 进程数（x21）本身；**候选口段全空（busy_ports=[]）**——阻塞非端口冲突，为「同机 dev 进程 x21」。按器械纪律『宁可推迟不抢机器』**live 全链推迟**（smoke/seq ON/OFF/dual solo+parallel/comfort/recon 8 案/ablation verify 均未跑）。
- **非 live 全收**：红先证复证（13/13 RED + GREEN 全组）；smooth 槽位落位=**保留**（P3 决策）；P1~P3 **五卷宗 frozen 复算入档**（含轮首窗剥离 kept-p95；新增 ZB33AON/ZB34 一致性 0 mismatch ×2）；prelim 判据计算（单调/滞后/平仓/密度）。
- **回归全绿**：combo 13 件 97/6 · thunk 61/3 · browser 3 · typecheck web 0 / node 0 · （lint 沿用 P3 终扫 0——本轮零产品码改动）。
- **触停止条件：无**（竞争阻塞非设计边界；按纪律登记推迟）。

## 2. 逐条判定表（checklist §十 机器项）

| §十 | 条目 | 判定 | 数字 / 证据 |
|---|---|---|---|
| ① | 主判据（v3 五条：节奏 p95≤16.7/平仓有界/UI 健康/总时延/源静默） | **红（未达；档案级）** | 冻结复算（轮首窗剥离 kept-p95）：ZB30 median 279.82 / ZB32 r4 206.43 / ZB33AON median 344.26 / ZB34 median 333.09 / ZB31OFF r4 359.9（全 FAIL_RHYTHM；达标线 16.7 远未及）。live 长轮（--mode long + 护栏校准）因门禁推迟，可细化分布但量级已由 22 份真实 dump 坐实。**完整判据 live 待补测** |
| ② | 显示道性质（≤1 更新/帧/块；不回退） | **Prelim 绿（live 补证）** | lane coalesced 77~84%（ZB33/34 live 实测）+ maxDeliveryMs 0.2~0.5ms + **judge_monotonic PASS（22 dumps 负字符差 = 0）**；≤1/帧为 lane 帧合并设计（P1 单测 L1/L2 锁定） |
| ③ | 结构重同步（帧预算/局部替换/平仓/等价） | **Prelim 绿（live 补证）** | 等价护栏 200 种子 + 突变红（P2 入库）；fasttail syncs 5~12/轮（结构同步活跃）；**lane jumps = 0**（三 run）≤1/活跃轮；live structure 案待补 |
| ④ | React 共治（无回退/闪烁；收敛一致） | **Prelim 绿（live 补证）** | P1 Markdown×lane 集成 M1~M7 全绿 + 单调 PASS；live complete/generation 案待补 |
| ⑤ | 对账 7 条逐条用例 | **1/7 Prelim 绿；6/7 当前不可判定（live 门禁）** | #7 滞后界：lag p95 max ≤252.5ms（界 1500）**PASS**；#1 完成/#2 结构/#3 断线/#4 reload/#5 代际/#6 持久化 = live 探针 8 案待跑（p4_recon_probe） |
| ⑥ | 多实例（2 实例并行洪峰；互扰/降级） | **当前不可判定（live 门禁）** | 器械就绪（p4_dual；端口双槽无重叠实测）；他路机器上已有 4 实例在跑——P4 双实例须待静机 |
| ⑦ | 自然舒适（输入/滚动/longtask 对照） | **当前不可判定（live 门禁）** | 器械就绪（p4_comfort）；基线（--base-json）待 live |
| ⑧ | 不反压（源密度 ON vs OFF ±15%） | **当前不可判定（预对比不可用——内容混叠）** | prelim 尝试：rate_on 0.135 vs rate_off 0.2 —**不可采信**（轮内容/时长差异混叠；专用同提示词 ON/OFF 对照轮待 live）；lane budgetExceeded/degraded = 0/0（无显示侧背压迹象） |
| ⑨ | 退役消融（F2/A/smooth；lane off 红证） | **矩阵+槽位落位完成；verify 待 live** | smooth 槽位=保留（矩阵已更，combo 标 NA）；P3 档案对照（A on ZB33AON vs A off ZB34：合并率 77%/84%、jumps 0/0、longtask band 同带）已档；`lane_off` 红证（ZB31OFF p95 359.9 vs ON 116~294）档案在案；live verify 待补 |
| ⑩ | 全量回归 + 红先证/器械自检 | **绿** | combo 97/6 · thunk 61/3 · browser 3 · tc web 0/node 0 · lint 0（P3 终扫，零改动沿用）；redfirst 复证 **13/13 RED + GREEN 全组**；p4_selfcheck selftest 过 |
| ⑪ | 人类体感终验 | **非机器项（人类场）** | 不在本会话范围（F16 场） |

## 3. 证据索引

| 件 | 位置 |
|---|---|
| 门禁阻塞证据（三连检 + 四树父链归属） | `gate_blocked_evidence.json` |
| 档案复算（五卷宗 full analyze） | `runs_prelim/analyze_*.txt`（ZB30/31OFF/32/33AON/34） |
| Prelim 判据计算 | `prelim_metrics.py`（输出：单调 PASS / 滞后 PASS / 密度不可采信） |
| 器械健康复证 | `p4_redfirst.py red/green` 输出（13/13 + GREEN 全组） |
| smooth 槽位落位 | `patch_smooth_slot.py` + `p4_abl_matrix.json`（updated） |
| 回归日志 | `log_b2p4_{combo,thunk,browser,tc_web,tc_node}` |
| 探针脚本（本会话新增，p4 域） | `probe_trees.py` / `probe_chain.py` / `prelim_metrics.py` / `patch_smooth_slot.py` / `gate_blocked_evidence.json` |
| 运行台账 | `P4_RUNS_STATUS.md`（append 3 条） |

## 4. 红先证 / 器械自检记录

- **红先证复证**：RED 13/13（R1~R13 反事实全数如预期失败——判据有鉴别力）；GREEN 10 组（含 G1 ART 三型：frozen FAIL 1522 / stripped PASS 10 / class=ARTIFACT；G4 剥离等价 filter≡manual 逐元素）。
- **器械自检**：观测发生性库（reload/DOM/注入/进程四类）selftest 过；p4_analyze 死轮判定在真实数据再证（ZB31OFF valid=1/5、ZB33AON valid=3/6、ZB34 valid=6/6）。
- **本会话零产品码改动**：无需新红先证（未新增产品判据）；prelim 判别（单调/密度）均标注证据强度与不可采信项。

## 5. 未闭合 / 待定（live 待跑清单——静机窗口一次跑完）

| # | 项 | 器械/命令 | 预计 |
|---|---|---|---|
| 1 | 首日 smoke 过门 + 轻量冒烟 | `p4_smoke.py --check-only` → `p4_smoke.py --slot 0 --tag P4SMK --rounds 2` | 门禁 rc=0 后 |
| 2 | 主判据长轮 ON | `p4_seq.py --tag P4A1 --slot 0 --arm A --mode long --rounds 4`（含 recon complete/structure/lag/lane + 建议 `--comfort`） | ~20min |
| 3 | 主判据长轮 OFF（≥3 有效轮累积） | `p4_seq.py --tag P4O1 --slot 0 --arm A --mode long --off --min-valid 3` | ~25min |
| 4 | 双实例（solo 基线 → parallel） | `p4_dual.py --tagbase P4D --mode solo --rounds 4` → `--mode parallel --rounds 4` | ~35min |
| 5 | 自然舒适（若未随 seq） | `p4_comfort.py --runtime-file runs/<T>/runtime_ports.json --dur 25` | ~5min |
| 6 | 对账 8 案（disconnect/generation/reload/persist 需专项） | `p4_recon_probe.py`（seq 内联或独立） | ~15min |
| 7 | 消融矩阵 verify（default/lane_off/rollback_a/f2/both/retire_off_explicit + ZB*AON 对照） | `p4_ablation.py verify --combo <x> --run-dir runs/<T> --baseline runs/<T2>` | 复用 run 目录 |
| 8 | 长轮护栏产出率校准（若首跑空轮率高） | `--mode prose` 或守卫文案（登记改动） | 视情 |

- **空轮现象维持**（档案：OFF 臂 valid=1/5、ON 臂 3~6/6）——累积参数已内置；校准留 live 首跑。
- smooth 保留槽位 = 无退役臂（矩阵标 NA；理由 P3 卷宗）。
- node tc 外部红已愈（P3 末复 0；本轮 0 复证）。

## 6. 接续入口

- **下一步 = 静机窗口跑完 §5 全清单**（预计 100~120 分钟；命令序见 `B2P4_PREP_STATUS.md` §7 + 本档 §5）；随后 P5 收口（note 三段 + 变更档结果章 + GN-004 送审准备）。
- **门禁判据不变**：`p4_smoke.py --check-only` rc=0（无他路 dev 树/orchestrator + 候选口空 + 内存 ≥6144MB）。
- 回退点 = 本档完成点；零产品码改动。
