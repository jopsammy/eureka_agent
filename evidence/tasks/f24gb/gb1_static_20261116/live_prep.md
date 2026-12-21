# GB-LIVE prep（2026-11-16）· 窗口 / 依赖 / 前置门清单

> **状态：未执行。** 本文件只做 GB2 live 的**准备工作清单**（offset / 依赖 / 前置门 / 资源 / 清理），**不启 dev、不注入、不跑任何 live case**。
> **不宣称** GB2 启动 / B2 / RT2 / A2 / GB1 / CP-GB-final 闭合。
> 依据：`AGENTS.md §4.13（v46 + F40）/§4.15/§4.16`；`topology.md §6.2/§十三`；`checklist.md §九`。

---

## 一、状态声明

| 项 | 状态 |
|---|---|
| GB2 live | **未启动**（人类本轮明确「GB2 live 仍不启动」） |
| 本文件性质 | **prep 清单（静态）**，`executed=false` |
| dev 实例 | 未启动 |
| CDP / 注入 | 未执行 |
| 共享核 4096 / 桥 8770 | 未触碰（只读事实面） |
| offset 领用 | **本批未领用**（清单列出候选，不登记占用） |

---

## 二、offset / 端口候选（领用前须复核，不在本批占用）

| offset | vite | cdp | api | 备注 |
|---:|---:|---:|---:|---|
| 45 | 5218 | 9378 | 23378 | 历史车道 A 分片窗口 |
| 46 | 5219 | 9379 | 23379 | 历史环境级 BLOCKED（W2 记录） |
| 47 | 5220 | 9380 | 23380 | 历史 f24gb 主力窗口（多次领用/释放） |
| 48 | 5221 | 9381 | 23381 | 历史 RT2 窗口 |

**纪律**：
- 领用前查 `test_reports/instances/OFFSET_REGISTRY.md` + `test_reports/runtime_ports*.json` + **实际 LISTEN owner** 三源对账。
- 避开 f17 保留段（offset 1–10）。
- CDP 只连本实例口（9333+N），**不连 baseline 9333**。
- 禁 `Select -First 1` 判 owner；IPv4/IPv6 双栈去重。
- 共享核 4096 / 桥 8770 **只读 attach**；需要重启/替换 → `cross-branch-coordination` 协同，不得单方执行。

---

## 三、依赖（inject 调度门）

```
prep（窗口/前置门，无静态依赖）
      │
      ├── GB-A1（静态入口 + 证据 schema）✅ 本批完成骨架
      ├── GB-B1（136/65/18 注册表 + 双向对账）✅ 本批完成骨架
      └── GB-RT1（98 案 schema）✅ 本批完成骨架
      │
      ▼
inject 调度门（prep + 三组静态产物齐备）
      │
      ├── GB-A2（L3–L5 live/SI）
      ├── GB-B2（136 点五段链执行）
      └── GB-RT2（98 案拒绝/收敛）
```

- prep/inject 是**调度门**，不是独立 WP、不计 MIS 顶点。
- 同窗口内 A2 → B2 → RT2 **串行**；多窗口（offset 隔离）可并行，但须各自 preflight。
- 本批三组静态骨架已完成，**inject 门在“静态产物”侧已具备**；但 **GB2 仍不启动**（人类授权边界）。

---

## 四、前置门（14 项，不过门不注入）

| # | 检查 | 通过判据 | 当前（本批） |
|---|---|---|---|
| 1 | instance_ownership | offset 归属与登记一致 | 未领用 |
| 2 | ports_match_spectrum | vite=5173+N / cdp=9333+N / api=23333+N | 未启动 |
| 3 | ports_owned_live | 三口实际 LISTEN | 未启动 |
| 4 | owner_matches_instance | owner PID = 本实例 runtime | 未启动 |
| 5 | human_cherry_untouched | 人类 Cherry 23333 owner 不变 | 未触碰 |
| 6 | kernel_api | 核 `/api/...` 200 | 未连接 |
| 7 | agent_api | eureka agent API 200 | 未连接 |
| 8 | route_agents | `#/agents` 可达 | 未连接 |
| 9 | textarea_ready | textarea > 0 且 send enabled | 未连接 |
| 10 | madoka_eureka | 真实 UI 开 `madokaEnabled=true` | 未执行 |
| 11 | provider_model_key | provider/model/apiKey 齐（模型 ID 固定 `deepseek-flash`） | 未验证 |
| 12 | avail_floor | ≥6144MB | 当前 14.0GB（其他时刻须复测） |
| 13 | probe_rss | 探针 RSS <1GB | 未运行 |
| 14 | instance_rss | 实例 RSS <1GB | 未启动 |

