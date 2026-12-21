# 组级契约 · 锚点星座 UI 真实管线组（h14/g）

> 组 lead 冻结基线。任何叶不得偏离本契约；偏离须回到 lead（闸门包）再续接。

## 0. 组级目标（一句话）

把已批准冻结样张 `test_reports/f37/hsg/h14/e/sample/index.html` 产品化，接**真实** `anchor-header` 扫描链
（`extract_declared` → `AnchorLeaf` → `StateVectorFolder.from_leaves` → `fold_constellation`/`build_view` → UI），
产出 dev 可试用的产品页 `ui/constellation.html` 与可复跑 producer `ui/real_snapshot.py`。

## 1. 组级产物（共享基线）

`modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json`，schema `hsg-real-snapshot/v1`。
**producer 是唯一写者；UI 只读消费者。**

### 1.1 字段（全部必须存在）

```
schema: "hsg-real-snapshot/v1"
source: "header"
generated_at: ISO-8601
scope: "f37/homura-s-gun"
document_root: 仓库相对路径
producer: "modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py"
counts: {documents, claims, carrier{header,anchor,dual,none}, position_ok,
         claim_type{...}, status{...}, families{state,craft,structural},
         authority{human,gn004,none}, settled{settled,open,unknown,conflict},
         evidence_present}
state: {I,V,C,S}                       # StateVectorFolder.from_leaves(全部 leaves)
state_counts: {I:{...},V:{...},C:{...},S:{...}}   # 每 leaf 组件值归一化计数（去 (k)）
clusters: [{key, scope, claim_type, members, state{I,V,C,S}, critical, critical_reasons}]
root: "sha256:..."
members: [{id, anchor_id, generation, subject{kind,id}, claim_type, family, doc_kind,
           state{I,V,C,S}, status, asserted_status, authority{kind,actor}, evidence[...],
           asserted_at, document_ref, carrier:"header", position_ok:true}]
views: {constellation,task,evidence,time,responsibility}   # ViewGraph.to_dict() 原样
provenance: {...}
```

### 1.2 语义铁律

- `snapshot.state` == `StateVectorFolder().from_leaves(leaves).as_dict()` == `fold_constellation(...).state`
- `member.state` == `StateVectorFolder().from_leaves([leaf]).as_dict()`（单 leaf）
- `clusters` 一律来自 `fold_constellation`（禁止自组/自算 state）
- `views` 一律来自 `views.registry.build_view(kind, leaves, constellation, scope="f37/homura-s-gun", scope_known=scope_known(...), depth=2, budget=64)`
- `content_hash` = **完整文档字节** sha256（`"sha256:"+hex`）；`body_hash` = `extract_declared().body_hash`
- `claim` 传 `{}` 给 AnchorLeaf（对齐 oracle root）；`generation`/`subject`/`asserted_status`/`status`/`evidence`/`authority`/`valid_until`/`provenance` 来自 header claim
- `family`/`doc_kind` **只**来自 `test_reports/f37/hsg/h14/b/classification.json`（只读）
- 绝不产出 `supported`/`valid` 之类"已验证"标签；V=unknown 如实 unknown
- `carrier != header` / position 不 ok / schema != `anchor-header/v1` → **拒绝**，distinct 错误码：`LEGACY_CARRIER` / `HEADER_POSITION_INVALID` / `HEADER_SCHEMA_INVALID`（可选 `HEADER_DUAL_CARRIER` 用 LEGACY_CARRIER 也行），不得跳过/伪装
- **一篇一 claim（lead 2026-11-16 补裁）**：本批产品形态（冻结样张契约）一篇一 claim。`len(declared.claims) != 1` → **整轮拒绝**：0 → `HEADER_NO_CLAIM`；>1 → `HEADER_CLAIM_COUNT`（detail 带 `claims`）。**禁止静默只取 `claims[0]`**；未来多 claim 需另行契约变更，不在本组内扩展。
- `counts.claims` 必须等于 `members` 数且等于全部被接受 claim 数；`members` 覆盖全部 claim（一篇一 claim 下即每篇一条）

## 2. 组基线：冻结 oracle（parent lead 提供）

```
docs=44; carrier header=44; position_ok=44; claims=44
claim_type: closure 30 / evidence 14
status: closed 30 / declared 13 / unverified 1
families: state 36 / craft 5 / structural 3
authority: human 35 / gn004 8 / none 1
evidence_present=44; retired=0; I6 violations=0
state = {"I":"intact","V":"unknown","C":"complete","S":"open(1)"}
per-claim: 30×(intact,unknown,complete,settled); 13×(intact,unknown,complete,open(1));
           1×(unknown,unknown,complete,unknown)
state_counts: I{intact:43,unknown:1}; V{unknown:44}; C{complete:44};
              S{settled:30,open:13,unknown:1,conflict:0}
clusters=2: f37/homura-s-gun::closure members 30, state=whole; evidence members 14;
            both critical=True（closure-unsettled / authority:insufficient）
views node/edge: constellation 46/44, task 47/46, evidence 101/228, time 46/87, responsibility 50/95
root = sha256:2e92805b730f0738fca0747e6f163248ae4c8989181aba7308fdec28a31437a7
```

