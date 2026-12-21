# E3 批 2-A L2 配置落地验证（GET /config）

> 2026-10-05 F20 E3 全平齐四落点之「配置落地 + L2 对账」。运行核（手工 spawn，
> pid 20568，env 对齐 OpenCodeKernelManager.spawnKernel：剥离代理变量 +
> `NO_PROXY=*` + `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true`，
> cwd=`D:\eureka_agent`）的 `GET http://127.0.0.1:4096/config` 有效配置断言。
> 原始响应 = `e3_batch2_L2_config_raw.json`；逐条断言 = `e3_batch2_L2_assertions.txt`；
> 核 stdout = `e3_batch2_kernel_spawn.log`。

## 一、结果：**32/32 PASSED**

| 组 | 断言 | 结果 |
|---|---|---|
| 顶层 | `subagent_depth = 1000000`（原 999） | PASS |
| 六段 | agent 段含 eureka / general / explore / Geass / Homura / GN-004（explore 段为合并新增） | PASS |
| task | 六类型 `permission.task = {"*": "allow"}`（原 GN-004 为字符串形 `"allow"`、Geass/Homura 缺键） | PASS |
| GN-004 清剿 | `webfetch`/`websearch` 键已删；`write` 无裸 `*`/`**` 键 | PASS |
| GN-004 写面 | `sandbox/** allow` + `public/** deny`（红线经兜底展开），`read * allow` | PASS |
| 键序 | Geass.bash = `[public/** deny, sandbox/public/** deny, * allow, .anchors/** deny]`；Homura.bash = `[.anchors/** deny, * allow, public/** deny, sandbox/public/** deny]`；GN-004.bash = `[* allow, public/** deny, .anchors/** deny, sandbox/public/** deny]` | PASS |
| 兜底红线 | eureka/general/explore 的 write/edit/delete/bash × {public/**, .anchors/**, sandbox/public/**} 全 deny；bash 无 `sandbox/**` 宽拦截 | PASS |
| 属主例外 | Geass.delete public allow、Homura.delete .anchors allow、Geass.write public allow、Homura.write .anchors allow | PASS |

## 二、落地过程关键事实

1. **备份**：改前全局配置 `~/.config/opencode/opencode.json` →
   `evidence/opencode.json.bak-f20`（SHA256 `d7731b89…`，15756 B）。
2. **`--production-apply`**（Python 模块经 `importlib` 调 `apply_production_config`，
   绕 PowerShell 中文模块名编码坑）：CHANGED True，合并新增 explore 段。
3. **手工键修订（第一次，有缺陷→修正）**：初版误以 `merge_into_opencode(landed)`
   为 canonical——merge 的 `dict.update` 语义**保留陈旧键**，`sandbox/** deny`、
   `** allow` 等历史键随"canonical"写回，首轮 L2 仅 27/32（5 FAIL 全在 bash 键）。
   **修正**：canonical 改取 `compile_ruleset` 编译产物（eureka 的 bash 另叠加
   `_apply_protected_path_denies` 的 6 个路径变体键），陈旧键随整体替换清除；
   复核 `merge_into_opencode(landed) == landed` **幂等成立**（dev 托管方下次
   `applyMadokaProductionConfig` 收敛时零改写，手工键不会被冲掉）。
4. **落地后配置**：SHA256 `5bfc8a48…`（18452 B）。
5. **核重启**：taskkill 旧 pid（27220→11260→最终 20568），手工 spawn 环境对齐
   `spawnKernel`。dev（5173，pid 21044）全程未触碰；dev 后续 `ensureReady` 对
   本配置的覆写语义 = 保留 permission（`existingAgents` 展开 + 逐 agent
   `existingAgents.X?.permission ?? fallback`），不会回退本次落地。

## 三、登记的预期差（非 FAIL，生效条件已注明）

- **Homura/Geass prompt 削减条款残留在有效配置中**（`不执行 bash、不拉起其他
  代理、不访问网络`）——TS 源码（`OpenCodeKernelManager.ts`）已删，但 dev 主
  进程跑的是旧编译产物，prompt 覆写发生在 dev 下次 `ensureReady`（dev 重启或
  其判定的 config 变化触发）。届时条款自动消失。**GN-004 prompt 无削减条款**
  （`{file:…words.md}` 经核解析，内容实测干净）。
- **bash 前缀锚定不对称**（L1 已标定）：核 bash pattern 为整串前缀锚定正则，
  仅命中「以受保护路径开头」的命令；路径在命令中段不命中——声明层 U3 词法
  token 拦截为主防线，核侧 bash 红线为浅防线。L3 探针设计须按此分层预期。

## 四、复算命令

```
python -X utf8 C:/Users/jopsa/AppData/Local/Temp/opencode/e3_l2_assert.py
# （临时探针；正式探针资产待 L3 波次固化入 test_reports/）
```
