# B2 残余 R2 核验：f37 evidence hash（B1.1 后）

> 角色：lelouch/Zero 下 B2 对账叶/中层。强制召回块：G0-zero-mask-meta-discipline-ritual 已加载（leaf ref）；本节点显式召回并向下传递。
> 性质：**只读核验 + append-only 登记**。不重做 B2、不改 H14 / 源 / current-note / f37 四锚、不写 public。
> 唯一写面：`test_reports/f37/hsg/migration_v2/b2_specs/`。

## 0. 判定

**R2：`UNDECIDABLE-for-freshness` → `RESOLVED`**（仅此一条残余；**不**据此宣称 B2 迁移闭合）。

核验时刻 `2026-11-19T19:52:49+0800`；资源 `rss=21.6MB / avail=10771.2MB`；耗时 `0.006s`（墙 ≤120s / RSS ≤1GB / avail ≥6144MB）。

## 1. 逐条核验

### 1.1 f37 spec/tasks：header evidence ↔ 当前源字节

| 文件 | B2 观测期声明的旧 hash | B1.1 后 header 声明 | 当前源字节 | 一致 |
|---|---|---|---|---|
| `.trae/specs/f37-homura-s-gun/spec.md` | `sha256:ff5d414ca70bff66652422a47701bae81426f4c8af40a9f71393b65f4a483ac7` | `sha256:2be967571715fe919b407ef8634ad23fc906f9fdec40eceb8dba832a8051b933` | `sha256:2be967571715fe919b407ef8634ad23fc906f9fdec40eceb8dba832a8051b933` | **✅** |
| `.trae/specs/f37-homura-s-gun/tasks.md` | `sha256:727efce67e2d3f7f24d1cb63094775830376a0c0652fffeff16a8858813157a2` | `sha256:6c92256a49a95669b69ba3753d7b8d39f8a354e4d98448506a3a0acf86518fa8` | `sha256:6c92256a49a95669b69ba3753d7b8d39f8a354e4d98448506a3a0acf86518fa8` | **✅** |

- header 共 5 条 evidence，**全部**与当前源/报告文件一致：`true`。

### 1.2 H14 f37 文档与 B1.1 引用

| 项 | 值 |
|---|---|
| H14 f37 当前文件 SHA | `sha256:37c4df2a8716c5c2fdf5cb7e5d579f64f24958915f4db1b5da1844578b499b55` |
| B1.1 记录 after_sha256 | `sha256:37c4df2a8716c5c2fdf5cb7e5d579f64f24958915f4db1b5da1844578b499b55` |
| B1.1 前值（B1 发布） | `sha256:b98573a7c09e76e201fb4c56e0bcfcd1bef7538a4478bfb87ff8081b1648cbec` |
| B1.1 root | `sha256:6db48b4e3e1c42fceda1559592b8fd216f897d14707de27e054b4ba2524fc793` |
| root 与 `6db48b4e…` 一致 | true |

**H14 f37 文档 SHA / root 变化只影响 H14 投影自身，不改变 B2 的 59 范围与 claim 映射**（映射键是 `h14.task.<slug>`，不是文档字节）。

### 1.3 附：源目录字节未变（漂移只在 header 声明侧）

| 项 | 值 |
|---|---|
| f37 源目录树 SHA（当前重算） | `fdb3d73eb66e9c01d8afa77d9a1be2773bbb64d92ce0716dcb5dc5d9614c9214` |
| f37 源目录树 SHA（B2 观测留存） | `fdb3d73eb66e9c01d8afa77d9a1be2773bbb64d92ce0716dcb5dc5d9614c9214` |
| 一致（源未被改动） | true |

即：**源字节自 B2 观测以来未变**；变化的是 H14 header 的 evidence 声明值被 B1.1 刷新为当前源真值。旧 R2 的「声明 ≠ 源」状态因此消失。

## 2. B2 范围不变量（59 / 44 / 3）

| 判据 | 实测 | 期望 |
|---|---|---|
| 当前直接目录 | 63（裁决时为 62；核验时新增观测见 §2.1） | — |
| scope59 行 | 59 | 59 ✅ |
| scope59 集合 == 独立推导集 | true | true |
| 44 映射 | 44 | 44 ✅ |
| claim id 唯一 | true | true |
| 12 列名新增 | 12 | 12 ✅ |
| 冻结空目录 present | 3 | 3 ✅ |
| 裁决点名 3 个 out-of-scope 仍在外 | true | true |
| 裁决后新增的非 B2 目录 | `['f41-mdlt-acceleration']` | 登记不并入 |
| status | `{"closed": 30, "unverified": 1, "declared": 13}` | 30/13/1 |
| relations | 3 | 3 |

**结论：59 / 44 / 3 均不变。**

### 2.1 裁决后新增目录（不改变 59）

- 核验时观测到 `.trae/specs` 又多出非 B2 目录：`['f41-mdlt-acceleration']`（裁决时未见）。按同一口径**登记为 out-of-scope、不并入 59、不建 claim**。
- 该类新增只说明 `.trae/specs` 是活跃变动源；**不影响** B2 的 59 集合与 44 映射，也不影响 R2 判定（R2 的对象是 f37 的 evidence 声明 vs 源字节）。
- 注意：`B2_OUT_OF_SCOPE.json` 记录的是**裁决时**的 3 行，保持原样不改写；新增目录仅在此登记。

## 3. 核验命令（可复算）

```powershell
python D:\eureka_agent\test_reports\f37\hsg\migration_v2\b2_specs\tools\b2_r2_verify.py
```

产物：`B2_R2_CHECK.json`（机器证据：旧/新 hash、不变量、判定）。

## 4. 边界

- 本次**不重做 B2**、不重扫全量、不重算 oracle/root、不改 H14。
- R2 由 `UNDECIDABLE-for-freshness` 转 `RESOLVED`；`B2_SCOPE59 = CONDITIONAL_PASS` 的其余条件（3 个 out-of-scope 归属）不受影响。
- **不主张** B2 迁移闭合、不主张 claim 语义真值、不替代 H-14f / C-HSG-6 / C-HSG-12 / 人类签收。
