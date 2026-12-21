// 错误类型
export class ProviderError extends Error {
    providerId;
    code;
    cause;
    constructor(message, providerId, code, cause) {
        super(message);
        this.providerId = providerId;
        this.code = code;
        this.cause = cause;
        this.name = 'ProviderError';
    }
}
const METHOD_MAP = {
    text: 'languageModel',
    image: 'imageModel',
    embedding: 'embeddingModel',
    transcription: 'transcriptionModel',
    speech: 'speechModel'
};
