# -*- coding: utf-8 -*-
"""R2: extract eureka-project user messages, probe-filter, full candidate classify.

Read-only. Code-level wall (deadline). No long text persisted (<=80 chars in outputs).
Scope: sessions whose directory/path points to D:/eureka_agent, top-level (parent_id IS NULL),
human-facing agents (same set as gap analysis source C), dedupe by message id across two DBs.

Outputs (work files, internal for sampling):
  _work_all.json   : per-message {id, session, date, month, agent, text80, cls_auto, probe_tag}
  _work_dist.json  : monthly x class distributions + filter counters
"""
import sqlite3, os, json, re, datetime, time, hashlib

DEADLINE = time.time() + 285  # code-level wall (sec) for whole run

DBS = [
    ('opencode-dev.db', os.path.expanduser(r'~\.local\share\opencode\opencode-dev.db')),
    ('opencode.db', os.path.expanduser(r'~\.local\share\opencode\opencode.db')),
]
OUTDIR = r'D:\eureka_agent\test_reports\promo_research\q3_gap\extract\session'
os.makedirs(OUTDIR, exist_ok=True)

HUMAN_AGENTS = {'eureka', 'build', 'Lelouch', 'Lelouch-discuss', 'Lelouchomp',
                'Lelouchomp2', 'Lelouchomp2-s', 'lelouch-a', 'schneizel-b',
                'Entelechy', 'LelouchTest'}

def ro(path):
    con = sqlite3.connect('file:%s?mode=ro' % path.replace('\\', '/'), uri=True, timeout=60)
    con.execute('PRAGMA query_only=1')
    con.execute('PRAGMA busy_timeout=60000')
    t0 = time.time()
    con.set_progress_handler(lambda: 1 if time.time() - t0 > 120 else 0, 10000)
    return con

def need():
    if time.time() > DEADLINE:
        raise RuntimeError('DEADLINE_HIT')

# ---- classification rules -------------------------------------------------
PROBE_PATTERNS = [
    r'F02[A-Z0-9]', r'F20[A-Z0-9]', r'F13[A-Z]', r'F21[A-Z]', r'B6A\d', r'W5[A-Z]',
    r'T9-[A-Z]', r'E2-LIVETEST', r'R\d+V\d+S\d+-\d+',
    r'ping\s+-n', r'nonce=', r'OK-S-', r'OK-M-',
    r'只回复', r'逐字输出', r'逐个数到', r'每行一个数字', r'并发压力测试',
    r'负载轮', r'暗语', r'观测面探针', r'收口探测轮', r'数到\s*\d+',
    r'^\[治理回传\]', r'submission_id=', r'<task id=', r'<summary>Background task',
    r'请严格按(以下|下面)步骤', r'请调用一次\s*bash', r'请用\s*bash\s*工具运行命令',
    r'请依次做两件事', r'prompt\s*设为', r'step\s*1\s*\)',
    r'gen_storm', r'storm_probe', r'sleep\s*\(?\s*\d', r'time\.sleep',
    r'你是「工程\s*E」', r'rolewalk', r'skill_cross_branch', r'README_scene',
    r'WP\d+\s*真实迁移回合', r'^【F\d', r'随便在sandbox',
    r'请原样列出', r'请只回复一个字', r'只回复该暗语', r'只回复：?ok',
]
PROBE_RE = re.compile('|'.join(PROBE_PATTERNS), re.I)
FILLER_OPENINGS = (
    '分布式系统的一致性模型', '渲染管线的各个阶段', '内存分配器的分层设计',
    '时序数据库的存储引擎', '编译器优化的阶段划分', '网络拥塞控制的演进',
    '日志系统的结构性设计',
)
L2_RE = re.compile(
    r'请|帮我|要|去|做|实现|修|改|加|删|查|分析|解释|推进|继续|拆|合并|汇报|告诉|说清楚'
    r'|整理|对齐|复核|验证|跑|启动|接入|设计|规划|给出|输出|考虑|检查|找到|确认|看看'
    r'|加载|调用|授权|批准|同意|通过|否决|不要|别|不对|不是|停止|取消|错|纠正|应该|必须'
    r'|优先|重点|先|再|只|仅|范围|下一步|极限|最大化|收敛|重新|换|降级|撤回|回滚'
)
L3_RE = re.compile(r'？|\?|怎么|为什么|如何|什么|哪|是否|能不能|可不可以|对不对|好不好|吗|呢')
SHORT_CONFIRM_RE = re.compile(
    r'^(好|行|可以|继续|嗯|对|是|OK|ok|再来|确认|同意|没问题|收到|明白|了解|可以了|好的|对，|是，|嗯，|收到，|可以，|行，|继续[。！!]?|？|\?)$'
)
FILLER_RE = re.compile(r'权衡|设计|阶段|路径|协议|一致|吞吐|碎片|调度|复制|崩溃|延迟|窗口|内核|编译器|分配器')
NUMERIC_RE = re.compile(r'^[\d\s,，.。\n\r\t-]+$')

