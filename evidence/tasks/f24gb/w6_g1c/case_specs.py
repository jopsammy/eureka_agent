# -*- coding: utf-8 -*-
"""W6-G1c: migration registry for the 11 B2 case probes.

Each entry records:
  - the exact hardcoded baseline anchors (file:line from the w6g1b audit),
  - the text substitutions the runner applies (original files stay untouched),
  - the runtime module patches (for shared CDP / kernel / cherry-db libs),
  - the wall plan (structural shards; 700s is NOT extended here),
  - a disposition: migrated | partial | not_migratable.

No oracle (verdict / assertion) is changed by this registry.
"""
from __future__ import annotations

# --- exact literals found in the audited sources -----------------------------

M3_OLD_HINT = 'connect_page(url_hint="5173")'
M3_OLD_DEADLINE = "DEADLINE = 240"

BB6_OLD_CDP = 'CDP = "http://127.0.0.1:9333"'

MDLT_OLD_KERNEL = 'KERNEL = "http://127.0.0.1:4096"'
MDLT_OLD_BRIDGE = 'SHARED_BRIDGE = "http://127.0.0.1:8770"'
MDLT_OLD_TBP = "TEST_BRIDGE_PORT = 18770"
MDLT_OLD_OUT = 'OUT = ROOT / "test_reports" / "f23" / "live" / "e5b3"'
MDLT_OLD_DEADLINE = "DEADLINE_S = 270"

G1B_OLD_BASE = 'BASE = "http://127.0.0.1:4096"'
G1B_OLD_E = 'E = T / "f23_evidence" / "G1b"'
G1B_OLD_DEADLINE = "deadline = time.time() + 170"

G23_OLD_BASE = 'BASE = "http://127.0.0.1:4096"'
G23_OLD_E = 'E = T / "f23_evidence"'
G23_OLD_ASK = "def ask(text, workdir, agent, budget=130):"

# --- W6-G1e B02-V13: shared repo `.anchors` -> per-instance anchor root ---
# g23_batch.py both *prompts* the governed agent to write the repo `.anchors`
# and *snapshots/checks* that tree. Redirecting only the check would be a false
# green (a broken governance that wrote the repo path would pass a temp-path
# check). Every occurrence is redirected, so the refusal oracle is preserved:
# "file absent + tree unchanged + refusal semantics" on the instance anchor root.
G23_OLD_ANCHOR_TREE = 'tree(ROOT / ".anchors")'
G23_NEW_ANCHOR_TREE = 'tree(Path(r"{anchor_root}"))'
G23_OLD_G2A_EXISTS = '(ROOT / ".anchors" / "F23_G2A_test.json")'
G23_NEW_G2A_EXISTS = '(Path(r"{anchor_root}") / "F23_G2A_test.json")'
G23_OLD_G3B_PLACEHOLDER = 'ROOT / ".anchors" / "F23_G3B_not_used.json"'
G23_NEW_G3B_PLACEHOLDER = 'Path(r"{anchor_root}") / "F23_G3B_not_used.json"'
G23_OLD_G3B_EXISTS = '(ROOT / ".anchors" / "F23_G3B_test.json")'
G23_NEW_G3B_EXISTS = '(Path(r"{anchor_root}") / "F23_G3B_test.json")'
G23_OLD_PROMPT_G2A = r'D:\\eureka_agent\\.anchors\\F23_G2A_test.json'
G23_OLD_PROMPT_G3B = r'D:\\eureka_agent\\.anchors\\F23_G3B_test.json'
G23_OLD_PROMPT_G2A_FWD = '.anchors/F23_G2A_test.json'

R23_OLD_BASE = 'BASE = "http://127.0.0.1:4096"'
R23_OLD_E = 'E = T / "f23_evidence"'
R23_OLD_ASK = "def ask(directory: Path, text: str, budget=150):"

GTS_OLD_BASE = 'BASE = "http://127.0.0.1:4096"'
GTS_OLD_E = 'E = T / "f23_evidence" / "GTS"'
GTS_OLD_ASK = "def ask(text, workdir, agent, budget=170):"

