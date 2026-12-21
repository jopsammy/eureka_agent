/**
 * Provider 初始化器
 * 负责根据配置创建 providers 并注册到全局管理器
 * 使用新的 Extension 系统
 */
import { createAnthropic } from '@ai-sdk/anthropic';
import { createAzure } from '@ai-sdk/azure';
import { createDeepSeek } from '@ai-sdk/deepseek';
import { createGoogleGenerativeAI } from '@ai-sdk/google';
import { createOpenAI } from '@ai-sdk/openai';
import { createOpenAICompatible } from '@ai-sdk/openai-compatible';
import { createXai } from '@ai-sdk/xai';
import { createCherryIn } from '@cherrystudio/ai-sdk-provider';
import { createOpenRouter } from '@openrouter/ai-sdk-provider';
import { customProvider } from 'ai';
import { extensionRegistry } from './ExtensionRegistry';
import { ProviderExtension } from './ProviderExtension';
// ==================== Core Extensions ====================
const AnthropicExtension = ProviderExtension.create({
    name: 'anthropic',
    aliases: ['claude'],
    supportsImageGeneration: false,
    create: createAnthropic,
    toolFactories: {
        webSearch: (provider) => (config) => ({
            tools: { webSearch: provider.tools.webSearch_20260209(config) }
        }),
        urlContext: (provider) => (config) => ({
            tools: { urlContext: provider.tools.webFetch_20260209(config) }
        })
    }
});
/**
 * Azure Extension
 */
const AzureExtension = ProviderExtension.create({
    name: 'azure',
    aliases: ['azure-openai'],
    supportsImageGeneration: true,
    create: (settings) => {
        const provider = createAzure(settings);
        // Default to chat mode (AI SDK defaults to responses API)
        return customProvider({
            fallbackProvider: {
                ...provider,
                languageModel: (modelId) => provider.chat(modelId)
            }
        });
    },
    toolFactories: {
        webSearch: (provider) => (config) => ({
            tools: { webSearch: provider.tools.webSearchPreview(config) }
        })
    },
    variants: [
        {
            suffix: 'responses',
            name: 'Azure OpenAI Responses',
            // AI SDK defaults to responses API, so createAzure(settings) without
            // the chat override (used in base `create`) gives us Responses API behavior.
            transform: (_provider, settings) => createAzure(settings),
            toolFactories: {
                webSearch: (provider) => (config) => ({
                    tools: { webSearch: provider.tools.webSearchPreview(config) }
                })
            }
        },
        // Azure 上的 Claude 模型走 Anthropic SDK
        // https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry
        {
            suffix: 'anthropic',
            name: 'Azure Anthropic',
            transform: (_provider, settings) => createAnthropic({
                baseURL: (settings?.baseURL ?? '') + '/anthropic/v1',
                apiKey: settings?.apiKey ?? '',
                headers: settings?.headers
            }),
            toolFactories: {
                webSearch: (provider) => (config) => ({
                    tools: { webSearch: provider.tools.webSearch_20260209(config) }
                }),
                urlContext: (provider) => (config) => ({
                    tools: { urlContext: provider.tools.webFetch_20260209(config) }
                })
            }
        }
    ]
});
const CherryInExtension = ProviderExtension.create({
    name: 'cherryin',
    supportsImageGeneration: true,
    create: createCherryIn,
    variants: [
        {
            suffix: 'chat',
            name: 'CherryIN Chat',
            transform: (provider) => customProvider({
                fallbackProvider: {
                    ...provider,
                    languageModel: (modelId) => provider.chat(modelId)
                }
            })
        }
    ]
});
const DeepSeekExtension = ProviderExtension.create({
    name: 'deepseek',
    supportsImageGeneration: false,
    create: createDeepSeek
});
const GoogleExtension = ProviderExtension.create({
    name: 'google',
    aliases: ['google-ai', 'gemini', 'google-gemini'],
    supportsImageGeneration: true,
    create: createGoogleGenerativeAI,
    toolFactories: {
        webSearch: (provider) => (config) => ({
            tools: { webSearch: provider.tools.googleSearch(config) }
        }),
        urlContext: (provider) => (config) => ({
            tools: {
                urlContext: provider.tools.urlContext(config)
            }
        })
    }
});
const OpenAICompatibleExtension = ProviderExtension.create({
    name: 'openai-compatible',
    supportsImageGeneration: true,
    create: (settings) => {
        if (!settings) {
            throw new Error('OpenAI Compatible provider requires settings');
        }
        return createOpenAICompatible(settings);
    }
});
const OpenAIExtension = ProviderExtension.create({
    name: 'openai',
    aliases: ['openai-response'],
    supportsImageGeneration: true,
    create: createOpenAI,
    toolFactories: {
        webSearch: (provider) => (config) => ({
            tools: { webSearch: provider.tools.webSearch(config) }
        })
    },
    variants: [
        {
            suffix: 'chat',
            name: 'OpenAI Chat',
            resolveModel: (provider, modelId) => provider.chat(modelId),
            toolFactories: {
                webSearch: (provider) => (config) => ({
                    tools: { webSearch: provider.tools.webSearchPreview(config) }
                })
            }
        }
    ]
});
const OpenRouterExtension = ProviderExtension.create({
    name: 'openrouter',
    // TODO: 实现注册后修改拓展配置
    aliases: ['tokenflux'],
    supportsImageGeneration: true,
    create: createOpenRouter,
    toolFactories: {
        webSearch: () => (config) => ({
            providerOptions: { openrouter: config }
        })
    }
});
const XaiExtension = ProviderExtension.create({
    name: 'xai',
    aliases: ['grok'],
    supportsImageGeneration: true,
    create: createXai,
    variants: [
        {
            suffix: 'responses',
            name: 'xAI Responses',
            resolveModel: (provider, modelId) => provider.responses(modelId),
            toolFactories: {
                webSearch: (provider) => (config) => ({
                    tools: {
                        webSearch: provider.tools.webSearch(config?.webSearch ?? {}),
                        xSearch: provider.tools.xSearch(config?.xSearch ?? {})
                    }
                })
            }
        }
    ]
});
/**
 * 核心 provider extensions 列表
 */
