export const isPlainObject = (value) => {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
};
export function deepMergeObjects(target, source) {
    const result = { ...target };
    Object.entries(source).forEach(([key, value]) => {
        if (isPlainObject(value) && isPlainObject(result[key])) {
            result[key] = deepMergeObjects(result[key], value);
        }
        else {
            result[key] = value;
        }
    });
    return result;
}
