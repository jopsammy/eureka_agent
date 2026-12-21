# f26 WP7 · madoka 构成清单与显隐门控 —— 清单化 + 双向覆盖审计

> 执行叶：f26 WP7（Eureka Agent / cherry 渲染层只读审计 + 清单产出于证据域）。日期 2026-11-02。
> 规格锚：`.trae/specs/f26-mode-switch-system/spec.md` §〇.2（五组构成清单）/§〇.3（单一状态源 + 四门控层）、§三 f26-C5；`topology.md` §三 WP7/§八。
> 证据目录：`test_reports/f26/wp7_capability/`。

## 一、结论（工程过程）

本叶**不做显隐实现**（挂点后置、四层门控改动不在授权写面），而是把 §〇.2 的「代表性项」穷尽为**可机判清单**，
并建立「清单 ↔ 门控点」双向覆盖审计（清单每项必须回指门控点；门控点必须回指清单项）。

产物：

| 文件 | 内容 |
|---|---|
| `madoka_manifest.json` | 43 项，按五组枚举；每项 `id/group/label/gate_layer/gate_point/gate_kind` + `gate_anchor`（最小命中 token）/`impl_point`/`impl_anchor`/`gate_exempt`/`gate_note`；`open` 列表显式列出 30 个缺口 |
| `src/renderer/src/components/Eureka/__tests__/madokaManifest.wp7.test.ts` | jsdom + `node:fs`：合法性 / 双向覆盖 / 四层不漏层 / EXPECT_COVERAGE + 反事实 |
| `pytest.txt` / `red_first.txt` | 真实两跑输出 |

## 二、覆盖率（GREEN 实测）

```
total    = 43
covered  = 13   （gate_point ≠ MISSING）
gated    = 7    （covered 且非 gate_exempt：真受单一状态源/路由守卫控制）
exempt   = 6    （状态源本体/视觉件/挂点：自身即入口，不参与隐藏）
open     = 30   （gate_point = MISSING，显式登记，未静默当作已覆盖）
```

- **组分布**：UI 12 / CAPABILITY 16 / PROMPT 6 / CONTEXT 6 / OTHER 3。
- **门控层分布**（spec §〇.3 四层）：`main` 19 / `renderer` 16 / `kernel` 5 / `bridge` 3 —— **四层各 ≥1，清单不漏层**。
- **真门控 7 项**：`agents-route`、`route-guard`、`u6-global-gate`、`governance-render-family`、`ide-panel-dock`、`hsg-entry`、`bringup-montage`。
- **缺口 30 项**：核/桥/能力/提示词/上下文面**当前均无 madoka 显隐门控**（引擎在 chat 态仍全量存在），与 W0 审计 R7「构成清单→门控 WP7 未收口」一致。

## 三、测试（交接状态 = 已闭合；通道 A WP7 片）

| 项 | 结果 |
|---|---|
| GREEN（`pytest.txt`） | **11 passed / 11，exit 0** |
| 红先证（`red_first.txt`，`WP7_RED_FIRST=1`） | **1 failed / 10 passed，exit 1**（EXPECT_COVERAGE 反事实断言失败） |

命令：

```
python run_pnpm.py vitest run --project renderer src/renderer/src/components/Eureka/__tests__/madokaManifest.wp7.test.ts
```

### 断言设计（红先证友好）

- `validateManifest(model)` 纯校验器返回问题码：`group-missing / id-dup / bad-layer / bad-kind / gate-file-missing / gate-anchor-missing / gate-anchor-not-found / impl-file-missing / impl-anchor-not-found / open-mismatch / open-dup / open-has-gated`。
- 反事实 A：把某 `gate_point` 改成不存在路径 → 必须 `gate-file-missing`。
- 反事实 B：把某个 MISSING 项移出 `open` → 必须 `open-mismatch`。
- 反事实 C：把 `gate_anchor` 改成不存在 token → 必须 `gate-anchor-not-found`。
- `WP7_RED_FIRST=1`：T4 期望值偏移 +1 → 必失败（证明判据非恒真）。
- 行号仅作定位提示；命中判定**只看 token 是否在文件文本中**，避免行号漂移造成假红。

## 四、未闭合项（必须显式）

1. **挂点残余：C5 可能不可达**——`Sidebar.tsx:74` / `TabContainer.tsx:240` 未获授权，本叶未改动；WP6 开关本体仍依赖该两挂点。
2. **无 live 证据**：本叶只做静态清单↔门控覆盖；「chat 态逐项不可达（DOM 不命中）→ eureka 恢复」的 CDP 遍历（topology §三 WP7 / checklist §二）**未执行**。
3. **30 项 open 是真实缺口**：四层显隐门控尚未实现；本清单不声称已覆盖，`open` 计数即为缺口账本。
4. **清单完整性边界**：§〇.2 为代表性项；本清单按仓内可定位实现点补全到 43 项，但 U1~U6 每个 Unit 的内部子能力未逐函数展开（以所属层代表项记）；若上游要求逐 Unit 穷尽，需另立清单版本（语义版本号 `1.0.0`）。
5. **`typecheck:web` 受既有无关错误阻断**（`R2C1DetailSafe.r2c1.test.tsx` 缺 `clusterIso` 导出），非本叶产物。

## 五、禁区未触碰声明

`EurekaToggle.tsx` / `useToggleTransition.ts` / `madokaCore.ts` / `Sidebar.tsx` / `TabContainer.tsx` / `AgentNavbar.tsx` / `permissionModeTool.tsx` / `AgentModal.tsx` / `config/agent.ts` / i18n / `public/**` / `modules/**` / cherry 主进程 / alias 三文件 / `.trae/**` —— **均未改动**。
本叶仅：读源码（审计）+ 写 `test_reports/f26/wp7_capability/**` + 新增测试文件。

## 六、接续入口

- 门控实现批次按 `open` 列表逐层推进：renderer（`permissionModeTool`/`SoulModeSetting`/`AgentModal` eureka 选项）→ main（`EurekaAgentService`/`blackbox`/`multi-instance`）→ kernel（`agent.eureka`/三族注册/权限编译）→ bridge（桥 spawn/checkpoint）。
- C5 端到端（DOM 不可达 + 上下文保持）待挂点授权 + 通道 B MDLT。
