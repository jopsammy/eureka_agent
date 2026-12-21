/**
 * 契约投影测试：protocol.ts ↔ public/schema/ide_panel/host_protocol.schema.json
 * 一致性对账（rules-3 §五 契约可验证性；v3 §2.8「双端对账契约测试钉死——
 * 编码→解码回环 + 非法载荷双拒绝」）。
 *
 * 方法：schema 原文读入 → ajv（draft-07）编译为权威判据；对 16 消息类型逐型
 * 合法样本须【ajv 通过 ∧ decode 通过】，非法样本须【ajv 拒绝 ∧ decode 抛对应
 * 错误码】——双向对账，防投影过宽/过窄。FsEventFrame 由 host_protocol 经 $ref
 * 直接投影 frames.schema.json（模块9↔模块8 零依赖边，C-越5）。
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import Ajv from 'ajv'
import { describe, expect, it } from 'vitest'
import {
  ACK_TIMEOUT_MS,
  DEBOUNCE_MS,
  HEARTBEAT_INTERVAL_MS,
  REVALIDATE_INTERVAL_MS,
  REVALIDATE_MAX_PATHS,
  SHUTDOWN_GRACE_MS
} from '../clocks'
import { DEFAULT_IGNORE_GLOBS } from '../ignoreRules'
import {
  decode,
  encode,
  HostProtocolError,
  MESSAGE_TYPES,
  PROTOCOL_VERSION,
  type HostMessage
} from '../protocol'

// 契约原文锚定：以 import.meta.url 为基（rules-0 §三 file_pathing 的 ESM 等价形态）
const HOST_PROTOCOL_SCHEMA_PATH = fileURLToPath(
  new URL('../../../../../public/schema/ide_panel/host_protocol.schema.json', import.meta.url)
)
const FRAMES_SCHEMA_PATH = fileURLToPath(
  new URL('../../../../../public/schema/ide_panel/frames.schema.json', import.meta.url)
)

const TYPES_SCHEMA_PATH = fileURLToPath(
  new URL('../../../../../public/schema/ide_panel/types.schema.json', import.meta.url)
)

const hostProtocolSchema = JSON.parse(readFileSync(HOST_PROTOCOL_SCHEMA_PATH, 'utf-8'))
const framesSchema = JSON.parse(readFileSync(FRAMES_SCHEMA_PATH, 'utf-8'))
// frames.schema.json 的 GateChangeFrame/根 oneOf 连带引用 types.schema.json——
// ajv 编译期解析 $ref，须一并挂入（host_protocol 本体只消费 FsEventFrame 一条边）。
const typesSchema = JSON.parse(readFileSync(TYPES_SCHEMA_PATH, 'utf-8'))

// strictRequired 关闭：契约使用 draft-07 if/then+required 惯用法（crash-signature→exitCode
// 等条件必填），ajv strict 模式对该惯用法的静态检查误报；其余 strict 检查保留。
const ajv = new Ajv({ strict: true, strictRequired: false })
ajv.addSchema(typesSchema)
ajv.addSchema(framesSchema)
const validateEnvelope = ajv.compile(hostProtocolSchema)

const V = PROTOCOL_VERSION
const env = (type: string, payload: unknown, version: string = V, id = 'm-1') => ({
  version,
  type,
  id,
  payload
})

const fp = { path: 'src/a.ts', mtimeMs: 1726000000000, size: 42 }
const frame = { root: 'd:/repo', path: 'd:/repo/src/a.ts', kind: 'change', content: 'x', hash: 'abc' }

/** 16 型合法样本（逐型至少一条；条件分支另列）。 */
const VALID: Record<string, unknown[]> = {
  'watch-roots': [env('watch-roots', { roots: ['d:/repo'] })],
  'unwatch-roots': [env('unwatch-roots', { roots: ['d:/repo', 'e:/other'] })],
  config: [
    env('config', {}), // 空对象 = 全默认（schema 明文允许）
    env('config', {
      backend: 'fs-watch-recursive',
      ignoreMode: 'js-early-exit',
      ignoreGlobs: ['**/tmp/**'],
      debounceMs: 200,
      revalidateIntervalMs: 10000,
      revalidateMaxPaths: 50,
      heartbeatIntervalMs: 1000
    }),
    // 边界骑缝样本（GN-004 G-0 出口 OV-3）：合法下限/上限必须在 VALID 集
    env('config', { debounceMs: 10 }), // 合法下限
    env('config', { debounceMs: 1000 }) // 合法上限
  ],
  'heartbeat-ack': [env('heartbeat-ack', { seq: 3 })],
  'recover-request': [
    env('recover-request', { sinceSeq: 10, mirror: [fp] }),
    env('recover-request', { sinceSeq: 0, mirror: [] }) // 空镜像 = 全量初扫
  ],
  shutdown: [env('shutdown', {}), env('shutdown', { graceMs: 0 })],
  'seed-fingerprint': [env('seed-fingerprint', { path: 'd:/repo/src/a.ts' })],
  'expect-write': [env('expect-write', { path: 'd:/repo/src/a.ts' })],
  'frame-batch': [
    env('frame-batch', { seq: 0, frames: [frame] }),
    env('frame-batch', {
      seq: 7,
      frames: [{ root: 'd:/repo', path: 'd:/repo/b.ts', kind: 'unlink' }],
      emittedAtMs: 1726000000123
    })
  ],
  heartbeat: [env('heartbeat', { seq: 1, rssBytes: 1024, watchedRoots: ['d:/repo'], lastFrameSeq: 0 })],
  'seq-gap': [
    env('seq-gap', { expectedSeq: 1, actualSeq: 3, cause: 'buffer-overflow' }),
    env('seq-gap', { expectedSeq: 0, actualSeq: 0, cause: 'host-restart' })
  ],
  'fingerprint-mirror': [env('fingerprint-mirror', { seq: 2, roots: ['d:/repo'], entries: [fp] })],
  'fault-report': [
    env('fault-report', { kind: 'engine-overflow', atMs: 1, detail: 'kernel buffer overflow' }),
    env('fault-report', { kind: 'crash-signature', exitCode: 3221226505, atMs: 2 }),
    env('fault-report', {
      kind: 'protocol-error',
      atMs: 3,
      error: { code: 'IDE_PANEL_HOST_INVALID_PAYLOAD', message: '[IDE_PANEL_HOST_INVALID_PAYLOAD] x' }
    })
  ],
  'engine-self-check': [
    env('engine-self-check', { backend: 'parcel-windows', ok: true, scanMs: 120 }),
    env('engine-self-check', { backend: 'fs-watch-recursive', ok: false, scanMs: 2050, detail: 'reject window' })
  ],
  'recover-report': [
    env('recover-report', { fromSeq: 11, toSeq: 15, replayedFrames: 5, scanMs: 300 }),
    env('recover-report', { fromSeq: 11, toSeq: 11, replayedFrames: 0, scanMs: 50 }) // 零补帧闭合
  ],
  ack: [
    env('ack', { ackTo: 'm-1', ok: true }),
    env('ack', {
      ackTo: 'm-1',
      ok: false,
      error: { code: 'IDE_PANEL_HOST_UNKNOWN_TYPE', message: '[IDE_PANEL_HOST_UNKNOWN_TYPE] x' }
    })
  ]
}