def classify(text, agent):
    t = (text or '').strip()
    if not t:
        return ('empty', 'empty')
    if '<task id=' in t or t.startswith('<summary>') or 'Background task completed' in t:
        return ('probe', 'tool_result_echo')
    if t.startswith('[治理回传]') or 'submission_id=' in t:
        return ('probe', 'governance_receipt')
    if any(t.startswith(o) for o in FILLER_OPENINGS):
        return ('probe', 'filler_essay')
    # long academic filler without directive density
    if len(t) > 400 and FILLER_RE.search(t) and not re.search(r'请|帮我|你|我|裁决|授权|继续|修改|改|修复', t):
        return ('probe', 'filler_essay_heuristic')
    if NUMERIC_RE.match(t):
        return ('probe', 'numeric_filler')
    if PROBE_RE.search(t):
        return ('probe', 'probe_regex')
    # non-probe: candidate decision
    if SHORT_CONFIRM_RE.match(t):
        return ('human_L3', 'short_confirm')
    has_l2 = bool(L2_RE.search(t))
    has_l3 = bool(L3_RE.search(t))
    if has_l2 and len(t) >= 8:
        return ('human_L2', 'directive')
    if has_l3:
        return ('human_L3', 'question_or_short')
    if len(t) <= 6:
        return ('human_L3', 'very_short')
    return ('human_other', 'statement_no_directive')

def iso(ms):
    try:
        return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).isoformat()
    except Exception:
        return None

