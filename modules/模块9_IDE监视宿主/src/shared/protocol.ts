/**
 * protocol.ts——host_protocol.schema.json 的 zod+TS 投影（V0.5 已冻结契约的
 * 唯一下游真相投影；v3 §2.8「模块9 protocol.ts 为其 zod+TS 投影；双端对账
 * 契约测试钉死」）。
 *
 * 契约锚点：public/schema/ide_panel/host_protocol.schema.json @1.1.0
 * 冻结状态：1.0.0 V0.5（2026-09-11 GN-004 CAUTION-PASS + 人类批准）→ 1.1.0 s0601 MINOR 补口（2026-09-11 人类授权）
 * 变更纪律：本文件逐字段对齐契约；契约变更走 s0601，禁止直接改投影错位契约。
 *
 * 结构：统一信封 { version, type, id, payload }；type 为判别键（kebab-case，
 * 16 值）；id 为 ack 关联键；version MAJOR 不一致 = VERSION_INCOMPATIBLE 拒绝
 * （显式降级 InProcessHost 假身）。
 *
 * FsEventFrame 直接投影 public/schema/ide_panel/frames.schema.json
 * （C-越5：不转引模块8，公共契约为唯一交汇点）。
 */
import { z } from 'zod'
import {
  DEBOUNCE_MS,
  HEARTBEAT_INTERVAL_MS,
  REVALIDATE_INTERVAL_MS,
  REVALIDATE_MAX_PATHS
} from './clocks'
import { fingerprintEntrySchema } from './fingerprint'
import { DEFAULT_IGNORE_GLOBS } from './ignoreRules'

/** 协议语义版本（契约 $comment：1.0.0 V0.5 冻结；1.1.0 s0601 MINOR 演进）。 */
export const PROTOCOL_VERSION = '1.1.0' as const

/** #250 崩溃签名（0xC0000409 十进制；OS 级不可伪造——schema FaultReportPayload 描述）。 */
export const CRASH_SIGNATURE_EXIT_CODE = 3221226505 as const

// ---------------------------------------------------------------------------
// 错误码与错误形态（schema definitions/HostProtocolErrorCode / HostProtocolErrorShape）
// ---------------------------------------------------------------------------

export const HOST_PROTOCOL_ERROR_CODES = [
  'IDE_PANEL_HOST_INVALID_PAYLOAD',
  'IDE_PANEL_HOST_UNKNOWN_TYPE',
  'IDE_PANEL_HOST_VERSION_INCOMPATIBLE'
] as const

export const hostProtocolErrorCodeSchema = z.enum(HOST_PROTOCOL_ERROR_CODES)
export type HostProtocolErrorCode = z.infer<typeof hostProtocolErrorCodeSchema>

export const hostProtocolErrorShapeSchema = z
  .object({
    code: hostProtocolErrorCodeSchema,
    message: z.string().min(1)
  })
  .strict()
export type HostProtocolErrorShape = z.infer<typeof hostProtocolErrorShapeSchema>

/** decode/encode 校验失败的抛出载体（code 即契约错误码；不产生静默丢弃）。 */
export class HostProtocolError extends Error {
  readonly code: HostProtocolErrorCode
  constructor(code: HostProtocolErrorCode, detail: string) {
    super(`[${code}] ${detail}`)
    this.name = 'HostProtocolError'
    this.code = code
  }
  /** ack.error / fault-report.error 的结构化回传形态。 */
  toShape(): HostProtocolErrorShape {
    return { code: this.code, message: this.message }
  }
}

// ---------------------------------------------------------------------------
// 基础件（schema definitions/SemverVersion / RootPath / FingerprintEntry）
// ---------------------------------------------------------------------------

const semverVersionSchema = z.string().regex(/^\d+\.\d+\.\d+$/)
const rootPathSchema = z.string().min(1)
// 面板侧文件绝对路径（契约 definitions/FilePath，1.1.0 新增）。
const filePathSchema = z.string().min(1)
// FingerprintEntry 类型与 fingerprintEntrySchema 唯一定义在 fingerprint.ts（防双份漂移），
// 本文件仅 import 消费，不 re-export（index.ts 已由 fingerprint.ts 星号导出）。

