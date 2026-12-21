# `schema/surface/` 族内 CHANGELOG（**1.0.0，已落盘（2026-11-26）**）

> 本文件为族内权威 CHANGELOG，于 2026-11-26 首发落盘至 `public/schema/surface/CHANGELOG.md`（人类 2026-11-26 直接治理授权 + GN-004 观察 CAUTION-PASS + Geass 落盘）。
> 追加式：不删除历史条目。

## surface_protocol 1.0.0 (2026-11-26)

> 授权链：人类 2026-11-26「批准。直接治理授权。GN-004观察，直接Geass写入」→ P1.5 契约草案经 GN-004 独立观察 = CAUTION-PASS（无硬阻断，要求落盘前闭合 H-a/H-b/H-c，已闭合）→ Geass 落盘。
> **拉起路径偏差（如实登记）**：本批经人类显式授权**直拉 Geass**（非 `governance_submit` contract 型通道）；仅本批，不泛化。
> 落盘材料：`test_reports/f42/phase1/p1_5/`（schema_draft / SUBMIT_PACKAGE / validate_surface_schema.py / consistency_lock.py / landing/）。

| 文件 | 版本 | 说明 |
|---|---|---|
| `surface_protocol.schema.json` | **1.0.0** | 模块16 TUI 后端口帧契约（newline-delimited JSON，一行一帧，UTF-8）。draft-07；8 类闭合 allowlist；`x-forbidden-class-namespaces=["decision","decision.*"]`；`payload.propertyNames.not.enum` 封禁决策保留名（H-a）。`$id=https://eureka.local/schema/surface/surface_protocol.schema.json`。 |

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
- **H-a（payload 夹带封禁）**：`payload` 为对象时，`propertyNames.not.enum` 封禁保留名
  （decision / decision.permission / permission / permission_id / allow / deny / ec7 /
  ec7_option / arbitration / reply / reject / approved / human_decision）；实测
  `{"type":"surface.navigate","payload":{"decision":{"permission":"allow"}}}` 被 REJECT。

### Notes
- `surface.state` 为子→父；`surface.human_notice` 仅通知，非裁决。
- `x-class-direction` 为方向元数据（解码端不强制；如需硬约束由端点按角色校验，属后续增强）。
- 与桥（8770）/ 核（4096）无契约交叠；后端口独立 loopback。
- 反向影响声明：本契约不修改、不替代任何既有 public 契约；纯新增。

### 契约测试 / 证据
- Draft-07 meta 自检 PASS；8 类合法帧全 accepted；7 非法帧（含 decision.permission / decision /
  decision.ec7_option / bogus.class / 缺 type / payload 夹带 decision / payload 夹带 permission）全 rejected。
- 红先证两跑：RED（`F42_P15V_RED=1`，反事实「payload 夹带 decision 应 valid」真实失败，rc=1）；
  GREEN（未武装，全部断言通过，rc=0）。
- H-b 双源一致性锁：`consistency_lock.py` 对 **public 路径**重跑，`ALLOWED_CLASSES` == `type.enum`（逐字相等，8==8）；RED 反事实（集合应相异）真实失败。
- 证据：`test_reports/f42/phase1/p1_5/landing/**`（pre_snapshot.json / post_sha256.json / RED·GREEN 日志）。

### 回滚（族内）
- 首发为 NEW：删除本目录 2 文件（`surface_protocol.schema.json` + 本 CHANGELOG）+ 撤销根 CHANGELOG
  对应条目（恢复至 `pre_snapshot.json` 记录的 `public/schema/CHANGELOG.md` sha256=38ab0231…877111，88654 bytes）。
- 既有 `schema/terminal/**`、`schema/anchor/**`、`schema/prokaryon/**` 等零改动，无需还原。
