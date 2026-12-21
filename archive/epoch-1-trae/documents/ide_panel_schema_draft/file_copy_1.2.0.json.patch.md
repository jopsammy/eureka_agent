---
timestamp: "2026-12-05 12:00:00"
issue_id: "模块8-20261205-02-staging"
status: "待分析"
related_files:
  - "d:/eureka_agent/public/schema/ide_panel/ipc.schema.json"
affected_modules: ["模块8", "模块0（cherry 主进程）"]
---

# ide_panel IPC 契约 1.1.0 → 1.2.0 补丁（ide-panel:file-copy）· staging

> **性质**：staging 草案，供主线程经 **s0601 + Geass + 人类批准** 将
> `public/schema/ide_panel/ipc.schema.json` 升版 1.2.0 时机械套用。
> **本文件不改 `public/**`**；权威契约变更由 Geass 落盘。
> **变更档**：`.trae/documents/20261205_模块8_IDE文件复制粘贴重命名.md` §2.2/第三章步骤 2。
> **语义版本**：MINOR（纯新增通道 + definitions，向后兼容；既有 1.1.0 通道不变）。

## 一、版本注释

`ipc.schema.json` 顶层 `$comment`：

```diff
-  "$comment": "@version 1.1.0",
+  "$comment": "@version 1.2.0",
```

`description` 可选补一句（不改语义，仅登记）：

```diff
  ... 根 schema 主体 = oneOf 信封 { channel, payload, result? }：channel 判别 handler；
+ 1.2.0 追加 ide-panel:file-copy（内部复制粘贴：sources→destDir，重名自动改名）。
```

## 二、在 `definitions` 内新增三个定义

插入位置：`definitions` 对象内、`UnwatchRootsResponse` 之后（`}` 关闭 definitions 之前），
与既有 `XxxRequest` / `XxxResponse` 风格一致。

```json
"FileCopyEntry": {
  "type": "object",
  "additionalProperties": false,
  "required": ["source", "dest"],
  "properties": {
    "source": { "type": "string", "minLength": 1, "description": "被复制源绝对路径（'/' 分隔）。" },
    "dest": { "type": "string", "minLength": 1, "description": "复制落点绝对路径（'/' 分隔；冲突时已自动改名）。" }
  },
  "description": "单个复制条目（源 → 落点）。"
},
"FileCopyRequest": {
  "type": "object",
  "additionalProperties": false,
  "required": ["sources", "destDir"],
  "properties": {
    "sources": {
      "type": "array",
      "minItems": 1,
      "maxItems": 100,
      "items": { "type": "string", "minLength": 1 },
      "description": "待复制源绝对路径清单（1..100；每项非空）。"
    },
    "destDir": { "type": "string", "minLength": 1, "description": "目标目录绝对路径（须为已存在目录）。" }
  },
  "description": "ide-panel:file-copy 请求（sources 复制到 destDir）。"
},
"FileCopyResponse": {
  "type": "object",
  "additionalProperties": false,
  "required": ["copied"],
  "properties": {
    "copied": {
      "type": "array",
      "items": { "$ref": "#/definitions/FileCopyEntry" },
      "description": "成功复制的条目清单（与 sources 同序；重名时 dest 为改名后路径）。"
    }
  },
  "description": "ide-panel:file-copy 响应。适用错误码：INVALID_PAYLOAD（数量/路径非法、destDir 不在受管根内、目录复制进自身/后代）/ NOT_FOUND（destDir 或 source 不存在、destDir 非目录）/ IO_ERROR（其它 IO 失败）/ GATE_LOCKED（evaluateForPath(destDir) 锁定——零写入）。"
}
```

> 注：`oneOf` 内可直接把 `FileCopyEntry` 展开为内联 `items` schema（等价），但推荐
> 抽成独立 definition 以便后续复用与契约测试定点引用。

## 三、在根 `oneOf` 追加一个分支

插入位置：`oneOf` 数组末尾（当前最后一个分支为 `ide-panel:read-file-binary`，在其后追加）。

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["channel", "payload"],
  "properties": {
    "channel": { "type": "string", "const": "ide-panel:file-copy" },
    "payload": { "$ref": "#/definitions/FileCopyRequest" },
    "result": { "$ref": "#/definitions/FileCopyResponse" }
  }
}
```

并在该分支前补 `,`（JSON 数组分隔符）。追加后 `oneOf` 末尾形如：

```json
    {
      ... "const": "ide-panel:read-file-binary" ...
    },
    {
      "type": "object",
      "additionalProperties": false,
      "required": ["channel", "payload"],
      "properties": {
        "channel": { "type": "string", "const": "ide-panel:file-copy" },
        "payload": { "$ref": "#/definitions/FileCopyRequest" },
        "result": { "$ref": "#/definitions/FileCopyResponse" }
      }
    }
  ]
```

## 四、契约测试转绿条件

`cherry-studio-v1.9/src/main/services/idepanel/__tests__/idePanelContract.test.ts` 已追加
`describe('ide_panel 契约 1.2.0 —— ide-panel:file-copy（PENDING Geass 1.2.0 …）')`：

- 本补丁落盘（`$comment` 1.2.0 + 三定义 + oneOf 分支）后，该 describe 内：
  - 「合法信封」expectValid 转绿；
  - 「sources 空数组 / 元素空串 / 缺 destDir」expectInvalid 由「channel 未登记」转为
    「命中 FileCopyRequest 约束」而拒绝（终态语义正确）。
- 既有 66 用例逻辑不变，仍全绿。

## 五、错误码适用面（对照 IDE_PANEL_ERRORS）

| 错误码 | 触发面 |
|---|---|
| `IDE_PANEL_INVALID_PAYLOAD` | sources 数量越界 / 元素空串 / source 非绝对路径 / destDir 非绝对路径 / destDir 不在 watched∪tracked 根内 / 目录复制进自身或后代 |
| `IDE_PANEL_NOT_FOUND` | destDir 不存在或非目录 / source 不存在 / 复制过程中源消失 |
| `IDE_PANEL_IO_ERROR` | destDir 访问失败 / 门控求值失败 / cp·copyFile 其它 IO 失败 |
| `IDE_PANEL_GATE_LOCKED` | `evaluateForPath(destDir).locked === true`（门控锁定，零写入） |

> `watchedRoots ∪ trackedRoots` 皆空（watcher 降级）时**不阻断**：记录 `logger.warn` 后允许本地复制。
