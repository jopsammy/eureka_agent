import { codeLanguages } from './code-languages';
export const imageExts = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'];
export const videoExts = ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv'];
export const audioExts = ['.mp3', '.wav', '.ogg', '.flac', '.aac'];
export const documentExts = ['.pdf', '.doc', '.docx', '.pptx', '.xlsx', '.odt', '.odp', '.ods'];
export const thirdPartyApplicationExts = ['.draftsExport'];
export const bookExts = ['.epub'];
export const API_SERVER_DEFAULTS = {
    HOST: '127.0.0.1',
    PORT: 23333
};
/**
 * A flat array of all file extensions known by the linguist database.
 * This is the primary source for identifying code files.
 */
const linguistExtSet = new Set();
for (const lang of Object.values(codeLanguages)) {
    if (lang.extensions) {
        for (const ext of lang.extensions) {
            linguistExtSet.add(ext);
        }
    }
}
export const codeLangExts = Array.from(linguistExtSet);
/**
 * A categorized map of custom text-based file extensions that are NOT included
 * in the linguist database. This is for special cases or project-specific files.
 */
export const customTextExts = new Map([
    [
        'language',
        [
            '.R', // R
            '.ets', // OpenHarmony,
            '.uniswap', // DeFi
            '.usf', // Unreal shader format
            '.ush' // Unreal shader header
        ]
    ],
    [
        'template',
        [
            '.vm' // Velocity
        ]
    ],
    [
        'config',
        [
            '.babelrc', // Babel
            '.bashrc',
            '.browserslistrc',
            '.conf',
            '.config', // 通用配置
            '.dockerignore', // Docker ignore
            '.eslintignore',
            '.eslintrc', // ESLint
            '.fishrc', // Fish shell配置
            '.htaccess', // Apache配置
            '.npmignore',
            '.npmrc', // npm
            '.prettierignore',
            '.prettierrc', // Prettier
            '.rc',
            '.robots', // robots.txt
            '.yarnrc',
            '.zshrc'
        ]
    ],
    [
        'document',
        [
            '.authors', // 作者文件
            '.changelog', // 变更日志
            '.license', // 许可证
            '.nfo', // 信息文件
            '.readme',
            '.text' // 纯文本
        ]
    ],
    [
        'data',
        [
            '.atom', // Feed格式
            '.ldif',
            '.map',
            '.ndjson' // 换行分隔JSON
        ]
    ],
    [
        'build',
        [
            '.bazel', // Bazel
            '.build', // Meson
            '.pom'
        ]
    ],
    [
        'database',
        [
            '.dml', // DDL/DML
            '.psql' // PostgreSQL
        ]
    ],
    [
        'web',
        [
            '.openapi', // API文档
            '.swagger'
        ]
    ],
    [
        'version',
        [
            '.bzrignore', // Bazaar ignore
            '.gitattributes', // Git attributes
            '.githistory', // Git history
            '.hgignore', // Mercurial ignore
            '.svnignore' // SVN ignore
        ]
    ],
    [
        'subtitle',
        [
            '.ass', // 字幕格式
            '.sub'
        ]
    ],
    [
        'log',
        [
            '.log',
            '.rpt' // 日志和报告 (移除了.out，因为通常是二进制可执行文件)
        ]
    ],
    [
        'eda',
        [
            '.cir',
            '.def', // LEF/DEF
            '.edif', // EDIF
            '.il',
            '.ils', // SKILL
            '.lef',
            '.net',
            '.scs', // Spectre
            '.sdf', // SDF
            '.spi'
        ]
    ]
]);
/**
 * A comprehensive list of all text-based file extensions, combining the
 * extensive list from the linguist database with our custom additions.
 * The Set ensures there are no duplicates.
 */
