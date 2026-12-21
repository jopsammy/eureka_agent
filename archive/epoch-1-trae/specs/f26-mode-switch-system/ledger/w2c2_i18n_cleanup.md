# W2-C2 · f26-Q5a 可感知品牌残留处置 + H2 旧名统一（静态执行）

> **角色**：W2-C2（cherry i18n/可感知品牌清理叶）。**只改可感知面**；未跑 live、未起 dev、未改 `public/` / `current-note` / 用户 `DECISION_SHEET` / `CodeToolsService.ts run()` / claudecode。
> **授权依据**：`.trae/specs/s5-finalization/cherry-write-surface.md` §4.2.1 **C 组**（f26：i18n 仅 `eureka.*` 命名空间）；**V4-1** 人类裁决（全局统一 `X4-kongming-spec-forge`）；`f25/ledger/patches/h2_i18n_canonical.patch.md`；`f26/ledger/w2c_brand_inventory.md`；`volume_03_alignment.md §二 f26-Q5a`。
> **时间**：2026-11-08。**四锚已读**：spec.md / topology.md / tasks.md / checklist.md + note.md（本叶进入前逐份核对）。

---

## 〇、首屏结论

| 项 | 结论 |
|---|---|
| 10 个可感知残留 | **10/10 逐条核验并登记**；**0/10 可改** —— 全部落在 §4.2.1 C 组 `eureka.*` 之外，**无写权**，不越界；已出 token 申请（§三） |
| H2 旧名 | **已改 3 语**（`eureka.f25.planEntry.inject`）→ `X4-kongming-spec-forge`；**残留 0**（cherry 可感知面） |
| provider 真名 | `CherryAI` / `CherryIN` **保留**（f30 U15-H1⑥） |
| 内部面 | 路径/DB/日志/注释**未改**（best-effort 登记，见 §四） |
| 产品逻辑 | **零改动**（仅 i18n 字符串值） |
| live | **未跑** |

---

## 一、H2 已执行（授权内）

**key**：`eureka.f25.planEntry.inject`（三语，属 `eureka.*` 命名空间 → §4.2.1 C 组 f26 写权）