def main():
    sids = {}          # session_id -> (dbname, agent, parent, directory, time_created, title)
    per_db = {}
    for name, path in DBS:
        need()
        con = ro(path); cur = con.cursor()
        cnt = 0
        q = ("SELECT id, agent, parent_id, directory, time_created, title FROM session "
             "WHERE (directory LIKE 'D:/eureka_agent%' OR path LIKE 'D:/eureka_agent%')")
        for sid, agent, parent, directory, tc, title in cur.execute(q):
            if sid in sids:
                continue
            sids[sid] = (name, agent, parent, directory, tc, title)
            cnt += 1
        per_db[name] = {'sessions_seen': cnt}
        con.close()

    # top-level human sessions + null-agent top-level (reported separately)
    top_human = {sid for sid, v in sids.items() if v[2] is None and v[1] in HUMAN_AGENTS}
    top_null = {sid for sid, v in sids.items() if v[2] is None and v[1] is None}
    per_db['top_human_sessions'] = len(top_human)
    per_db['top_null_sessions'] = len(top_null)

    # messages: dedupe by message id across DBs
    msgs = {}  # mid -> dict
    for name, path in DBS:
        need()
        con = ro(path); cur = con.cursor()
        q = ("SELECT m.id, m.session_id, m.time_created FROM message m "
             "JOIN session s ON m.session_id=s.id "
             "WHERE (s.directory LIKE 'D:/eureka_agent%' OR s.path LIKE 'D:/eureka_agent%') "
             "AND m.data LIKE '%\"role\":\"user\"%'")
        n = 0
        for mid, sid, tc in cur.execute(q):
            if mid in msgs:
                continue
            meta = sids.get(sid)
            if not meta:
                continue
            if sid not in top_human:
                continue
            msgs[mid] = {'id': mid, 'session_id': sid, 'time': tc, 'agent': meta[1]}
            n += 1
        per_db[name + '_user_msgs_kept'] = n
        con.close()

    # null-agent top-level user messages (secondary, not in main count)
    null_msgs = set()
    for name, path in DBS:
        need()
        con = ro(path); cur = con.cursor()
        q = ("SELECT DISTINCT m.id FROM message m JOIN session s ON m.session_id=s.id "
             "WHERE (s.directory LIKE 'D:/eureka_agent%' OR s.path LIKE 'D:/eureka_agent%') "
             "AND s.parent_id IS NULL AND s.agent IS NULL AND m.data LIKE '%\"role\":\"user\"%'")
        for (mid,) in cur.execute(q):
            null_msgs.add(mid)
        con.close()

    # fetch first text part per message
    dbmap = {n: ro(p) for n, p in DBS}
    def fetch_text(mid, dbname):
        con = dbmap[dbname]; cur = con.cursor()
        try:
            q = ("SELECT data FROM part WHERE message_id=? "
                 "AND data LIKE '%\"type\":\"text\"%' ORDER BY time_created LIMIT 3")
            for (pd,) in cur.execute(q, (mid,)):
                try:
                    o = json.loads(pd)
                except Exception:
                    continue
                if o.get('type') == 'text' and o.get('text'):
                    return o['text']
        except Exception:
            pass
        return ''

    records = []
    for i, (mid, m) in enumerate(msgs.items()):
        if i % 500 == 0:
            need()
        dbname = sids[m['session_id']][0]
        txt = fetch_text(mid, dbname)
        short = (txt or '').replace('\r', ' ').replace('\n', ' ').strip()
        cls, tag = classify(txt, m['agent'])
        dt = iso(m['time'])
        records.append({
            'id': mid,
            'session': m['session_id'],
            'date': (dt or '')[:10],
            'month': (dt or '')[:7],
            'agent': m['agent'],
            'text80': short[:80],
            'text_len': len(txt or ''),
            'cls_auto': cls,
            'probe_tag': tag,
            'sha1': hashlib.sha1((txt or '').encode('utf-8', 'ignore')).hexdigest()[:12],
        })
    for c in dbmap.values():
        c.close()

    # distributions
    months = sorted({r['month'] for r in records if r['month']})
    dist = {'months': {}, 'classes': {}, 'probe_tags': {}}
    for r in records:
        dist['months'].setdefault(r['month'], {})
        dist['months'][r['month']][r['cls_auto']] = dist['months'][r['month']].get(r['cls_auto'], 0) + 1
        dist['classes'][r['cls_auto']] = dist['classes'].get(r['cls_auto'], 0) + 1
        dist['probe_tags'][r['probe_tag']] = dist['probe_tags'].get(r['probe_tag'], 0) + 1

    out_all = {
        'generated_at': iso(int(time.time() * 1000)),
        'filter': {
            'db_sessions_seen': per_db.get('opencode-dev.db', {}).get('sessions_seen', 0),
            'db2_sessions_seen': per_db.get('opencode.db', {}).get('sessions_seen', 0),
            'top_human_sessions': len(top_human),
            'top_null_sessions': len(top_null),
            'user_msgs_top_human': len(records),
            'null_agent_user_msgs_secondary': len(null_msgs),
        },
        'dist': dist,
        'records': records,
    }
    with open(os.path.join(OUTDIR, '_work_all.json'), 'w', encoding='utf-8') as f:
        json.dump(out_all, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUTDIR, '_work_dist.json'), 'w', encoding='utf-8') as f:
        json.dump({'filter': out_all['filter'], 'dist': dist}, f, ensure_ascii=False, indent=2)

    print(json.dumps(out_all['filter'], ensure_ascii=False, indent=2))
    print('classes:', json.dumps(dist['classes'], ensure_ascii=False))
    print('months:', json.dumps(dist['months'], ensure_ascii=False))
    print('probe_tags:', json.dumps(dist['probe_tags'], ensure_ascii=False))

if __name__ == '__main__':
    main()
