# 取数命令（逐层计数 / 三证据面 / 记录）

> 全部只读：sqlite 用 `mode=ro`；guard 账本按行读 JSON；不起进程、不联网。
> 路径变量以 `fix_r3_live` 为例；换 artifact 只改 `$ART`。

```powershell
$ART = "D:\eureka_agent\test_reports\f34\w1_live\fix_r3_live\T3\result.json"
$EV  = "D:\eureka_agent\test_reports\f34\w1_live\fix_r3_live\T3\guard\events.jsonl"
$DB  = Join-Path $env:USERPROFILE ".local\share\opencode\opencode-dev.db"
```

## 1. 逐层计数表（推荐：一条命令出表）

```powershell
python D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\analyze_t3_strict.py `
  --artifact $ART `
  --json-out D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\fix_r3_live_strict.json `
  --md-out   D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\fix_r3_live_layered_table.md
```

输出字段：

- `T3_1.required_layers` / `missing_layers` / `under_min_layers`
- `T3_1.layers[]`：`{layer, sessions, terminated_sessions, evidence{arbitration,kernel_terminal,projection}, evidence_total, meets_min}`
- `T3_1.excluded_terminated_session_ids`（子树外，不计证据）
- `T3_1.legacy`（旧口径 `layers >= depth` 对照）
- `T3_2.*` / `T3_4.*`

## 2. 守卫账本证据面（arbitration）

```powershell
python -c "import json;rows=[json.loads(l) for l in open(r'D:\eureka_agent\test_reports\f34\w1_live\fix_r3_live\T3\guard\events.jsonl',encoding='utf-8') if l.strip()];print([{'sessionId':r.get('sessionId'),'eventId':r.get('eventId'),'status':r.get('status')} for r in rows if r.get('kind')=='arbitration' and r.get('status')=='terminated'])"
```

## 3. 核真值证据面（kernel_terminal）

> 判定：`part.state.metadata.cancelReason.terminal` 存在，**或** assistant `message.error.name` 以 `AbortedError` 结尾。

```powershell
python -c "import sqlite3,json,os;db=os.path.expanduser(r'~/.local/share/opencode/opencode-dev.db');c=sqlite3.connect('file:%s?mode=ro'%db.replace('\\','/'),uri=True);sids=['ses_e61ea0e5cffe6DWsy16C5j1NW1','ses_e61ea067affeNXtWUZKMeexoJs','ses_e61ea0636ffeiVrF1Kr1jVDdyt'];print({s:{'parts':[p for (p,) in c.execute('select id from part where session_id=?',(s,))],'aborted':[1 for (d,) in c.execute('select data from message where session_id=?',(s,)) if json.loads(d).get('role')=='assistant' and str(((json.loads(d).get('error') or {}).get('name')) or '').endswith('AbortedError')]} for s in sids});c.close()"
```

具体层证据明细（本包已跑）：

```powershell
python D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\db_evidence_probe.py
```

## 4. 子树与层号（父链真相源）

```sql
-- 只读打开：file:<db>?mode=ro
SELECT id, parent_id, title FROM session WHERE id IN (
  'ses_e61ea0e5cffe6DWsy16C5j1NW1',
  'ses_e61ea067affeNXtWUZKMeexoJs',
  'ses_e61ea0636ffeiVrF1Kr1jVDdyt',
  'ses_e61e9b8c6ffetU21kUmDO7tWVP'
);
```

层 = `depth(session) - depth(target)`（target depth=2）：
target layer0；两后代 layer1；同父兄弟与 target 同深度但**不在** target 子树内。

## 5. 主进程投影证据面（projection）

```powershell
python -c "import json;d=json.load(open(r'D:\eureka_agent\test_reports\f34\w1_live\fix_r3_live\T3\result.json',encoding='utf-8'));rows=d.get('events') or [];print([r.get('sessionId') for r in rows if r.get('kind')=='main_action_ok']);print(json.dumps(d['criteria']['attribution'],ensure_ascii=False))"
```

## 6. T3-2 取数（delivered / fallback / 裸父消息）

```powershell
python -c "import json;d=json.load(open(r'D:\eureka_agent\test_reports\f34\w1_live\fix_r3_live\T3\result.json',encoding='utf-8'));rows=d.get('events') or [];print('notifications',[(r.get('sessionId'),r.get('delivered')) for r in rows if r.get('kind')=='parent_notification']);print('skipped',len([r for r in rows if r.get('kind')=='parent_notification_skipped']));print('fallback',len([r for r in rows if r.get('kind')=='parent_notification_fallback']));print('parent_message',len([r for r in rows if r.get('kind')=='main_action_attempt' and r.get('action')=='parent_message']));print('T6',d['criteria']['T6_zero_parent_root_user_delta'])"
```

## 7. T3-4 取数（record + mismatch）

```powershell
python -c "import json;d=json.load(open(r'D:\eureka_agent\test_reports\f34\w1_live\fix_r3_live\T3\result.json',encoding='utf-8'));print(json.dumps(d['criteria']['attribution'],ensure_ascii=False,indent=2))"
```

## 8. 红先证 / 器械自检

```powershell
python D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\red_first_strict.py
# 产物：red_first_strict.json / RED_run.log / GREEN_run.log （split_red_green_logs.py 拆分）
```
