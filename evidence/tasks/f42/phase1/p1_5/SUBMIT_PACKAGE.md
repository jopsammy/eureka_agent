# SUBMIT_PACKAGE — surface_protocol 契约提交提案（P1.5）

- 状态：**未闭合（等 s0601 + [V5]）**
- 日期：2026-11-26
- 判据：FC4（P1.5 后端口双向 + 消息类 allowlist + 无 decision 类）
- 提案者：f42-tui-surface / Phase1 / P1.5 叶（契约包就绪化）

> 本文件只是**提交提案**。**未经 s0601 适配 + [V5] 人类裁决，不得写入 `public/**`。**
> 权威契约仍以 `public/schema/` 为准；当前 `public/` 下**尚无**本契约。

## 1. 提交物

| 项 | 路径 | 说明 |
|---|---|---|
| Schema 正文（草案） | `test_reports/f42/phase1/p1_5/schema_draft/surface_protocol.schema.json` | draft-07；8 类 enum；`x-version=0.1.0-draft` |
| 变更说明 | `test_reports/f42/phase1/p1_5/schema_draft/CONTRACT_CHANGE.md` | 变更性质 / 方向 / semver / 影响面 |
| 就绪性校验脚本 | `test_reports/f42/phase1/p1_5/validate_surface_schema.py` | Draft7 自检 + 8 合法 + 非法拒绝 + 红先证两跑 |
| 红先证证据 | `test_reports/f42/phase1/p1_5/RED_run.log`（rc=1）、`GREEN_run.log`（rc=0） | 反事实断言真实失败 / 正向全通过 |

## 2. 目标权威路径

```
public/schema/surface/surface_protocol.schema.json
```

- `$id` 拟定：`https://eureka.local/schema/surface/surface_protocol.schema.json`
- 传输形态：UTF-8 JSON，一行一帧（`\n` 分隔）；schema 校验单帧解码结果。
- 业务仍走桥（8770）；本协议为模块16 TUI 旁路控制/观测面，不新建第二桥、不承载第二真相。

## 3. semver 建议

- 现草案：`0.1.0-draft`（未固定，禁止下游按权威消费）。
- **[V5] 批准落 `public/schema/` 后首发：`1.0.0`**（NEW 契约，MAJOR 基线）。
- 后续演进：新增可选类 = MINOR；删除/改名类、收紧必填 = MAJOR；描述/方向注释修正 = PATCH。

## 4. CHANGELOG 文案（完整，供落 public 时使用）

```markdown
## surface_protocol 1.0.0 (2026-11-26)

### Added
- NEW 契约：模块16 TUI 后端口帧协议（newline-delimited JSON，一行一帧，UTF-8）。
- 消息类闭合 allowlist（8）：
  - 父->子：`surface.spawn` / `surface.attach` / `surface.navigate` /
    `surface.resize` / `surface.observe` / `surface.close`
  - 子->父：`surface.state`
  - 通知：`surface.human_notice`

### Security
- schema 层**不存在**任何 `decision` / `decision.*` 类；未知类与 decision 命名空间一律按
  `type.enum` 拒绝（`x-forbidden-class-namespaces = ["decision", "decision.*"]`）。
- 父、子均无法经此后端口产生裁决（裁决通道仍归既有治理/桥路径）。

### Notes
- `surface.human_notice` 仅通知，非裁决。
- `x-class-direction` 为方向元数据（解码端不强制；如需硬约束由端点按角色校验，属后续增强）。
- 与桥（8770）/ 核（4096）无契约交叠；后端口独立 loopback。
```

## 5. 影响面（消费者）

| 消费方 | 关系 |
|---|---|
| 模块16 `src/surface/{protocol,server,client}.rs` | 直接实现/消费本协议（P1.5 已实现，通道 A 13/13 绿） |
| 未来 GUI / 另一 TUI / agent 拉起方 | 以父端身份发送 `surface.*` 六类、接收 `surface.state` |
| Phase 2 接线（P2.x） | 只读消费，不新增裁决通道 |
| 桥（8770）/ 核（4096） | **无交叠**，不反向影响桥契约 |