### 2.1 已确认的语料漂移（lead 只读复算，非迁就）

2026-11-16 21:20 三个文档被并行规范化批次改动（mtime 实证）：
`f37-homura-s-gun.md`(declared→closed, asserted="已闭合")、`popper-sword.md`(asserted="已闭合")、
`f27-agent-cluster-tree.md`(asserted="pending")。

live 实测（2026-11-16 本组开工时）：
- status: closed 32 / declared 11 / unverified 1（oracle 30/13/1）
- state = `{"I":"intact","V":"suspect(1)","C":"complete","S":"open(1)"}`
- state_counts: I{intact:43,unknown:1}; V{unknown:41,suspect:1,valid:2}; C{complete:44};
  S{settled:32,open:11,unknown:1}
- clusters: closure(30) 非 critical；evidence(14) critical=True `["authority:insufficient"]`
- root = `sha256:127a31b65d00302f92fcdc6f156921800c167dc11158a19f3c6054033337a726`
- **其余全部与 oracle 一致**（docs/claims/carrier/position/claim_type/families/authority/evidence_present/views 几何）

处置（lead 裁决）：producer **不得**迁就 live 或 oracle 任一侧。`--selfcheck` = 硬断言 live 结构不变量（必过）
+ 对冻结 oracle 做**逐项 diff 如实报告**（`ORACLE_DRIFT`，写 `oracle_drift` 块，禁止静默）。
`--expect <oracle.json>` 模式可做严格全等断言（供语料恢复后复跑）。

## 3. UI 契约

- 数据源**唯一**：`./data/real_snapshot.json`（fetch `{cache:'no-store'}`）
- 禁止引用：`hsg_snapshot.js`、`h14/e/snapshot.json`、`.anchors`、`build_snapshot.py`、`anchor/v1`
- 状态分组只按 `member.state.S`：`settled→已闭合 / open→未闭合 / unknown|conflict→当前不可判定`
- 卷宗与 tooltip 显示完整 I/V/C/S；V=unknown 必须显式"未验证"；不得出现 supported/valid 假象
- 族筛选来自 `counts.families`；一切计数动态注入（禁止硬编码 44/36/5/3/30/13/1/35/8/1）
- 五视图 tab 用 producer 的真实 `views`；lens 分组只从 ViewGraph 的 nodes/edges 字段派生
- 保留样张视觉/交互：展开折叠、族筛选、状态筛选、roster、卷宗、help、键盘、tooltip、拖拽抑制、窄屏

## 4. 叶划分（写面互斥）

| 叶 | 角色 | 写面 | 依赖 |
|---|---|---|---|
| P | producer | `ui/real_snapshot.py`、`ui/data/real_snapshot.json` | 无（依赖本契约） |
| U | UI 移植 | `ui/constellation.html`、`ui/src/real_model.js`、`ui/src/constellation.js`、`ui/serve.py`、`ui/README.md` | 契约字段（可与 P 并行） |
| T | 测试+文档 | `test_reports/f37/hsg/h14/g/run_g5.py`、`ui/tests/real_model.test.mjs`、`.trae/documents/20261116_模块13_锚点星座真实管线.md` | P+U 完成后收口 |

## 5. 禁止面（全组）

不写 `public/`、`.eureka/`、`.trae/specs/`、根 `current-note.md`；不改 `core/**`、`views/**`、`extractors/**`、`validators/**`；
不跑 1e6 / live / dev 实例 / Electron / Cherry；不装依赖、不建 vite；无可见窗；
一切测试/脚本须代码级时间墙 + finally 清理，单轮 ≤5min。

## 6. 验收（lead 收口）

1. P `--selfcheck` 通过 + 拒绝码红先证成立
2. U 静态审计（无 legacy/唯一数据源/无硬编码计数）+ 产品页可加载
3. T harness 全绿 + node 纯函数测试 + serve 冒烟 + 红先证 ≥8 案
4. F40 adapter 六值状态与 summary 路径
5. lead 独立复算 + 四值结论（PASS/FAIL/BLOCKED/UNDECIDABLE）

## 7. lead 收口结论（2026-11-16）

