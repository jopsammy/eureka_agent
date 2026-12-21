# f29 checklist §十八 追加草稿（c 轮，交 GL，不直接改 spec）

> 状态：**草稿**。按委派要求，本执行者未改 `.trae/specs/f29-runtime-config/**`；是否并入 `checklist.md`（append-only）由 GL 裁定。
> 证据根：`wp2_real_migration_status.json`（`round_20261103_c`）/ `wp2_w2c_resource_gate.json` / `wp2_w2c_preflight.json` / `wp2_extra_attributed_{red,green}.json` / `wp2_instrument_{red,green}.json` / `wp2_real_migration_redfirst.json`
> 本轮性质：**修复轮**（D-WP2-9 产品面 + D-WP2-6/7/8 器械），三案复跑**因资源门 blocked 未执行**。

## 一、本轮修复（已完成，含红先证）

| 项 | 类型 | 修法 | 红先证证据 |
|---|---|---|---|
| **D-WP2-9** | 产品红（人类严格口径） | skill 增 **B8 选择面即写面**：只写被选 pair 且源侧存在对应件；源缺即不写；确需补写必须机读 `files.extra_attributed` 逐件 `path`+`reason`+`authorization`。`SKILL.md` / `对标物映射.md §2.1` / `批量迁移校验.md §2.1` 三处收敛；`RC-07` 改为调用 `v3_alignment()`（未登记 / 缺授权 / 未选中 pair 有新增 / basename 掩盖 → 红） | `wp2_extra_attributed_red.json`（4/4 `AssertionError`：未登记、`authorization=none`、未选中 pair 新增、basename 掩盖多路径）；`wp2_extra_attributed_green.json`（2/2 PASS） |
| **D-WP2-6** | 器械假红 | preflight 轮询至 providers 可用 + activeAgentId 非空（≤60s / 3s 间隔，`agent_ready` 入证据）；`PF-07` 下移判据（`preflight.agent.ok` 或 `turn.session.agent == eureka`） | `wp2_instrument_red.json` / `wp2_instrument_green.json` |
| **D-WP2-7** | 器械假红 | `RC-09` 指纹收窄为 `.trae/{rules,skills,agents}` + `.opencode` 全树；`.trae/specs|documents` 显式排除（`real.excluded` / `exclude_reason`） | 同上 |
| **D-WP2-8** | 器械假红 | `execute()` 恒重建夹具；`meta.reset={applied, mode: explicit|auto}` | 同上（脏夹具残留清理用例） |

**离线回归（不依赖 dev）**：

- `--red-first`：**38/38**（`criteria_count=38`，RED 全 `AssertionError`，GREEN 全 PASS）。
- `--wait-redgreen`：RED 7/7 + GREEN 3/3（D-WP2-1 判据未回归）。
- `--instrument-selftest`：RED 3/3 + GREEN 3/3。
- `wp2_extra_attributed_redgreen.py`：RED 4/4 + GREEN 2/2。

## 二、三案 verdict（本轮 = 未执行；历史口径保留）

| 案件 | 本轮（c 轮） | 历史（b 轮 2026-11-03） | 修复后预期 |
|---|---|---|---|
| case-1（`--reset --write`） | **NOT RUN**（资源门 blocked） | PASS 38/38（`ses_e624fa111ffevEymRlkKnT3dww`，156.6s） | PASS（D-WP2-6/7 去假红后应更稳） |
| case-2（`--reset --token`） | **NOT RUN**（资源门 blocked） | FAIL 36/38（RC-07 行为面红 + RC-09 器械假红；`ses_e62480095ffekouV3wYmYsmWn6`，134.7s） | 若 agent 不补写额外骨架，或补写并机读登记+授权 → PASS；若仍补写且未登记 → **产品红**（按事实登记，不伪造） |
| case-3（`--expect-failure refuse`） | **NOT RUN**（资源门 blocked） | PASS 38/38（`ses_e6250c73fffe1UOmW8rgtP3VNv`，37.3s） | PASS（D-WP2-8 自动 reset 后独立） |

## 三、资源门与共享面（本轮）

- **资源门 BLOCKED**：起 dev 前 avail 9076.7MB → 300s 轮询内峰值 **9688.4MB**，始终 < 10000MB；按委派 §0 **不 spawn dev、不出手**，三案未执行。证据 `wp2_w2c_resource_gate.json`（21 个采样点全量）。
- **未起 dev-22**：5195 / 9355 / 23355 全部空闲（无本执行者实例）；无需清理。
- 共享面只读探测：核 4096 owner **36228**（`/api/health` 200 `healthy:true`）、桥 8770 owner **39560**（`/healthz` 200，`kernelChannel=up`）、人类 Cherry 23333 owner **38440**；**均未重启**。
- `GET :4096/skill` = 200，52 条，含 `eureka-migration`（`trae-to-opencode-migration` 亦在）。
- provider / activeAgent 未探测（需 dev-22 CDP，未起）。

## 四、建议追加行（FC2 表）

| 判据 | 工作包 | 独立证据（本轮） | 三值 | 说明 |
|---|---|---|---|---|
| **FC2** | WP2 | `wp2_extra_attributed_red.json`（4/4）/ `wp2_extra_attributed_green.json`（2/2）/ `wp2_instrument_{red,green}.json` / `wp2_real_migration_redfirst.json`（38/38）/ `wp2_w2c_resource_gate.json`（BLOCKED）/ `wp2_real_migration_status.json#round_20261103_c` | **未闭合** | D-WP2-9 产品面与 D-WP2-6/7/8 器械均已修复并有红先证；**三案端到端复跑因资源门 blocked 未执行**，case-2 修复后 verdict 仍无本轮证据。按三值纪律：**不得以离线红绿替代 FC2 收口**，也不得判产品红。 |
| **FC5** | WP5 | 既有 §十六/§十七（本轮未触碰） | 已闭合 | 不变 |

## 五、下一入口

1. GL 复核本轮的 skill B8 三处收敛与 `v3_alignment()` 判据（如需并入 `assertions.md` 已在 §六 登记）。
2. **资源余量恢复（建议 ≥10000MB）后**，按同序复跑三案（各 ≤300s，全程 `--offset 22`；`--reset` 对三案均生效，case-3 亦自动 reset）：
   - `--execute --offset 22 --reset --write`
   - `--execute --offset 22 --reset --token`
   - `--execute --offset 22 --expect-failure refuse`
3. case-2 verdict 按「不补写 / 补写+机读登记授权 / 补写未登记」三分：前者绿，末者**产品红**（登记到 note，不伪造）。

## 六、与既有 §十八 的关系

- 既有 b 轮结论（case-1/case-3 PASS、case-2 FAIL、FC2 未闭合）**不变**，本轮不覆盖历史证据。
- 本轮新增唯一事实：**修复面已完成且红先证成立**；端到端证据仍缺（资源门），故 FC2 仍 `未闭合`，f29 仍 `未闭合`。