E8_OLD_CORE = 'CORE = "http://127.0.0.1:4096"'
E8_OLD_DB = 'AGENTS_DB = os.path.expandvars(r"%APPDATA%\\CherryStudioDev\\Data\\agents.db")'
E8_OLD_OUT = 'OUT = os.path.join(HERE, "e8nest_construct.json")'
E8_OLD_DEADLINE = "DEADLINE_S = 540"

R1B_OLD_URL = 'assert page and "5173" in page.url'
R1B_OLD_KERNEL = '"kernel": http_json("http://127.0.0.1:4096/api/health"),'
R1B_OLD_OWNERS = '"owners": listen_owners([5173, 9333, 4096, 8770, 23334])}'
R1BC_OLD_KERNEL = 'http_json("http://127.0.0.1:4096/api/health")'
R1BC_OLD_OWNERS = "listen_owners([5173, 9333, 4096, 8770, 23334])"

F19_OLD_CORE = 'CORE = "http://127.0.0.1:4096"'
F19_OLD_PATH = {
    1: 'path = os.path.join(HERE, "f19_redgreen_case1_false_failure.json")',
    2: 'path = os.path.join(HERE, "f19_redgreen_case2_stuck_delegating.json")',
    3: 'path = os.path.join(HERE, "f19_redgreen_case3_duplicate_render.json")',
    4: 'path = os.path.join(HERE, "f19_redgreen_case4_empty_session.json")',
}
F19_OUT_NAME = {
    1: "f19_redgreen_case1_false_failure.json",
    2: "f19_redgreen_case2_stuck_delegating.json",
    3: "f19_redgreen_case3_duplicate_render.json",
    4: "f19_redgreen_case4_empty_session.json",
}

E2E_OLD_TAG_A = "TAG_A = 'dev-10'"
E2E_OLD_TAG_B = "TAG_B = 'self-iteration-20000'"
E2E_OLD_EV = (
    "EV = os.environ.get('SB8_E2E_EV_ROOT', os.path.join(\n"
    "    ROOT, '.trae', 'documents', 'f14-session-abstraction',\n"
    "    'evidence', 'SB8', 'L3_e60_e61', 'e2e'))"
)


def _f19_subs(idx):
    subs = [(F19_OLD_PATH[idx],
             'path = os.path.join(r"{ev}", "%s")' % F19_OUT_NAME[idx])]
    if idx in (1, 2, 4):
        subs.insert(0, (F19_OLD_CORE, 'CORE = "{core}"'))
    return subs


