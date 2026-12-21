/**
 * 工具执行器类
 */
export class ToolExecutor {
    /**
     * 执行多个工具调用
     */
    async executeTools(toolUses, tools, controller) {
        const executedResults = [];
        for (const toolUse of toolUses) {
            try {
                const tool = tools[toolUse.toolName];
                if (!tool || typeof tool.execute !== 'function') {
                    throw new Error(`Tool "${toolUse.toolName}" has no execute method`);
                }
                // 发送 tool-call 事件
                controller.enqueue({
                    type: 'tool-call',
                    toolCallId: toolUse.id,
                    toolName: toolUse.toolName,
                    input: toolUse.arguments
                });
                const result = await tool.execute(toolUse.arguments, {
                    toolCallId: toolUse.id,
                    messages: [],
                    abortSignal: new AbortController().signal
                });
                // 发送 tool-result 事件
                controller.enqueue({
                    type: 'tool-result',
                    toolCallId: toolUse.id,
                    toolName: toolUse.toolName,
                    input: toolUse.arguments,
                    output: result
                });
                executedResults.push({
                    toolCallId: toolUse.id,
                    toolName: toolUse.toolName,
                    result,
                    isError: false
                });
            }
            catch (error) {
                console.error(`[MCP Prompt Stream] Tool execution failed: ${toolUse.toolName}`, error);
                // 处理错误情况
                const errorResult = this.handleToolError(toolUse, error, controller);
                executedResults.push(errorResult);
            }
        }
        return executedResults;
    }
    /**
     * 格式化工具结果为 Cherry Studio 标准格式
     */
    formatToolResults(executedResults) {
        return executedResults
            .map((tr) => {
            if (!tr.isError) {
                return `<tool_use_result>\n  <name>${tr.toolName}</name>\n  <result>${JSON.stringify(tr.result)}</result>\n</tool_use_result>`;
            }
            else {
                const error = tr.result || 'Unknown error';
                return `<tool_use_result>\n  <name>${tr.toolName}</name>\n  <error>${error}</error>\n</tool_use_result>`;
            }
        })
            .join('\n\n');
    }
    /**
     * 发送工具调用开始相关事件
     */
    // private sendToolStartEvents(controller: StreamController, toolUse: ToolUseResult): void {
    //   // 发送 tool-input-start 事件
    //   controller.enqueue({
    //     type: 'tool-input-start',
    //     id: toolUse.id,
    //     toolName: toolUse.toolName
    //   })
    // }
    /**
     * 处理工具执行错误
     */
    handleToolError(toolUse, error, controller) {
        // 使用 AI SDK 标准错误格式
        const toolError = {
            type: 'tool-error',
            toolCallId: toolUse.id,
            toolName: toolUse.toolName,
            input: toolUse.arguments,
            error
        };
        controller.enqueue(toolError);
        // 发送标准错误事件
        // controller.enqueue({
        //   type: 'tool-error',
        //   toolCallId: toolUse.id,
        //   error: error instanceof Error ? error.message : String(error),
        //   input: toolUse.arguments
        // })
        return {
            toolCallId: toolUse.id,
            toolName: toolUse.toolName,
            result: error,
            isError: true
        };
    }
}
