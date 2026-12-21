export function isAnthropicProvider(provider) {
    return provider.type === 'anthropic';
}
export function isOllamaProvider(provider) {
    return provider.type === 'ollama';
}
export function isGeminiProvider(provider) {
    return provider.type === 'gemini';
}
export function isAzureOpenAIProvider(provider) {
    return provider.type === 'azure-openai';
}
// FIXME: #13194
export function isVertexProvider(provider) {
    return provider.type === 'vertexai';
}
export function isPerplexityProvider(provider) {
    return provider.id === 'perplexity';
}
export function isCherryAIProvider(provider) {
    return provider.id === 'cherryai';
}
