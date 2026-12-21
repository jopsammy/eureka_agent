# R14 运行报告（BLOCKED）

> 生成：2026-11-17T09:56:23 · 叶：R14-RUN · 纪律：G0(lelouch) → popper-sword → popper-sword-coding
> 基线：`R13.5c`（n=21） · 有效样本：**0**

## 1. 结论

- campaign 判定：**BLOCKED(resource_avail_low)**。
- 触发点：F40 唯一入口 smoke 案（1 case）执行 10.76s，系统可用内存 **6067.3 MB < 6144 MB**，适配器在**注入前**
  按 §4.13/§4.16 资源门中止；未产生任何 R14 样本。
- **附加观测（归因补充）**：同轮 smoke progress 记录 CDP `WinError 10061`（9393 未就绪），dev stdout 仍有
  `Redux store not ready` / kernel session list HTTP 400；因此本轮是「资源下探 + CDP 未就绪」双条件，
  资源充足也未必能注入。重跑前须加 CDP 就绪门（见 §6）。
- 依据 R14_RUN_SPEC §6 与任务边界：「F40 前置失败 → BLOCKED，清理，不重试」。

## 2. 环境与可比性

| 项 | 值 |
|---|---|
| offset / tag | 60 / dev-60 |
| 实例端口 | vite 5233 / cdp 9393 / api 23393 |
| 共享面（只读 attach） | bridge 8770（owner 30180）→ prokaryon kernel 23336（owner 29576） |
| 记录位 | 4096（未监听）、23333（人类 Cherry，未运行）——未触碰 |
| 不触碰 | dev-58 PERSIST（5231/9391/23391）、Homura UI 28548、隔壁 dev 8688/34464 |
| 模型 | served model id = `deepseek-flash`（v47 固定） |
| 基线 | R13.5c（B_render p50 190.6 / A_main p50 118.9 / preflight p50 36.0 / D_commit p50 132.2） |

**口径偏差（已登记）**：spec 期望「共享核 4096」，实测 4096 未监听；共享桥 8770 的 `kernel_base_url`
明确指向 `http://127.0.0.1:23336`（prokaryon）。因此本轮的「共享核」= 23336，只读 attach，
owner 前后不变（30180 / 29576）。该偏差影响跨轮可比性（共享核实例不同），已写入 R14 残余。

## 3. R14-A/B/C/D 四值

| 项 | 判定 | 原因 |
|---|---|---|
| R14-A | **BLOCKED** | 资源门（未注入）；观测面本身可用（pf_* 腿 + bridge 读合并计数） |
| R14-B | **BLOCKED** | 资源门（未注入）；观测面本身可用（mirror_probe branch/ageMs） |
| R14-C | **UNDECIDABLE** | `layout_hash` / `label_count` 未插桩 → 布局等价性不可证；无等价证明不计收益 |
| R14-D | **UNDECIDABLE** | G8 finish 词表未冻结；`commit_seq_len` / longtask 未采集 |

`D_total < 300ms`：**UNDECIDABLE(no_samples)** —— 不是 FAIL，也不是 PASS。

## 4. 红先证

`r14/redfirst.json`：19/19 通过（RED=反事实不通过，GREEN=正向通过）。覆盖：
A 无机制不得 PASS；B 未触发尾条件不得 PASS；C 1px 漂移破坏同构；D 缺 finish / 伪 sid / seq 计数。
**口径注**：本叶 red-first 用「值不等于 PASS」的反事实（非 `AssertionError`），与设计 §4.3 的 AssertionError 口径有差异；19/19 + GREEN 可证非恒真，但登记为 D-T1 口径残余。

## 5. 清理

- 只按自起 PID 树 `taskkill /T /F`（launcher/electron/vite + 端口 owner）；**不按名杀**。
- 实例三口全部 closed；共享 8770(30180) / 23336(29576) 前后一致；4096 / 23333 始终未监听。
- 清理 verdict = **PASS**；清理后 avail = 10468 MB。

## 6. 最小补证清单（供父层/后续轮）

1. 释放 ≥1 GB 常驻内存或在宿主空闲窗口重跑（dev-60 自身 ≈4.1GB；相邻 dev-58 ≈1.1GB；opencode 宿主 ≈5.5GB）。
2. **CDP 就绪门**：重跑前确认 9393 可连、Redux/store ready、kernel session list 200；否则先 `BLOCKED(cdp_not_ready)`。
3. 重跑：`--start-dev` → 就绪门 → `--smoke` → `--cases 5 --case-start 1`（共 21 case，每批 ≤5min）。
4. R14-C：探针增加 `layout_hash`（label 最终坐标稳定哈希）+ `label_count`，否则 C 恒为 UNDECIDABLE。
5. R14-D：冻结 G8 finish 词表；采集 `commit_seq_len` 与 longtask；G5 用桥/核双端点三时点（600ms 间隔）。

## 7. 未闭合声明

本报告为运行叶自述，**未通过 GN-004 独立复核**，不宣称 f34 闭合 / R14 达标。
`BLOCKED` / `UNDECIDABLE` **未证明不是失败**；所有 PASS 类结论本轮均未产生。