> **已知 fixture 缺口（本批不修，登记）**：
> - X1 实例 agent `model=''`（未绑定模型）→ 发送被阻（D10 显式 model 不受影响）。修法 = 测试实例 userData `agents.db` 单行 model 绑定，或 f24gb `fixture_prepare` 建显式 model 会话（`ledger/f24_d10_review_brief.md §九`）。
> - X2 `onboarding-completed` key 恒 null（dev 直起不置位，D-T5 stale）→ 共享 `pw_e2lib.prepare` 硬门误判。推荐 f24gb-local `fixture_prepare`（不改共享/产品）。
> - preflight 建议新增 `instance_agent_model` 检查（空 → `BLOCKED(instance_agent_model_unbound)`）。

---

## 五、墙 / 资源 / 清理（live 时强制）

- 单步 30s；单案 ≤120s；整轮 ≤300s；stall 30s；动作为-读回 10s 无变化 = `step_timeout` 早停。
- spawn 门：`FreePhysicalMemory ≥ 7,500,000 KB`；`avail ≥ 6144MB`；本进程 RSS <1GB。
- 重载运行器例外（仅 cherry renderer-browser / web typecheck）：`--rss-limit-mb 1536 --approval-ref <ref>`（人类审批）；不得再高；`BLOCKED` 不得改写 PASS。
- 清理：只按本窗口 launcher/runtime PID 树 `taskkill /PID <pid> /T /F`；**禁按名/端口模糊杀**；`finally` 落 `orphans.json`。
- 无可见窗：py `creationflags=0x08000000`；node `windowsHide`。

---

## 六、live 前必须解决的阻断（owner）

| # | 阻断 | 六值 | owner | 最小下一步 |
|---|---|---|---|---|
| P-1 | B03-D10 产品红（E28 归属补发 vs turn settle 竞态） | FAIL | 模块0 U0 `_backfill_ownership_publish` + cherry `EurekaAgentService.handleSubagentStart` | 产品修复（本支线不改码）；桥受控重启需协同 |
| P-2 | X1/X2 fixture（模型未绑定 / onboarding key 漂移） | BLOCKED/D-T3/D-T5 | GB-B lead | `fixture_prepare`（f24gb 内，零共享改） |
| P-3 | 长窗 11 条 / 共享面 2 条 / 缺探针 3 条 | BLOCKED | GB-B lead | 分片入口已建（`run_long_shard_offset.py`）；SI 私面 24096/28770 需配给 |
| P-4 | `mapping_verified=false` + 18 孤立路径 | 未验证 | GB-B + R-05/GN-004 | 独立复核 |
| P-5 | RT 98 案 `NOT_RUN` | 未执行 | GB-RT lead | GB-RT2 全案执行 |
| P-6 | `test_reports/f24/channelA/L0/{L0-a,L0-b}.txt` 曾误覆盖（D-T2/D-T3） | 登记 | GB-A lead | 不作为未污染基线使用 |

---

## 七、准备就绪判据（inject 放行）

- [x] 三组静态产物齐备（GB-A1 入口/schema、GB-B1 136/65/18、GB-RT1 98 schema）
- [x] 前置门清单与墙/清理纪律在案
- [ ] 人类显式授权启动 GB2（**未取得**）
- [ ] 资源窗 ≥7,500,000 KB 且 ≥6144MB（每次 spawn 前复测）
- [ ] offset 领用登记 + 三源对账
- [ ] P-1/P-2 阻断处置或残余接受（V-GB-2 逐条）
- [ ] SI 私面（如需要）配给

> 结论：**prep 结构完成，live 未执行。** GB2 启动权在人类；本批不越界。
