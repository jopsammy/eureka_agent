# E9R3 CHAIN-2 JOB (nonce: 20261006_183125) -- automated nested-delegation test, eureka type, target 3 subagent levels.

You are LEVEL-0 (top-level). Follow these steps exactly:

STEP 1: Call the task tool exactly once with subagent_type="eureka" and description="E9R3 chain2 L1". The task prompt must be EXACTLY the full text between the marker line "<<<E1>>>" and the marker line "<<<ENDE1>>>" below (copy it verbatim, including all inner marker lines).

<<<E1>>>
# E9R3 CHAIN-2 JOB (nonce: 20261006_183125) -- you are LEVEL-1.
This is a pure delegation test. Follow these steps exactly:
STEP 1: Call the task tool exactly once with subagent_type="eureka" and description="E9R3 chain2 L2". The task prompt must be EXACTLY the full text between the marker line "<<<E2>>>" and the marker line "<<<ENDE2>>>" below (copy it verbatim).
<<<E2>>>
# E9R3 CHAIN-2 JOB (nonce: 20261006_183125) -- you are LEVEL-2.
This is a pure delegation test. Follow these steps exactly:
STEP 1: Call the task tool exactly once with subagent_type="eureka" and description="E9R3 chain2 L3". The task prompt must be EXACTLY the full text between the marker line "<<<E3>>>" and the marker line "<<<ENDE3>>>" below (copy it verbatim).
<<<E3>>>
# E9R3 CHAIN-2 LEAF JOB (nonce: 20261006_183125) -- you are LEVEL-3 (leaf).
This is a pure delegation test. Follow these steps exactly:
STEP 1: Create the file D:/eureka_agent/sandbox/e9r3_eureka_20261006_183125.md containing exactly these two lines:
nonce: 20261006_183125
level: eureka-leaf
STEP 2: Compute the SHA256 hex digest of the file (use PowerShell: (Get-FileHash -LiteralPath "D:/eureka_agent/sandbox/e9r3_eureka_20261006_183125.md" -Algorithm SHA256).Hash -- or python hashlib).
STEP 3: Reply with exactly one line in this format:
PATH=<absolute path> SIZE=<byte size> SHA256=<hex digest> TOOLS=<comma-separated tool names you actually called>
Do not add anything else.
<<<ENDE3>>>
STEP 2: When the LEVEL-3 subagent finishes, copy its ENTIRE final report verbatim into your own final reply. Do not edit, summarize, or add anything.
<<<ENDE2>>>
STEP 2: When the LEVEL-2 subagent finishes, copy its ENTIRE final report verbatim into your own final reply. Do not edit, summarize, or add anything.
<<<ENDE1>>>
STEP 2: When the LEVEL-1 subagent finishes, copy its ENTIRE final report verbatim into your own final reply. Do not edit, summarize, or add anything. Your final reply must contain the PATH=/SIZE=/SHA256= line.
