# Batch A · F701_eureka-prokaryon 证据 hash 对齐报告

> 组级包：anchor-alignment ｜ 组：A ｜ Homura task_id：`ses_e081628feffewgyLJTdpOmJ2cJ`
> 写面：仅 5 篇文档顶部 anchor-header 内的 `claims[0].evidence[1].hash`。

---

## 一、概况

| 项 | 值 |
|---|---|
| 文件数 | 5（spec.md / topology.md / tasks.md / checklist.md / note.md） |
| claims | 5（每篇 1 claim） |
| 路径根 | `.eureka/.anchors/specs/F701_eureka-prokaryon/` |
| 改动文件 | 2（note.md / tasks.md） |
| 未改动文件 | 3（spec.md / topology.md / checklist.md） |
| 改动字段总数 | 2 |

---

## 二、基线（改前）

`files=5 claims=5 violations=2 block=2 warn=0 verdict=FAIL`，规则 `L-03`（evidence hash mismatch）：

| 文件 | 行 | pointer | 声明 old | 真实 computed |
|---|---:|---|---|---|
| `note.md` | 33 | `/claims/0/evidence/1/hash` | `sha256:e8b026d798be888476b74b51bc406344493891a7497b8d8dfba92229c772e093` | `sha256:029c5f17d33c3c180b9d89ee75e9a09e97fd2cc463f67f3ed20f4c7692636376` |
| `tasks.md` | 33 | `/claims/0/evidence/1/hash` | `sha256:202951e9818c1248fcba0ff1877d821daeed1523e60bdb8c6b6cba3ead18285e` | `sha256:a4e86487161de464bff90a40a9d85cf1b6d3bff85e74835d083cb6ed4b19c82a` |

---

## 三、改动清单（2 条）

| # | 文件 | 字段 | old | new（= computed） |
|---|---|---|---|---|
| 1 | `.eureka/.anchors/specs/F701_eureka-prokaryon/note.md` | `claims[0].evidence[1].hash`（ref=`.eureka/specs/F701_eureka-prokaryon/note.md`） | `sha256:e8b026d798be888476b74b51bc406344493891a7497b8d8dfba92229c772e093` | `sha256:029c5f17d33c3c180b9d89ee75e9a09e97fd2cc463f67f3ed20f4c7692636376` |
| 2 | `.eureka/.anchors/specs/F701_eureka-prokaryon/tasks.md` | `claims[0].evidence[1].hash`（ref=`.eureka/specs/F701_eureka-prokaryon/tasks.md`） | `sha256:202951e9818c1248fcba0ff1877d821daeed1523e60bdb8c6b6cba3ead18285e` | `sha256:a4e86487161de464bff90a40a9d85cf1b6d3bff85e74835d083cb6ed4b19c82a` |

两条 `computed == new`（见 `DIFF_SUMMARY.txt` / `HASH_A_post.json`）。

---

## 四、未改动（3 篇）

| 文件 | 原因 |
|---|---|
| `spec.md` | `evidence[1].hash` 与实际 `.eureka/specs/F701_eureka-prokaryon/spec.md` 一致（基线无 violation） |
| `topology.md` | 同上，一致，无需改 |
| `checklist.md` | 同上，一致，无需改 |

---

## 五、body_hash 清单（全部未变）

| 文件 | body_hash |
|---|---|
| spec.md | `sha256:139d3684ba82984372d0d2012ebeb32e55cc51a4445ec9ea285c97a656deee15` |
| topology.md | `sha256:43f67c18d0b83ff03688db932fba483f1221d34a9f03f9fc577875c75c8aab1e` |
| tasks.md | `sha256:ef792d1cfc870314c937a30e47d34b020f89da507af458e3e6694de0d5517977` |
| checklist.md | `sha256:979b936b9db00131100715fa9b91c4ef06c9cca115d85983c2f3d685cb68cc23` |
| note.md | `sha256:21a51e15cdd47eff7294cf71c6f031bab3cc562b047d629c3ade93d3ccd9f955` |

---

## 六、mtime 证据

| mtime | 文件 | 说明 |
|---|---|---|
| 2026-11-20T15:44:51 | tasks.md | 本次改动 |
| 2026-11-20T15:44:52 | note.md | 本次改动 |
| 2026-11-12T08:08:53 | spec.md / topology.md / checklist.md | 未动，保持原值 |

仅 note.md / tasks.md 的 mtime 为 2026-11-20；其余 3 篇仍为 2026-11-12T08:08:53。

---

## 七、validator 前后

| 阶段 | files | claims | violations | block | warn | hash_recomputations | verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| 改前（A_before） | 5 | 5 | 2 | 2 | 0 | 10 | **FAIL** |
| 改后（A_post） | 5 | 5 | 0 | 0 | 0 | 10 | **PASS** |

改后 `notes=5`：5 条 L-06 notes（`supersedes` 目标不在本批 → not judged），**非 warn、不阻断**。

---

## 八、根因

两处 evidence.ref（`.eureka/specs/F701_eureka-prokaryon/{note,tasks}.md`）**均存在**：

- `note.md` mtime = 2026-11-13T00:17:20
- `tasks.md` mtime = 2026-11-12T09:54:47

二者均晚于锚点 `asserted_at = 2026-11-12T08:08:53+08:00`，说明锚点钉的是**旧字节**，目标文件在断言后被编辑过 → **as-of 陈旧（stale as-of）**，**非文件缺失**。修正方式 = 按真实文件当前字节重算 sha256 回填声明值；不触碰正文与 body_hash。

---

## 九、三段交接

- **(1) 工程过程**：读 HASH_A_pre/post、DIFF_SUMMARY、MTIMES → 确认 2 处差异 → 由 Homura 子会话（`ses_e081628feffewgyLJTdpOmJ2cJ`）改 2 字段 → 复跑 validator。
- **(2) 交接状态**：**已闭合**（A 组范围内）。A validator PASS、block=0。
- **(3) 最终结果**：2 字段对齐、3 篇零改动、5 篇 body_hash 全未变；本组为组级对齐，不构成 F701/F37 全局闭合。