> 反向影响声明：本契约**不修改、不替代**任何既有 public 契约；纯新增。

## 6. 回滚

- 若落 `public/` 后需回退：**删除 `public/schema/surface/surface_protocol.schema.json`** 即回退到
  「无 public 后端口契约」状态（模块16 内部协议实现不受影响；外部消费方按"契约不存在"处理）。
- 因首发为 NEW（`1.0.0`），删除即完整回退，无下游数据迁移负担。

## 7. 就绪性校验（本轮证据）

- `jsonschema 4.25.1`；schema 自检 `Draft7Validator.check_schema` = **PASS**。
- 8 类合法帧全部 `is_valid == True`；5 个非法帧（`decision.permission` / `decision` /
  `bogus.class` / 缺 `type` / `decision.ec7_option`）全部 `is_valid == False`。
- 红先证两跑：RED（`F42_P15V_RED=1`）反事实断言"`decision.permission` 应 valid" **真实失败**
  （`AssertionError`，`EXIT_CODE=1`）；GREEN（未武装）全部断言通过（`EXIT_CODE=0`）。
- 证据文件：`RED_run.log` / `GREEN_run.log`。

## 8. 未闭合 / 前置

1. **s0601 适配 + [V5] 人类裁决未发生** → 本契约**未固定**，**不得**写入 `public/**`。
2. 版本号 `1.0.0` 待 [V5] 确认；当前 schema 草案标 `0.1.0-draft`。
3. 通道 B（真实双实例注入 navigate/observe、发送 `decision.*` 观察拒绝）**当前不可判定**
   （无第二 TUI 实例装置 + `f42.p15.surface` manifest 未登记）。
4. 方向约束目前为协议元数据（`x-class-direction`），未在解码层强制。

按约：**本包仅为提交提案，未经 s0601 不得落 public。**

## 9. 落盘步骤清单（H-c，s0601 + [V5] 批准后执行；当前不执行）

> 落盘前必须做改前快照；落盘后必须登记族级与根级 CHANGELOG。缺一不得视为完成。

完整落盘步骤（顺序）：

1. **改前快照 `pre_snapshot.json`**（记录落盘前 `public/schema/` 现状，供回滚）：
   - 采集 `public/schema/CHANGELOG.md`、`public/schema/surface/`（若不存在记录 `absent`）的
     sha256 + 文件清单；
   - 写入 `test_reports/f42/phase1/p1_5/pre_snapshot.json`；
   - 回滚依据 = 该快照；`surface/` 落盘前不存在 → 回滚 = 删除 `public/schema/surface/`。
2. **落 schema 正文**：`test_reports/f42/phase1/p1_5/schema_draft/surface_protocol.schema.json`
   → `public/schema/surface/surface_protocol.schema.json`（经 s0601 + Geass；版本 `0.1.0-draft` → `1.0.0`）。
3. **族级 CHANGELOG**：`public/schema/surface/CHANGELOG.md`（新建）——写入 §4 的
   `surface_protocol 1.0.0 (2026-11-26)` Added/Security/Notes 文案。
4. **根级 CHANGELOG**：`public/schema/CHANGELOG.md`（追加一条）——登记“新增 surface 族契约
   `surface_protocol.schema.json` 1.0.0（模块16 TUI 后端口，无 decision 类）”。
5. **一致性复核**：跑 `consistency_lock.py`（H-b 锁）与 `validate_surface_schema.py`（GREEN），
   两者必须 PASS；结果随 s0601 落盘记录留存。
6. **回滚**：按 `pre_snapshot.json` 删除/还原；因首发为 NEW（`1.0.0`），完整回滚 = 删除
   `public/schema/surface/surface_protocol.schema.json` + 撤销两条 CHANGELOG 追加。

> 落盘三件套（务必显式枚举、不可省略）：① `public/schema/surface/CHANGELOG.md`（族级）
> ② `public/schema/CHANGELOG.md`（根级）③ `test_reports/f42/phase1/p1_5/pre_snapshot.json`（落盘前 sha256 快照）。