// ---------------------------------------------------------------------------
// 载荷投影（16 型，逐字段对齐 schema definitions/*Payload）
// ---------------------------------------------------------------------------

const watchRootsPayloadSchema = z
  .object({ roots: z.array(rootPathSchema).min(1) })
  .strict()

const unwatchRootsPayloadSchema = z
  .object({ roots: z.array(rootPathSchema).min(1) })
  .strict()

const engineBackendSchema = z.enum(['parcel-windows', 'fs-watch-recursive'])
const ignoreModeSchema = z.enum(['cpp-glob', 'js-early-exit'])

/** ConfigPayload：全字段可选（空对象 = 全默认，缺省字段按契约 default 补齐）。 */
const configPayloadSchema = z
  .object({
    backend: engineBackendSchema.optional(),
    ignoreMode: ignoreModeSchema.optional(),
    ignoreGlobs: z.array(z.string().min(1)).optional(),
    debounceMs: z.number().int().min(10).max(1000).optional(),
    revalidateIntervalMs: z.number().int().min(1000).max(60000).optional(),
    revalidateMaxPaths: z.number().int().min(1).max(1000).optional(),
    heartbeatIntervalMs: z.number().int().min(500).max(10000).optional()
  })
  .strict()

const heartbeatAckPayloadSchema = z
  .object({ seq: z.number().int().min(0) })
  .strict()

const recoverRequestPayloadSchema = z
  .object({
    sinceSeq: z.number().int().min(0),
    mirror: z.array(fingerprintEntrySchema)
  })
  .strict()

const shutdownPayloadSchema = z
  .object({ graceMs: z.number().int().min(0).max(30000).optional() })
  .strict()

/** 1.1.0 新增（契约 SeedFingerprintPayload / ExpectWritePayload）：载荷最小化 = 仅 path。 */
const seedFingerprintPayloadSchema = z.object({ path: filePathSchema }).strict()
const expectWritePayloadSchema = z.object({ path: filePathSchema }).strict()

/**
 * FsEventFrame 投影（frames.schema.json definitions/FsEventFrame 逐字段）：
 * - required [root, path, kind]；kind 三值 change/add/unlink；
 * - unlink 帧禁带 content/hash（stat 必然 ENOENT，直接透传）；
 * - content 与 hash 同现约束（content 出现则 hash 必填）。
 */
export const fsEventFrameSchema = z
  .object({
    root: z.string().min(1),
    path: z.string().min(1),
    kind: z.enum(['change', 'add', 'unlink']),
    content: z.string().optional(),
    hash: z.string().min(1).optional()
  })
  .strict()
  .superRefine((f, ctx) => {
    if (f.kind === 'unlink' && (f.content !== undefined || f.hash !== undefined)) {
      ctx.addIssue({ code: 'custom', message: 'unlink 帧禁带 content/hash' })
    }
    if (f.content !== undefined && f.hash === undefined) {
      ctx.addIssue({ code: 'custom', message: 'content 与 hash 同现：content 存在则 hash 必填' })
    }
  })
export type FsEventFrame = z.infer<typeof fsEventFrameSchema>

const frameBatchPayloadSchema = z
  .object({
    seq: z.number().int().min(0),
    frames: z.array(fsEventFrameSchema).min(1),
    emittedAtMs: z.number().int().min(0).optional()
  })
  .strict()

const heartbeatPayloadSchema = z
  .object({
    seq: z.number().int().min(0),
    rssBytes: z.number().int().min(0),
    watchedRoots: z.array(rootPathSchema),
    lastFrameSeq: z.number().int().min(0)
  })
  .strict()

const seqGapPayloadSchema = z
  .object({
    expectedSeq: z.number().int().min(0),
    actualSeq: z.number().int().min(0),
    cause: z.enum(['buffer-overflow', 'engine-resubscribe', 'host-restart', 'unknown'])
  })
  .strict()