- 三叶闭合：P `ses_e1b74e597ffe6av0DLgiRFiVfL` / U `ses_e1b748356ffeoJY83Q2dl0adCB` / T `ses_e1b578240ffe6k4Z3E0gF26j1L`（见 `task_ids.json`）。
- lead 独立复算（不采信叶自述）：重扫 44 文档重建 leaves → state/member_state/clusters/views/root/counts 全部与
  `ui/data/real_snapshot.json` 相等；views 46/44、47/46、101/228、46/87、50/95；root `sha256:127a…a726`；
  `no_supported_label=true`；node 侧 `stateGroup` 四分组正确 + `assertRealSnapshot` 拒绝坏 schema。
- F40 adapter：PASS=1 / 其余 0，`adapter_run/01_run_g5.py/result.json`；g5 直跑 3.6s。
- oracle 漂移 10 项 = §2.1 已登记的 3 文档语料事实，未迁就；`unknown/open` 未伪装。
- 四值结论：**PASS（dev 可试用；oracle 全等待语料稳定后 `--expect` 复跑）**。

## 8. follow-up 收口（2026-11-16 / claims 覆盖率如实性）

- 缺陷：`collect_records` 只取 `claims[0]`，多 claim 会静默丢弃（members 一篇一条、check_snapshot 不报）。
- 裁决：本批一篇一 claim；`len(claims)>1` → `HEADER_CLAIM_COUNT` 整轮拒绝（README/契约同步），不做多 claim UI。
- 叶：F1 `ses_e1b422216ffeOzJgbmpkXy2w9L`、F2 `ses_e1b41f775ffeTvhUGyyKYpGD65`、F3 `ses_e1b3f0776ffeCmQRRdr3MIhSNV`。
- lead 独立验证：自造 2-claim 临时文档 → producer exit 2 + `HEADER_CLAIM_COUNT`（detail claims=2, anchor_ids 2 条）；
  代码中 `claims[0]` 仅存在于 `_single_claim` 长度==1 之后（无裸取路径）。
- 复跑：producer `--selfcheck --red` red 9/9 + GREEN；node 40/40；harness overall PASS（红先证 9/9、独立复算 13/13）；
  F40 adapter `adapter_run_followup` = PASS=1 其余 0（5.782s，orphans=[]）。
- 语料未再漂移（44/claims44、state V=suspect(1) S=open(1)、root 127a…a726）；oracle drift 仍为 §2.1 已登记 10 项，未迁就。
- 四值结论：**PASS（如实性缺口已闭合；oracle 全文断言仍待语料稳定后 `--expect`）。**

## 9. 稳定语料 oracle v2（2026-11-16 晚，H-14 44 篇全量规范化后）

> §2 的旧 oracle 作废**仅作为历史对照**（保留原文）；现行 oracle = `test_reports/f37/hsg/h14/g/oracle_frozen.json`（`hsg-oracle/v1`）。

- 语料事实（新）：44 篇 `anchor_validate` 全 PASS（block=0/warn=0）；`claims` 仍一篇 1 条；
  41 篇 asserted_status 改 exact token，3 篇样本跳过。
- live 实测（本组复算）：status closed 32 / declared 11 / unverified 1；
  `state_counts I{intact:43,unknown:1} V{valid:32,suspect:12} C{complete:44} S{settled:32,open:11,unknown:1}`；
  整树 state `{I:intact,V:suspect(1),C:complete,S:open(1)}`；
  clusters closure(30, non-critical, valid/settled) / evidence(14, critical `authority:insufficient`, suspect(1)/open(1))；
  views 46/44、47/46、101/228、46/87、50/95；root `sha256:874ec35b5d2330d410c391aa4cf0f785c001a90da2194447c5c03c4aa2d309a8`。
- **oracle 数据源（双通道）**：
  1. **pinned**：`g/oracle_frozen.json`（schema `hsg-oracle/v1`，字段 `expected.{documents,claims,carrier,position_ok,claim_type,status,families,authority,settled,evidence_present,state,state_counts,clusters,views,root}`）——回归钉死；
  2. **independent audit**：`test_reports/f37/anchor_audit/full44/state44.json` 的 `rows[]`（`file/status/state_vector/document_bytes_sha256/generation`）与 `counts`/`state_counts`/`folder_state`——逐篇交叉核对（独立扫描产物）。
- producer：`--oracle` 默认指向 pinned 文件；`oracle_diff` = pinned 逐字段 + audit 逐行 合并；**目标 `oracle_drift=0`**；
  `--selfcheck` 现强制 `oracle.status=="match"`（drift 即失败），不再允许静默漂移。
- 变更纪律：语料再变化时重新钉 pin（并记录 before/after diff），不得让 drift 静默、不得按 live 改 pin 而不留痕。

### 9.1 lead 独立验收（2026-11-16 晚，稳定语料复跑）

