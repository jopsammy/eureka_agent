/**
 * f35 sound catalog — the single mapping table (W3-F brief §5.2 / V4 wiring).
 *
 * 19 inventory semantics (O-01..O-09, P-01..P-08, P-02Q, P-12) map to 22
 * playable sounds. All assets point at the frozen V4 set under
 * `modules/模块15_音景资产/assets/audio/v4/`.
 * Runtime consumers must go through this table; no second mapping is allowed.
 */
import type { SoundEventId, SoundMeta } from './types'

import madokaEngageUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_madoka_engage.wav?url'
import madokaDisengageUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_madoka_disengage.wav?url'
import messageSendUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_message_send.wav?url'
import ideRefDroppedUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_ide_ref_dropped.wav?url'
import ideDragStartUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_ide_drag_start.wav?url'
import idePanelToggleUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_ide_panel_toggle.wav?url'
import decisionSubmittedUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_decision_submitted.wav?url'
import toolPermissionGrantedUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_tool_permission_granted.wav?url'
import toolPermissionDeniedUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_tool_permission_denied.wav?url'
import actionSuccessUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_action_success.wav?url'
import turnCompleteUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_turn_complete.wav?url'
import decisionRequiredUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_decision_required.wav?url'
import questionAskedUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_question_asked.wav?url'
import toolRejectedUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_tool_rejected.wav?url'
import toolFailedUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_tool_failed.wav?url'
import turnFailedUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_turn_failed.wav?url'
import connectionLostUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_connection_lost.wav?url'
import connectionRestoredUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_connection_restored.wav?url'
import subagentTerminalUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_subagent_terminal.wav?url'
import bringupDoneUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_bringup_done.wav?url'
import awaitingElsewhereUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_awaiting_elsewhere.wav?url'
import rootPacingUrl from '../../../../../../modules/模块15_音景资产/assets/audio/v4/f35_root_pacing.wav?url'


