# 1-01 · FC10 视角差距清单（PKG 打包分发）

> 叶 F702 面-A · run=`20261124T_faceA_build02` · 2026-11-24（不重新构建）
> **纪律**：本清单**不宣称 1-01 / FC10 闭合**；三值/四值不混用。

---

## 一、FC10 闭合判据（原文引用，来自 `F702 spec.md §三`）

> **FC10 PKG 打包分发闭合**：`1-01a–h 全过`；干净机安装→启动→配 provider/model/key→发消息→流式→停止→会话树全通；签名有效；≥2 家 AV 不误报；卸载残留 0、升级保留配置。

**FC10 总判 = `未闭合`**（仅 1-01a 部分达；b/c/d/e/f/g/h 均未闭合）。

## 二、1-01a–h 各自状态（一句话 + 阻塞/证据）

| 子点 | 语义 | 三值 | 一句话状态 |
|---|---|---|---|
| **1-01a** | 构建流水线与产物骨架 | **部分达**（构建产物已出；**可复现性 PASS(结构口径)**；整体仍属 1-01 未闭合项） | 已产 `out/`(3001)/`dist/win-unpacked/`(267)，结构等价 PASS、版本 1.9.13 一致、全量 sha256 在案；但**规范门 `npm run build:unpack` 仍红**（模块12 TS6133）。 |
| **1-01b** | 核二进制内嵌与路径解析（**门后**，触 `OpenCodeKernelManager.ts`） | `未闭合`（门后未触） | launcher 侧核内嵌/路径解析属门后子点，本轮**未触碰**；依赖 D1 令牌/R15 冻结。 |
| **1-01c** | Python 桥运行时冻结/内嵌 | `BLOCKED(needs_build_window/cleanroom)` | 冻结方案（默认 embeddable）与骨架在案；真实冻结产物 + 干净机「无系统 python 起桥 `/healthz` 200」**未执行**。 |
| **1-01d** | 首启向导 provider/model/key（**门后**，触 renderer onboarding） | `未闭合`（门后未触） | 属门后 renderer onboarding，本轮**未触碰**；配置模板若入 public 须 s0601。 |
| **1-01e** | 签名证书 | `BLOCKED(cert_human_external)` | 证书=人类外部密钥（C1–C3 未提供、C5 待裁）；`cert_ready_checks.ps1` 已就绪，真签名与 `rc=0(全 Valid)` 绿侧未执行。 |
| **1-01f** | AV 免误报 + 卸载/升级 | `未闭合`（未执行） | ≥2 家 AV 扫描、卸载残留 0、升级保留配置**均未执行**；当前产物未签名（与 1-01e 联动）。 |
| **1-01g** | 干净机安装/运行验收 | `BLOCKED(cleanroom)` | 全新 Win profile/VM 的「安装→启动→配→发→流式→停止→会话树全通」**未执行**（无干净机环境）。 |
| **1-01h** | 发行冒烟 E2E 金路径 | `未闭合`（未执行） | 经唯一入口 `test_entry_adapter.py` 的冷启→向导→发送→终态→停止黄金路径**未执行**（依赖门后 + 发行包）。 |

## 三、FC10 未闭合项（聚合）

1. **1-01a 规范门红**：模块12 `ClusterTreeNode.tsx:41` TS6133（`canTerminateLifecycle`）——pre-existing、归属他线，本叶不改；当前安装产物仅 gate-bypassed 路径可得。
2. **1-01b/d 门后未触**：执行门（R15 收口 + F701-a 形式校验）未过前不得触产品 launcher/renderer。
3. **1-01c**：冻结产物 + 干净机起桥未证（`BLOCKED(needs_build_window/cleanroom)`）。
4. **1-01e**：签名证书未到位（`BLOCKED(cert_human_external)`）。
5. **1-01f/g/h**：AV/干净机/发行冒烟均未执行。
6. **残差（不阻塞，原值保留）**：逐字节可复现 = accepted residual；naming-source residual 1 例（leader 裁 X 豁免，可被推翻）。

> **结论**：FC10 **未闭合**；本清单仅陈述差距，不作闭合声明。
