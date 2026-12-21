/**
 * Convert a string to camelCase, ensuring it's a valid JavaScript identifier.
 *
 * - Normalizes to lowercase first, then capitalizes word boundaries
 * - Non-alphanumeric characters are treated as word separators
 * - Non-ASCII characters are dropped (ASCII-only output)
 * - If result starts with a digit, prefixes with underscore
 *
 * @example
 * toCamelCase('my-server') // 'myServer'
 * toCamelCase('MY_SERVER') // 'myServer'
 * toCamelCase('123tool')   // '_123tool'
 */
export function toCamelCase(str) {
    let result = str
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9]+(.)/g, (_, char) => char.toUpperCase())
        .replace(/[^a-zA-Z0-9]/g, '');
    if (result && !/^[a-zA-Z_]/.test(result)) {
        result = '_' + result;
    }
    return result;
}
/**
 * Build a valid JavaScript function name from server and tool names.
 * Uses camelCase for both parts.
 *
 * @param serverName - The MCP server name (optional)
 * @param toolName - The tool name
 * @param options - Configuration options
 * @returns A valid JS identifier
 */
export function buildMcpToolName(serverName, toolName, options = {}) {
    const { prefix = '', delimiter = '_', maxLength, existingNames } = options;
    const serverPart = serverName ? toCamelCase(serverName) : '';
    const toolPart = toCamelCase(toolName);
    const baseName = serverPart ? `${prefix}${serverPart}${delimiter}${toolPart}` : `${prefix}${toolPart}`;
    if (!existingNames) {
        return maxLength ? truncateToLength(baseName, maxLength) : baseName;
    }
    let name = maxLength ? truncateToLength(baseName, maxLength) : baseName;
    let counter = 1;
    while (existingNames.has(name)) {
        const suffix = String(counter);
        const truncatedBase = maxLength ? truncateToLength(baseName, maxLength - suffix.length) : baseName;
        name = `${truncatedBase}${suffix}`;
        counter++;
    }
    existingNames.add(name);
    return name;
}
function truncateToLength(str, maxLength) {
    if (str.length <= maxLength) {
        return str;
    }
    return str.slice(0, maxLength).replace(/_+$/, '');
}
/**
 * Generate a unique function name from server name and tool name.
 * Format: serverName_toolName (camelCase)
 *
 * @example
 * generateMcpToolFunctionName('github', 'search_issues') // 'github_searchIssues'
 */
export function generateMcpToolFunctionName(serverName, toolName, existingNames) {
    return buildMcpToolName(serverName, toolName, { existingNames });
}
/**
 * Builds a valid JavaScript function name for MCP tool calls.
 * Format: mcp__{serverName}__{toolName}
 *
 * @param serverName - The MCP server name
 * @param toolName - The tool name from the server
 * @returns A valid JS identifier in format mcp__{server}__{tool}, max 63 chars
 *
 * @example
 * buildFunctionCallToolName('github', 'search_issues') // 'mcp__github__searchIssues'
 */
export function buildFunctionCallToolName(serverName, toolName) {
    return buildMcpToolName(serverName, toolName, {
        prefix: 'mcp__',
        delimiter: '__',
        maxLength: 63
    });
}
