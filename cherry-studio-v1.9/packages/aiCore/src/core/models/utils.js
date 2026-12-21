export const isV2Model = (model) => {
    return typeof model === 'object' && model !== null && model.specificationVersion === 'v2';
};
export const isV3Model = (model) => {
    return typeof model === 'object' && model !== null && model.specificationVersion === 'v3';
};
/**
 * Type guard to check if a model has a modelId property
 */
export const hasModelId = (model) => {
    if (typeof model !== 'object' || model === null) {
        return false;
    }
    if (!('modelId' in model)) {
        return false;
    }
    const obj = model;
    return typeof obj.modelId === 'string';
};