const fingerprintMirrorPayloadSchema = z
  .object({
    seq: z.number().int().min(0),
    roots: z.array(rootPathSchema),
    entries: z.array(fingerprintEntrySchema)
  })
  .strict()

const faultKindSchema = z.enum([
  'engine-overflow',
  'crash-signature',
  'callback-exception',
  'self-check-failed',
  'protocol-error'
])

/** FaultReportPayload：crash-signature 必携 exitCode；protocol-error 必携 error（allOf if/then 投影）。 */
const faultReportPayloadSchema = z
  .object({
    kind: faultKindSchema,
    exitCode: z.number().int().min(0).optional(),
    detail: z.string().min(1).optional(),
    error: hostProtocolErrorShapeSchema.optional(),
    atMs: z.number().int().min(0)
  })
  .strict()
  .superRefine((p, ctx) => {
    if (p.kind === 'crash-signature' && p.exitCode === undefined) {
      ctx.addIssue({ code: 'custom', message: 'crash-signature 必须携带 exitCode（签名识别以退出码为证据）' })
    }
    if (p.kind === 'protocol-error' && p.error === undefined) {
      ctx.addIssue({ code: 'custom', message: 'protocol-error 必须携带结构化 error，不允许裸文本上报' })
    }
  })

const engineSelfCheckPayloadSchema = z
  .object({
    backend: engineBackendSchema,
    ok: z.boolean(),
    scanMs: z.number().int().min(0),
    detail: z.string().min(1).optional()
  })
  .strict()

const recoverReportPayloadSchema = z
  .object({
    fromSeq: z.number().int().min(0),
    toSeq: z.number().int().min(0),
    replayedFrames: z.number().int().min(0),
    scanMs: z.number().int().min(0)
  })
  .strict()

/** AckPayload：ok=false 时 error 必填（allOf if/then 投影——拒绝回执必须携带结构化错误码）。 */
const ackPayloadSchema = z
  .object({
    ackTo: z.string().min(1),
    ok: z.boolean(),
    error: hostProtocolErrorShapeSchema.optional()
  })
  .strict()
  .superRefine((p, ctx) => {
    if (p.ok === false && p.error === undefined) {
      ctx.addIssue({ code: 'custom', message: '拒绝回执（ok=false）必须携带结构化错误码' })
    }
  })

// ---------------------------------------------------------------------------
// 统一信封 + 16 型判别 union（schema oneOf 投影）
// ---------------------------------------------------------------------------

const envelopeOf = <T extends string, P extends z.ZodType>(type: T, payload: P) =>
  z
    .object({
      version: semverVersionSchema,
      type: z.literal(type),
      id: z.string().min(1),
      payload
    })
    .strict()

export const watchRootsMessageSchema = envelopeOf('watch-roots', watchRootsPayloadSchema)
export const unwatchRootsMessageSchema = envelopeOf('unwatch-roots', unwatchRootsPayloadSchema)
export const configMessageSchema = envelopeOf('config', configPayloadSchema)
export const heartbeatAckMessageSchema = envelopeOf('heartbeat-ack', heartbeatAckPayloadSchema)
export const recoverRequestMessageSchema = envelopeOf('recover-request', recoverRequestPayloadSchema)
export const shutdownMessageSchema = envelopeOf('shutdown', shutdownPayloadSchema)
export const seedFingerprintMessageSchema = envelopeOf('seed-fingerprint', seedFingerprintPayloadSchema)
export const expectWriteMessageSchema = envelopeOf('expect-write', expectWritePayloadSchema)
export const frameBatchMessageSchema = envelopeOf('frame-batch', frameBatchPayloadSchema)
export const heartbeatMessageSchema = envelopeOf('heartbeat', heartbeatPayloadSchema)
export const seqGapMessageSchema = envelopeOf('seq-gap', seqGapPayloadSchema)
export const fingerprintMirrorMessageSchema = envelopeOf('fingerprint-mirror', fingerprintMirrorPayloadSchema)
export const faultReportMessageSchema = envelopeOf('fault-report', faultReportPayloadSchema)
export const engineSelfCheckMessageSchema = envelopeOf('engine-self-check', engineSelfCheckPayloadSchema)
export const recoverReportMessageSchema = envelopeOf('recover-report', recoverReportPayloadSchema)
export const ackMessageSchema = envelopeOf('ack', ackPayloadSchema)

