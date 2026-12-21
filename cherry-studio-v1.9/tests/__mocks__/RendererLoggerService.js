/* oxlint-disable @typescript-eslint/no-empty-function */
// Simple mock LoggerService class for renderer process
export class MockRendererLoggerService {
    static instance;
    static getInstance() {
        if (!MockRendererLoggerService.instance) {
            MockRendererLoggerService.instance = new MockRendererLoggerService();
        }
        return MockRendererLoggerService.instance;
    }
    static resetInstance() {
        MockRendererLoggerService.instance = new MockRendererLoggerService();
    }
    initWindowSource() { }
    withContext() {
        return this;
    }
    setLevel() { }
    getLevel() {
        return 'silly';
    }
    resetLevel() { }
    error(...args) {
        console.error(...args);
    }
    warn(...args) {
        console.warn(...args);
    }
    info(...args) {
        console.info(...args);
    }
    verbose(...args) {
        console.log(...args);
    }
    debug(...args) {
        console.debug(...args);
    }
    silly(...args) {
        console.log(...args);
    }
}
// Create and export the mock instance
export const mockRendererLoggerService = MockRendererLoggerService.getInstance();
// Mock the LoggerService module
const RendererLoggerServiceMock = {
    LoggerService: MockRendererLoggerService,
    loggerService: mockRendererLoggerService
};
export default RendererLoggerServiceMock;
