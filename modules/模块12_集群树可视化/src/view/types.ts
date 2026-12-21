/**
 * Module 12 view-local contract types (R1, 2026-10-25).
 *
 * These are structural copies of the cherry host types. Module 12 never imports cherry;
 * the host passes values that are structurally compatible (same field sets / signatures).
 */
/** Host-injected child-session detail (source: cherry `useClusterChildDetail`). */
export interface ClusterChildDetail {
    status: 'idle' | 'loading' | 'ready' | 'error';
    task: string | null;
    report: string | null;
    tools: number | null;
    elapsedMs: number | null;
    startedAt: string | null;
    endedAt: string | null;
    source: 'message' | null;
    error: string | null;
    /** R5-10：最后一条 TOOL 的单行摘要（toolName + command/首个参数）；无工具 → null。 */
    lastTool?: string | null;
}
/** Termination scope (frozen payload `{sessionId, scope}`). */
export type ClusterTerminateScope = 'node' | 'subtree';
/**
 * f34 C-f34-3 / 契约 1.2.0：record 侧终止域投影。
 * 请求侧仍为 `ClusterTerminateScope`（node|subtree，逐字不变）；结果 record 可为根记录 `scope='root'`。
 */
export type TerminalRecordScope = ClusterTerminateScope | 'root';
/** M13 record actor values. */
export type TerminalActor = 'human' | 'subagent' | 'system' | 'guard';
/** M13 record state values (terminate records). */
export type TerminalRecordState = 'cancelled' | 'failed';
/** M13 record cause values. */
export type TerminalCause = 'human_terminated' | 'timeout' | 'arbitrated' | 'failed';
/** f39：run 级受影响终态（`affectedRuns[].state`；run 投影值域，不是共享 TerminalState）。 */
export type RunAffectState = 'cancelled' | 'failed';
/** f39：run 级受影响原因（`affectedRuns[].cause`；共享 TerminalCause 不增 cascade/hung）。 */
export type RunAffectCause = 'human_terminated' | 'arbitrated' | 'hung' | 'timeout' | 'cascade';
/** f39：targetTurnId 来源标签（unassigned ⇒ targetTurnId=null）。 */
export type TargetTurnSource = 'origin_input' | 'derived' | 'unassigned';
/** f39：run 级受影响条目（按 `(sessionId,runId)` 去重）。 */
export interface AffectedRun {
    sessionId: string;
    runId: string;
    turnId?: string | null;
    state: RunAffectState;
    cause: RunAffectCause;
}
/** f39：连带终止条目（只含有 cherry id 的后代 run；固定 cancelled/cascade）。 */
export interface CascadeEntry {
    sessionId: string;
    runId: string;
    turnId?: string | null;
    kernelSessionId?: string;
    state: 'cancelled';
    cause: 'cascade';
    confirmedAt?: string;
}
/** M13 G-D4: reasonCode = 4 literals + null. */
export type TerminalReasonCode = 'direction_drift' | 'insufficient_evidence' | 'human_withdrawal' | 'human_note';
/** M13 evidence.kind = 3 kinds (task_result is not an evidence.kind). */
export type TerminalEvidenceKind = 'action_receipt' | 'idle_confirm' | 'cancel_reason';
export interface TerminalEvidence {
    kind: TerminalEvidenceKind;
    id: string;
    source: string;
    at: string;
}
/** f39 run 级记录字段（2.0.0；旧 15 字段记录缺省这些键，保持向后兼容）。 */
export interface TerminalRecordRunFields {
    targetRunId?: string | null;
    targetTurnId?: string | null;
    targetTurnSource?: TargetTurnSource;
    affectedRuns?: AffectedRun[];
    kernelOnlySessionIds?: string[];
    cascade?: CascadeEntry[];
}
/** M13 CORE-C2: atomic termination record (15 top-level fields + f39 run 级可选字段). */
export interface TerminalRecord extends TerminalRecordRunFields {
    frameId: string;
    idempotencyKey: string;
    targetSessionId: string;
    parentSessionId: string;
    scope: ClusterTerminateScope;
    affected: string[];
    actor: TerminalActor;
    state: TerminalRecordState;
    cause: TerminalCause;
    requestedAt: string;
    confirmedAt: string;
    evidence: TerminalEvidence[];
    note: string | null;
    tags: string[];
    reasonCode: TerminalReasonCode | null;
}
/**
 * f34 C-f34-3 / 契约 1.2.0：eureka 根会话终止记录
 * （`public/schema/subagent/root_terminal_record.schema.json` 1.0.0）。
 * M13 `TerminalRecord` 的同构兄弟，不是对 M13 的修改：
 * - `parentSessionId=null` 是一等根语义（不是缺失/空串/自指）；
 * - `scope='root'` 与 node/subtree 区分；`actor='guard'`、`state='failed'`；
 * - `cause ∈ {arbitrated, hung, timeout}`（根记录专用，不污染 M13 子节点真相源）。
 */
export interface RootTerminalRecord extends TerminalRecordRunFields {
    frameId: string;
    idempotencyKey: string;
    targetSessionId: string;
    parentSessionId: null;
    scope: 'root';
    affected: string[];
    actor: 'guard';
    state: 'failed';
    cause: 'arbitrated' | 'hung' | 'timeout';
    requestedAt: string;
    confirmedAt: string;
    evidence: TerminalEvidence[];
    note: string | null;
    tags: string[];
    reasonCode: TerminalReasonCode | null;
}
/** 结果 record 投影（契约 2.0.0 `oneOf [TerminalRecord, RootTerminalRecord]`）。 */
export type TerminalRecordLike = TerminalRecord | RootTerminalRecord;
/** Same-frame options for single-step termination. */
export interface ClusterTerminateOptions {
    note?: string | null;
    tags?: string[];
    reasonCode?: TerminalReasonCode | null;
    idempotencyKey?: string;
    /** f39：target 当前被终止的运行中 run；target 空闲时可缺省/null（activity-scoped）。 */
    targetRunId?: string | null;
}
/** Termination result (IPC response; `record` is the sole fact source). */
export interface ClusterTerminateResult {
    ok: boolean;
    state: string;
    reason?: string;
    scope: ClusterTerminateScope;
    record?: TerminalRecordLike | null;
}
/**
 * Frozen action surface: only `terminateNode`.
 * f39：`scope` 产品路径恒 `subtree`（node 仅 legacy 兼容）；`targetRunId` 走 options。
 */
export interface ClusterTreeActions {
    terminateNode: (id: string, scope: ClusterTerminateScope, options?: ClusterTerminateOptions) => Promise<ClusterTerminateResult>;
}
/** Card data source (host-injected structural copy). */
export interface NodeDetailSource {
    task?: string | null;
    decision?: string | null;
    anchorPath?: string | null;
    createdAt?: string | null;
    tools?: number | null;
    lastCommand?: string | null;
    /** R7：终止元数据（与汇报分开；不得覆盖真实汇报）。 */
    termination?: {
        reason?: string | null;
        reasonCode?: string | null;
    } | null;
    /** R7：decision 来源；termination = 由终止 record 生成的摘要，不是子→父真实汇报。 */
    decisionSource?: 'block' | 'termination';
}