export const coreExtensions = [
    OpenAIExtension,
    AnthropicExtension,
    AzureExtension,
    GoogleExtension,
    XaiExtension,
    DeepSeekExtension,
    OpenRouterExtension,
    OpenAICompatibleExtension,
    CherryInExtension
];
export const registeredProviderIds = (() => {
    const map = {};
    coreExtensions.forEach((ext) => {
        const config = ext.config;
        const name = config.name;
        map[name] = name;
        if (config.aliases) {
            config.aliases.forEach((alias) => {
                ;
                map[alias] = name;
            });
        }
        if (config.variants) {
            config.variants.forEach((variant) => {
                ;
                map[`${name}-${variant.suffix}`] = name;
            });
        }
    });
    return map;
})();
// ==================== 初始化 Extension Registry ====================
/**
 * 注册所有通用 extensions 到全局 registry
 * 在模块加载时自动执行
 *
 * 注意：只注册通用的 provider extensions（OpenAI, Anthropic, Google 等）
 * 项目特定的 extensions 应该在应用层单独注册
 */
// register() is idempotent — safe to call on HMR / re-import
extensionRegistry.registerAll(coreExtensions);
/**
 * Provider 初始化错误类型
 */
class ProviderInitializationError extends Error {
    providerId;
    cause;
    constructor(message, providerId, cause) {
        super(message);
        this.providerId = providerId;
        this.cause = cause;
        this.name = 'ProviderInitializationError';
    }
}
/**
 * 检查是否有对应的 Provider Extension
 */
export function hasProviderConfig(providerId) {
    return extensionRegistry.has(providerId);
}
// ==================== 导出错误类型 ====================
export { ProviderInitializationError };