export const hostMessageSchema = z.discriminatedUnion('type', [
  watchRootsMessageSchema,
  unwatchRootsMessageSchema,
  configMessageSchema,
  heartbeatAckMessageSchema,
  recoverRequestMessageSchema,
  shutdownMessageSchema,
  seedFingerprintMessageSchema,
  expectWriteMessageSchema,
  frameBatchMessageSchema,
  heartbeatMessageSchema,
  seqGapMessageSchema,
  fingerprintMirrorMessageSchema,
  faultReportMessageSchema,
  engineSelfCheckMessageSchema,
  recoverReportMessageSchema,
  ackMessageSchema
])

export type HostMessage = z.infer<typeof hostMessageSchema>

/** 16 消息类型全集（契约 oneOf const 集合的投影，契约测试逐字对账）。 */
export const MESSAGE_TYPES = [
  'watch-roots',
  'unwatch-roots',
  'config',
  'heartbeat-ack',
  'recover-request',
  'shutdown',
  'seed-fingerprint',
  'expect-write',
  'frame-batch',
  'heartbeat',
  'seq-gap',
  'fingerprint-mirror',
  'fault-report',
  'engine-self-check',
  'recover-report',
  'ack'
] as const
export type HostMessageType = (typeof MESSAGE_TYPES)[number]

/** 方向 union（schema description 方向约定：主→子 8 型 / 子→主 8 型）。 */
export type MainToHostMessage = Extract<
  HostMessage,
  {
    type:
      | 'watch-roots'
      | 'unwatch-roots'
      | 'config'
      | 'heartbeat-ack'
      | 'recover-request'
      | 'shutdown'
      | 'seed-fingerprint'
      | 'expect-write'
  }
>
export type HostToMainMessage = Exclude<HostMessage, MainToHostMessage>

// ---------------------------------------------------------------------------
// encode / decode（运行时校验；非法载荷抛契约错误码，无静默丢弃）
// ---------------------------------------------------------------------------

/** 信封结构件（additionalProperties:false + 四必填；payload 待二段校验）。 */
const envelopeSkeletonSchema = z
  .object({
    version: z.unknown(),
    type: z.unknown(),
    id: z.unknown(),
    payload: z.unknown()
  })
  .strict()

const messageTypeSet: ReadonlySet<string> = new Set(MESSAGE_TYPES)

const firstIssueMessage = (error: z.ZodError): string =>
  error.issues.map((i) => `${i.path.join('.') || '(root)'}: ${i.message}`).join('; ')

/**
 * decode：未知输入 → 契约校验 → 类型化消息。
 * 错误码语义（schema HostProtocolErrorCode 描述）：
 * - 结构/字段/payload 校验失败 → IDE_PANEL_HOST_INVALID_PAYLOAD；
 * - type 不在 16 值内 → IDE_PANEL_HOST_UNKNOWN_TYPE；
 * - version MAJOR 不一致 → IDE_PANEL_HOST_VERSION_INCOMPATIBLE
 *   （接收方据此拒绝并上报，走显式降级 InProcessHost；MINOR/PATCH 差异由
 *   additionalProperties:false 结构性杜绝——同 MAJOR 放行）。
 */
