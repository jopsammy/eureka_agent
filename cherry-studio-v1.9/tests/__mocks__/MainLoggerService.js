/* oslint-disable @typescript-eslint/no-empty-function */
// Simple mock LoggerService class for main process
export class MockMainLoggerService {
    static instance;
    static getInstance() {
        if (!MockMainLoggerService.instance) {
            MockMainLoggerService.instance = new MockMainLoggerService();
        }
        return MockMainLoggerService.instance;
    }
    static resetInstance() {
        MockMainLoggerService.instance = new MockMainLoggerService();
    }
    withContext() {
        return this;
    }
    finish() { }
    setLevel() { }
    getLevel() {
        return 'silly';
    }
    resetLevel() { }
    getLogsDir() {
        return '/mock/logs';
    }
    getBaseLogger() {
        return {};
    }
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
export const mockMainLoggerService = MockMainLoggerService.getInstance();
// Mock the LoggerService module for main process
const MainLoggerServiceMock = {
    LoggerService: MockMainLoggerService,
    loggerService: mockMainLoggerService
};
export default MainLoggerServiceMock;
