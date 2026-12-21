# QUERIES · f34 C-f34-3 Cherry 主行动（可复算）

```powershell
$D = "D:\eureka_agent\test_reports\f34\w1\cherry_mainaction_20261104"
```

## 1. 四路同帧 / 记录

```powershell
python "$D\build_evidence.py"
python -c "import json;d=json.load(open(r'$D\canonical\terminalAttribution_records.json',encoding='utf-8'));print(d['four_paths']);print(d['record'],d['mismatch'],d['terminatedBy'])"
```

## 2. 分析 + 红先证 + 自检

```powershell
python "$D\analyze_cm.py" --base "$D\canonical" --dom-file "$D\canonical\dom_reobserve.json"
python -c "import json;d=json.load(open(r'$D\canonical\analysis_cm.json',encoding='utf-8'));print(d['red_green_ok'],d['selfcheck_ok'],d['child_verdict'],d['root_verdict'])"
```

## 3. 核 DB 中的 record（只读 SQL）

```powershell
python -c "import sqlite3,json,os;c=sqlite3.connect('file:'+os.path.expanduser('~/.local/share/opencode/opencode-dev.db').replace('\\','/')+'?mode=ro',uri=True);f='trm_d0a95a5f-b4bf-4b22-b655-3c0d2bffdf4e';print([ (r[0],r[1]) for r in c.execute('SELECT id,session_id FROM part WHERE data LIKE ?',('%'+f+'%',))])"
```

## 4. 映射（Cherry agents.db 只读）

```powershell
python -c "import sqlite3;c=sqlite3.connect('file:'+r'D:/eureka_agent/test_reports/instances/dev-40/userData/Data/agents.db'.replace('\\','/')+'?mode=ro',uri=True);print(list(c.execute('SELECT id,agent_session_id,parent_session_id FROM sessions WHERE agent_session_id IN (?,?)',('ses_e5a04d198ffe6dp2nqhmG3KUaE','ses_e5a04ea13ffeEwQfkVcb5z35sF'))))"
```

## 5. 样本 A 主行动 403

```powershell
python -c "import json;rows=[json.loads(l) for l in open(r'$D\canonical\CASE_ROOT\guard\events.jsonl',encoding='utf-8') if l.strip()];e=[x for x in rows if x.get('kind')=='main_action_fallback'][0];print(e['httpStatus'],e['errorCode'],e['detail'])"
```

## 6. 现场复跑（需 dev-40，avail ≥6144，1234 FREE）

```powershell
python "$D\launch_dev33.py"            # start_dev offset 40（脚本名历史保留）
python "$D\snapshot_env.py"
python "$D\conductor_cm.py" --case all
python "$D\cleanup_dev40.py"
```
