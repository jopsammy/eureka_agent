# 锚点声明块示例（anchor/v1 · 文档级唯一块）

> **归属**：f37/homura-s-gun W1 · H-01（schema / 示例草案）
> **性质**：**合成示例**，用来说明 `anchor/v1` 的文档形态与字段组合；**不声明任何真实任务的闭合**，其中 actor / subject / 证据均为演示值。
> **schema**：`test_reports/f37/hsg/h01/draft/anchor.schema.json`（草案；正式落位须 CH-HSG-2 = s0601 + Geass + 人类）。
> **scope 真相源**：`modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml`。本文件 `scope` 用 canonical 形 `f37/homura-s-gun`；schema 只做字符串格式约束，**不复制注册表枚举**。

## 一、本文件演示什么

1. **一份文档只有一个 fenced anchor 块**（本文件正文即证据/说明；块是机器接口）。
2. **`claims[]` 至少两条**，本文件覆盖 `closure` 与 `craft` 两类。
3. **`asserted_by` 与 `authority` 分离**：前者是断言者（agent），后者是认证者（human / gn004）。
4. **`generation` / `supersedes`**：closure claim 演示第 2 代修正（`supersedes` 指向第 1 代 id，字符串），craft claim 演示第 1 代（`supersedes: null`）。
5. **`valid_until` 三选一**：closure 用 `seq`，craft 用 `time`；闭合类不得永久有效（L-05）。
6. **`body_hash`**：本文件**剔除整个 anchor 块（含围栏行）后**正文的 sha256，UTF-8 + LF 归一化。因此：改正文 → `body_hash` 变；只改块内文本 → `body_hash` 不变。

## 二、正文与块的边界

- 正文承担：背景、验证过程、证据引用、未闭合项、接续入口（人类/agent 阅读面）。
- 块承担：结构化 claim（机器读取面）。任何结论若不在块内，就不构成可校验的声明。
- 证据引用必须显式（路径/事件 id + `sha256:` 哈希）；**禁止把自身注记当证据**（L-08），证据是否存在/哈希是否匹配由 L-03（H-02）判定。

## 三、演示用证据

- `test_reports/f37/hsg/h01/REPORT.md`：字段表、分工表、三值状态。
- `test_reports/f37/hsg/h01/red_first.json`：红先证两跑与 body_hash 两跑证明。

## 四、未闭合说明（演示）

本示例文件本身不闭合任何真实 checkpoint。真实锚点的 `authority` 必须由 human / gn004 给出，`rule_engine` / `system_auto` 永不足以支撑闭合类 claim（L-04）。

## 五、声明块（全文唯一，置于文档末尾）

```anchor
{
  "schema": "anchor/v1",
  "scope": "f37/homura-s-gun",
  "claims": [
    {
      "id": "f37.hsg.h01.example.closure",
      "subject": {
        "kind": "checkpoint",
        "id": "C-HSG-2-demo"
      },
      "claim_type": "closure",
      "asserted_status": "未闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-drafter"
      },
      "generation": 2,
      "supersedes": "f37.hsg.h01.example.closure.g1",
      "status": "declared",
      "body_hash": "sha256:629dcbf45d4738f0f2faf626a64b621cf964a7676a1404d2b844eabd0319a596",
      "evidence": [
        {
          "kind": "report",
          "ref": "test_reports/f37/hsg/h01/REPORT.md",
          "hash": "sha256:cdf79198846e24f8c5aa06d2a33a68558c1aa7b6bb59a332606337d5d8cb2343"
        },
        {
          "kind": "test",
          "ref": "test_reports/f37/hsg/h01/red_first.json",
          "hash": "sha256:754432b0a9626e09885007fbf7eee196899d07a3d9920d16cc89c844395f71ba"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "example-human",
        "decided_at": "2026-10-30T08:00:00Z"
      },
      "valid_until": {
        "seq": 10200
      },
      "provenance": "declared",
      "asserted_at": "2026-10-30T07:50:00Z"
    },
    {
      "id": "f37.hsg.h01.example.craft",
      "subject": {
        "kind": "document",
        "id": "test_reports/f37/hsg/h01/REPORT.md"
      },
      "claim_type": "craft",
      "asserted_status": "已记录 body_hash 剔除块规则",
      "asserted_by": {
        "kind": "agent",
        "actor": "h01-drafter"
      },
      "generation": 1,
      "supersedes": null,
      "status": "declared",
      "body_hash": "sha256:629dcbf45d4738f0f2faf626a64b621cf964a7676a1404d2b844eabd0319a596",
      "evidence": [
        {
          "kind": "test",
          "ref": "test_reports/f37/hsg/h01/red_first.json",
          "hash": "sha256:754432b0a9626e09885007fbf7eee196899d07a3d9920d16cc89c844395f71ba"
        }
      ],
      "authority": {
        "kind": "gn004",
        "actor": "gn004-example",
        "decided_at": "2026-10-30T08:05:00Z"
      },
      "valid_until": {
        "time": "2026-11-30T00:00:00Z"
      },
      "provenance": "declared",
      "asserted_at": "2026-10-30T07:50:00Z"
    }
  ]
}
```
