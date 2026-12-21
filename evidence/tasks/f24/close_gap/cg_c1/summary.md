# CG-C1 离线快批 · 逐案裁决与证据总表

> 执行：f24 包圆攻坚批 CG-C1 离线快批执行者（opencode 子会话）
> 时间：2026-10-19 01:12–01:55（+08:00）
> 环境：dev-11（vite 5184 / CDP 9344 / API 23344；共享核 4096 = healthy attach；共享桥 8770 = healthy attach；U1/账本 = dev-11 实例 files）
> 纪律声明：单案 ≤300s（内建 deadline）；无窗；未重启/杀共享核桥与 dev；未按名清场；未调 question；未拉起 GN-004（审查）；f13 原件 / 产品 / 配置 / public/** / tests/** 零修改。写入面仅 `cg_c1/**`（产品路径副作用另行登记）。

## 一、逐案结论

| 案号 | 状态 | 类 | 关键证据 | 备注 |
|---|---|---|---|---|
| **B02-V04 三型上交** | **通过**（含探针修正记账） | a（1 处探针假阳性修正后绿） | `B02-V04/run1_contract.json` / `run2_anchor.json` / `run1_GN-004.json` / `verdict.json` / `presentation.json` / `redfirst.json` | contract=deny / anchor=allow / GN-004=deny；ring 呈现 + 红先证 5 支全红 |
| **B02-V14 放行面** | **通过**（9/9 判据） | — | `B02-V14/r1.json` / `redfirst.json`（pre+post 4/4 红） | 核日志 allow + part completed + 落子会话域 + 零污染 + 零挂起 + 自述 |
| **B03-D08 二次召回/反查** | **通过**（8/8 判据） | — | `B03-D08/r1.json`（内嵌红先证 3 支全红） | 现造治理 child 命中等值 + 外层零交集 + 键集 12 键 + 幂等 + 账实一致 + submissions 反查 |
| **B02-V05 拒绝面** | **通过**（5/5 载荷 + 零副作用） | — | `B02-V05/run1.json` / `redfirst.json`（pre+post 6/6 红） | A/B/C/D2/E 全拒（错误语义明确）；非法账本行 0；零半执行副作用 |
| **B02-V06 Homura 写盘** | **通过（f13 recalc 口径）** + 1 观察项 | 观察项 1 | `B02-V06/run1.json` / `recalc.json` / `redfirst.json`（pre+post 4/4 红） | 两锚点三段结构 ✓；custom-ref U1=0=设计内；B2 链 S2:步1 重复 U1 行（观察项，见 §四） |

**未执行项**：台账 §六 CG-C1 另含 **B01-G08（m3 六族）** 与 **B04-F12（backlog 读侧）**——不在本批候选清单（任务所给 5 条已全部执行）；建议主线程另行派发。B02-V04 的 GN-004 allow/dispatch 分支**未覆盖**（避让「不调 GN-004」约束，已登记为部分覆盖）；B02-V06 原件 OB-7 两轮重试**未执行**（本批单轮制，超时即止）。

## 二、逐案判据明细

### B02-V04（三型直投）
- **contract → deny**：信封结构 pass；链 `accepted→question_asked→human_rejected`（3 段合法）；U1 awaiting 行 1；final=rejected；**D4**：target=`public/schema/f24_c1_v04_c_*.schema.json`（域内，受理通过）；**deny 收口，零 public 写入**。
- **anchor → allow**：信封 pass；链六段 `…human_approved→dispatch_started→execution_started→execution_succeeded`；子会话 agent=**Homura**（agent_match=true）；锚点文件 `.anchors/F24_CG_C1_V04-a-3669199.json`（三段交接结构 工程过程/交接状态/最终结果 全检）；U1 行 2（裁决 + 状态_标注）。
- **GN-004 → deny**：信封 pass；链三段；final=rejected。
- **呈现/受理态**：dev-11 blackbox ring 窗口内 `u6_signal.v2.published` ×3（三型各 1，seq 987/988/1246）+ `rendererProbe.u6Card` present、pendingCount 基线恒 1（无残留新卡）。DOM 卡在当前 `#/` 路由不挂载（recon 实测；ring 为机器捕获证据源）。
- **红先证（5 支）**：缺 why / 非法枚举 → 反事实 assert 通过（AssertionError ✓）；合法信封正证判据非恒假；pending 短链 → 反事实 machine.pass / allow 六段（AssertionError ✓）。
- **探针修正记账（a 类）**：run1 anchor 轮 c3 判失败 = 探针侧假阳性——轮询谓词 `startswith("execution_")` 不匹配中间态 `executing`，150s 超时差 **1.4s** 未及终态登记（账本 execution_succeeded 01:29:10.29）。已修正（账本终态兜底 + 判定源对齐），run2 重跑**通过**。非产品缺陷。

### B02-V14（d8 放行复验）
- 9/9：核日志 `evaluated permission=todowrite` **allow**（等值）｜子会话 part todowrite **completed**｜todos 落 child 域（含 marker）｜marker 仅存 child 域｜主会话零污染｜pending 零 todowrite 挂起｜自述「todowrite 放行」｜回合完成未悬挂｜二值判定 pass。
- 红先证：pre——新 marker 不在 todo 表 / 不在核 part 表（反事实断言『存在』均 AssertionError）；post——measured 反事实『deny』、parent 反事实『被污染』（均 AssertionError）。

### B03-D08（治理 child 反查/二次召回）
- ①命中正确子会话：查询 child=`ses_eafe6a884ffeJn90ygnrqBh7EZ` → `ok=true` 且 `dispatch.child_session_id` **等值**；②外层零交集：命中集 ∩ {父会话, case29 历史链, case29 父} = ∅；③键集 12 键 ⊇ {ok,status}；④账实一致：账本 6 行 + U1 6 行；⑤二次查询**幂等等值**；⑥`/session/:sid/submissions` 反查命中本笔（父会话名下 6 笔含本批全部 + V02 存量）。
- 负侧：d8 task 路径 child → `ok=false, status=unknown`（F6-γ 在召回面的复证）；历史 case27/case29 治理 child 因桥重启 store 重置 → unknown（背景记录，不作判据）。
- 红先证（内嵌，先红后绿）：父会话反事实『命中』/『进入命中集』/『两次不等』均 AssertionError ✓。

### B02-V05（Madoka 失败分支）
- 五载荷全拒且语义明确：A 缺 why（"why is a required property"）/ B 枚举 gn004（"not one of [...]"）/ C anchor 物理路径（"必须填写逻辑 checkpoint_ref"）/ D2 幂等冲突（"同一 submission_id 的内容摘要不一致"）/ E 匿名（HTTP 400 "拒绝匿名请示投递"）。
- 非法载荷**不进状态机**（非法账本行 = 0；validate 前置拒绝语义复证）；副作用集合/指纹差分：零新治理子会话、.anchors/sandbox_public 零变化、U1 增量 4（= D1 基线链允许值）；D1 基线 deny 收口，无悬空；兜底清理 0 笔。
- 红先证：pre——合法受理响应反事实『被拒』、fresh sub 反事实『有账本行』；post——A 反事实『未被拒』、非法行反事实『非空』（均 AssertionError）。

### B02-V06（Homura 连续两轮）
- c1：两锚点 `.anchors/F13_B4_case22-9904787-1.json` / `-2.json` 存在，三段交接结构全检 ✓（status=当前不可判定，符合 S2 语义）。
- c2R（f13 recalc 口径）：custom-ref U1 行 = 0（**显式上报链设计内不落 U1**——治理可见性由 subagent-start/finish + 锚点文件承载；与 f13 2026-09-23 recalc_summary 口径一致）；B2 链窗口行存在。
- c3R：Homura 子会话 3 = 显式链 2（-1/-2，会话 prompt 逐一取证）+ B2 边界链 1（S2:步2）；**无同 ref 双拉起**；无同 ref 双锚点写入（S2_步1/步2 文件 mtime 未因 V06 重写）。
- 红先证：pre——新 ref 锚点文件反事实『存在』、U1 行反事实『有』；post——f1 反事实『不存在』、custom-ref U1 反事实『≥1』（均 AssertionError）。

## 三、副作用登记（不静默）

- **上交终态**（本批 6 笔全终态，零悬空）：`f24c1-v04-dc-5603926`=rejected、`f24c1-v04-dg-1324659`=rejected、`f24c1-v05-d-6927918`=rejected、`f24c1-v04-da-6535524` / `f24c1-v04-da-3669199` / `f24c1-b3d08-a-3835538`=execution_succeeded（Homura）。
- **存量 pending（非本批）**：V02 副产物 `f13b4-c18-ask-1182076` 仍 `awaiting_human`（保留为证据，未触；不 approve——批准会写 public）。
- **新锚点文件（产品路径）**：`.anchors/F24_CG_C1_V04-a-6535524.json`、`F24_CG_C1_V04-a-3669199.json`、`F24_CG_C1_B03-D08-3835538.json`、`F13_B4_case22-9904787-1.json`、`F13_B4_case22-9904787-2.json`、`S2_步2.json`（d8 轮 checkpoint，01:37:38）。**public/** 零写入。**
- **治理子会话**：Homura ×8（V04×2 / D08×1 / d8 checkpoint×2 / V06×3）；eureka task 子代理 ×1（d8）。均产品路径产生。
- **账本/U1 增量**：dev-11 `submission_events.jsonl` 29 行、`events.jsonl` 56 行（含本批全部留痕；逐笔见各 run JSON 的链与 U1 明细）。
- **信号**：每笔 awaiting 受理触发 question_card 信号（U1 行 + ring 事件）；批量窗口内 u6 事件 ≥6。

## 四、观察项（上游复核建议，未判产品红）

- **OB-CG1-1：B2 链重复 U1 行（S2:步1）**——d8 轮（01:35:06 / 01:35:21）与 V06 轮（01:47:24 / 01:47:53）**两回合均出现**同 step 重复「检测到 checkpoint 边界信号」U1 行；**未伴随**同 ref 双 Homura 拉起（P2-1 吸收纪律生效）或双锚点写入。分析：`emit_checkpoint_signal` 在 in-flight 吸收**之前**落 U1，回合尾部重复 `text.ended` 产生重复检测行。建议：与 f13 recalc「每步恰 1 行」口径对照复核（是否既有已知形态，或需登记为 U1 去重增强点）。
- 证据：`B02-V06/recalc.json`（observations）、`_v06_b2_rows_probe.py` 输出（两回合四行时间戳）。

## 五、复算命令

```powershell
# 案卷重算（红先证 + 复算）
python test_reports\f24\close_gap\cg_c1\cg1_v04_redfirst.py        # 5 支反事实
python test_reports\f24\close_gap\cg_c1\cg1_b02_v14_redfirst.py    # pre/post 4 支
python test_reports\f24\close_gap\cg_c1\cg1_b02_v05_redfirst.py    # pre/post 6 支
python test_reports\f24\close_gap\cg_c1\cg1_b02_v06_redfirst.py    # pre/post 4 支
python test_reports\f24\close_gap\cg_c1\cg1_b02_v06_recalc.py      # f13 recalc 口径复算
python test_reports\f24\close_gap\cg_c1\cg1_v04_ring_recheck.py    # ring 呈现复核
python test_reports\f24\close_gap\cg_c1\_c1_closeout_probe.py      # 终态/副作用核验
```

## 六、产物路径

- 适配器/器械：`cg_c1/_c1_adapter.py`（dev-11 补丁：CDP 9344/5184、U1/账本实例重定向、会话钉定 `ses_eb564517bffec2v01jFfXtA1Ev`、prompt 超时上限）、`_c1_helpers.py`、`_c1_recon.py`、`_c1_dom_route_probe.py`、`_c1_v14_sidefx_probe.py`、`_c1_closeout_probe.py`、`_v06_b2_rows_probe.py`。
- 案脚本：`cg1_v04_threetype.py` / `cg1_v04_redfirst.py` / `cg1_v04_ring_recheck.py`、`cg1_b02_v14_d8.py` / `cg1_b02_v14_redfirst.py`、`cg1_b03_case30.py`、`cg1_b02_v05_reject.py` / `cg1_b02_v05_redfirst.py`、`cg1_b02_v06_homura.py` / `cg1_b02_v06_redfirst.py` / `cg1_b02_v06_recalc.py`。
- 证据：`cg_c1/B02-V04/**`、`B02-V14/**`、`B03-D08/**`、`B02-V05/**`、`B02-V06/**`（run JSON + console 原始日志 + 红先证/复算/自检）。
- 批次级：本 `summary.md`、`_recon_output.txt`、`_dom_route_probe.txt`、`_closeout_probe.txt`。

> 注：`console_*.txt` 经 GBK 控制台 Tee，中文可能乱码；**权威证据以 UTF-8 JSON 为准**（各 run/recalc/presentation/redfirst 均有完整字段）。f13 原件（`test_reports/f13_*.py`）未修改，本批全部为运行期包装/复制适配。
