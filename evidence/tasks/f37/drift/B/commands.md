# 叶 B 复跑命令（只读取证）

> 环境：Windows PowerShell 5.1，工作目录 `D:\eureka_agent`。
> 纪律：全部为**单发只读**命令；无循环、无守护、无 spawn、无可见窗；单条 ≤120s，整轮 <5min（本扫描实际约 3min，均一次性命令，无长轮询）。
> 说明：运行期权限规则拒绝 `bash` 触碰 `public/**`、`.anchors/**`；对应取证改用 opencode 只读工具 `Read`/`Grep`/`Glob`（命令列在 §6 供人工在放行环境复核）。

---

## §1 生产者（谁写 anchor 块）

```powershell
# 生成器/模板/改写器中所有 anchor 块与写盘点
Select-String -Path "D:\eureka_agent\test_reports\f37\hsg\new_standard\tools\build_documents_v2.py" -Pattern 'anchor|FENCE|write_text|body.append\("#|body.append\("##|body.append\("```anchor"\)|return "\\n".join'
Select-String -Path "D:\eureka_agent\test_reports\f37\hsg\new_standard\tools\build_new_standard.py" -Pattern 'anchor|FENCE|write_text|doc_text'
Select-String -Path "D:\eureka_agent\test_reports\f37\hsg\h14\c\tools\gen_documents.py" -Pattern '```anchor|anchor_obj|json.dumps\(|append\(|置于文档末尾'
Select-String -Path "D:\eureka_agent\test_reports\f37\hsg\new_standard\tools\red_first_documents.py" -Pattern '```anchor|compose|write_text'
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\ui\live_snapshot.py" -Pattern '```anchor|_write_mutated_draft'
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\ui\h14_snapshot.py" -Pattern '```anchor|BLOCK|body_hash'
```

块位置实测（文档中部 vs 尾部）：

```powershell
Select-String -Path "D:\eureka_agent\test_reports\f37\hsg\new_standard\documents\S2_probe.md" -Pattern '```anchor'   # -> 27 行 / 全文 80 行
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\templates\anchor_doc_template.md" -Pattern '置于文档末尾|```anchor'
```

---

## §2 消费者（extract_l0 / parse_block / extract_blocks / body_hash）

```powershell
# 全仓调用点（py）
rg -n "extract_l0|parse_block|extract_blocks|extract_l0_text|body_hash" -g "*.py" D:\eureka_agent
# 或（无 rg 时）
Get-ChildItem -Path "D:\eureka_agent" -Recurse -Filter *.py | Select-String -Pattern 'extract_l0|parse_block|extract_blocks|extract_l0_text|body_hash'

# 定义与内部调用
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\extractors\l0_declared.py" -Pattern 'def extract_blocks|def parse_block|def extract_l0|def count_anchor_blocks|FENCE_OPEN|FENCE_CLOSE'
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\validators\anchor_validate.py" -Pattern 'def extract_blocks|def body_hash_of|blocks\[0\]|DOC-UNIQUE'

# 模块外唯一调用点
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\ui\live_snapshot.py" -Pattern 'extract_l0'
```

---

## §3 「文档头部声明」捕获层是否存在的反证（计数）

```powershell
$dirs=@(
 "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约",
 "D:\eureka_agent\modules\模块0_核适配层",
 "D:\eureka_agent\test_reports\f37",
 "D:\eureka_agent\.opencode\agents\Homura")