export const textExts = [...new Set([...Array.from(customTextExts.values()).flat(), ...codeLangExts])];
export const ZOOM_LEVELS = [0.25, 0.33, 0.5, 0.67, 0.75, 0.8, 0.9, 1, 1.1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4, 5];
// 从 ZOOM_LEVELS 生成 Ant Design Select 所需的 options 结构
export const ZOOM_OPTIONS = ZOOM_LEVELS.map((level) => ({
    value: level,
    label: `${Math.round(level * 100)}%`
}));
export const ZOOM_SHORTCUTS = [
    {
        key: 'zoom_in',
        shortcut: ['CommandOrControl', '='],
        editable: false,
        enabled: true,
        system: true
    },
    {
        key: 'zoom_out',
        shortcut: ['CommandOrControl', '-'],
        editable: false,
        enabled: true,
        system: true
    },
    {
        key: 'zoom_reset',
        shortcut: ['CommandOrControl', '0'],
        editable: false,
        enabled: true,
        system: true
    }
];
export const KB = 1024;
export const MB = 1024 * KB;
export const GB = 1024 * MB;
export const defaultLanguage = 'en-US';
export { UpgradeChannel };
var UpgradeChannel;
(function (UpgradeChannel) {
    UpgradeChannel["LATEST"] = "latest";
    UpgradeChannel["RC"] = "rc";
    UpgradeChannel["BETA"] = "beta"; // 预览版本
})(UpgradeChannel || (UpgradeChannel = {}));
export const DEFAULT_TIMEOUT = 30 * 1000 * 60;
export const occupiedDirs = ['logs', 'Network', 'Partitions/webview/Network'];
export const MIN_WINDOW_WIDTH = 960;
export const SECOND_MIN_WINDOW_WIDTH = 520;
export const MIN_WINDOW_HEIGHT = 600;
export const defaultByPassRules = 'localhost,127.0.0.1,::1';
export { codeTools };
var codeTools;
(function (codeTools) {
    codeTools["qwenCode"] = "qwen-code";
    codeTools["claudeCode"] = "claude-code";
    codeTools["geminiCli"] = "gemini-cli";
    codeTools["openaiCodex"] = "openai-codex";
    codeTools["iFlowCli"] = "iflow-cli";
    codeTools["githubCopilotCli"] = "github-copilot-cli";
    codeTools["kimiCli"] = "kimi-cli";
    codeTools["openCode"] = "opencode";
})(codeTools || (codeTools = {}));
export { terminalApps };
var terminalApps;
(function (terminalApps) {
    terminalApps["systemDefault"] = "Terminal";
    terminalApps["iterm2"] = "iTerm2";
    terminalApps["kitty"] = "kitty";
    terminalApps["alacritty"] = "Alacritty";
    terminalApps["wezterm"] = "WezTerm";
    terminalApps["ghostty"] = "Ghostty";
    terminalApps["tabby"] = "Tabby";
    // Windows terminals
    terminalApps["windowsTerminal"] = "WindowsTerminal";
    terminalApps["powershell"] = "PowerShell";
    terminalApps["cmd"] = "CMD";
    terminalApps["wsl"] = "WSL";
})(terminalApps || (terminalApps = {}));
export const MACOS_TERMINALS = [
    {
        id: terminalApps.systemDefault,
        name: 'Terminal',
        bundleId: 'com.apple.Terminal'
    },
    {
        id: terminalApps.iterm2,
        name: 'iTerm2',
        bundleId: 'com.googlecode.iterm2'
    },
    {
        id: terminalApps.kitty,
        name: 'kitty',
        bundleId: 'net.kovidgoyal.kitty'
    },
    {
        id: terminalApps.alacritty,
        name: 'Alacritty',
        bundleId: 'org.alacritty'
    },
    {
        id: terminalApps.wezterm,
        name: 'WezTerm',
        bundleId: 'com.github.wez.wezterm'
    },
    {
        id: terminalApps.ghostty,
        name: 'Ghostty',
        bundleId: 'com.mitchellh.ghostty'
    },
    {
        id: terminalApps.tabby,
        name: 'Tabby',
        bundleId: 'org.tabby'
    }
];
export const WINDOWS_TERMINALS = [
    {
        id: terminalApps.cmd,
        name: 'Command Prompt'
    },
    {
        id: terminalApps.powershell,
        name: 'PowerShell'
    },
    {
        id: terminalApps.windowsTerminal,
        name: 'Windows Terminal'
    },
    {
        id: terminalApps.wsl,
        name: 'WSL (Ubuntu/Debian)'
    },
    {
        id: terminalApps.alacritty,
        name: 'Alacritty'
    },
    {
        id: terminalApps.wezterm,
        name: 'WezTerm'
    }
];
export const WINDOWS_TERMINALS_WITH_COMMANDS = [
    {
        id: terminalApps.cmd,
        name: 'Command Prompt',
        command: (_, fullCommand) => ({
            command: 'cmd',
            args: ['/c', fullCommand]
        })
    },
    {
        id: terminalApps.powershell,
        name: 'PowerShell',
        command: (_, fullCommand) => ({
            command: 'powershell',
            args: ['-NoExit', '-Command', `& "${fullCommand}"`]
        })
    },
    {
        id: terminalApps.windowsTerminal,
        name: 'Windows Terminal',
        command: (_, fullCommand) => ({
            command: 'wt',
            args: ['--', 'cmd', '/c', fullCommand]
        })
    },
    {
        id: terminalApps.wsl,
        name: 'WSL (Ubuntu/Debian)',
        command: (_, fullCommand) => ({
            command: 'wsl',
            args: ['bash', '-c', `cmd.exe /c '${fullCommand}' ; read -p 'Press Enter to exit'`]
        })
    },
    {
        id: terminalApps.alacritty,
        name: 'Alacritty',
        customPath: '',
        command: (_, fullCommand) => ({
            command: 'alacritty',
            args: ['-e', 'cmd', '/c', fullCommand]
        })
    },
    {
        id: terminalApps.wezterm,
        name: 'WezTerm',
        customPath: '',
        command: (_, fullCommand) => ({
            command: 'wezterm',
            args: ['start', '--', 'cmd', '/c', fullCommand]
        })
    }
];
// Helper function to escape strings for AppleScript
const escapeForAppleScript = (str) => {
    // In AppleScript strings, backslashes and double quotes need to be escaped
    // When passed through osascript -e with single quotes, we need:
    // 1. Backslash: \ -> \\
    // 2. Double quote: " -> \"
    return str
        .replace(/\\/g, '\\\\') // Escape backslashes first
        .replace(/"/g, '\\"'); // Then escape double quotes
};
export const MACOS_TERMINALS_WITH_COMMANDS = [
    {
        id: terminalApps.systemDefault,
        name: 'Terminal',
        bundleId: 'com.apple.Terminal',
        command: (_directory, fullCommand) => ({
            command: 'sh',
            args: [
                '-c',
                `open -na Terminal && sleep 0.5 && osascript -e 'tell application "Terminal" to activate' -e 'tell application "Terminal" to do script "${escapeForAppleScript(fullCommand)}" in front window'`
            ]
        })
    },
    {
        id: terminalApps.iterm2,
        name: 'iTerm2',
        bundleId: 'com.googlecode.iterm2',
        command: (_directory, fullCommand) => ({
            command: 'sh',
            args: [
                '-c',
                `open -na iTerm && sleep 0.8 && osascript -e 'on waitUntilRunning()\n  repeat 50 times\n    tell application "System Events"\n      if (exists process "iTerm2") then exit repeat\n    end tell\n    delay 0.1\n  end repeat\nend waitUntilRunning\n\nwaitUntilRunning()\n\ntell application "iTerm2"\n  if (count of windows) = 0 then\n    create window with default profile\n    delay 0.3\n  else\n    tell current window\n      create tab with default profile\n    end tell\n    delay 0.3\n  end if\n  tell current session of current window to write text "${escapeForAppleScript(fullCommand)}"\n  activate\nend tell'`
            ]
        })
    },
    {
        id: terminalApps.kitty,
        name: 'kitty',
        bundleId: 'net.kovidgoyal.kitty',
        command: (_directory, fullCommand) => ({
            command: 'sh',
            args: [
                '-c',
                `cd "${_directory}" && open -na kitty --args --directory="${_directory}" sh -c "${fullCommand.replace(/\\/g, '\\\\').replace(/"/g, '\\"')}; exec \\$SHELL" && sleep 0.5 && osascript -e 'tell application "kitty" to activate'`
            ]
        })
    },
    {
        id: terminalApps.alacritty,
        name: 'Alacritty',
        bundleId: 'org.alacritty',
        command: (_directory, fullCommand) => ({
            command: 'sh',
            args: [
                '-c',
                `open -na Alacritty --args --working-directory "${_directory}" -e sh -c "${fullCommand.replace(/\\/g, '\\\\').replace(/"/g, '\\"')}; exec \\$SHELL" && sleep 0.5 && osascript -e 'tell application "Alacritty" to activate'`
            ]
        })
    },
    {
        id: terminalApps.wezterm,
        name: 'WezTerm',
        bundleId: 'com.github.wez.wezterm',
        command: (_directory, fullCommand) => ({
            command: 'sh',
            args: [
                '-c',
                `open -na WezTerm --args start --new-tab --cwd "${_directory}" -- sh -c "${fullCommand.replace(/\\/g, '\\\\').replace(/"/g, '\\"')}; exec \\$SHELL" && sleep 0.5 && osascript -e 'tell application "WezTerm" to activate'`
            ]
        })
    },
    {
        id: terminalApps.ghostty,
        name: 'Ghostty',
        bundleId: 'com.mitchellh.ghostty',
        command: (_directory, fullCommand) => ({
            command: 'sh',
            args: [
                '-c',
                `cd "${_directory}" && open -na Ghostty --args --working-directory="${_directory}" -e sh -c "${fullCommand.replace(/\\/g, '\\\\').replace(/"/g, '\\"')}; exec \\$SHELL" && sleep 0.5 && osascript -e 'tell application "Ghostty" to activate'`
            ]
        })
    },
    {
        id: terminalApps.tabby,
        name: 'Tabby',
        bundleId: 'org.tabby',
        command: (_directory, fullCommand) => ({
            command: 'sh',
            args: [
                '-c',
                `if pgrep -x "Tabby" > /dev/null; then
          open -na Tabby --args open && sleep 0.3
        else
          open -na Tabby --args open && sleep 2
        fi && osascript -e 'tell application "Tabby" to activate' -e 'set the clipboard to "${escapeForAppleScript(fullCommand)}"' -e 'tell application "System Events" to tell process "Tabby" to keystroke "v" using {command down}' -e 'tell application "System Events" to key code 36'`
            ]
        })
    }
];
// resources/scripts should be maintained manually
export const HOME_CHERRY_DIR = '.cherrystudio';
// CherryIN OAuth configuration
export const CHERRYIN_CONFIG = {
    CLIENT_ID: '2a348c87-bae1-4756-a62f-b2e97200fd6d',
    ALLOWED_HOSTS: ['https://open.cherryin.net', 'https://open.cherryin.dev'],
    REDIRECT_URI: 'eurekaagent://oauth/callback',
    SCOPES: 'openid profile email offline_access balance:read usage:read tokens:read tokens:write'
};
export const APP_NAME = 'Eureka Agent';