- 叶：O1 `ses_e1b2ac910ffejDyfCYpbDD8qPz`、O2 `ses_e1b2a9514ffeJBsEaKDVjcSEpW`、O3 `ses_e1b20c118ffe2McgEUe1aw42aN`。
- lead 独立复算（不采信叶/harness）：44 篇重扫 → status 32/11/1；state_counts V{valid32,suspect12}、S{settled32,open11,unknown1(+conflict 0)}；
  root `874ec35b…d309a8`；views 46/44、47/46、101/228、46/87、50/95；pin/state44/snapshot 三源逐篇（status/state/doc-hash/generation）一致
  （唯一形式差：state44 省略 0 桶 `conflict`，归一化后等价）。
- 测试：producer `--selfcheck --red` exit 0（oracle match diff0、audit match rows44 diff0、red 9/9）；
  harness overall PASS（selfcheck/独立复算 15/15/red 10/10/static/node 40/40/serve 16/16）；
  F40 adapter `adapter_run_stable` = PASS=1 其余 0（5.248s，orphans=[]，未放宽墙）。
- 四值结论：**PASS（稳定语料 dev 可试用；oracle v2 drift=0）。** 残余：f24 unverified 的 I/S=unknown 语义归 f24；craft 仅分类；语料再变须重钉 pin。

### 9.2 lead 独立验收（入口迁移修复）

- 缺陷：旧 `ui/index.html` 仍渲染 H-10，`serve.py` 仅 `/` 302 → 用户仍看到旧星座。
- 叶：E1 `ses_e19555199ffeDPXKjiyDwBBK6G`、E2 `ses_e19552af8ffeD5v7xLZvUxCJ4n`、E3 `ses_e1953161dffeO8eDqhhJLoa4fp`。
- 修复：index.html 跳转页（meta refresh + `location.replace` + fallback）；serve `/` 与 `H10_PATH` 双 302；页面 `REAL · 真实管线` badge + chip 前缀；README 事实校正。
- lead 独立实测（无跟随重定向）：`/`=302、`H10_PATH`=302（GET/HEAD/query）、产品页=200（含 REAL）、JSON=200 且 3 claim 在库；
  `index.html` 无旧 app/脚本残留；harness red 11/11、node 40/40、独立复算 15/15；
  F40 `adapter_run_entry` PASS=1 其余 0（5.237s，orphans=[]）。
- 事实校正：`h14.task.f27-agent-cluster-tree` family 实为 **state**（非 structural）；structural 3 篇不含 f27。README/证据按数据写，未迁就原文。
- 四值结论：**PASS（入口单点化完成；旧 serve 进程需重启生效，302 不保留 query）。**

### 9.3 lead 独立验收（dev app 入口接入，2026-11-17）

- 缺陷：dev app 的 “锚点星座” 走 Cherry `HsgEntry` → `@eureka/hsg-ui` → `ui/dist/index.js` 旧 React H-10，未接 8779 真实页。
- 叶：R1 `ses_e19053ec0ffeEk2Gp0Ty3pzjxe`、R2 `ses_e18ff1fc4ffe3pg8jN2Gsd8uzE`、R3 `ses_e18f7624cffem9GqYkEn3DNV9X`、R4 `ses_e18f18e26ffe9z5twIb4qm8wCG`、R5 `ses_e18e7e10affeBEjCyrGeBtb21O`、R6 `ses_e18e05a28ffeT3vnUoG7CZHQuw`。
- 改法：仅模块13 `HsgEntry.tsx` 改全屏 iframe overlay（`http://127.0.0.1:8779/`）；dist 重建（sha256 `d6c714e0…bca9`）；不改 Cherry / HsgOverlay（仍导出，历史测试保留）。
- 环境事实：dev-58 由**并行 PERSIST 支线**持有（vite 20952 / electron 7436 / bridge 30180 / kernel 23336=29576）；共享 4096 absent；本组未杀任何进程。R4 的 WMI launcher 备好（`g/dev58_bringup/wmi_bringup.py`），待释放后可直接用。
- 实测（R5 + R6 独立复核 + lead 验收）：`#/agents` trigger → overlay fixed；`iframe[src="http://127.0.0.1:8779/"]` → frame 最终 `constellation.html`，`REAL · 真实管线` 可见、无加载错误；旧五视图 tab/stage=0；关闭/Esc 均恢复 trigger 焦点与 body overflow；F40 adapter PASS（3.12s，orphans=[]）。
- 四值结论：**PASS（app 内已接真实管线；8779 为硬依赖，dist 更新后需 Electron 硬刷新/重启）。** 残余：dev-58 实例归属他路；kernel 拓扑 23336；未覆盖打包态/跨机/离线。
