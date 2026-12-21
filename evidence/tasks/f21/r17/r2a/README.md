# F21 R17 批 lane R2a 证据索引——`SessionMessageService.e1e2abort.test.ts` ×1 红修复（main）

> 变更档：`.trae/documents/20261011_模块8_R17_e1e2abort修复.md`
> 结论一句话：**夹具-环境耦合缺陷（非产品缺陷）**——测试的「真实 LoggerService 绝对路径 vi.mock」在 `@logger` alias 替身生效后永久 inert ⇒ `hoisted.infoCalls` 恒空 ⇒ :185 断言纯红；夹具更新为 §4.9 现行替身单例 spy 后 **3/3 绿**；族 11/11；agents 面 617/619（2 红 = 既有基线同签名）；typecheck node rc=0。
> 纪律：§4.16（无窗 / 单跑 ≤5min / deadline / 收尾清理）；未启动 dev/核/桥；未动产品源码。

## 证据清单

| 文件 | 内容 |
|---|---|
| `red_repro.txt` | 修前复现：1 failed \| 2 passed，`:185:26 expected undefined to be truthy` |
| `family_pre.txt` | 修前族基线：10 passed \| 1 failed（唯一红 = 本例） |
| `probe_run.txt` + `probe_r2a_logger_capture.test.ts` | 根因探针：`A(vi.mock 绝对路径) captured=0 \| B(替身单例 spy) captured=1 \| getLogsDir=/mock/logs`（A/B 双机制同场对比；探针仓库内已删） |
| `redfirst_cf.txt` + `redfirst_counterfactual.test.ts` | 红先证反事实（`toBeFalsy()` 反向断言 ⇒ 期望 AssertionError）：实测 `expected [ …(2) ] to be falsy`，载荷 = 真实捕获条目（判据非恒真 + 捕获发生双证） |
| `green_target.txt` / `green_target_rerun.txt` | 修后正向：3/3 绿 ×2（稳定） |
| `family_post.txt` | 修后族全量：3 文件 / 11 例全绿 |
| `agents_post.txt` | `services/agents` 面：65 文件 / 619 例，63 passed / 2 failed（617P）——两红与 D5 改前隔离复跑逐字同签名（`e1e2:302:36` / `terminalFrame:330:31`）⇒ 既有基线零新增 |
| `typecheck_node.txt` | `tsgo --noEmit -p tsconfig.node.json --composite false`：rc=0 零输出 |
| `pre_recon_SessionMessageService.e1e2abort.test.ts` | 改前重建件（自本 lane 会话首次读取原文逐行重建；经 patch 模拟自校验：`transform(pre_recon) == current`，diff 恰为变更档 §4.3(3) 表列 3 处 hunk，零杂散——重建语义保真证据） |
| `sha256.json` | 改前重建 / 改后 / 反事实变体 / 探针 / vitest.config.ts / LoggerService 替身 六件 SHA256 |
| `run_r2a.py` | 跑批器（node 经 Python subprocess；无窗 `creationflags=0x08000000`；单跑 deadline ≤290s） |

## 复算命令

```powershell
# 目标文件（修后应 3/3 绿）
python -X utf8 test_reports/f21/r17/r2a/run_r2a.py green_target_rerun.txt SessionMessageService.e1e2abort
# 族全量（应 11/11）
python -X utf8 test_reports/f21/r17/r2a/run_r2a.py family_post.txt SessionMessageService
# agents 面（应 617/619，2 红 = 既有基线）
python -X utf8 test_reports/f21/r17/r2a/run_r2a.py agents_post.txt services/agents
# typecheck node（应 rc=0）
python -X utf8 test_reports/f21/r17/r2a/run_r2a.py tc-node typecheck_node.txt
```

## 未闭合项（如实登记）

1. **通道 B（MDLT live）不在本 lane 范围**（R17 批收口批统一 live 验证；dev 全停，禁自行启动）——本 lane 为纯 main 面测试夹具修复，无产品行为变更，live 面按批统一口径。
2. `services/agents` 面 2 红（`e1e2:302:36` / `terminalFrame:330:31`）为既有基线，非 R15R 四红之列，本 lane 零处置。
3. 惰性 `vi.mock(真实 LoggerService 绝对路径)` 同款残留另存于 `SessionMessageService.persist.test.ts` / `SessionService.test.ts` / `SessionService.e19.test.ts` / `SessionService.e62.test.ts` / `OpenCodeKernelManager.providersReadFailure.test.ts`（均无 logger 捕获断言 ⇒ 无害）；建议另案批量清理（本 lane 未动）。
