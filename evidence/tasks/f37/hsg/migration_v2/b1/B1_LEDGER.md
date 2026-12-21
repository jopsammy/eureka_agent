# B1_LEDGER — 44 篇 header 真相对齐（staging）

> 写面：`test_reports/f37/hsg/migration_v2/b1/**`。未发布、未 pin、未写 H-14。

## 1. 任务与边界

| 项 | 内容 |
|---|---|
| 任务 | B1 真相映射 + 44 篇 v2 staging（仅 header） |
| 上级 | lelouch/Zero 全面授权支线 · B1 组 lead（中层） |
| 写面 | `migration_v2/b1/**` |
| 禁写 | `h14/documents/**`、`.trae/**`、`public/**`、prompt/UI/Cherry/.anchors、44 以外文档 |
| 发布 | 不在本叶；Homura/授权 writer 在独立验证后另批 |
| 测试入口 | F40 `test_reports/_harness/test_entry_adapter.py` |
| 环境 | 未启 dev / 核 / 桥 / 浏览器；无网络 |

## 2. 输入（只读）

| 输入 | 用途 |
|---|---|
| `h14/documents/*.md`（44） | 源 v1 文档、body 字节、当前 header |
| `h14/a/inventory.json` | `status_raw.value` / `status_bucket_derived` / `authority_raw` / 四锚 |
| `h14/b/classification.json` | `claim_type` / family / kind / support |
| `h14/c/tools/gen_documents.py` | H-14c 生成器声明（gen1/null、status 映射、authority 映射） |
| `h14/d/**`、`h14/g/**` | 前序审计、oracle pin、root |
| `.trae/specs/*/spec.md` | 四锚原文（relations 依据、标题） |
| `public/schema/anchor/anchor_header_v2.schema.json` | v2 契约 |
| `public/schema/anchor/anchor_relations.schema.json` | relation 契约 |
| `test_reports/f37/anchor_audit/full44/state44.json` | 前序状态基线（只读对照） |

## 3. 产出清单

| 产物 | 说明 |
|---|---|
| `B1_TRUTH_MAP.md` / `truth_map.json` | 44 行真相表（source / current / target / 依据 / UNDECIDABLE） |
| `staging/*.md`（44） | v2 staging，仅 header 改动 |
| `B1_DIFF.md` | 44 篇逐字段 before/after |
| `manifest.json` | 44 行 staging 记录（SHA、body_hash、fields、relations） |
| `baseline.json` | 源/ staging SHA 基线、root before/after |
| `B1_VALIDATE.json` | 生产侧机械校验（44/44、184/184、root） |
| `B1_REDGREEN.json` | 生产侧红先证 12/12 red + 2/2 green |
| `B1_SOURCE_BASELINE.json` | 源 v1 anchor_validate：恰 1 个 f31 L-03（预期漂移） |
| `B1_V1_AUDIT.json` | audit_generator v1：源 PASS；v2 staging 固定 UNDECIDABLE |
| `oracle_expected.json` | root/oracle before→after 预期（不 pin） |
| `B1_REPORT.md` | 本批报告 |
| `adapter_runs/official_final3/**` | F40 正式执行证据（6/6 PASS） |
| `independent/**` | 独立审计叶证据 |

## 4. 关键数字

| 指标 | 值 |
|---|---|
| 文档 / claims | 44 / 44 |
| truth map UNDECIDABLE | 0 |
| owner 未确认 | 1（`f31-architecture-audit`） |
| asserted_status 恢复原文 | 44/44 |
| status 纠正 | 2（`f37-homura-s-gun`、`popper-sword`） |
| generation 1 / supersedes null | 44/44 |
| self-supersedes | 0 |
| body_hash 复算一致 | 44/44 |
| body 字节一致 | 44/44 |
| UTF-8 BOM / U+FFFD / CRLF | 0 / 0 / 0 |
| evidence | 184/184 当前字节 |
| relations | 3（仅 s3a） |
| schema | 44/44 v2；v1 双读 44/44 |
| root before | `sha256:874ec35b…` == pin |
| root after | `sha256:274da420…`（未 pin） |
| 独立审计 | 44/44，mismatch 0，红先证 8/8 |
| F40 | 6/6 PASS，run `20261119T075423Z_432`，wall 8.36s |

