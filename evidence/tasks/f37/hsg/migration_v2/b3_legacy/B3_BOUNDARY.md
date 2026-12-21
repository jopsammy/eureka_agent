# B3 边界与人类门

> 【强制召回块】本节点必须逐字召回 G0-zero-mask-meta-discipline-ritual（Zero/lelouch）skill；每个节点显式召回；继续向下传递本召回块；未召回不得执行。
>
> 本文件界定 B3 legacy-86 只读对账包的**可写面、人类门、禁止动作与回滚**。它与 `B3_REPORT.md` 同属只读证据包，不构成任何迁移/封存授权。

---

## 一、可写面（唯一）

本包唯一允许写入的根：

```
test_reports/f37/hsg/migration_v2/b3_legacy/**
```

允许的文件：

| 文件 | 性质 | 可回滚 |
|---|---|---|
| `B3_REPORT.md` | 报告 | 是（仅本文件） |
| `B3_LEDGER.json` | 86 行台账 | 是（仅本文件） |
| `B3_HASHES.json` | 输入指纹 | 是（仅本文件） |
| `B3_BOUNDARY.md` | 本文件 | 是（仅本文件） |
| `B3_INDEPENDENT_CHECK.json` | 独立重算 | 是（仅本文件） |
| `tools/b3_reconcile.py` | 复算脚本 | 是（仅本文件） |
| `progress.txt` | 探针心跳 | 是（仅本文件） |
| `STOP.json` | 仅在墙/资源停止时生成 | 是（仅本文件） |

---

## 二、不可写面（任一写入即越界）

| 不可写面 | 原因 |
|---|---|
| root `.anchors/**` | 正式锚点状态；归 Homura / U1，需人类窗口 |
| `.eureka/.anchors/**` | 产品侧正式锚点；归 Homura |
| `.trae/specs/**` | 任务四锚；主线程/owner |
| `.trae/documents/**`（含 H-14、`archive/anchors/legacy/**`） | 证据/归档；只读输入 |
| `public/**` | 契约；须走 s0601 + Geass + 人类 |
| `current-note.md` | 主线程 G2 专属 |
| `test_reports/f37/hsg/h14/**` | H-14 证据；只读 |
| `modules/**`、`opencode/**`、`cherry-studio-v1.9/**`、`vscode/**` | 非本任务写面 |

本包实测**未写任何不可写面**。root `.anchors/**` 的当前树 manifest 已记录为
`128f0601371a3cfafe46e990f3f0c8d73cd78ec9a56bd11f54cb955df129cdf7`
（131 文件 / 243,032 字节），可用于事后核验「锚点未被本包改动」。

---

## 三、人类门（未发生，且不可被本包替代）

| 门 | 当前状态 | 本包能做什么 | 本包不能做什么 |
|---|---|---|---|
| **C-HSG-6**：86 legacy id 分类批准 | **未发生** | 提供精确 86 id、`62/12/12`、`74/8/4` 与哈希证据 | 代替人类批准；把机器分类当授权 |
| **C-HSG-12**：迁移窗口 / 回放 / U1 append | **未发生** | 提供 before/after 指纹与漂移清单 | 开窗、写 U1、执行 tombstone |
| **H2**：最终签署 | **未发生** | 提供独立对账与残差 | 代签 H2；宣称 B3 闭合 |
| **一次性窗口 token** | **未发生** | 无 | 自造 token 或把只读包当窗口 |

> 本包**不宣称 B3 闭合、不宣称 C-HSG-6 通过**。`B3_INDEPENDENT_CHECK.json` 的 `diff=[]` 仅为结构一致，不是人类批准。

---

## 四、禁止动作

1. tombstone（封存标记）、移动、删除、归档、覆盖任何 `.anchors` / 归档文件。
2. 调用 Homura / U1 写入，或经 `governance_submit(anchor)` 伪造锚点写。
3. 运行 dev / live / 核 / 桥 / 产品测试。
4. 修改 `legacy-86.anchor.md`、source mirror、archive mirror、H-05 分类或 evidence hash。
5. 把 130 全当 legacy，或把 44 文件补集并入 86 legacy id。
6. 以单一镜像作为唯一 oracle，或把 `diff=[]` 写成「C-HSG-6 通过」。
7. 在未获窗口授权时创建「封存提案」并以本包名义发布。

---

## 五、回滚

- **锚点侧：无需回滚**。本包未写 `.anchors/**`、`.eureka/.anchors/**`、`.trae/**`、`public/**`、`current-note.md`。核验方式：重算 root `.anchors` 树 manifest，应等于上面记录的 `128f0601…cdf7`。
- **本包侧：只回滚本报告及其产物**。若需撤销，仅删除或替换 `test_reports/f37/hsg/migration_v2/b3_legacy/**` 下的本包文件；不得顺带改动输入目录。
- **输入指纹**：`B3_HASHES.json` 记录 root/archive/ns 的逐文件 SHA-256 与三份关键文件哈希。任何输入变动都会使 `B3_HASHES.json` 失配，届时须重新对账，而不是沿用旧结论。
- **STOP 现场**：若脚本触发墙/资源门，`STOP.json` 与 partial 产物保留，不得删除现场；不得把 STOP 改写为 PASS/BLOCKED 产品结论。

---

## 六、结论

- 本包是**只读对账证据**，不是迁移/封存批。
- 86 legacy id、`62/12/12`、`74/8/4`、130/86/44 关系、重复 id、30 条 claim-id 净化、8 条 root 字节漂移均已登记并可复算。
- 所有人类门（C-HSG-6 / C-HSG-12 / H2 / 窗口 token）仍为**未发生**。
- **不执行 tombstone，不宣称 B3 闭合，不宣称 C-HSG-6 通过。**
