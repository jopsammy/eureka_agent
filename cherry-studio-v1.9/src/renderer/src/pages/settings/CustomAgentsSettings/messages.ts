/**
 * f45 P10 · 兜底文案常量（i18n default value）。
 *
 * 生产以 `settings.eureka.agents.*`（3 个 locale）为准；本文件只作为
 * `t(key, { defaultValue: messages.xxx })` 的兜底文本，防止资源缺失时裸 key 上屏。
 */
import type { CustomAgentMode } from './types'

export const messages = {
  title: '自定义代理',
  description:
    '自定义代理以 `.eureka/agents/<id>.md` 为唯一真相源。创建/编辑后可锁定模型与思考档位、限制可用工具，并按 mode 暴露给 task 工具。',
  empty: '暂无自定义代理，点击右上角「新建」创建一个。',
  emptyDescription: '（无描述）',
  loading: '加载中…',
  error: '操作失败，请重试。',
  idRequired: '请填写 ID（不能为空）。',
  loadFailed: '加载自定义代理失败',
  saveFailed: '保存失败',
  deleteFailed: '删除失败',
  toolsLoadFailed: '工具清单加载失败，当前无可用工具。',
  scanErrorsTitle: '以下 md 因非法被排除：',

  modes: {
    primary: 'primary（可在输入栏套皮）',
    subagent: 'subagent（仅供 task 调用）',
    all: 'all（可套皮，也可供 task 调用）'
  } satisfies Record<CustomAgentMode, string>,

  sections: {
    identity: '基本信息',
    prompt: 'Prompt（追加到系统提示末尾）',
    mode: '模式',
    modelLock: '锁定模型',
    toolRestriction: '限制工具',
    delete: '危险操作'
  },

  fields: {
    id: 'ID',
    description: '描述',
    prompt: 'Prompt 正文',
    mode: 'Mode',
    lockModel: '锁定模型与思考档位',
    model: '模型',
    variant: '思考档位',
    restrictTools: '限制可用工具',
    allowedTools: '允许的工具',
    modelPlaceholder: '未选择',
    variantDefault: 'provider 默认'
  },

  hints: {
    id: 'ID 即文件名，保存后不可改名；建议使用小写短横线。',
    lockOff: '开启后本模式内固定使用所选模型与思考档位（切会话重置）。',
    toolsOff: '开启后仅允许勾选的工具可用；关闭时使用默认全量工具。',
    modeAllNote: '会话绑定仅 primary/all 生效；subagent 仅经 task 调用（V8）。',
    toolsEmpty: '工具清单为空，请检查核 / 桥连接。',
    variantInvalid: '当前思考档位不在所选模型的支持范围内。',
    variantInvalidSave: '所选模型不支持该思考档位，请选择有效档位或修复为默认。',
    variantNotSelected: '未选择 variant：保存后只锁 model，不锁 variant（provider 默认）。',
    variantUnavailable: '该 model 无可用 variant，variant 将使用 provider 默认。'
  },

  actions: {
    new: '新建',
    edit: '编辑',
    save: '保存',
    cancel: '取消',
    delete: '删除',
    saving: '保存中…',
    deleting: '删除中…',
    fixToDefault: '修复为默认'
  },

  deleteConfirm: {
    title: '确认删除该自定义代理？',
    body: '删除后该 agent 定义将从清单中移除，此操作不可撤销。',
    confirm: '确认删除',
    cancel: '取消删除'
  }
}
