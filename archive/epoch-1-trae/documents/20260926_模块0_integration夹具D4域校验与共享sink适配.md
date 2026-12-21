---
timestamp: "2026-09-26 05:40:00"
issue_id: "模块0-20260926-03"
status: "已完成"
related_files:
  - "d:/eureka_agent/tests/integration/test_contract_anchor_chain.py"
  - "d:/eureka_agent/tests/integration/test_gn004_chain.py"
affected_modules: ["模块0"]
---

# integration 夹具适配：D4 域校验冲突 + session 共享 sink 断言污染（T8① 回归对账发现）

> 来源：f13 T8 ① 回归总对账（subagent ζ1，`test_reports/t8_recon/00_汇总.md`）报 integration 2 红；主线程波普尔之剑归因复核（单跑/联跑对照实验）后扩充为 3 项测试资产失配。
> 定性：**全部为非本批引入的测试资产缺陷**（u0_governance_consumer.py mtime=2026-09-24，D1/DK 批未触碰），非产品缺陷。

## 第一章：问题分析

### 问题现象（三项）

1. **contract geass 用例红（确定性）**：`test_contract_anchor_chain.py::test_contract_chain_geass_dispatch` 上交被拒 `rejected: target_domain`（:57）。
2. **gn004_chain 用例红（语境依赖）**：全目录/联跑语境红（ζ1 报 :134 `accepted` 账本空；主线程联跑复现于 :150 `结论回传次数异常: 2`），**单跑绿（53.6s）**。
3. **anchor homura 用例红（语境依赖，疑 flake）**：ζ1 全目录跑绿、主线程双文件联跑红——非确定形态。

### 根因分析（逐条实证归因）