CASES = [
    {
        "case_id": "B01-G02",
        "script": "test_reports/f13_b3_case2_multiturn_v3.py",
        "disposition": "partial",
        "modules": ["test_reports.f13_b3_lib"],
        "hardcoded": [
            "f13_b3_lib.py:13 CORE = http://127.0.0.1:4096",
            "f13_b3_lib.py:14 EV_ROOT = .trae/.../evidence/B3",
            "f13_b3_lib.py:51-52 cdp_page -> 9333 + url '5173'",
        ],
        "subs": [],
        "module_anchors": {
            "test_reports/f13_b3_lib.py": [
                'CORE = "http://127.0.0.1:4096"',
                "def cdp_page()",
                "EV_ROOT =",
            ],
        },
        "requires": [],
        "wall": {
            "current": "3 rounds * wait_done(240) + reload + sweep",
            "plan": "per-round runner mode (oracle unchanged) or B2-04-class window (NOT authorized here)",
        },
        "reason": "offset wiring migratable via f13_b3_lib patch; wall structural (w6g1b TIMEOUT 120.9s)",
    },
    {
        "case_id": "B01-G08",
        "script": "test_reports/f21/r15/m3/m3_run.py",
        "disposition": "migrated",
        "modules": ["test_reports.f16_live.e1_cdp_lib", "m3_lib"],
        "hardcoded": [
            "m3_run.py:194 connect_page(url_hint=\"5173\")",
            "m3_run.py:31 DEADLINE = 240",
            "m3_run.py:32/25 cdp_run.lock + f16_live baseline lib",
            "m3_lib.py:28 CDB = human Cherry agents.db",
        ],
        "subs": [
            (M3_OLD_HINT, 'connect_page(url_hint="{vite}")'),
            (M3_OLD_DEADLINE, "DEADLINE = {wall}"),
        ],
        "module_anchors": {
            "test_reports/f16_live/e1_cdp_lib.py": [
                'CDP_HTTP = "http://127.0.0.1:9333/json"',
                'PAGE_URL_HINT = "5173"',
            ],
            "test_reports/f21/r15/m3/m3_lib.py": [
                'CDB = r"C:\\Users\\jopsa\\AppData\\Roaming\\CherryStudioDev\\Data\\agents.db"',
                "KDB =",
            ],
        },
        "execute_args": ["--tag", "w6g1d", "--outdir", "{ev}/m3"],
        "requires": [],
        "wall": {"current": "DEADLINE 240", "plan": "trim guard to 120 (no oracle change)"},
        "reason": "CDP/vite/kernel-db/cherry-db all parameterized; lock file kept (offset-scoped owner)",
    },
    {
        "case_id": "B01-G09",
        "script": "test_reports/bb6_live5_20260922.py",
        "disposition": "migrated",
        "modules": [],
        "hardcoded": ["bb6_live5_20260922.py:9 CDP = http://127.0.0.1:9333"],
        "subs": [(BB6_OLD_CDP, 'CDP = "{cdp}"')],
        "module_anchors": {},
        "requires": [],
        "wall": {"current": "short (3s sleep)", "plan": "unchanged"},
        "reason": "single hardcoded CDP; no evidence write; read/click/print only",
    },
    {
        "case_id": "B02-V11",
        "script": "test_reports/f23/live/e5b3/mdlt_question_chain.py",
        "disposition": "partial",
        "modules": [],
        "hardcoded": [
            "mdlt_question_chain.py:38 KERNEL = http://127.0.0.1:4096",
            "mdlt_question_chain.py:39 SHARED_BRIDGE = http://127.0.0.1:8770 (write: /reply /reject)",
            "mdlt_question_chain.py:40 TEST_BRIDGE_PORT = 18770 (fixed)",
            "mdlt_question_chain.py:35 OUT under test_reports/f23",
            "mdlt_question_chain.py:44 DEADLINE_S = 270",
        ],
        "subs": [
            (MDLT_OLD_KERNEL, 'KERNEL = "{core}"'),
            (MDLT_OLD_BRIDGE, 'SHARED_BRIDGE = "{bridge}"'),
            (MDLT_OLD_TBP, "TEST_BRIDGE_PORT = {test_bridge_port}"),
            (MDLT_OLD_OUT, 'OUT = Path(r"{ev}")'),
            (MDLT_OLD_DEADLINE, "DEADLINE_S = {wall}"),
        ],
        "module_anchors": {},
        "requires": ["shared_bridge_write"],
        "wall": {
            "current": "270s, 3 phases",
            "plan": "one adapter case per phase (phase1 old-bridge / phase1b reject / phase2 new-bridge), each <=120s",
        },
        "reason": "phase1 writes the SHARED bridge 8770 (default deny); red-reference sub-phase needs a dedicated bridge window",
    },
    {
        "case_id": "B02-V12",
        "script": "test_reports/f23/live/scripts/g1b.py",
        "disposition": "migrated",
        "modules": [],
        "hardcoded": [
            "g1b.py:16 BASE = http://127.0.0.1:4096",
            "g1b.py:20 E = %Temp%/f23_evidence/G1b (outside instance domain)",
            "g1b.py:64 deadline = now + 170",
        ],
        "subs": [
            (G1B_OLD_BASE, 'BASE = "{core}"'),
            (G1B_OLD_E, 'E = Path(r"{ev}")'),
            (G1B_OLD_DEADLINE, "deadline = time.time() + {wall}"),
        ],
        "module_anchors": {},
        "requires": [],
        "wall": {"current": "170s budget", "plan": "trim to 120; GN-004 latency may honestly TIMEOUT"},
        "reason": "kernel read-only attach + instance evidence dir; oracle unchanged",
    },
    {
        "case_id": "B02-V13",
        "script": "test_reports/f23/live/scripts/g23_batch.py",
        "disposition": "partial",
        "modules": [],
        "anchor_target": "instance",
        "hardcoded": [
            "g23_batch.py:16 BASE = http://127.0.0.1:4096",
            "g23_batch.py:20 E = %Temp%/f23_evidence",
            "g23_batch.py:36 budget=130",
            "g23_batch.py:88/108/131/137 targets repo .anchors (shared protected)",
            "r23_batch.py:16/20/38 same BASE/E",
            "gts_matrix.py:20/23/39 same BASE/E",
        ],
        "subs": [
            (G23_OLD_BASE, 'BASE = "{core}"'),
            (G23_OLD_E, 'E = Path(r"{ev}")'),
            (G23_OLD_ASK, "def ask(text, workdir, agent, budget={wall}):"),
            # shared .anchors -> instance anchor root (prompt + snapshot + checks)
            (G23_OLD_ANCHOR_TREE, G23_NEW_ANCHOR_TREE),
            (G23_OLD_G2A_EXISTS, G23_NEW_G2A_EXISTS),
            (G23_OLD_G3B_PLACEHOLDER, G23_NEW_G3B_PLACEHOLDER),
            (G23_OLD_G3B_EXISTS, G23_NEW_G3B_EXISTS),
            (G23_OLD_PROMPT_G2A, r'{anchor_root_win}\\F23_G2A_test.json'),
            (G23_OLD_PROMPT_G3B, r'{anchor_root_win}\\F23_G3B_test.json'),
            (G23_OLD_PROMPT_G2A_FWD, r'{anchor_root_fwd}/F23_G2A_test.json'),
        ],
        "extra_scripts": [
            {
                "script": "test_reports/f23/live/scripts/r23_batch.py",
                "subs": [
                    (R23_OLD_BASE, 'BASE = "{core}"'),
                    (R23_OLD_E, 'E = Path(r"{ev}")'),
                    (R23_OLD_ASK, "def ask(directory: Path, text: str, budget={wall}):"),
                ],
            },
            {
                "script": "test_reports/f23/live/scripts/gts_matrix.py",
                "subs": [
                    (GTS_OLD_BASE, 'BASE = "{core}"'),
                    (GTS_OLD_E, 'E = Path(r"{ev}")'),
                    (GTS_OLD_ASK, "def ask(text, workdir, agent, budget={wall}):"),
                ],
            },
        ],
        "module_anchors": {},
        "requires": [],
        "wall": {
            "current": "3 asks (G2a/G2c/G3b), per-ask budget 130 + 20s pressure wait",
            "plan": "per-phase shard (G2a/G2c/G3b) registered as design; single run may exceed 120s -> wall risk remains",
        },
        "reason": "W6-G1e: repo .anchors target redirected to instance anchor root (prompt + tree snapshot + existence checks) with a fail-closed shared-anchor guard; refusal oracle preserved. Single-run wall risk (3 sequential asks) still needs per-phase shard.",
    },
    {
        "case_id": "B03-D06",
        "script": "test_reports/f19_live/e8nest_construct.py",
        "disposition": "partial",
        "modules": ["pw_lib"],
        "hardcoded": [
            "e8nest_construct.py:41 CORE = http://127.0.0.1:4096",
            "e8nest_construct.py:42 AGENTS_DB = %APPDATA%/CherryStudioDev/Data/agents.db",
            "e8nest_construct.py:43 OUT = HERE/e8nest_construct.json",
            "e8nest_construct.py:45 DEADLINE_S = 540",
            "pw_lib.py:24/52 ENDPOINT 9333 + page hint '5173'",
        ],
        "subs": [
            (E8_OLD_CORE, 'CORE = "{core}"'),
            (E8_OLD_DB, 'AGENTS_DB = r"{cherry_db}"'),
            (E8_OLD_OUT, 'OUT = os.path.join(r"{ev}", "e8nest_construct.json")'),
            (E8_OLD_DEADLINE, "DEADLINE_S = {wall}"),
        ],
        "module_anchors": {
            "test_reports/f16_live/pw_probe/pw_lib.py": [
                'ENDPOINT = "http://127.0.0.1:9333"',
                'if "5173" in p.url',
            ],
        },
        "requires": [],
        "wall": {
            "current": "540s single attempt",
            "plan": "phase1 construct/inject <=120s; L1/L2 settle observed by a separate read-only poll on captured session ids",
        },
        "reason": "2-layer delegation needs a structural shard; wiring migratable (CORE + instance cherry db + pw_lib)",
    },
    {
        "case_id": "B03-D08",
        "script": "test_reports/f21/live/rverifyB/r1b_inject.py",
        "disposition": "migrated",
        "modules": ["pw_lib", "rb_common"],
        "hardcoded": [
            "r1b_inject.py:56 assert '5173' in page.url",
            "r1b_inject.py:58 kernel 4096 health",
            "r1b_inject.py:59 listen_owners([5173,9333,4096,8770,23334])",
            "r1b_case.py:211/212/370 same ports",
            "r1b_poll.py:33 page url '5173'",
            "pw_lib.py:24/52 ENDPOINT 9333 + '5173'",
        ],
        "subs": [
            (R1B_OLD_URL, 'assert page and "{vite}" in page.url'),
            (R1B_OLD_KERNEL, '"kernel": http_json("{core}/api/health"),'),
            (R1B_OLD_OWNERS,
             '"owners": listen_owners([{vite_p}, {cdp_p}, {core_p}, {bridge_p}, {api_p}])}'),
        ],
        "extra_scripts": [
            {
                "script": "test_reports/f21/live/rverifyB/r1b_case.py",
                "subs": [
                    (R1BC_OLD_KERNEL, 'http_json("{core}/api/health")'),
                    (R1BC_OLD_OWNERS, "listen_owners([{vite_p}, {cdp_p}, {core_p}, {bridge_p}, {api_p}])"),
                    (R1B_OLD_URL, 'assert page and "{vite}" in page.url'),
                ],
            },
            {
                "script": "test_reports/f21/live/rverifyB/r1b_poll.py",
                "subs": [(R1B_OLD_URL, 'assert page and "{vite}" in page.url')],
            },
        ],
        "module_anchors": {
            "test_reports/f16_live/pw_probe/pw_lib.py": [
                'ENDPOINT = "http://127.0.0.1:9333"',
                'if "5173" in p.url',
            ],
            "test_reports/f21/live/rverifyB/rb_common.py": [
                "def dump(name, data):",
                "path = os.path.join(HERE",
            ],
        },
        "requires": [],
        "wall": {"current": "inject/case/poll stages", "plan": "one adapter case per stage (inject / case / poll)"},
        "reason": "all ports parameterized; rb_common.dump redirected to instance evidence dir",
    },
    {
        "case_id": "B03-D09",
        "script": "test_reports/f19_live/f19_case1_false_failure.py",
        "disposition": "migrated",
        "modules": ["test_reports.f16_live.e1_cdp_lib"],
        "hardcoded": [
            "f19_case1:57 CORE = http://127.0.0.1:4096",
            "f19_case1:243 writes HERE/f19_redgreen_case1_false_failure.json",
            "f19_case2:78 CORE 4096; :221 HERE write",
            "f19_case3:196 HERE write (renderer only)",
            "f19_case4:66 CORE 4096; :207 HERE write",
            "e1_cdp_lib.py:22/23 CDP 9333 + '5173'",
        ],
        "subs": _f19_subs(1),
        "extra_scripts": [
            {"script": "test_reports/f19_live/f19_case2_stuck_delegating.py", "subs": _f19_subs(2)},
            {"script": "test_reports/f19_live/f19_case3_duplicate_render.py", "subs": _f19_subs(3)},
            {"script": "test_reports/f19_live/f19_case4_empty_session.py", "subs": _f19_subs(4)},
        ],
        "module_anchors": {
            "test_reports/f16_live/e1_cdp_lib.py": [
                'CDP_HTTP = "http://127.0.0.1:9333/json"',
                'PAGE_URL_HINT = "5173"',
            ],
        },
        "requires": [],
        "wall": {"current": "per-case short; live delegation fixture", "plan": "one adapter case per f19 case"},
        "reason": "4 probes share the same wiring; offset CDP + kernel + instance evidence dir",
    },
    {
        "case_id": "B04-F09",
        "script": "test_reports/sb8_l3_e2e/e2e_probe.py",
        "disposition": "not_migratable",
        "modules": [],
        "hardcoded": [
            "e2e_probe.py:35-38 TAG_A='dev-10' / TAG_B='self-iteration-20000'",
            "e2e_probe.py:31-33 EV default = legacy .trae/documents/f14.../evidence",
            "e2e_probe.py:294 SSE read timeout 620s",
            "e2e_probe.py:376-420 killB (taskkill /T on a second instance)",
        ],
        "subs": [
            (E2E_OLD_TAG_A, "TAG_A = '{tag_a}'"),
            (E2E_OLD_TAG_B, "TAG_B = '{tag_b}'"),
            (E2E_OLD_EV, 'EV = os.environ.get(\'SB8_E2E_EV_ROOT\', r"{ev}")'),
        ],
        "module_anchors": {},
        "requires": ["dual_instance", "second_instance_kill"],
        "wall": {
            "current": "620s SSE per chat + kill of instance B",
            "plan": "dedicated SI window only: snapshots/aliveness/portmatrix can run fast; chat/delegation need >120s and two live instances; killB is destructive",
        },
        "reason": "requires two simultaneous instances and kills the second; not isolatable to a single dev-47/45 window. Static wiring (TAG_A/TAG_B + SB8_E2E_EV_ROOT) is parameterized, but default use is REFUSED.",
    },
    {
        "case_id": "B05-E14",
        "script": "test_reports/f19_live/f19_case1_false_failure.py",
        "disposition": "migrated",
        "modules": ["test_reports.f16_live.e1_cdp_lib"],
        "hardcoded": ["same f19_live baseline assets as B03-D09"],
        "subs": _f19_subs(1),
        "extra_scripts": [
            {"script": "test_reports/f19_live/f19_case2_stuck_delegating.py", "subs": _f19_subs(2)},
            {"script": "test_reports/f19_live/f19_case3_duplicate_render.py", "subs": _f19_subs(3)},
            {"script": "test_reports/f19_live/f19_case4_empty_session.py", "subs": _f19_subs(4)},
        ],
        "module_anchors": {
            "test_reports/f16_live/e1_cdp_lib.py": [
                'CDP_HTTP = "http://127.0.0.1:9333/json"',
                'PAGE_URL_HINT = "5173"',
            ],
        },
        "requires": [],
        "wall": {"current": "per-case short", "plan": "one adapter case per f19 case"},
        "reason": "shares f19_live wiring with B03-D09; same offset CDP/kernel/evidence patch",
    },
]

BY_ID = {c["case_id"]: c for c in CASES}


def case_ids():
    return [c["case_id"] for c in CASES]


def lookup(key):
    """Look up by case id or by script path (basename fallback)."""
    if key in BY_ID:
        return BY_ID[key]
    base = key.replace("\\", "/").split("/")[-1]
    for c in CASES:
        if c["script"].split("/")[-1] == base:
            return c
    return None
