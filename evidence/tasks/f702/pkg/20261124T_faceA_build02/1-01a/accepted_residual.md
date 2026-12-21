# 1-01a · 逐字节可复现 = accepted residual（登记在案，发行期 4-02 再论）

> 叶 F702 面-A · run=`20261124T_faceA_build02` · 2026-11-24
> 依据：人类 2026-11-24 裁「逐字节可复现降级为 accepted residual（登记在案，发行期 4-02 再论）」。
> 纪律：本文件是**残差登记**，不宣称闭合；「accepted residual」= 原值保留、不宣称技术全绿。

---

## 一、残差定义

- **被降级项**：1-01a 的「**逐字节可复现**」（旧判据：`out/` bundle 两次构建 sha256 diff = ∅）。
- **现状**：两次构建**并非逐字节一致**（bundle 存在内容哈希 churn 级联 + asar/exe 元数据差异）。
- **处置**：登记为 **accepted residual**；不作为当前阻塞，**发行期（4-02 签名/干净机/发行）再论**（届时可引入确定性构建选项或接受残差）。

## 二、残差差异摘要（build01 基线 vs build02 重建，raw/逐字节口径）

| 单元 | identical | differ | missing | extra |
|---|---|---|---|---|
| `out_bundle`（3001↔3001） | 2939 | **5** | **57** | **57** |
| `dist_win_unpacked`（267↔267） | 265 | **2** | 0 | 0 |

合计逐字节差异面 = out 的 5 differ + 57 missing + 57 extra + dist 的 2 differ。

### 2.1 `out_bundle` differ（5，同路径内容变）
| 路径 | 基线 sha256 | 重建 sha256 | 重建字节 |
|---|---|---|---|
| `main/index.js` | `2fb3f3591673b25d70c31b1ebcc99a7e5944279641693b5092ff75cdcac9cec9` | `79d7690c2ffeb9ea06d67e2990eda6575f30ce5c4f2b08dee0b23f59f4535e72` | 26,666,162（+446B） |
| `renderer/index.html` | `d03876ec6dbf7551603aa2fa15894a69751fb0b0190969bceeafbb21bbd5f2ef` | `6dd6d6344192d4626f8b92b9ef5068f2f1ec6325ad40cf6d105199ba4b64aaa3` | 17,755 |
| `renderer/miniWindow.html` | `0b9c286ac0c6c52e7307e3fad3cdd481b9f57997d9e43a830739e8f1cdab2f59` | `a105f17fb419b2d1899c3cd1c130c7edf10d82cf4d504d6b5a0e4a3323e862a5` | 11,716 |
| `renderer/selectionAction.html` | `f6f27fb5ae796cdac293256525d8592fd871f9d0f596b69eff10c2514f434ba0` | `6ddc485f08e3858abda14670ea06a5bb65668a05305189982c7416a423002a4f` | 12,273 |
| `renderer/selectionToolbar.html` | `8281438e121fcfed24729bbdcab4fde212a64015b2020f2e67c78fd1939826a4` | `0594493509f9763e13b87c91f5b01833f506931e906da039b6ede4bb65f57252` | 12,170 |

### 2.2 `out_bundle` missing=57 / extra=57（全部 `renderer/assets/`；56 `.js` + 1 `.png`）
- **56 个 `.js`**：同基名、仅 `-<hash>` 后缀漂移（示例）：
  `AgentMessageDataSource-lN_h0eIE.js → AgentMessageDataSource-DgrAXd4v.js`；`SettingsPage-BHSSiAeE.js → SettingsPage-<新hash>.js`；`react-DmGWYZfu.js → react-<新hash>.js` 等（共 56 对）。
- **1 个 `.png`**：`gpt_dark--2_yMGcs.png → openai--2_yMGcs.png`（**内容哈希段相同、基名不同**；内容推定一致，基名漂移——即 `judge_revise.md §四` 的残留 1 对，另需人类裁定是否豁免）。

### 2.3 `dist_win_unpacked` differ（2）
| 路径 | 基线 sha256 | 重建 sha256 |
|---|---|---|
| `Eureka Agent.exe` | `d6b7a237aa5523b8b3b3775a209340e383e66c342a12dfcb07ebef381e189d54` | `98cc839641f047edfea0777108a8c4c6998af494b8098713fd0ad2df92a3ab41` |
| `resources/app.asar` | `9f5748f2ef8c141acc190705d65521cb70d4103fd818300e8be5e5a211e2ec5a` | `54ad121a9827c006bc92fd16771d1f1fc7d25aa33541933ef08c94a6bd22080d` |

> dist 其余 265 文件逐字节一致；2 处 differ 属人类**明示允许**的 asar integrity / exe PE 元数据差异。

## 三、差异来源判定（残差归因）

| 差异 | 归因 | 是否人类明示允许 |
|---|---|---|
| 57 个 `renderer/assets/*` 飘移 | 内容寻址文件名 churn（构建期非确定性） | ✅ 允许「内容哈希命名的文件内容漂移」 |
| 4 HTML + `main/index.js` | 引用/内容随内容哈希资产图变化 | ✅ 同上（内容哈希命名链路） |
| `app.asar` | 重打包 `out/` 输入变化 | ✅ 允许 integrity 差异 |
| `Eureka Agent.exe` | asar integrity 资源 + PE 时间戳/元数据 | ✅ 允许 PE/integrity 差异 |
| 1 `.png` 基名漂移（gpt_dark↔openai，内容哈希相同） | 内容寻址去重的命名非确定性（内容推定一致） | ⚠️ **字面外**（后缀同、基名变）→ 待人类裁定（见 judge_revise §七） |

## 四、残差保留原则

- **原值保留**：本文件保留两次构建的完整 sha256（见各自 `evidence_hashes/*`）与差异明细；**不宣称技术全绿**。
- **不改判**：accepted residual 不改变「1-01 未闭合」事实（规范门仍红 / 1-01c/e 未闭合，见 `judge_revise.md §八`）。
- **可追溯**：任一差异文件均可在两 run 的 `sha256sums.txt` 中定位。

## 五、发行期（4-02）再论入口

| 入口 | 内容 | 触发 |
|---|---|---|
| E1 | 引入确定性构建（固定 hash seed / 稳定排序 / 关闭内容哈希文件名）后重测逐字节 | 4-02 或人类授权 R2 |
| E2 | 若维持非确定性：以「结构可复现 + 全量 sha256 + 版本身份」为发行追溯口径（即本轮新判据） | 4-02 确认 |
| E3 | 对 `gpt_dark↔openai` 基名漂移给出确定性豁免规则 | 与 judge_revise §七 同一裁定 |
| 证据引用 | `build01/1-01a/*`、`build02/1-01a/*`、`build02/1-01a/structural_equiv.json`、`reproducibility.json` | — |

> **入口责任人/时机**：发行层 4-02（本叶不闭合）；accepted residual 在本文件登记，不再作为 1-01a 当前阻塞。

---

## 六、naming-source residual（1 例，append · 不覆写 §一~§五）

- **对象**：`gpt_dark--2_yMGcs.png` ↔ `openai--2_yMGcs.png`——内容哈希段相同（`--2_yMGcs`）、仅**基名**不同。
- **处置**：经 **leader 裁定 X 纳入「结构等价」豁免**，登记为本文件第 1 例 **naming-source residual**。
- **效力**：**被 leader 裁定接受**（可被人类推翻；推翻 → 可复现性回退 `FAIL`）。原值保留（见 §2.2 漂移对）。
- **与逐字节 residual 的关系**：逐字节可复现 residual（§一~§五）**原样保留、不受本节影响**；本节仅追加命名源残差 1 例。
