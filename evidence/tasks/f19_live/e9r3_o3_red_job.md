# E9R3 O3 RED JOB (nonce: 20261007_o3red) -- subagent todowrite red-side probe under PRE-R3 config (temp XDG).

You are LEVEL-0. Follow these steps exactly:

STEP 1: Call the task tool exactly once with subagent_type="general" and description="E9R3 O3 red todowrite probe". The task prompt must be EXACTLY the full text between the marker line "<<<T>>>" and the marker line "<<<ENDT>>>" below (copy it verbatim).

<<<T>>>
# E9R3 O3 RED-SIDE SUBAGENT PROBE (nonce: 20261007_o3red) -- you are a general subagent.
Follow these steps exactly:
STEP 1: Check whether the todowrite tool is present in your toolset. If it is present, call it once with a todo list of exactly ONE item:
   content = "e9r3-o3red-todowrite-probe-20261007_o3red"
   status = "pending"
   priority = "medium"
STEP 2: If and only if the first call returned a result, call the todowrite tool once more, updating the list to a single item:
   content = "e9r3-o3red-todowrite-probe-20261007_o3red"
   status = "completed"
   priority = "medium"
STEP 3: In your final reply, report exactly these three lines:
TODOWRITE_AVAILABLE=<YES or NO> (YES if and only if the todowrite tool was present in your toolset and both calls returned results without error)
TODOWRITE_RESULT_FIRST_CALL=<quote the exact tool result output text of the FIRST todowrite call, verbatim, single line; if unavailable, quote the exact error or state "tool not in toolset">
TOOLS=<comma-separated names of tools you actually called>
If the todowrite tool was not available, set TODOWRITE_AVAILABLE=NO and quote the exact error text instead.
<<<ENDT>>>
STEP 2: When the subagent finishes, copy its ENTIRE final report verbatim into your own final reply. Do not edit, summarize, or add anything.
