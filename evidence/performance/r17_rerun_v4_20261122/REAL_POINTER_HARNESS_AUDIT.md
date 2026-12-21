# REAL_POINTER_HARNESS_AUDIT — R17-RERUN-V4 leaf H

> Scope: **test instrument only**. No product / `public/` / `current-note` / dev-77 / shared kernel-bridge / other branch.
> Background (accepted as fact, not re-litigated): old R17 KPI used DOM `element.click()` (`isTrusted=false`),
> which is a methodology error. The real-pointer arm already exists in
> `test_reports/r17/_harness/rp_v3.py` (CDP `Input.dispatchMouseEvent`).
> This leaf rewrites the remaining DOM-click call sites in `probe_r17.py`, keeps the KPI pause/terminate/confirm
> of `build_tree_r17.py` / `stop_pilot_r17.py` on `rp.real_click`, and adds a **static** red-first proof.

Machine-readable companion: `test_reports/r17_rerun_v4_20261122/harness_audit.json`.

---

## 1. Real-pointer arm (reused, not reinvented)

`rp_v3.real_click(cdp, selector, note="", clickable_sel="button")`:

1. resolves the anchor + a hit point inside the clickable ancestor (`resolve_click_point`);
2. installs an in-page capture listener **before** dispatch;
3. dispatches `mouseMoved → mousePressed(left, clickCount=1) → mouseReleased(left, clickCount=1)`;
4. PASS requires `trusted_n >= 2` **and** `hit.inAnchor`; missing trusted evidence ⇒ `UNDECIDABLE`; off-target ⇒ `FAIL`;
5. **never** falls back to a DOM click.

## 2. `action_proof` contract (every real KPI action returns it)

| field | meaning |
|---|---|
| `pointer_mode` | `"real"` for a KPI action (`"dom_click"` only for explicit contrast / non-KPI arms) |
| `trusted_n` | count of `isTrusted=true` pointer events captured during dispatch |
| `hit_target` | `hit.inAnchor` — trusted pointer landed inside the anchor / clickable ancestor |
| `top_tag` | `hit.top_tag` — topmost element at the clicked point |
| `rect` | `{ownRect, clickRect}` from the resolver |
| `t_action` | trusted click event timestamp (`performance.timeOrigin + e.timeStamp`), same clock as `t_decide` |
| `dom_click_used` | `false` for every real pointer action |
| `verdict` / `reason` | `PASS / FAIL / BLOCKED / UNDECIDABLE` from rp_v3 |

Proofs also accumulate in `probe_r17.R17_ACTION_PROOFS[action]`.

---

## 3. Before / after table — `probe_r17.py`

Line numbers are: **before → after** (the file shifted as helpers were added).

