# 复算查询（f34 T3 live 逐层样本）

> 全部只读：核 sqlite `mode=ro`、guard 账本 JSONL、artifact JSON。不联网、不起进程。

```powershell
$D   = "D:\eureka_agent\test_reports\f34\w1\t3_live_layered_20261103"
$ART = "$D\T3\result.json"
$EV  = "$D\T3\guard\events.jsonl"
$HB  = "$D\T3\guard\heartbeat.json"
$DB  = Join-Path $env:USERPROFILE ".local\share\opencode\opencode-dev.db"
```

## 1. 逐层计数表（T3-1 strict）

```powershell
python D:\eureka_agent\test_reports\f34\w1\t3_strict_20261103\analyze_t3_strict.py `
  --artifact $ART --json-out "$D\live_layered_strict.json" --md-out "$D\live_layered_table.md"
```

关键字段：`T3_1.required_layers` / `missing_layers` / `under_min_layers` /
`T3_1.layers[].evidence_total` / `meets_min` / `terminated_sessions`。

实测：`required_layers=[0,1]`、`missing_layers=[]`、`under_min_layers=[]`、
layer0 `evidence_total=2`、layer1 `evidence_total=4`（`terminated_sessions=2`）⇒ `ok=true`。

## 2. T3-2（delivered / 零裸父消息 / 禁用 fallback）

```powershell
python -c "import json;d=json.load(open(r'$ART',encoding='utf-8'));print(json.dumps(d['criteria']['T6_zero_parent_root_user_delta'],ensure_ascii=False));rows=d['events'];print('notifications',[(r.get('sessionId'),r.get('delivered')) for r in rows if r.get('kind')=='parent_notification']);print('skipped',len([r for r in rows if r.get('kind')=='parent_notification_skipped']));print('fallback',len([r for r in rows if r.get('kind')=='parent_notification_fallback']));print('parent_message',len([r for r in rows if r.get('kind')=='main_action_attempt' and r.get('action')=='parent_message']))"
```

实测（`live_layered_strict.json`）：`notifications=3 / delivered_count=3 / all_delivered=true`、
`skipped=0 / fallback=0 / parent_delta=0 / root_delta=0 / parent_message_calls=0` ⇒ `T3_2.ok=true`。

## 3. T3-4（回归）

```powershell
python "$D\run_regression_live.py"
```

实测：`pytest_all_f34 exit=0` / `vitest_main_action_server exit=0` /
`vitest_regression exit=0` / `typecheck_node exit=2（仅既有 R9BusContract.test.ts:140 基线）`。

`fix_r3_live` 真实 main-action 样本复算：

```powershell
python -c "import json;d=json.load(open(r'D:\eureka_agent\test_reports\f34\w1\t3_live_layered_20261103\red_first_live_layered.json',encoding='utf-8'));print(json.dumps(d['t3_4_sources'],ensure_ascii=False,indent=1))"
```

实测：`fix_r3_live` → `guard/failed/arbitrated` + `mismatch=false` ⇒ `ok=true`；
`guard_map`（human）→ `human/cancelled/human_terminated` + `mismatch=true` ⇒ `ok=false`（正确区分）。

## 4. 器械自检 + 红先证两跑

```powershell
python "$D\red_first_live_layered.py"
```

## 5. 三方证据面（核 DB / guard / 心跳）

```powershell
python "$D\collect_live_evidence.py"
```

## 6. 核 DB 直查（会话 + 终止）

```powershell
python -c "import sqlite3,json,os;db=os.path.expanduser(r'~/.local/share/opencode/opencode-dev.db');c=sqlite3.connect('file:%s?mode=ro'%db.replace('\\\\','/'),uri=True);sids=['ses_e61741b49ffekvd3dVhkSI3lzW','ses_e61740152ffeuAdMleg85G65pp','ses_e6173f612ffeuDNjyrW82l3Va0','ses_e6173ea2fffehQpl0WTV6jO4SG','ses_e6173ec16ffe17DUAqvJIWsw5e'];print([(s,)+c.execute('select parent_id,agent from session where id=?',(s,)).fetchone() for s in sids]);print({s:[json.loads(d).get('error',{}).get('name') for (d,) in c.execute('select data from message where session_id=?',(s,)) if json.loads(d).get('error')] for s in sids[2:]});c.close()"
```

## 7. guard 账本（终止顺序 / 归因 / 父通知）

```powershell
python -c "import json;rows=[json.loads(l) for l in open(r'$EV',encoding='utf-8') if l.strip()];[print(r.get('status'),r.get('sessionId'),'depth',r.get('depth'),'silence',r.get('silenceMs'),'src',(r.get('cancelReason') or {}).get('source'),'reason',(r.get('cancelReason') or {}).get('reason'),'delivered',(r.get('result') or {}).get('deliveredToParent')) for r in rows if r.get('kind')=='arbitration' and r.get('status')=='terminated'];print('notifications',[(r.get('sessionId'),r.get('delivered')) for r in rows if r.get('kind')=='parent_notification'])"
```
