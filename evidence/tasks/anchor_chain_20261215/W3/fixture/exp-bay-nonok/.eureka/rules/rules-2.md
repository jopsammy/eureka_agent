---
description: AC范式目录架构与命名规范——定义标准目录树、模块命名强制规则，Mock规则与禁止操作清单分别指向rules-3和rules-4
alwaysApply: true
condition_mapping: EC-2/EC-3
---
# 目录架构与命名规范

> 🚨 【最高优先级规则】本文件为项目全局架构的强制约束

> 📌 【上下文保留规则】本文件为核心规则文件，任何上下文压缩、裁剪、溢出场景下必须完整保留本文件的全部内容，不得删减、忽略本文件的任何规则；所有自动压缩、批量处理行动前必须先读取本文件的完整内容。

## 一、标准目录架构

### 1.1 根目录结构

```yaml
Project_Root:
  public/:                # 全局公共资源区（只读，仅项目负责人可修改）
  modules/:               # 业务模块区，按「模块N_模块中文名」命名，N从0递增
    模块0_全局调度面板/:   # 模块0：全局调度与进度监控（无业务逻辑）
    模块N_xxx/:            # 模块数量不限，按需新增
  interfaces/:            # 入口层（app.py / main.py / start.bat）
  workspace/:             # 用户数据区
  config/:                # 配置文件目录（可选）
  tests/:                 # 测试目录（可选）
  docs/:                  # 文档目录（可选）
  README.md:              # 用户向入口锚点
```

### 1.2 公共资源区结构

```yaml
public/:
  schema/:                # 数据契约（不变，见 rules-3）
  interface_stub/:        # 接口契约（.pyi 存根，见 rules-3）
  pre_generated_mock/:    # 全量预生成Mock（Mock规则见 rules-3§四）
  global_mock/:           # 全局可自定义Mock
  config_template/:       # 配置模板（不变）
  dependencies/:          # 依赖锁定
  test_cases/:            # 通用测试用例
```

### 1.3 锚点区与锚点草稿区（eureka 态独有）

**写入分工**：`.anchors/` 的**正式区**唯一写者是状态管理者 Homura；**草稿区 `.anchor-drafts/` 按分区纪律任意线程可写**。任何非 Homura 线程（主线程 / 子线程）需要推进或变更锚点时，一律先经「锚点草稿区」起草，不得直写正式区。

**读面与工具层口径（C1）**：Homura 的**读面不限于正式区**——可读全仓（含 `.eureka/specs/` 草案、根 `AGENTS.md`、`.eureka/documents/`）；原始意图从未限制 Homura 的阅读范围。工具层对 Homura 的写路径**不设「仅锚点」矩阵约束**（唯一工具级硬约束 = 非 Geass 写 `public/**` 被拒）；「正式区唯一写者」是**规则 / 流程约束**，不是工具矩阵。

**目录（工程根下）**：

```yaml
<工程根>:
  .anchors/:            # 正式锚点储存区（权威；仅 Homura 可写）
  .anchor-drafts/:      # 锚点草稿区（起草落点；任意线程可写）
```

**起草（任意非 Homura 线程）**：

- 不限锚点类型——状态锚点 / 工艺实现锚点 / 全局永久冻结锚点 等，均先落草稿；**规划四锚草案按 X4 J8 落 `.eureka/specs/<task>/`**，其余锚点草稿落 `.anchor-drafts/`。
- 命名：`<sanitized-target-ref>.<YYYYMMDDHHmmss>.draft.json`（可带同前缀 `.draft.md` 长文载荷 / 人读说明）；详见 §二 `draft_naming`。
- 提呈后草稿即定稿：不得改写；任何修订 = 新时间戳新草稿文件（append-only）。

**提呈与冻结**：

```yaml
flow:
  起草（任意非 Homura 线程） → 提呈（L3 question 选择题：批准冻结 / 驳回 / 暂停；附草稿路径 + 摘要 + 影响面） → 人类批准 → **点名 Homura** 冻结（写前判定 + 指纹复核） → `.anchors/` 正式储存区
  驳回 → 草稿保留原文（修订 = 新草稿文件）
```

**纪律**：

- 冻结动作只归 Homura：批准后不得由起草线程代写正式区；Homura 冻结前复核内容指纹，与提呈登记不一致时拒绝冻结（冻结对象 = 提呈对象）。
- 治理执行失败 / 未拉起时：正式区保持原状并留痕，不得回退为起草线程直写。
- 草稿区只承载待提呈草稿：锚点状态的读取一律以正式区 `.anchors/` 为准。

**域外指路（Geass）**：对象在锚点域外时（如契约类对象）——草稿区只是前置起草面；正式变更走对象归属正途（契约变更经 S7-adapting-contract-changes，由 Geass 承接），不替代正式通道。

> **落位**：本节所示根级 `.anchors/` + `.anchor-drafts/` 为开发侧落位；eureka 产品侧对应结构：规划四锚草案 = `.eureka/specs/<task>/`（J8），固定正式副本 = `.eureka/.anchors/specs/<task>/`，运行状态 = `.eureka/.anchors/state/`，其他锚点草稿 = `.eureka/.anchors/.anchor-drafts/`。批准后必须**点名 Homura** 执行固定；起草线程不得代写正式区。

- **固定对象口径（2026-12-15）**：批准对象 = 四锚 + note 正文指纹；机械头（`anchor-header`）由 Homura 在固定时生成写入（固定元数据，不改正文）；固定件为权威（`.eureka/.anchors/specs/<task>/`）；草稿固定后入归档区保留不删除（`.eureka/specs/_draft-archive/<task>/`）。

## 二、模块命名强制规则

```yaml
naming:
  pattern: "模块{N}_{中文名}"    # N为阿拉伯数字，从0开始递增
  rationale:
    - "数字前缀保证IDE中按依赖顺序排序"
    - "中文名称明确模块核心职责"
    - "模块数量不做固定限制，按需拆分"
```

**锚点草稿命名（配套 §1.3）**：

```yaml
draft_naming:
  pattern: "<sanitized-target-ref>.<YYYYMMDDHHmmss>.draft.json"
  companion: "<同前缀>.draft.md"     # 可选；长文载荷/人读说明
  rules:
    - "sanitized-target-ref = 目标正式锚点的逻辑引用（与正式区同一引用域、同一消毒规则）"
    - "时间戳 = 起草时点（并行多线程起草防撞；同一引用多版本 = 多文件）"
    - "提呈即定稿：提呈后不得改写该文件；任何修订 = 新时间戳新文件（append-only）"
    - "禁止：把草稿落入 .anchors/**（正式区）；禁止：以草稿文件名冒充正式锚点"
```

## 三、交叉引用

| 规则域 | 指向 |
|--------|------|
| Mock机制（预生成Mock、导入切换、自定义覆盖） | [rules-3](rules-3.md) §四 |
| 禁止操作清单（禁改public/、禁跨模块导入、禁违约数据写入、禁违规命名） | [rules-4](rules-4.md) §AC范式通用约束 |
| 锚点草稿/冻结（起草→提呈→批准→Homura 冻结）；契约变更（契约类对象） | [rules-5](rules-5.md) §一 + §四（锚点体系与提呈通道）；S7-adapting-contract-changes（契约变更正途；草稿区为前置起草面，不替代 S7-adapting-contract-changes） |
