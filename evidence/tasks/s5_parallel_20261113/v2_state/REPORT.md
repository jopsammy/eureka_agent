# F701 V2 五件 · 治理状态只读复核报告

> 叶：E4（general）· 2026-11-13 · **只读**：仅调用 `governance_query` 5 次（一 id 一次），**未调用 `governance_submit`、未写 `public/**`、未重试**。

## 1. 结论

| 项 | 结果 |
|---|---|
| 治理可达 | **是**（5/5 `ok=true`） |
| 五件状态 | **5/5 `awaiting_human`**（无变化；`version=2`，`updated_at` 均 2026-11-11） |
| 是否有状态变化 | **无**（相对上游 `human_gates` / current-note 记录） |
| 可达性变化 | **有**：`current-note.md:60`（2026-11-11）记「治理服务不可达」；本轮已可达。**可达 ≠ 已批。** |
| `public/schema/prokaryon/` | **不存在**（glob 无命中；与 `pre_validate.json` `prokaryon_dir_exists=false` 一致） |
| 候选正本 sha256 | **5/5 与上游 `pre_validate.json` 一致**（无内容漂移） |
| 本轮是否提交 / 落盘 | **否**（0 提交、0 public 写入） |

## 2. 逐 id

| id | target | status | version | updated_at |
|---|---|---|---|---|
| f701-a0-compat-v2-001 | `public/schema/prokaryon/event_envelope.schema.json` | awaiting_human | 2 | 2026-11-11T07:08:34.772020+08:00 |
| f701-a0-compat-v2-002 | `public/schema/prokaryon/session_state.schema.json` | awaiting_human | 2 | 2026-11-11T07:08:40.625400+08:00 |
| f701-a0-compat-v2-003 | `public/schema/prokaryon/http_api.schema.json` | awaiting_human | 2 | 2026-11-11T07:08:46.294902+08:00 |
| f701-a0-compat-v2-004 | `public/schema/prokaryon/config_keys.schema.json` | awaiting_human | 2 | 2026-11-11T07:08:50.567224+08:00 |
| f701-a0-compat-v2-005 | `public/schema/prokaryon/CHANGELOG.md` | awaiting_human | 2 | 2026-11-11T07:08:56.897145+08:00 |

## 3. 候选 sha256（实测）

| 文件 | bytes | sha256 | 与上游一致 |
|---|---|---|---|
| `event_envelope.schema.json` | 15783 | `c2ebd741…15f4009` | 是 |
| `session_state.schema.json` | 7689 | `0fba71db…a5a5e9838` | 是 |
| `http_api.schema.json` | 26388 | `b696cff5…794bf0943` | 是 |
| `config_keys.schema.json` | 12202 | `57c1ce72…97d8aa350` | 是 |
| `CHANGELOG.md` | 3273 | `887ac5f0…b3abb9c551` | 是 |

## 4. 解释与边界

1. **上游 MANIFEST 的 `totals` 与 `payload` 口径未变**；本轮不重新生成 payload、不重新提交。
2. **current-note.md:68**（2026-11-12）记「人类已批准 V2 五件，但按人类指令暂不推进」——这属**人类意图记录**，与治理账本 `awaiting_human` **并存**；本轮**不把两者合并**、不据此写「已批准终态」。
3. 若后续需落盘，仍须：Geass + s0601 流程 + 人类裁决；**本叶不执行**。
4. 证据：`v2_state/query.log`（逐件原值摘要）、`v2_state.json`（机读）、`verify.json`（sha / 存在性机检）。

## 5. 声明

- 不宣称 V2 五件已批准 / 已落盘 / 已闭合。
- 不宣称 F701 / S5 / 任何支线闭合。
- 未触碰共享核 4096 / 桥 8770 / Cherry 23333；未启 dev / live / CDP。