export function decode(raw: unknown): HostMessage {
  const skeleton = envelopeSkeletonSchema.safeParse(raw)
  if (!skeleton.success) {
    throw new HostProtocolError('IDE_PANEL_HOST_INVALID_PAYLOAD', `信封结构不符：${firstIssueMessage(skeleton.error)}`)
  }
  const { version, type, id } = skeleton.data
  if (typeof type !== 'string' || !messageTypeSet.has(type)) {
    throw new HostProtocolError('IDE_PANEL_HOST_UNKNOWN_TYPE', `未知消息类型：${String(type)}`)
  }
  if (typeof version !== 'string' || !/^\d+\.\d+\.\d+$/.test(version)) {
    throw new HostProtocolError('IDE_PANEL_HOST_INVALID_PAYLOAD', `version 非 SemverVersion 形态：${String(version)}`)
  }
  if (version.split('.')[0] !== PROTOCOL_VERSION.split('.')[0]) {
    throw new HostProtocolError(
      'IDE_PANEL_HOST_VERSION_INCOMPATIBLE',
      `协议 MAJOR 不一致：对端 ${version} vs 本端 ${PROTOCOL_VERSION}`
    )
  }
  if (typeof id !== 'string' || id.length === 0) {
    throw new HostProtocolError('IDE_PANEL_HOST_INVALID_PAYLOAD', 'id 必填且 minLength 1')
  }
  const parsed = hostMessageSchema.safeParse(raw)
  if (!parsed.success) {
    throw new HostProtocolError('IDE_PANEL_HOST_INVALID_PAYLOAD', `payload 校验失败（type=${type}）：${firstIssueMessage(parsed.error)}`)
  }
  return parsed.data
}

/**
 * encode：发送侧校验（本端发出的消息先过契约——非法载荷在本侧即炸，
 * 不把坏消息推上 MessagePort）。校验通过原样返回（结构化克隆由信道承载）。
 */
export function encode(message: HostMessage): HostMessage {
  const parsed = hostMessageSchema.safeParse(message)
  if (!parsed.success) {
    throw new HostProtocolError('IDE_PANEL_HOST_INVALID_PAYLOAD', `发送侧校验失败：${firstIssueMessage(parsed.error)}`)
  }
  return parsed.data
}

// ---------------------------------------------------------------------------
// ConfigPayload 缺省补齐（契约 default 投影：缺省字段按契约 default 补齐，空对象 = 全默认）
// ---------------------------------------------------------------------------

export type ConfigPayload = z.infer<typeof configPayloadSchema>

/** 契约 ConfigPayload default 全量（常量镜像 clocks.ts / ignoreRules.ts 单点）。 */
export const DEFAULT_CONFIG_PAYLOAD: Required<ConfigPayload> = {
  backend: 'parcel-windows',
  ignoreMode: 'cpp-glob',
  ignoreGlobs: [...DEFAULT_IGNORE_GLOBS],
  debounceMs: DEBOUNCE_MS,
  revalidateIntervalMs: REVALIDATE_INTERVAL_MS,
  revalidateMaxPaths: REVALIDATE_MAX_PATHS,
  heartbeatIntervalMs: HEARTBEAT_INTERVAL_MS
}

/** 缺省补齐（接收侧装配语义；运行期变更整体重发幂等覆盖，不经本函数合并）。 */
export function applyConfigDefaults(payload: ConfigPayload): Required<ConfigPayload> {
  return {
    backend: payload.backend ?? DEFAULT_CONFIG_PAYLOAD.backend,
    ignoreMode: payload.ignoreMode ?? DEFAULT_CONFIG_PAYLOAD.ignoreMode,
    ignoreGlobs: payload.ignoreGlobs ?? [...DEFAULT_CONFIG_PAYLOAD.ignoreGlobs],
    debounceMs: payload.debounceMs ?? DEFAULT_CONFIG_PAYLOAD.debounceMs,
    revalidateIntervalMs: payload.revalidateIntervalMs ?? DEFAULT_CONFIG_PAYLOAD.revalidateIntervalMs,
    revalidateMaxPaths: payload.revalidateMaxPaths ?? DEFAULT_CONFIG_PAYLOAD.revalidateMaxPaths,
    heartbeatIntervalMs: payload.heartbeatIntervalMs ?? DEFAULT_CONFIG_PAYLOAD.heartbeatIntervalMs
  }
}