| # | Location (before → after) | Before | After | KPI? | Classification |
|---|---|---|---|---|---|
| 1 | `SEND_BTN_JS` 896 → 902 | DOM `b.click()` (defined, no call site) | `SEND_BTN_JS_CONTRAST_ONLY` + RETIRED comment; deprecated alias | no | contrast_only_retired |
| 2 | `HARDENED_SEND_JS` 899 → 910 | native text-set **+ DOM `s.click()`** in `inject_robust` fallback (call 935) | `HARDENED_SEND_SETUP_JS` = text-set + mark `[data-r17-send="1"]` (no click); `hardened_send_real()` (1555) does `rp.real_click`; call site 947 | **yes** | kpi_real_pointer |
| 3 | `node_click_js` 1145 → 1157 | DOM `el.click()`; used at 2368 / 2938 | RETIRED comment; call sites → `node_select_real()` (1479) at 2561 / 3131 | **yes** | kpi_real_pointer |
| 4 | `CONFIRM` 1223 → 1241 | DOM `b.click()`, pre-click t; evaluated 2456 / 2967 | `CONFIRM_JS_CONTRAST_ONLY` + alias; call sites → `confirm_real_click()` (1501) at 2648 / 3159 | **yes** | kpi_real_pointer |
| 5 | `CLOSE_MODAL` 1224 → 1248 | DOM `c.click()` | kept DOM; explicit `CLOSE_MODAL_CLASSIFICATION = {pointer_mode: dom_click, counts_for_user_path: false, non_kpi_cancel: true}` | no | non_kpi_cancel |
| 6 | `NEW_CHAT_JS` 1389 → 1417 | DOM `b.click()`; `bind_active_root` eval at 1810 | RETIRED comment + alias; `bind_active_root` → `new_chat_real()` (1542) at 1995 (marks `[data-r17-newchat="1"]`) | **yes** | kpi_real_pointer |
| 7 | terminate `ACTION_JS` (path 1) 2370-2371 → 2563 | DOM `x.click()`, pre-click `t_action` | `terminate_action_real(cdp, cherry_child)` (1489) via `rp.real_click` | **yes** | kpi_real_pointer |
| 8 | `CONFIRM` (path 1) 2456 → 2648 | `cdp.eval(CONFIRM)` | `confirm_real_click(cdp)` | **yes** | kpi_real_pointer |
| 9 | terminate `ACTION_JS` (path 2) 2940-2941 → 3133 | DOM `x.click()` (multi-session tier) | `terminate_action_real(cdp, cherryB)` | **yes** | kpi_real_pointer |
| 10 | `CONFIRM` (path 2) 2967 → 3159 | `cdp.eval(CONFIRM)` | `confirm_real_click(cdp)` | **yes** | kpi_real_pointer |
| 11 | node select (path 2) 2938 → 3131 | `cdp.eval(node_click_js(...))` | `node_select_real(cdp, cherryB)` | **yes** | kpi_real_pointer |
| 12 | sidebar select `_existing_click_js` 1611 → 1793 | DOM `el.click()` | kept DOM; returns `pointer_mode=dom_click, counts_for_user_path=false, non_kpi_view_toggle=true` | no | non_kpi_view_toggle |
| 13 | `FS_CLICK_JS` 1616 → 1800 | DOM `t.click()` | kept DOM; returns `pointer_mode=dom_click, counts_for_user_path=false, non_kpi_view_toggle=true` | no | non_kpi_view_toggle |
| 14 | scene tab 2210 → 2401 | inline DOM `b.click()` | kept DOM; returns `pointer_mode=dom_click, counts_for_user_path=false, non_kpi_view_toggle=true` | no | non_kpi_view_toggle |
| 15 | reload re-select root 2004 → 2191 | inline DOM `s.click()` | kept DOM; returns `pointer_mode=dom_click, counts_for_user_path=false, non_kpi_navigation=true` | no | non_kpi_navigation |

**KPI actions now routed through `rp.real_click`:**
`hardened_send` · `new_chat` · `node_select` · `terminate_action` · `terminate_confirm`.

### Semantics note (not a criterion change)
`t_decide` / `t_action` now come from the **trusted click event timestamp** (`performance.timeOrigin + e.timeStamp`)
instead of a pre-click eval epoch. It is the same renderer clock and the canonical epoch of a real pointer; the
metric definitions (`t_decide = renderer epoch at confirm click`) are unchanged. No threshold or judgement semantics
were loosened.

---

## 4. `build_tree_r17.py` / `stop_pilot_r17.py` — read-only verification

`build_tree_r17.py`
- `450` → `rp.real_click(cdp, rp.PAUSE_SEL, note="root pause @gate")` ✅
- `201` `PAUSE_JS_CONTRAST_ONLY` retired contrast-only comment ✅

