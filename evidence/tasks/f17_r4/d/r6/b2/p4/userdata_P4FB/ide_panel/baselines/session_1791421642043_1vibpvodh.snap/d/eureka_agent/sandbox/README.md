# sandbox/ —— 契约草稿工作区

> 本目录存放公共契约（`public/`）的**草稿与实验副本**：对契约结构的实验性修改、
> 格式调整、字段草案等先行在本目录中进行，经确认后再按契约流程合入正式
> `public/` 目录。本目录内容是进行中的工作，不代表正式契约状态。

## 用途

- 契约结构的草稿与实验：新字段、结构调整、格式探索
- 与正式契约保持同构，便于直接对照比较

## 约定

- 本目录内容不代表正式契约状态，正式契约以 `public/` 为准
- 草稿确认后按标准契约流程（EC-7 裁决 + 语义版本化 + CHANGELOG 登记）
  合入正式 `public/` 目录
- 正式 `public/` 与 `.anchors/` 仍受既有治理边界约束

## 结构

```
sandbox/
  public/schema/governance_event_log.schema.json   # 治理事件日志契约草稿副本
  public/schema/stage_seam_contract.schema.json    # 阶段交接契约草稿副本
```
