# cherryin|cherryai 剩余引用全量清单（分类留痕）

> 总计 282 行命中（src/renderer/src，含测试）。

## CHERRYAI_PROVIDER 注入（功能实现 · 保守保留）
- `/src/renderer/src/hooks/useStore.ts` — L17: import { CHERRYAI_PROVIDER } from '@renderer/config/providers'; L61: return store.getState().llm.providers.concat([CHERRYAI_PROVIDER])

## CherryAI free-model 回退（功能逻辑 · 保守保留）
- `/src/renderer/src/services/ErrorDiagnosisService.ts` — L1: import { CHERRYAI_PROVIDER } from '@renderer/config/providers'; L29: async function getCherryAiFreeModel(): Promise<Model | undefined> {; L31: const models = await fetchModels(CHERRYAI_PROVIDER); L34: logger.warn('Failed to fetch CherryAI free models'); L43: // CherryAI free model as primary diagnosis model; L44: const cherryModel = await getCherryAiFreeModel()

## CherryIN OAuth 流程（功能实现 · 保守保留）
- `/src/renderer/src/utils/oauth.ts` — L202: * CherryIN OAuth flow using Authorization Code with PKCE; L207: export const oauthWithCherryIn = async (setKey: (key: string) => void, config: NewApiOAuthConfig): Promise<str; L211: const { authUrl, state } = await window.api.cherryin.startOAuthFlow(oauthServer, apiHost); L263: const { apiKeys } = await window.api.cherryin.exchangeToken(code, state)

## aiCore 功能实现/测试（保守保留；测试勿动）
- `/src/renderer/src/aiCore/provider/providerConfig.ts` — L25: isCherryAIProvider,; L85: { match: isCherryAIProvider, format: (p) => formatApiHost(p.apiHost, false) },; L125: { match: (p) => p.id === 'cherryai', build: buildCherryAIConfig },; L131: { match: (_, id) => id === 'cherryin', build: buildCherryinConfig },; L253: function buildCherryinConfig(ctx: BuilderContext): ProviderConfig<'cherryin'> {; L254: const cherryinProvider = getProviderById(SystemProviderIds.cherryin) (+5)
- `/src/renderer/src/aiCore/services/listModels.ts` — L434: match: (p) => p.id === SystemProviderIds['new-api'] || p.type === 'new-api' || p.id === SystemProviderIds.cher
- `/src/renderer/src/aiCore/utils/options.ts` — L199: case 'cherryin':; L232: * For proxy providers (cherryin, aihubmix, newapi), this will be the actual SDK provider (e.g., 'google', 'ope; L254: *    - Otherwise → map to primary (this is a proxy provider like cherryin); L258: * - User writes `cherryin: { opt: 'val' }` → mapped to `google: { opt: 'val' }` (case 2, proxy); L286: // Proxy provider (cherryin, etc.) - map to actual AI SDK provider; L584: // Proxy providers (CherryIN, NewAPI) may annotate model.endpoint_type to force a specific protocol. (+1)
- `/src/renderer/src/aiCore/utils/reasoning.ts` — L435: case SystemProviderIds.cherryin: {
- `/src/renderer/src/aiCore/utils/websearch.ts` — L116: case 'cherryin': {

## label 映射（功能接线 · 保守保留）
- `/src/renderer/src/i18n/label.ts` — L38: cherryin: 'provider.cherryin',

## provider registry（功能本体 · 保守保留）
- `/src/renderer/src/config/providers.ts` — L16: import CherryInProviderLogo from '@renderer/assets/images/providers/cherryin.png'; L70: export const CHERRYAI_PROVIDER: SystemProvider = {; L71: id: 'cherryai' as SystemProviderId,; L72: name: 'CherryAI',; L82: cherryin: {; L83: id: 'cherryin', (+10)

## provider 工具（功能实现 · 保守保留）
- `/src/renderer/src/utils/provider.ts` — L128: provider.id === SystemProviderIds.cherryin; L140: return ['new-api', 'cherryin', 'aionly'].includes(provider.id) || provider.type === 'new-api'; L164: isCherryAIProvider,

## provider 服务（功能实现 · 保守保留）
- `/src/renderer/src/services/ProviderService.ts` — L29: if (provider?.id === 'cherryai') {; L31: 'Qwen/Qwen3-8B': 'cherryin',; L32: 'Qwen/Qwen3-Next-80B-A3B-Instruct': 'cherryin'

## provider 设置/OAuth 面板（服务功能面 · 保守保留）
- `/src/renderer/src/pages/settings/ProviderSettings/AddProviderPopup.tsx` — L252: // special case for cherryin-type, map to new-api internally; L253: setType(value === 'cherryin-type' ? 'new-api' : (value as ProviderType)); L262: { label: 'CherryIN', value: 'cherryin-type' },
- `/src/renderer/src/pages/settings/ProviderSettings/CherryINOAuth.tsx` — L2: import CherryINProviderLogo from '@renderer/assets/images/providers/cherryin.png'; L4: import { oauthWithCherryIn } from '@renderer/utils/oauth'; L13: const logger = loggerService.withContext('CherryINOAuth'); L15: const CHERRYIN_OAUTH_SERVER = 'https://open.cherryin.net'; L16: const CHERRYIN_TOPUP_URL = 'https://open.cherryin.net/console/topup'; L32: interface CherryINOAuthProps { (+11)
- `/src/renderer/src/pages/settings/ProviderSettings/CherryINSettings.tsx` — L6: interface CherryINSettingsProps {; L14: value: 'https://open.cherryin.net',; L16: description: 'open.cherryin.net'; L19: value: 'https://open.cherryin.ai',; L21: description: 'open.cherryin.ai'; L25: const CherryINSettings: FC<CherryINSettingsProps> = ({ providerId, apiHost, setApiHost }) => { (+1)
- `/src/renderer/src/pages/settings/ProviderSettings/ProviderSetting.tsx` — L57: import CherryINOAuth from './CherryINOAuth'; L58: import CherryINSettings from './CherryINSettings'; L83: SystemProviderIds.cherryin,; L119: const isCherryIN = provider.id === 'cherryin'; L403: if (isCherryIN) {; L412: }, [isCherryIN, provider]) (+3)
- `/src/renderer/src/pages/settings/ProviderSettings/ModelList/ModelList.tsx` — L115: const canAddCustomModel = provider.id !== SystemProviderIds.cherryin

## provider 路由（功能实现 · 保守保留）
- `/src/renderer/src/services/ApiService.ts` — L730: if (provider.id === 'cherryai') return true

## provider.cherryin 服务名（保守保留）
- `/src/renderer/src/i18n/locales/en-us.json` — L3580: "cherryin": "CherryIN",
- `/src/renderer/src/i18n/locales/zh-cn.json` — L3580: "cherryin": "CherryIN",
- `/src/renderer/src/i18n/locales/zh-tw.json` — L3580: "cherryin": "CherryIN",
- `/src/renderer/src/i18n/translate/de-de.json` — L3537: "cherryin": "CherryIN",
- `/src/renderer/src/i18n/translate/el-gr.json` — L3537: "cherryin": "CherryIN",
- `/src/renderer/src/i18n/translate/es-es.json` — L3537: "cherryin": "CherryIN",
- `/src/renderer/src/i18n/translate/fr-fr.json` — L3537: "cherryin": "CherryIN",
- `/src/renderer/src/i18n/translate/ja-jp.json` — L3537: "cherryin": "CherryIN",
- `/src/renderer/src/i18n/translate/pt-pt.json` — L3537: "cherryin": "CherryIN",
- `/src/renderer/src/i18n/translate/ro-ro.json` — L3537: "cherryin": "CherryIN",
- `/src/renderer/src/i18n/translate/ru-ru.json` — L3537: "cherryin": "CherryIN",
- `/src/renderer/src/i18n/translate/vi-vn.json` — L3537: "cherryin": "CherryIN",

## provider/cherryIn token 状态（功能实现 · 保守保留）
- `/src/renderer/src/store/llm.ts` — L50: cherryIn: {; L99: cherryIn: {; L243: setCherryInTokens: (state, action: PayloadAction<{ accessToken: string; refreshToken?: string }>) => {; L244: if (!state.settings.cherryIn) {; L245: state.settings.cherryIn = {; L251: state.settings.cherryIn.accessToken = action.payload.accessToken (+6)

## selector 内部命名（内部实现 · 保守保留）
- `/src/renderer/src/hooks/useProvider.ts` — L3: import { CHERRYAI_PROVIDER } from '@renderer/config/providers'; L40: .concat(CHERRYAI_PROVIDER); L53: const selectAllProvidersWithCherryAI = createSelector(selectProviders, (providers) =>; L54: [...providers, CHERRYAI_PROVIDER].map(normalizeProvider); L83: const allProviders = useAppSelector(selectAllProvidersWithCherryAI)

## 代码工具 provider 支持面（功能实现 · 保守保留）
- `/src/renderer/src/pages/code/CodeToolsPage.tsx` — L81: if (m.provider === 'cherryai') {
- `/src/renderer/src/pages/code/index.ts` — L42: export const GEMINI_SUPPORTED_PROVIDERS = ['aihubmix', 'dmxapi', 'new-api', 'cherryin']; L44: export const OPENAI_CODEX_SUPPORTED_PROVIDERS = ['openai', 'openrouter', 'aihubmix', 'new-api', 'cherryin']

## 免费试用模型 provider 归属标记（服务真名 · 保守保留）
- `/src/renderer/src/components/FreeTrialModelTag.tsx` — L21: if (model.provider !== 'cherryai') {; L28: providerId = 'cherryin'; L32: providerId = 'cherryin'

## 内置 MCP 归属字段（功能数据 · 保守保留）
- `/src/renderer/src/store/mcp.ts` — L99: provider: 'CherryAI',; L130: provider: 'CherryAI',; L144: provider: 'CherryAI',; L153: provider: 'CherryAI',; L166: provider: 'CherryAI',; L175: provider: 'CherryAI', (+5)
- `/src/renderer/src/utils/mcp-tools.ts` — L72: provider: 'CherryAI'

## 命名工具（功能实现 · 保守保留）
- `/src/renderer/src/utils/naming.ts` — L90: // for cherryin

## 外联 UA 标识头（U12 族 · 保守保留）
- `/src/renderer/src/utils/export.ts` — L704: 'User-Agent': 'CherryAI'; L726: 'User-Agent': 'CherryAI'

## 数据迁移（功能兼容 · 保守保留）
- `/src/renderer/src/store/migrate.ts` — L2293: addProvider(state, 'cherryin'); L2294: state.llm.providers = moveProvider(state.llm.providers, 'cherryin', 1); L2567: const cherryinProvider = state.llm.providers.find((provider) => provider.id === 'cherryin'); L2569: if (cherryinProvider) {; L2570: updateProvider(state, 'cherryin', {; L2571: apiHost: 'https://open.cherryin.ai', (+38)

## 模型工具（功能实现 · 保守保留）
- `/src/renderer/src/utils/model.ts` — L68: if (model.provider === 'cherryai') {

## 模型选择弹窗 cherryai 逻辑/归属标记（功能实现 · 保守保留）
- `/src/renderer/src/components/Popups/SelectModelPopup/agent-model-popup.tsx` — L87: prioritizedProviderIds={['cherryin']}
- `/src/renderer/src/components/Popups/SelectModelPopup/base-popup.tsx` — L131: const isCherryAi = provider.id === 'cherryai'; L149: {isCherryAi && <FreeTrialModelTag model={model} showLabel={false} />}; L214: const canNavigateToSettings = provider.id !== 'cherryai' && !!getProviderById(provider.id)

## 测试（勿动）
- `/src/renderer/src/utils/__tests__/api.test.ts` — L189: expect(routeToEndpoint('https://open.cherryin.net/v1/images/generations#')).toEqual({; L190: baseURL: 'https://open.cherryin.net/v1',; L196: expect(routeToEndpoint('https://open.cherryin.net/v1beta/models/imagen-4.0-generate-001:predict#')).toEqual({; L197: baseURL: 'https://open.cherryin.net/v1beta/models/imagen-4.0-generate-001',
- `/src/renderer/src/utils/__tests__/provider.test.ts` — L12: isCherryAIProvider,; L174: createSystemProvider({ id: SystemProviderIds.cherryin, type: 'openai', isSystem: true }); L190: expect(isNewApiProvider(createProvider({ id: SystemProviderIds.cherryin }))).toBe(true); L196: expect(isCherryAIProvider(createProvider({ id: 'cherryai' }))).toBe(true); L197: expect(isCherryAIProvider(createProvider())).toBe(false)
- `/src/renderer/src/store/thunk/__tests__/streamCallback.integration.test.ts` — L66: provider: 'cherryai',
- `/src/renderer/src/services/__tests__/ErrorDiagnosisService.test.ts` — L10: // Mock CHERRYAI_PROVIDER; L12: CHERRYAI_PROVIDER: { id: 'cherryai', type: 'openai', apiHost: 'https://api.cherry-ai.com', models: [] }; L57: // Default: CherryAI returns a free model as fallback; L58: mockFetchModels.mockResolvedValue([{ id: 'qwen', name: 'Qwen', provider: 'cherryai' }] as any); L105: it('uses CherryAI free model as primary', async () => {; L118: // First call should use CherryAI free model (primary), not defaultModel (+2)
- `/src/renderer/src/aiCore/utils/__tests__/options.test.ts` — L31: 'cherryin'; L943: it('should map cherryin provider ID to actual AI SDK provider ID (Google)', async () => {; L947: const cherryinProvider = {; L948: id: 'cherryin',; L952: apiHost: 'https://cherryin.com',; L959: provider: 'cherryin' (+30)
- `/src/renderer/src/aiCore/provider/__tests__/providerConfig.test.ts` — L64: import type { CherryInProviderSettings } from '@cherrystudio/ai-sdk-provider'; L97: cherryai?: { generateSignature: ReturnType<typeof vi.fn> }; L103: withCherryAI?: boolean; L116: if (options?.withCherryAI) {; L117: api.cherryai = {; L259: describe('CherryAI provider', () => { (+22)
- `/src/renderer/src/aiCore/provider/extensions/__tests__/types.test.ts` — L78: 'cherryin'

## 类型定义（功能面 · 保守保留）
- `/src/renderer/src/types/index.ts` — L352: export type PaintingProvider = 'zhipu' | 'aihubmix' | 'silicon' | 'dmxapi' | 'new-api' | 'ovms' | 'cherryin' |
- `/src/renderer/src/types/provider.ts` — L142: 'cherryin',; L214: cherryin: 'cherryin',

## 默认模型 provider（功能默认值 · 保守保留）
- `/src/renderer/src/config/models/default.ts` — L6: provider: 'cherryai',; L21: cherryin: [],

## 默认设置（功能默认值 · 保守保留）
- `/src/renderer/src/store/settings.ts` — L436: defaultPaintingProvider: 'cherryin',