`stop_pilot_r17.py`
- `844` / `850` → `rp.real_click(cdp, rp.PAUSE_SEL, ...)` (root-stop pause + retry) ✅
- `767` → `rp.real_click(cdp, node_sel, note="child select")` ✅
- `785` → `rp.real_click(cdp, act_sel, note="child terminate")` ✅
- `817` → `rp.real_click(cdp, confirm_sel, note="terminate confirm")` ✅
- `491` scene toggle: non-KPI DOM, now explicitly labelled `pointer_mode=dom_click / counts_for_user_path=false / non_kpi_view_toggle=true`.

No DOM-click fallback was found on any pause / terminate / confirm path.

---

## 5. Static red-first proof (recomputable)

Script: `test_reports/r17_rerun_v4_20261122/static_red_first.py`
Result: `test_reports/r17_rerun_v4_20261122/static_red_first_result.json`

```powershell
python test_reports/r17_rerun_v4_20261122/static_red_first.py
python -c "import json;d=json.load(open(r'test_reports/r17_rerun_v4_20261122/static_red_first_result.json',encoding='utf-8'));print(d['overall_static'],d['red_first_static'],d['static_checks'])"
```

What it proves (static):

1. **A DOM click cannot be a KPI PASS.** `kpi_real_pointer_pass(dom_result) is False`; the counterfactual
   `assert kpi_real_pointer_pass(dom_result) is True` **raises `AssertionError`** (RED can go red).
   A "masquerade" result (`pointer_mode="real"` but `trusted_n=0` or `hit.inAnchor=False`) is also rejected.
2. **Rewritten KPI action functions contain no DOM `.click()` direct call** and use the real-pointer path
   (`rp.real_click` or `_real_click_proof`).
3. **No KPI call site still evaluates** `CONFIRM` / `ACTION_JS` / `NEW_CHAT_JS` / `node_click_js` / `HARDENED_SEND_JS`.
4. `build_tree_r17.py` / `stop_pilot_r17.py` pause + terminate/confirm still call `rp.real_click`.

Current static result: **PASS** (all checks true, `pair_ok=true`).

What it does **not** prove: runtime trusted-event capture. That needs a live dev stack, so the runtime
red-first is **`UNDECIDABLE(no_stack_yet)`** — not fabricated.

PASS criterion used by the static proof (mirrors rp_v3):
`pointer_mode == "real" AND trusted_n >= 2 AND hit.inAnchor AND NOT dom_click_used`.

---

## 6. Stack self-check checklist (to run when a dev stack exists)

1. P0 preflight through `test_reports/_harness/test_entry_adapter.py` (`recipe_id` + `version`, hard gate).
2. Open the live CDP for the dev offset and run `rp_v3.red_first_proof(cdp)`; require `pair_ok=True`.
3. Run the KPI terminate flow; assert `R17_ACTION_PROOFS[*].pointer_mode == "real"`.
4. Assert every recorded `action_proof` has `trusted_n >= 2`, `hit_target=True`, `dom_click_used=False`.
5. Assert no KPI action has `pointer_mode == "dom_click"`.
6. Negative control: force a DOM-click arm once; assert it is **not** counted (`trusted_n == 0`).
7. Record run-scoped evidence under `<evidence-dir>/<case-id>/` and close P3.

---

## 7. Unclosed items

- **Runtime RED/GREEN not executed** → `UNDECIDABLE(no_stack_yet)` (no dev stack/CDP in this leaf run).
- `f02deep_common_r17.py` still has DOM-click **setup/navigation** helpers (`CLICK_TRIGGER_JS`,
  `CLOSE_PANEL_JS`, `open_node_action_js`, `click_terminate_confirm_js`, `CLICK_MADOKA_JS`). These are not on the
  probe KPI action path and are outside this leaf's write surface. Rule: never route KPI through them; any future
  KPI use must move to `rp.real_click`.
- `stop_pilot_r17.py.CORRUPT_20261120` is a corrupt backup (not executed); left untouched.
- `run_r17.py` `CLICK_MADOKA` is a non-KPI mode/setup switch; out of scope, unchanged.

No overall closure is claimed.
