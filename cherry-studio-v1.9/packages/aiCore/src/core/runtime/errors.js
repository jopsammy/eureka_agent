/**
 * Error classes for runtime operations
 */
/**
 * Error thrown when image generation fails
 */
export class ImageGenerationError extends Error {
    providerId;
    modelId;
    cause;
    constructor(message, providerId, modelId, cause) {
        super(message);
        this.providerId = providerId;
        this.modelId = modelId;
        this.cause = cause;
        this.name = 'ImageGenerationError';
        // Maintain proper stack trace (for V8 engines)
        if (Error.captureStackTrace) {
            Error.captureStackTrace(this, ImageGenerationError);
        }
    }
}
/**
 * Error thrown when model resolution fails during image generation
 */
export class ImageModelResolutionError extends ImageGenerationError {
    constructor(modelId, providerId, cause) {
        super(`Failed to resolve image model: ${modelId}${providerId ? ` for provider: ${providerId}` : ''}`, providerId, modelId, cause);
        this.name = 'ImageModelResolutionError';
    }
}