/** 非法样本：{ msg, 期望 decode 错误码 }（ajv 侧一律须拒绝）。 */
const INVALID: Array<{ name: string; msg: unknown; code: string }> = [
  { name: 'watch-roots roots 空数组（minItems 1）', msg: env('watch-roots', { roots: [] }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: 'config debounceMs 越界（minimum 10）', msg: env('config', { debounceMs: 5 }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: 'config debounceMs 越上限（maximum 1000，骑缝样本 OV-3）', msg: env('config', { debounceMs: 1001 }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: 'config 未知字段（additionalProperties:false）', msg: env('config', { debounceMs: 100, hacker: 1 }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: 'config backend 枚举外', msg: env('config', { backend: 'watchman' }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: 'frame-batch frames 空数组', msg: env('frame-batch', { seq: 0, frames: [] }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: 'unlink 帧携 content（条件禁带）', msg: env('frame-batch', { seq: 0, frames: [{ root: 'd:/r', path: 'd:/r/a', kind: 'unlink', content: 'x' }] }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: 'change 帧有 content 缺 hash（同现约束）', msg: env('frame-batch', { seq: 0, frames: [{ root: 'd:/r', path: 'd:/r/a', kind: 'change', content: 'x' }] }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: 'fault-report crash-signature 缺 exitCode', msg: env('fault-report', { kind: 'crash-signature', atMs: 1 }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: 'fault-report protocol-error 缺结构化 error', msg: env('fault-report', { kind: 'protocol-error', atMs: 1 }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: 'ack ok=false 缺 error', msg: env('ack', { ackTo: 'm-1', ok: false }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: '1.1.0 seed-fingerprint 缺 path', msg: env('seed-fingerprint', {}), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: '1.1.0 expect-write 未知字段（ttlMs 不在契约）', msg: env('expect-write', { path: 'd:/repo/a.ts', ttlMs: 5000 }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: '心跳 rssBytes 负数', msg: env('heartbeat', { seq: 0, rssBytes: -1, watchedRoots: [], lastFrameSeq: 0 }), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: '信封缺 id（required）', msg: { version: V, type: 'shutdown', payload: {} }, code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: 'version 非 semver 形态', msg: env('shutdown', {}, '1.0'), code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' },
  { name: '未知消息类型', msg: env('self-destruct', {}), code: 'IDE_PANEL_HOST_UNKNOWN_TYPE' }
]

describe('契约投影：16 消息类型全集对账', () => {
  it('MESSAGE_TYPES 与 schema oneOf const 集合逐字一致（不多不少）', () => {
    const schemaTypes = hostProtocolSchema.oneOf.map(
      (b: { properties: { type: { const: string } } }) => b.properties.type.const
    )
    expect(schemaTypes).toHaveLength(16)
    expect([...MESSAGE_TYPES].sort()).toEqual(schemaTypes.sort())
  })

  it('错误码枚举与 schema HostProtocolErrorCode 逐字一致', () => {
    const schemaCodes = hostProtocolSchema.definitions.HostProtocolErrorCode.enum
    expect(schemaCodes).toEqual([
      'IDE_PANEL_HOST_INVALID_PAYLOAD',
      'IDE_PANEL_HOST_UNKNOWN_TYPE',
      'IDE_PANEL_HOST_VERSION_INCOMPATIBLE'
    ])
  })
})

describe('契约投影：合法样本双通过（ajv ∧ decode）+ 编解码回环', () => {
  for (const [type, samples] of Object.entries(VALID)) {
    it(`${type}：${samples.length} 条合法样本`, () => {
      for (const msg of samples) {
        expect(validateEnvelope(msg), `ajv 应通过：${JSON.stringify(msg)}`).toBe(true)
        const decoded = decode(msg)
        expect(decoded.type).toBe(type)
        // 编码→解码回环（双端对账：合法载荷两端互认）
        const roundtripped = decode(encode(decoded))
        expect(roundtripped).toEqual(decoded)
      }
    })
  }
})

describe('契约投影：非法样本双拒绝（ajv 拒绝 ∧ decode 抛对应错误码）', () => {
  for (const { name, msg, code } of INVALID) {
    it(name, () => {
      expect(validateEnvelope(msg), `ajv 应拒绝：${JSON.stringify(msg)}`).toBe(false)
      try {
        decode(msg)
        expect.unreachable('decode 应抛 HostProtocolError')
      } catch (err) {
        expect(err).toBeInstanceOf(HostProtocolError)
        expect((err as HostProtocolError).code).toBe(code)
      }
    })
  }
})

describe('契约投影：config 缺省补齐与 clocks/ignoreRules 常量对账', () => {
  it('clocks 常量 == schema ConfigPayload default（协议投影锚定）', () => {
    const props = hostProtocolSchema.definitions.ConfigPayload.properties
    expect(DEBOUNCE_MS).toBe(props.debounceMs.default)
    expect(REVALIDATE_INTERVAL_MS).toBe(props.revalidateIntervalMs.default)
    expect(REVALIDATE_MAX_PATHS).toBe(props.revalidateMaxPaths.default)
    expect(HEARTBEAT_INTERVAL_MS).toBe(props.heartbeatIntervalMs.default)
    expect(SHUTDOWN_GRACE_MS).toBe(hostProtocolSchema.definitions.ShutdownPayload.properties.graceMs.default)
    expect(ACK_TIMEOUT_MS).toBe(5000) // schema AckPayload 描述钉死（无 default 字段，锚定数值）
  })

  it('DEFAULT_IGNORE_GLOBS == schema ignoreGlobs default（8 条逐字）', () => {
    expect([...DEFAULT_IGNORE_GLOBS]).toEqual(
      hostProtocolSchema.definitions.ConfigPayload.properties.ignoreGlobs.default
    )
  })
})

describe('契约投影：FsEventFrame 直接投影 frames.schema.json（不转引模块8）', () => {
  it('frame-batch.frames items $ref 指向 frames.schema.json（同构结构性承载）', () => {
    const ref =
      hostProtocolSchema.definitions.FrameBatchPayload.properties.frames.items.$ref
    expect(ref).toBe('frames.schema.json#/definitions/FsEventFrame')
    // frames.schema.json 中 FsEventFrame 三必填 + kind 三值（投影依据留痕）
    const fsf = framesSchema.definitions.FsEventFrame
    expect(fsf.required).toEqual(['root', 'path', 'kind'])
    expect(fsf.properties.kind.enum).toEqual(['change', 'add', 'unlink'])
  })
})

describe('协议常量锚定', () => {
  it('PROTOCOL_VERSION 为 1.1.0（1.0.0 V0.5 冻结 → 1.1.0 s0601 MINOR 补口）', () => {
    expect(PROTOCOL_VERSION).toBe('1.1.0')
  })

  it('MAJOR 版本不兼容：结构层（ajv）接受任意 semver，语义层（decode）拒绝并抛 VERSION_INCOMPATIBLE', () => {
    // 契约分层语义（$comment 版本兼容契约）：SemverVersion pattern 结构接受 '2.0.0'；
    // 「MAJOR 不一致 → 拒绝 + 上报 + 显式降级 InProcessHost」是接收方运行时语义，
    // 由 decode 承载而非 schema 结构承载——本用例钉死该分层，防误把版本闸门塞进结构层。
    const msg = env('shutdown', {}, '2.0.0')
    expect(validateEnvelope(msg)).toBe(true)
    try {
      decode(msg)
      expect.unreachable('decode 应抛 HostProtocolError')
    } catch (err) {
      expect(err).toBeInstanceOf(HostProtocolError)
      expect((err as HostProtocolError).code).toBe('IDE_PANEL_HOST_VERSION_INCOMPATIBLE')
    }
  })

  it('decode 接受同 MAJOR 任意 MINOR/PATCH？——否：schema additionalProperties:false + 同构建发布口径，decode 只查 MAJOR', () => {
    // 契约 $comment：双端同构建发布，MINOR/PATCH 差异本批不允许由结构承载；
    // decode 的版本闸门语义 = MAJOR 不一致拒绝（VERSION_INCOMPATIBLE），同 MAJOR 放行。
    const msg: HostMessage = decode(env('shutdown', {}, '1.3.7'))
    expect(msg.type).toBe('shutdown')
  })
})
