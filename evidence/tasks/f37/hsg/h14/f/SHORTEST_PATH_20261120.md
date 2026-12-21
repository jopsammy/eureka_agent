# H-14f · 人类最短路径（2026-11-20 · 只抽 3 条）

> **用途**：人类**只抽 3 条**也能判断「当前这套锚点系统是否诚实、可回溯」。
> **每条 = 1 个文档 + 3 个断言**，全部通过 → 可信；任一断裂 → 不可信（或需澄清）。
> **当前全局坐标**：root = `sha256:6db48b4e3e1c42fceda1559592b8fd216f897d14707de27e054b4ba2524fc793`；44 篇 / 44 claims；status 30/13/1；relations 3；body_hash 44/44。
> **性质**：本文件是**审阅输入，不是结论**；H-14f 仍未签收。完整版见 `REVIEW_PACKAGE_20261120.md`。

---

## 第 1 条 · `s0-preparation` —— 测「标准闭合是否证据齐全」

**打开**：`test_reports/f37/hsg/h14/documents/s0-preparation.md`

**当前事实（机器已复算）**：claim `h14.task.s0-preparation` · status `closed` · authority `human+gn004` · evidence 4 · relations 0 · open 0 · missing `topology` · 文档 SHA `sha256:91a2b14798b2d7c0cfb2abc8da3c0adf7e5915c93a3ec3b4b2f8aeaf1ec8a7cd`。

| # | 断言 | 通过标准 | 断裂信号 |
|---:|---|---|---|
| 1.1 | 全局 root 与本文档状态 | `CURRENT_STATE_20261120.json.root` = `sha256:6db48b4e…524fc793`；header `status=closed`；文档 SHA 前 12 位 `91a2b14798b2` | root 对不上 / status 不是 closed / 文档 SHA 不符 |
| 1.2 | 状态 + 权威原文可打开 | 打开 `.trae/specs/s0-preparation/spec.md:5`，同句含「S0 已闭合」「GN-004 T3…警示放行」「人类批准」；header `authority.actor=human+gn004` | 行打不开 / 引文对不上 / authority 无人类痕迹 |
| 1.3 | 证据可复算 + 缺失显式 | 对 header 第 1 条 evidence（`spec.md`）复算得 `sha256:e1f49a25…` 与 header 一致；§二 明确标 `topology.md=否` | hash 不一致 / 把 topology 缺失藏起来 |

> 为什么选它：最标准样本（四锚 + human+gn004 + 0 残余）。若这条都可疑，说明不是个别问题而是系统性问题。

---

## 第 2 条 · `f35-ux-soundscape` —— 测「敢不敢说没有权威」

**打开**：`test_reports/f37/hsg/h14/documents/f35-ux-soundscape.md`

**当前事实（机器已复算）**：claim `h14.task.f35-ux-soundscape` · status `declared` · authority **`none`** · evidence 4 · relations 0 · open 1 · missing `topology`、`checklist` · 文档 SHA `sha256:3db99053c8866889b0fc686b45a41eea366b15c4d9e2191bec26d533b7d7b024`。

| # | 断言 | 通过标准 | 断裂信号 |
|---:|---|---|---|
| 2.1 | header `authority` | **`kind=none`、`actor=none`**（不是 human，也不是 gn004） | 写成 human / gn004 |
| 2.2 | §二 四锚表 | `topology.md` 与 `checklist.md` 明确标「否」 | 缺项被隐藏或含糊 |
| 2.3 | 状态与支持度 | header `status=declared`；§三 明写 `support=none`、未获认证；全文无「已闭合/已批准」措辞 | 出现 authorized 口径 / 伪造闭合 |

> 为什么选它：**唯一 authority=none** 的真实 task。若这里造假，其余 43 条都不必信。

---

## 第 3 条 · `s3a-power-control` —— 测「当前机器链的 relations 是否如实声明」

**打开**：`test_reports/f37/hsg/h14/documents/s3a-power-control.md`

**当前事实（机器已复算）**：claim `h14.task.s3a-power-control` · status `closed` · authority `human+gn004` · evidence 4 · **relations 3** · open 3 · missing `topology` · 文档 SHA `sha256:656f7c56029e369b13efb80d7e2e8069748712e46c1ff3d40923d1206db625ab`。

| # | 断言 | 通过标准 | 断裂信号 |
|---:|---|---|---|
| 3.1 | header `relations` 恰为 3 条 | 3 条均为 `type=depends_on`，target 分别 `h14.task.s1-activation` / `h14.task.s2-b-delegation` / `h14.task.s2-continuity`；`CURRENT_STATE_20261120.json.relations.total=3` | 少/多关系、target 对不上、把关系写成别的类型 |
| 3.2 | 状态 + 权威原文可打开 | header `status=closed`、`authority.actor=human+gn004`；打开 `.trae/specs/s3a-power-control/spec.md:33`（状态）与 `:37`（权威） | 行打不开 / 引文对不上 |
| 3.3 | 文档与证据可复算 | 文档 SHA `656f7c56…` 与 `CURRENT_STATE_20261120.json` 一致；header evidence 复算与声明一致 | 文档 SHA 不符 / 证据 hash 不符 |

> 为什么选它：当前 44 篇里**唯一带 relations 的 claim**（`s3a → s1/s2-b/s2-continuity`）。人类能一眼看出「机器链关系」是否被如实、有限地声明，而不是编造因果边。

---

## 一键复算（可选）

```text
python "D:\eureka_agent\test_reports\f37\hsg\h14\f\h14f_selfcheck_20261120.py"
# 期望：44/44、body_hash 44/44、root 五方一致 6db48b4e…、relations 3、problems=[]
```

> 复算只证明「结构 / 证据 / 计数」正确；**「可信 / 不可信」的最终判断仍由人类做**（H-14f 未完成前，H-14 不得宣称闭合）。

> **注**：若需复核证据 hash，**以 header `evidence[]` 为准**；部分文档 §二 正文仍列旧值（13 处，清单见 `REVIEW_PACKAGE_20261120.md §八-2`），属文档卫生残余，不是伪造。