1. **D4 硬准 vs 夹具纪律的结构性冲突（设计冲突，非误伤）**：D4 硬准（案19 实证驱动、人类裁决落地，2026-09-24）要求 contract 型 target 必须在 `public/{schema,interface_stub,config_template}` 内，域外拒收；集成夹具纪律（test 文件 :10-11）**严禁** target 指向 public/**（防真实修改受保护契约），假契约放 `probe-targets/` → 必被拒。两条各自正确的规则直接冲突。`u0_governance_consumer.py:1099` 预留的 `_CONTRACT_TARGET_DOMAIN_ROOT` 测试注入口正是为此设计（「仅测试注入隔离域根」）。
2. **session 级共享 sink + 硬计数断言的隔离缺陷**：conftest `bridge` fixture 为 **session 级**，`_ConclusionSink.received` 全会话共享；`test_dual_submissions_no_crosstalk`（GN-004 型 ×2）的结论回传进入同一 sink → `test_gn004_chain.py:150` 的 `len(received)==1` 硬计数在多文件语境必然被污染。单跑独占 sink 故绿。ζ1 报的 :134 形态同为 session 级共享状态下的用例间时序干扰。
3. anchor 型红形态待单跑定性（疑 LLM 执行时序 flake——真实核+真 LLM 链，TERMINAL_TIMEOUT 420s）。

### 影响范围

仅 tests/integration 测试资产；产品行为（D4 拒收）已被模块0 单测钉死为预期（`test_u0_governance_submission.py:1223`），不动。

## 第二章：修复方案

- **① contract geass**：测试注入 `_CONTRACT_TARGET_DOMAIN_ROOT` 隔离域根（tmp_path），假契约放 `隔离根/public/schema/` 下，target 用该绝对路径——D4 校验通过且真实 public/ 零触碰（两规则同时满足）；finally 还原注入口。
- **② gn004_chain**：`:150` 硬计数断言改为按 `submission_id` 过滤后计数（`mine == 1`），`:152` 取 `mine[0]`——断言口径从「全局 sink 计数」改为「本 sid 结论恰好一条」。
- **③ anchor 型**：先单跑定性——flake 则登记观察项不硬修（LLM 行为层，L6 边界）；确定性红则另档处理。
- **替代方案（否决）**：给 D4 校验加集成沙箱放行通道——削弱生产安全校验服务测试，方向性错误，否决。
- **风险评估**：①② 均为测试资产内聚修改，零产品面影响；注入口 finally 还原防串扰其他用例。

## 第三章：实现步骤

- [x] 1. 红归因锚：ζ1 两跑一致红（`t8_recon/integration.txt`）+ 主线程单跑/联跑对照（gn004 单跑绿 53.6s / 联跑红 :150；contract 确定性红 :57；anchor 红归因锚 `t8_recon/anchor_solo.txt` = Homura assistant tool 调用后 busy 420s 至终）
- [x] 2. 修 ① contract 夹具注入隔离域根（第一轮 tmp 域外仍卡 executing——Geass 授权域按工程根解析实证；改 `REPO_ROOT/probe-targets/itest-domain/public/schema/` 后单跑 37.3s 绿）
- [x] 3. 修 ② gn004 sink 断言按 sid 过滤（:150-152 改 `mine == 1` 口径）**+ 追加根因修复**：`:134 账本空`形态实因前序函数级 fixture（test_fault_injection :186 / bridge_stack_factory teardown）把全局 `_SUBMISSION_STORE` 复位为 `SubmissionStore(None)`=**默认生产路径**——受理事件不落 session store_path；两文件 4 处用例开头加 `_repin_store` 重钉（幂等防御）
- [x] 4. anchor 型定性 + 处置：**非 flake**——单跑确定性 420s 超时；根因 = conftest `anchors_dir` 隔离到 tmp **域外**，核权限按 cwd(REPO_ROOT) 解析域外写入需权限请示，而 fixture 未注入 signal_gateway → question_card 降级跳过（请示被吞）→ Homura 死等；修复 = `anchors_dir` 迁 `REPO_ROOT/sandbox/itest-anchors/`（sandbox/** 在核 allow 域④b 实证）→ 单跑 27.4s 绿
- [x] 5. 复跑：三用例单跑（contract 37.3s ✓ / gn004 53.6s ✓ / anchor 27.4s ✓）+ **全目录终跑 15 passed + 1 skipped（coldstart 哨兵 skip = 设计行为）384.6s 全绿**（`t8_recon/integration_final.txt`）——integration 相对 T0 零劣化口径恢复

## 最终结果（rules-6 §5.3 必填）

- **实际修改**（全部测试资产，零产品面）：
  - `tests/integration/test_contract_anchor_chain.py`：新增 `_repin_store` 防御（3 用例调用）；geass 用例改注入 `_CONTRACT_TARGET_DOMAIN_ROOT` 隔离域根（`probe-targets/itest-domain/public/schema/`，try/finally 还原）。
  - `tests/integration/test_gn004_chain.py`：用例开头重钉 store；:150-152 sink 断言改按 submission_id 过滤计数。
  - `tests/integration/conftest.py`：session bridge fixture `anchors_dir` 从 tmp 域外迁 `REPO_ROOT/sandbox/itest-anchors/`。
- **测试结果**：修复前 ζ1 全目录 2 failed / 主线程联跑 3 failed → 修复后单跑全绿 + 全目录 15 passed + 1 skipped 全绿；T8 ① 回归总对账最终 = 全套件零劣化（main 1328+8s / renderer-browser 182 / u6 6 / m8 59 / m9 203+2s / m10 270 / 契约 114 / integration 15+1s / typecheck 44·23 零新增）。
- **经验教训**：①「 fixture teardown 复位为 None」在 `SubmissionStore(None)`=默认生产路径语义下是污染源而非清理——全局态复位必须显式指回消费者路径（本次 `_repin_store` 防御即此）；②核权限按 cwd 解析的模型下，**任何测试沙箱选址必须落在工程根 allow 域内**（tmp 域外 + 请示吞没 = 死等，两例：Geass executing 卡、Homura busy 卡）；③归因必做对照实验——ζ1「同根因」转述经单跑/联跑对照证伪了一半（gn004 红与 target_domain 无关）。
- **留 C4 复核的既有坑（未扩范围）**：`test_fault_injection` 执行期间受理事件会写入 `_DEFAULT_EVENTS_PATH`（默认生产路径）——harness 既有行为，本次未改，登记待 C4/H2 评估。

## 第四章：预期效果

- 验证方式：`python -m pytest tests/integration -q` 全目录 = 除 coldstart 哨兵 skip 外零红（相对 T0 零劣化口径恢复）。
- 回滚方案：两测试文件改动逐行还原（纯测试资产）。