| 文件 | 行 | BEFORE（片段） | AFTER（片段） | 改后 SHA-256 |
|---|---|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json` | 1994 | `加载 kongming-spec-forge 进入规划态` | `加载 X4-kongming-spec-forge 进入规划态` | `6232208de10003e76f8a9e44a7c55a870d66784b5895cee3634bdb9306e29ee8` |
| `…/en-us.json` | 1994 | `load kongming-spec-forge to enter the planning state` | `load X4-kongming-spec-forge to enter the planning state` | `175bd79d4d807ca74837e494fb092e74c1359d5b7eed3c0502e02c70b08f6328` |
| `…/zh-tw.json` | 1994 | `載入 kongming-spec-forge 進入規劃態` | `載入 X4-kongming-spec-forge 進入規劃態` | `b8597f830c6ed00b9855304879c59b545f7b1337dddacf2ce91cc92368c926ce` |

**改前 SHA-256**：zh-cn `86e77588e0d4196d6f133a7493a636d6696de7b62a410ff37636fdb28a6fa638` / en-us `f26baeff63636ba4b8de141215ea1ea5866b1f5140e9ef3aaf592c60f8bf6e4d` / zh-tw `077d62a92e819ccd65388e4759b7caef2790d022492880d9abf7145ac16e6973`。

**校验（机判）**：

```
OK zh-cn.json sha256=6232208de10003e76f8a9e44a7c55a870d66784b5895cee3634bdb9306e29ee8 bytes=232187
OK en-us.json sha256=175bd79d4d807ca74837e494fb092e74c1359d5b7eed3c0502e02c70b08f6328 bytes=242342
OK zh-tw.json sha256=b8597f830c6ed00b9855304879c59b545f7b1337dddacf2ce91cc92368c926ce bytes=234640
```

- 三语 `json.load` 成功；`inject` 均含 `X4-kongming-spec-forge`；`(?<!X4-)kongming-spec-forge` 命中 **0**。
- 文件仅 +3 字节（`X4-`）/ 文件（值内替换），key/结构/排序未动 → `content_oid` 语义不变（无需重跑 `scripts/sort.ts`；值变更不影响 canonical key 顺序）。
- `provider.cherryin` 值仍为 `CherryIN`（未误伤）。

---

## 二、10 个可感知残留 · 逐条核验与处置

> 判据：**是否落在 §4.2.1 C 组 `eureka.*` 命名空间 / 列名文件**。**全部否 → 不越界，登记 + 申请 token。**
> 当前值由 `json.load` 按 **key** 取值（不按行号硬定位，避免漂移）。

| # | 类 | 文件:行 | 键 | 当前值（BEFORE） | 建议 AFTER | 授权判定 | 处置 |
|---:|---|---|---|---|---|---|---|
| 1a | i18n | `locales/zh-cn.json:275` | `agent.cherryClaw.warning.bypassPermissions` | `CherryClaw Agent 默认以全自动模式运行。所有工具执行时不会请求批准。` | `该 Agent 默认以全自动模式运行。所有工具执行时不会请求批准。` | **授权外**（非 `eureka.*`） | 登记 + token |
| 1b | i18n | `locales/en-us.json:275` | 同上 | `CherryClaw agents run with Full Auto Mode by default. All tools execute without asking for approval.` | `This agent runs with Full Auto Mode by default. All tools execute without asking for approval.` | **授权外** | 登记 + token |
| 1c | i18n | `locales/zh-tw.json:275` | 同上 | `CherryClaw Agent 預設以全自動模式執行。所有工具執行時不會請求批准。` | `該 Agent 預設以全自動模式執行。所有工具執行時不會請求批准。` | **授权外** | 登记 + token |
| 2a | i18n | `locales/zh-cn.json`（`ovms.description`） | `ovms.description` | 含 `%USERPROFILE%\.cherrystudio\ovms` | 与 `install-ovms.js` 真实路径同步（如 `.eurekaagent\ovms`）或中性化为「由安装脚本创建」 | **授权外 + 功能决策**（路径迁移） | 登记 + token（f29/f30） |
| 2b | i18n | `locales/en-us.json` | 同上 | 同上 | 同上 | 同上 | 登记 + token |
| 2c | i18n | `locales/zh-tw.json` | 同上 | 同上 | 同上 | 同上 | 登记 + token |
| 3a | i18n | `locales/zh-cn.json`（`…css.cherrycss`） | `settings.display.custom.css.cherrycss` | `从 cherrycss.com 获取` | `从社区获取`（或标注为外部站点） | **授权外** | 登记 + token |
| 3b | i18n | `locales/en-us.json` | 同上 | `Get from cherrycss.com` | `Get from the community` | **授权外** | 登记 + token |
| 3c | i18n | `locales/zh-tw.json` | 同上 | `從 cherrycss.com 取得` | `從社群取得` | **授权外** | 登记 + token |
| 4 | renderer 标签 | `src/renderer/src/pages/code/index.ts:39` | `CLI_TOOLS[].label`（`value: codeTools.openCode`） | `{ value: codeTools.openCode, label: 'OpenCode' }` | `label: '内建代码工具'`（value 不变） | **授权外**（该文件不在 §4.2.1 任何组） | 登记 + token |

**计数**：i18n 3 类 × 3 语 = 9；renderer 1 = **10 实例 / 4 类**。全部**未改**（越界禁止）。

**未改证据（机判）**：

- `pages/code/index.ts` SHA-256 前后一致 = `9d6f62dad684969f7923a10d9a4d9464a087bb3140f2e0fdc66b2ad02e54a766`。
- 三语 `agent.cherryClaw.warning.bypassPermissions` / `ovms.description`（含 `.cherrystudio`）/ `settings.display.custom.css.cherrycss` 值均与清点基线一致（未触碰）。

---

## 三、Token 申请（授权外，待集成叶/人类）

| 申请项 | 目标键/文件 | 需要谁 | 理由 |
|---|---|---|---|
| T1 | 三语 `agent.cherryClaw.warning.bypassPermissions` | §4.2.1 C 组扩写 / 集成叶 | 非 `eureka.*`；f30 F 组已闭合且「残余文案转 f26 W2」但写面未随转 → 需明确扩写 |
| T2 | 三语 `ovms.description`（路径） | f29（运行时 config）+ f30 + 集成叶 | 纯文案改会与 `install-ovms.js` 真实路径不一致 → 需功能决策（改路径或中性化） |
| T3 | 三语 `settings.display.custom.css.cherrycss` | §4.2.1 C 组扩写 / 集成叶 | 非 `eureka.*` |
| T4 | `src/renderer/src/pages/code/index.ts:39` 标签 | 人类单次授权（该文件未列名） | 用户可见下拉标签；`value` 保持不变 |

> **不越界声明**：以上 4 项**本叶未改**。未以「同类文件/同目录/只改一行」外推。

---

## 四、保留项（不计残留）

| 文件:行 | 值 | 判读 |
|---|---|---|
| `src/renderer/src/config/providers.ts:72/84` | `name: 'CherryAI'` / `'CherryIN'` | 真实外部 provider 名 → 保留（f30 U15-H1⑥） |
| `src/renderer/src/pages/settings/ProviderSettings/AddProviderPopup.tsx:262` | `{ label: 'CherryIN', value: 'cherryin-type' }` | 真实 provider 名 → 保留 |
| 三语 `provider.cherryin` | `CherryIN` | provider 展示名 → 保留 |
| 代码面（`@cherrystudio/*`、目录、DB、日志、注释） | 311 文件/1343 处账面 | **预期内旧结构**；本轮不改（Q5a best-effort） |

---

## 五、H2 残留检查（全局）

`kongming-spec-forge`（裸名）扫描（cherry `src` + `modules` + `.opencode` + `.eureka` + `public`，排除二进制/产物）：

- **cherry 可感知面：0 残留**（3 处均已在本次改为 `X4-kongming-spec-forge`）。
- `modules/**/data/*.jsonl`：历史证据/账本（运行时 append-only 记录），**非可感知文案，不回写**。
- `.eureka/HISTORY.md` / `.eureka/documents/**`：**历史留痕（append-only）**，按纪律不改。
- `.opencode/skills/X4-kongming-spec-forge/**` / `.eureka/skills/X4-kongming-spec-forge/**`：目标目录已是 canonical 名（本叶只核验、不写）。

---

## 六、三段交接 / wall

- **(1) 工程过程**：读四锚 + 授权面 + 清点/补丁 → 逐条核验 10 残留（JSON key 取值）→ 记录基线哈希 → 应用 H2 三语 → JSON/值/残留机判 → 写本 ledger + 变更档 + 更新 f26 ledger。
- **(2) 交接状态**：H2 = **已完成（授权内）**；10 残留 = **全部登记、0 修改（授权外，待 token）**；token 申请 T1–T4 已出。**可感知残留未清零** → 仍阻塞 f26 签收，直至 token 到位并清理。
- **(3) 最终结果**：本文件 + 三语 H2 改动 + 变更档 `.trae/documents/20261108_模块0_f26W2C2品牌i18n清理.md`。**未跑 live、未写 public/current-note/DECISION_SHEET、未改 CodeToolsService.run()/claudecode、未 git 提交。**
- **wall / 资源**：纯静态读改 + 文档写入；无测试执行（不触发 §4.13/§4.16 测试墙）；未起 dev、未占端口、未触共享核/桥/人类 Cherry。累计 ≈ 20min（未仪器化，登记为文档/静态作业，不作产品判据）。