export const SOUND_CATALOG: Record<SoundEventId, SoundMeta> = {
  madoka_engage: {
    id: 'madoka_engage',
    inventoryId: 'O-01',
    semantic: '开启 eureka（Madoka engage）',
    className: 'operation',
    priority: 'P1',
    asset: madokaEngageUrl,
    label: '开启 eureka'
  },
  madoka_disengage: {
    id: 'madoka_disengage',
    inventoryId: 'O-02',
    semantic: '关闭 eureka（Madoka leave）',
    className: 'operation',
    priority: 'P1',
    asset: madokaDisengageUrl,
    label: '关闭 eureka'
  },
  message_send: {
    id: 'message_send',
    inventoryId: 'O-03',
    semantic: '用户发送消息',
    className: 'operation',
    priority: 'P2',
    asset: messageSendUrl,
    label: '发送消息'
  },
  ide_ref_dropped: {
    id: 'ide_ref_dropped',
    inventoryId: 'O-04',
    semantic: 'IDE 文件拖入引用条（drop 落位）',
    className: 'operation',
    priority: 'P2',
    asset: ideRefDroppedUrl,
    label: '引用落位'
  },
  ide_drag_start: {
    id: 'ide_drag_start',
    inventoryId: 'O-05',
    semantic: 'IDE 文件拖拽开始',
    className: 'operation',
    priority: 'P3',
    asset: ideDragStartUrl,
    label: '拖拽起手'
  },
  ide_panel_toggle: {
    id: 'ide_panel_toggle',
    inventoryId: 'O-06',
    semantic: 'IDE 面板展开/收起/宽度档',
    className: 'operation',
    priority: 'P3',
    asset: idePanelToggleUrl,
    label: 'IDE 面板形态'
  },
  decision_submitted: {
    id: 'decision_submitted',
    inventoryId: 'O-07',
    semantic: '裁决提交（人类点选并提交）',
    className: 'operation',
    priority: 'P1',
    asset: decisionSubmittedUrl,
    label: '裁决提交'
  },
  tool_permission_granted: {
    id: 'tool_permission_granted',
    inventoryId: 'O-08',
    semantic: '工具权限人工批准',
    className: 'operation',
    priority: 'P2',
    asset: toolPermissionGrantedUrl,
    label: '权限批准'
  },
  tool_permission_denied: {
    id: 'tool_permission_denied',
    inventoryId: 'O-08',
    semantic: '工具权限人工拒绝',
    className: 'operation',
    priority: 'P2',
    asset: toolPermissionDeniedUrl,
    label: '权限拒绝'
  },
  action_success: {
    id: 'action_success',
    inventoryId: 'O-09',
    semantic: '复制/保存/导出成功',
    className: 'operation',
    priority: 'P3',
    asset: actionSuccessUrl,
    label: '操作成功'
  },
  turn_complete: {
    id: 'turn_complete',
    inventoryId: 'P-01',
    semantic: '主线程回合完成',
    className: 'notification',
    priority: 'P1',
    asset: turnCompleteUrl,
    label: '回合完成',
    chatbox: 'turn_complete'
  },
  decision_required: {
    id: 'decision_required',
    inventoryId: 'P-02',
    semantic: '提呈裁决到达（question_card）',
    className: 'notification',
    priority: 'P0',
    asset: decisionRequiredUrl,
    label: '裁决到达'
  },
  question_asked: {
    id: 'question_asked',
    inventoryId: 'P-02Q',
    semantic: '提问/请示（需你回应）',
    className: 'notification',
    priority: 'P1',
    asset: questionAskedUrl,
    label: '提问'
  },
  tool_rejected: {
    id: 'tool_rejected',
    inventoryId: 'P-03',
    semantic: '工具拒绝/治理拒绝（含 A3 deny）',
    className: 'error',
    priority: 'P0',
    asset: toolRejectedUrl,
    label: '治理拒绝'
  },
  tool_failed: {
    id: 'tool_failed',
    inventoryId: 'P-03',
    semantic: '普通工具失败',
    className: 'error',
    priority: 'P0',
    asset: toolFailedUrl,
    label: '工具失败'
  },
  turn_failed: {
    id: 'turn_failed',
    inventoryId: 'P-04',
    semantic: '流错误/异常/超时',
    className: 'error',
    priority: 'P0',
    asset: turnFailedUrl,
    label: '流异常',
    chatbox: 'error'
  },
  connection_lost: {
    id: 'connection_lost',
    inventoryId: 'P-05',
    semantic: '连接断开',
    className: 'notification',
    priority: 'P2',
    asset: connectionLostUrl,
    label: '连接断开'
  },
  connection_restored: {
    id: 'connection_restored',
    inventoryId: 'P-05',
    semantic: '连接恢复',
    className: 'notification',
    priority: 'P2',
    asset: connectionRestoredUrl,
    label: '连接恢复'
  },
  subagent_terminal: {
    id: 'subagent_terminal',
    inventoryId: 'P-06',
    semantic: '长任务（子代理）终态',
    className: 'notification',
    priority: 'P3',
    asset: subagentTerminalUrl,
    label: '子代理终态'
  },
  bringup_done: {
    id: 'bringup_done',
    inventoryId: 'P-07',
    semantic: '启动演出完成（bringup done）',
    className: 'notification',
    priority: 'P3',
    asset: bringupDoneUrl,
    label: '启动演出完成'
  },
  awaiting_elsewhere: {
    id: 'awaiting_elsewhere',
    inventoryId: 'P-08',
    semantic: '跨会话挂起/治理等待横幅',
    className: 'notification',
    priority: 'P3',
    asset: awaitingElsewhereUrl,
    label: '跨会话挂起'
  },
  root_pacing: {
    id: 'root_pacing',
    inventoryId: 'P-12',
    semantic: '主线程起搏（卡死恢复/续跑）',
    className: 'notification',
    priority: 'P3',
    asset: rootPacingUrl,
    label: '主线程起搏'
  }
}

export const ALL_SOUNDS: SoundMeta[] = Object.values(SOUND_CATALOG)

export const ALL_SOUND_IDS = ALL_SOUNDS.map((s) => s.id)

/** Chatbox basic feedback is exactly two semantics (D5), reusing the same assets. */
export const CHATBOX_SOUND_IDS: SoundEventId[] = ['turn_complete', 'turn_failed']

export function isSoundEventId(value: unknown): value is SoundEventId {
  return typeof value === 'string' && value in SOUND_CATALOG
}

export function soundsOfClass(className: SoundMeta['className']): SoundMeta[] {
  return ALL_SOUNDS.filter((s) => s.className === className)
}
