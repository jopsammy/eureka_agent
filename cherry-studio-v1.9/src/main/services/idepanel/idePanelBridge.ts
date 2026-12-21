/**
 * fs-event 推送管道（S4.5 T13 · E1/E2 汇合，设计书 v2 E1.2/E2.1）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.2。
 *
 * 管道：chokidar 原始事件 → FsEventDebouncer（100ms 窗口合并）→
 * FileViewGuard.maybeRefresh（E2 磁盘指纹闸门）→ **指纹变化才向 renderer
 * 推送**（ide-panel:fs-event 电平语义：renderer 收到的每帧都是磁盘真变化，
 * 重复/虚假事件在源头吸收——④-5 重放对抗的机械化基础）。
 *
 * unlink 帧：stat 必然 ENOENT，跳过闸门直接透传（kind='unlink' 无内容），
 * 并遗忘该路径指纹缓存（重 add 时重建基线）。
 *
 * F7 OV-4（G-6a 承接项闭合）：防抖器换用模块9 shared/debouncer（'@watcher-host'
 * 投影）——该实现为 cherry fsEventDebouncer.ts 的逐字语义搬迁，仅构造签名翻为
 * (onFlush, windowMs)，缺省窗 DEBOUNCE_MS=100 与 FS_EVENT_DEBOUNCE_MS 等价；
 * 行为断言面（idePanelBridge.test.ts 6 项）零改动。cherry 本地 fsEventDebouncer.ts
 * 保留（FS_EVENT_DEBOUNCE_MS 常量锚定既有契约断言）。
 */
import type { IdePanelFsEventFrame } from '@ide-panel/governance'
import { FsEventDebouncer, type RawFsEvent } from '@watcher-host'

import type { FileViewGuard } from './fileViewGuard'

/** 推送给 renderer 的合并帧（E1.2 'ide-panel:fs-event' 载荷；契约类型在 @shared/agents/types）。 */
export type FsEventFrame = IdePanelFsEventFrame

export interface FsEventPipeline {
  onRawEvent(ev: RawFsEvent): void
  dispose(): void
}

export function createFsEventPipeline(
  guard: FileViewGuard,
  emit: (frame: FsEventFrame) => void,
  windowMs?: number
): FsEventPipeline {
  // OV-4：模块9 签名为 (onFlush, windowMs)；windowMs 缺省 → DEBOUNCE_MS=100（语义等价）
  const debouncer = new FsEventDebouncer((events) => {
    void (async () => {
      for (const ev of events) {
        if (ev.kind === 'unlink') {
          guard.forget(ev.path)
          emit({ root: ev.root, path: ev.path, kind: 'unlink' })
          continue
        }
        const r = await guard.maybeRefresh(ev.path)
        if (!r.reloaded) continue
        emit({ root: ev.root, path: ev.path, kind: ev.kind, content: r.content, hash: r.hash })
      }
    })()
  }, windowMs)

  return {
    onRawEvent: (ev) => debouncer.push(ev),
    dispose: () => debouncer.dispose()
  }
}
