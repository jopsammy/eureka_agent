import { AnthropicMessagesLanguageModel } from '@ai-sdk/anthropic/internal';
import { GoogleGenerativeAILanguageModel } from '@ai-sdk/google/internal';
import { OpenAICompletionLanguageModel, OpenAIEmbeddingModel, OpenAIImageModel, OpenAIResponsesLanguageModel, OpenAISpeechModel, OpenAITranscriptionModel } from '@ai-sdk/openai/internal';
import { OpenAICompatibleChatLanguageModel } from '@ai-sdk/openai-compatible';
import { loadApiKey, withoutTrailingSlash } from '@ai-sdk/provider-utils';
export const CHERRYIN_PROVIDER_NAME = 'cherryin';
export const DEFAULT_CHERRYIN_BASE_URL = 'https://open.cherryin.net/v1';
export const DEFAULT_CHERRYIN_ANTHROPIC_BASE_URL = 'https://open.cherryin.net/v1';
export const DEFAULT_CHERRYIN_GEMINI_BASE_URL = 'https://open.cherryin.net/v1beta/models';
const ANTHROPIC_PREFIX = /^anthropic\//i;
const GEMINI_PREFIX = /^google\//i;
const resolveApiKey = (options) => loadApiKey({
    apiKey: options.apiKey,
    environmentVariableName: 'CHERRYIN_API_KEY',
    description: 'CherryIN'
});
const isAnthropicModel = (modelId) => ANTHROPIC_PREFIX.test(modelId);
const isGeminiModel = (modelId) => GEMINI_PREFIX.test(modelId);
const createCustomFetch = (originalFetch) => {
    return async (url, options) => {
        if (options?.body) {
            try {
                const body = JSON.parse(options.body);
                if (body.tools && Array.isArray(body.tools) && body.tools.length === 0 && body.tool_choice) {
                    delete body.tool_choice;
                    options.body = JSON.stringify(body);
                }
            }
            catch (error) {
                // ignore error
            }
        }
        return originalFetch ? originalFetch(url, options) : fetch(url, options);
    };
};
class CherryInOpenAIChatLanguageModel extends OpenAICompatibleChatLanguageModel {
    constructor(modelId, settings) {
        super(modelId, {
            ...settings,
            fetch: createCustomFetch(settings.fetch)
        });
    }
}
const resolveConfiguredHeaders = (headers) => {
    if (typeof headers === 'function') {
        return { ...headers() };
    }
    return headers ? { ...headers } : {};
};
const toBearerToken = (authorization) => (authorization ? authorization.replace(/^Bearer\s+/i, '') : undefined);
const createJsonHeadersGetter = (options) => {
    return () => ({
        Authorization: `Bearer ${resolveApiKey(options)}`,
        ...resolveConfiguredHeaders(options.headers)
    });
};
const createAuthHeadersGetter = (options) => {
    return () => ({
        Authorization: `Bearer ${resolveApiKey(options)}`,
        ...resolveConfiguredHeaders(options.headers)
    });
};
export const createCherryIn = (options = {}) => {
    const { baseURL = DEFAULT_CHERRYIN_BASE_URL, anthropicBaseURL = DEFAULT_CHERRYIN_ANTHROPIC_BASE_URL, geminiBaseURL = DEFAULT_CHERRYIN_GEMINI_BASE_URL, fetch, endpointType } = options;
    const getJsonHeaders = createJsonHeadersGetter(options);
    const getAuthHeaders = createAuthHeadersGetter(options);
    const url = ({ path }) => `${withoutTrailingSlash(baseURL)}${path}`;
    const createAnthropicModel = (modelId) => new AnthropicMessagesLanguageModel(modelId, {
        provider: `${CHERRYIN_PROVIDER_NAME}.anthropic`,
        baseURL: anthropicBaseURL,
        headers: () => {
            const headers = getJsonHeaders();
            const apiKey = toBearerToken(headers.Authorization);
            return {
                ...headers,
                'x-api-key': apiKey
            };
        },
        fetch,
        supportedUrls: () => ({
            'image/*': [/^https?:\/\/.*$/]
        })
    });
    const createGeminiModel = (modelId) => new GoogleGenerativeAILanguageModel(modelId, {
        provider: `${CHERRYIN_PROVIDER_NAME}.google`,
        baseURL: geminiBaseURL,
        headers: () => {
            const headers = getJsonHeaders();
            const apiKey = toBearerToken(headers.Authorization);
            return {
                ...headers,
                'x-goog-api-key': apiKey
            };
        },
        fetch,
        generateId: () => `${CHERRYIN_PROVIDER_NAME}-${Date.now()}`,
        supportedUrls: () => ({})
    });
    const createOpenAIChatModel = (modelId, settings = {}) => new CherryInOpenAIChatLanguageModel(modelId, {
        provider: `${CHERRYIN_PROVIDER_NAME}.openai-chat`,
        url,
        headers: () => ({
            ...getJsonHeaders(),
            ...settings.headers
        }),
        fetch
    });
    const createChatModelByModelId = (modelId, settings = {}) => {
        if (isAnthropicModel(modelId)) {
            return createAnthropicModel(modelId);
        }
        if (isGeminiModel(modelId)) {
            return createGeminiModel(modelId);
        }
        return new OpenAIResponsesLanguageModel(modelId, {
            provider: `${CHERRYIN_PROVIDER_NAME}.openai`,
            url,
            headers: () => ({
                ...getJsonHeaders(),
                ...settings.headers
            }),
            fetch
        });
    };
    const createChatModel = (modelId, settings = {}) => {
        if (!endpointType)
            return createChatModelByModelId(modelId, settings);
        switch (endpointType) {
            case 'anthropic':
                return createAnthropicModel(modelId);
            case 'gemini':
                return createGeminiModel(modelId);
            case 'openai':
                return createOpenAIChatModel(modelId);
            case 'openai-response':
            default:
                return new OpenAIResponsesLanguageModel(modelId, {
                    provider: `${CHERRYIN_PROVIDER_NAME}.openai`,
                    url,
                    headers: () => ({
                        ...getJsonHeaders(),
                        ...settings.headers
                    }),
                    fetch
                });
        }
    };
    const createCompletionModel = (modelId, settings = {}) => new OpenAICompletionLanguageModel(modelId, {
        provider: `${CHERRYIN_PROVIDER_NAME}.completion`,
        url,
        headers: () => ({
            ...getJsonHeaders(),
            ...settings.headers
        }),
        fetch
    });
    const createEmbeddingModel = (modelId, settings = {}) => new OpenAIEmbeddingModel(modelId, {
        provider: `${CHERRYIN_PROVIDER_NAME}.embeddings`,
        url,
        headers: () => ({
            ...getJsonHeaders(),
            ...settings.headers
        }),
        fetch
    });
    const createResponsesModel = (modelId) => new OpenAIResponsesLanguageModel(modelId, {
        provider: `${CHERRYIN_PROVIDER_NAME}.responses`,
        url,
        headers: () => ({
            ...getJsonHeaders()
        }),
        fetch
    });
    const createImageModel = (modelId, settings = {}) => new OpenAIImageModel(modelId, {
        provider: `${CHERRYIN_PROVIDER_NAME}.image`,
        url,
        headers: () => ({
            ...getJsonHeaders(),
            ...settings.headers
        }),
        fetch
    });
    const createTranscriptionModel = (modelId) => new OpenAITranscriptionModel(modelId, {
        provider: `${CHERRYIN_PROVIDER_NAME}.transcription`,
        url,
        headers: () => ({
            ...getAuthHeaders()
        }),
        fetch
    });
    const createSpeechModel = (modelId) => new OpenAISpeechModel(modelId, {
        provider: `${CHERRYIN_PROVIDER_NAME}.speech`,
        url,
        headers: () => ({
            ...getJsonHeaders()
        }),
        fetch
    });
    const provider = (modelId, settings) => createChatModel(modelId, settings);
    provider.specificationVersion = 'v3';
    provider.languageModel = createChatModel;
    provider.chat = createOpenAIChatModel;
    provider.responses = createResponsesModel;
    provider.completion = createCompletionModel;
    provider.embedding = createEmbeddingModel;
    provider.embeddingModel = createEmbeddingModel;
    provider.image = createImageModel;
    provider.imageModel = createImageModel;
    provider.transcription = createTranscriptionModel;
    provider.transcriptionModel = createTranscriptionModel;
    provider.speech = createSpeechModel;
    provider.speechModel = createSpeechModel;
    return provider;
};
export const cherryIn = createCherryIn();
