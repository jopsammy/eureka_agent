# f45-custom-agent · 测试基座（P14）

> 归属：f45 执行期 B1 · P14 叶（测试基座）。**只写 `test_reports/f45_custom_agent/**`。**
> 当前状态：**基座草案**。7 条 recipe 的 manifest/registry 已落盘（结构可解析），script 为 **P0–P3 骨架**；
> **未启动任何 dev/PTY/CDP、未跑正式测试、未宣称 PASS**（未跑 = `UNDECIDABLE`）。

## 目录结构

```
test_reports/f45_custom_agent/
├─ README.md                 # 本文件
├─ channelA/                 # 通道 A（过饱和机械化）证据落点（P1..P13 单测入口）
├─ mdlt/
│  ├─ README.md              # MDLT 运行说明 / recipe 清单 / 参数化 / promotion 路径
│  ├─ gh_lib_f45.py          # 参数化 CDP 库（env/offset 注入端口；不硬编码 9413/5253）
│  ├─ recipes.yaml           # 7 条 recipe 草案注册表（version 1.0.0, status=draft）
│  ├─ manifests/             # 7 条 manifest（结构闸门 hard 可解析）
│  ├─ scripts/               # P0–P3 剧本骨架（不执行；调用即 UNDECIDABLE）
│  ├─ coverage/              # 设置页逐栏/逐选项/逐按钮覆盖清单模板
│  └─ _verify_manifests.py   # 纯静态结构自检（解析，不跑 recipe）
└─ runs/                     # run-scoped 证据根（每次 run 一个唯一子目录）
```

## 边界（硬）

- 本基座：不改 `test_entry_adapter.py`、不改 `.opencode/skills/mdlt-machinery`、不改产品代码。
- recipe/manifest 草案放本目录；晋升到 canonical registry 属 B6（FC12），不在 P14。
- 不按进程名/端口模糊清理；不碰共享核/桥。

## 与四锚的对应

- FC11（通道 A 全绿 + 红先证）→ `channelA/`。
- FC12（7 recipe PASS）→ `mdlt/`。两通道全绿才进入人类活测（FC13）。
- 判据语义/证据契约：`spec.md §三` / `checklist.md §一/§六`。