## 5. Subagent 台账

| 阶段标签 | [P]组 | `subagent_type` | `description` | `actual_agent_id` | `source` | `purpose` | 第二落点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| B1 独立审计 | — | `general` | `B1 independent audit` | `ses_e0d4cf935ffei1MCXc0g5sQiHr` | task 工具返回的 `task_id` | 独立复算 44 行、root、v1/v2 审计、红先证（不 import producer） | `test_reports/f37/hsg/migration_v2/b1/independent/**` | 已完成 |

> 主线程/本中层自身执行不记 subagent；未派其他叶。独立审计与 producer 代码分离。

## 6. 命令与证据

### 6.1 生产侧

```text
python test_reports/f37/hsg/migration_v2/b1/b1_truth.py
python test_reports/f37/hsg/migration_v2/b1/b1_build.py
python test_reports/f37/hsg/migration_v2/b1/b1_validate.py
python test_reports/f37/hsg/migration_v2/b1/b1_redgreen.py
python test_reports/f37/hsg/migration_v2/b1/b1_source_baseline.py
python test_reports/f37/hsg/migration_v2/b1/b1_v1_audit.py
python test_reports/f37/hsg/migration_v2/b1/b1_oracle_expected.py
```

### 6.2 F40 正式入口

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f37/hsg/migration_v2/b1/b1_validate.py \
  --script test_reports/f37/hsg/migration_v2/b1/b1_redgreen.py \
  --script test_reports/f37/hsg/migration_v2/b1/b1_source_baseline.py \
  --script test_reports/f37/hsg/migration_v2/b1/b1_v1_audit.py \
  --script test_reports/f37/hsg/migration_v2/b1/b1_oracle_expected.py \
  --script modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py \
    --script-arg=staging --script-arg=--carrier --script-arg=header \
    --script-arg=--hash-scope --script-arg=all --script-arg=--cross-doc \
    --script-arg=--json-out --script-arg=.../anchor_validate_staging.json \
  --evidence-dir test_reports/f37/hsg/migration_v2/b1/adapter_runs/official_final3 \
  --case-timeout-s 120 --whole-timeout-s 120
```

### 6.3 独立审计

- `independent/independent_check.py`（不 import producer）
- `independent/B1_INDEPENDENT.json` / `B1_INDEPENDENT.md`
- `independent/B1_INDEPENDENT_REDGREEN.json`（8/8）
- `independent/adapter_runs/**`（30 个 adapter case，均 `wall_violation=false`）

## 7. 回退

- 源 `h14/documents/**` 未写；无需回退源。
- staging 回退：删除 `b1/staging/**` 即可；`baseline.json` 保留源/ staging 全量 SHA。
- 未发布、未 pin；不存在需要回退的正式态。
- 若发布后发现错误：按发布批自己的 preimage/SHA 回退；本叶不承担发布回退。

## 8. 残余（与 B1_REPORT §9 同）

1. f31 owner 未确认（hash 已按当前源修正）。
2. v1 audit_generator 对 v2 固定 UNDECIDABLE（预期限制）。
3. root/oracle 未 pin；state/views 精确 after 未计算。
4. 未发布到 H-14。
5. relations 仅 s3a；其他文本性上游依赖未 curation。
6. f31 正文保留历史 hash 文本（body 冻结）。
7. 两项 status 纠正导致 oracle 计数 32/11/1 → 30/13/1（预期）。

## 9. 结论

**B1 staging 完成，可提交下一层独立验证；不可直接当作 H-14 正式发布态。**