foreach($p in @('anchor-header','anchor_header','frontmatter','front matter')){
  $c=0
  foreach($d in $dirs){ $c += (Get-ChildItem -Path $d -Recurse -File -ErrorAction SilentlyContinue |
    Select-String -Pattern $p -SimpleMatch -ErrorAction SilentlyContinue | Measure-Object).Count }
  "$p = $c"
}
# 实测：anchor-header=0 / anchor_header=0 / frontmatter=0 / "front matter"=0
```

位置无关证据：`extractors/l0_declared.py:59-81`（逐行扫全文）、`validators/anchor_validate.py:744`（取 blocks[0]，不看行号）。

---

## §4 push / pull 签名与文本格式

```powershell
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\signal_api\push.py" -Pattern 'DEFAULT_PUSH_BUDGET|LINE_EXPECTATION|def item_line|def push\(|OK \||还有|def validate_push_card'
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\signal_api\pull.py" -Pattern 'def anchor_view|def anchor_view_json|def render_view'
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\signal_api\service.py" -Pattern 'class SignalService|def push_boundary|def pull|def check|def quorum_ok_for'
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\views\model.py" -Pattern 'def render_lines|还有'
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\core\fold.py" -Pattern '还有|note =|def build_card|def fold_constellation|def select_leaves'
Select-String -Path "D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\views\common.py" -Pattern 'VIEW_KINDS|DEPTHS|BOUNDARIES|FIELD_LEGEND'
```

---

## §5 模块0 注入链路

```powershell
Select-String -Path "D:\eureka_agent\modules\模块0_核适配层\u0_hsg_signal.py" -Pattern 'BOUNDARIES|HIGH_RISK_ACTIONS|_STATE|leaf_provider|def _injectable|def _queue_for_prompt|def push_boundary|def note_session_created|def _format_injection|def prepare_prompt|def on_governance_submit|def observe_kernel_event|def configure|cards\[:4\]|\[:12\]'
Select-String -Path "D:\eureka_agent\modules\模块0_核适配层\u0_http_bridge.py" -Pattern 'u0_hsg_signal|note_session_created|prepare_prompt|hsg_signal_injected|on_governance_submit|_handle_hsg_signal|EUREKA_HSG_SIGNAL|leaf_provider'

# leaf_provider 全部配置点（证运行期只由测试注入）
rg -n "leaf_provider" -g "*.py" D:\eureka_agent
```

---

## §6 Homura 11 条与 cherry 注入

```powershell
Select-String -Path "D:\eureka_agent\modules\模块2_状态投影引擎\agent_config\Homura\Homura_prompt.md" -Pattern '11 条硬规则|声明块|头部|末尾|位置'
# 两侧同文校验
(Get-FileHash "D:\eureka_agent\modules\模块2_状态投影引擎\agent_config\Homura\Homura_prompt.md" -Algorithm SHA256).Hash
(Get-FileHash "D:\eureka_agent\.opencode\agents\Homura\prompt.md" -Algorithm SHA256).Hash

Select-String -Path "D:\eureka_agent\cherry-studio-v1.9\src\main\services\OpenCodeKernelManager.ts" -Pattern "Homura|Homura_prompt|头部|末尾|位置|header|block"
```

---

## §7 public 契约（bash 被拒时用只读工具）

```powershell
# 若运行期放行 bash：
Select-String -Path "D:\eureka_agent\public\schema\anchor\*.json" -Pattern '"\$id"|@version|at most one fenced|additionalProperties|"required"'
Select-String -Path "D:\eureka_agent\public\schema\anchor\*" -Pattern 'position|header|头部|末尾|first line|top of file|placement'
# 实测 position/header 类 = 0 命中
```

只读工具等价（本次实际采用）：

- `Glob` `public/schema/anchor/*` → 6 个文件
- `Grep` path=`public/schema/anchor` pattern=`"\$id"|@version` → 各文件 `:3` / `:5`
- `Grep` path=`public/schema/anchor` pattern=`position|header|头部|末尾|first line|top of file|placement|before|after the` → `No files found`（0 命中）
- `Read` `public/schema/anchor/anchor.schema.json` → `:5` $comment、`:7` additionalProperties、`:190` claim additionalProperties、`:191-206` claim.required

---

## §8 时间墙 / 器械自检

- 全部命令为**一次性只读**（Select-String / rg / Get-FileHash / Read），无 while/sleep/轮询，无子进程 spawn，无窗口；单条实测 <5s，整轮 <5min。
- 器械自检：每条 `Select-String` 均返回命中行号（非空）；头部概念计数命令返回 0 是**确认空**（4 个 ASCII 词面均 0，且 Read 复核了 `extract_blocks` 与 `blocks[0]` 无位置约束）——不是超时/不可判定。
- 观测对象：静态源文件（tokenize/逐行匹配），非运行期，无「观测动作是否发生」的不确定性。
