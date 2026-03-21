"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
const electron_1 = require("electron");
const path = __importStar(require("path"));
const child_process_1 = require("child_process");
let mainWindow;
let pythonProcess;
function createWindow() {
    mainWindow = new electron_1.BrowserWindow({
        width: 1200,
        height: 800,
        webPreferences: {
            preload: path.join(__dirname, 'preload.js'),
            nodeIntegration: false,
            contextIsolation: true,
        },
        // Frameless window for premium feel
        titleBarStyle: 'hidden',
        backgroundColor: '#0a0b10'
    });
    // Load standard Vite dev port or built dist
    const isDev = !electron_1.app.isPackaged;
    if (isDev) {
        mainWindow.loadURL('http://localhost:5173');
        mainWindow.webContents.openDevTools();
    }
    else {
        mainWindow.loadFile(path.join(__dirname, '../dist/index.html'));
    }
    mainWindow.on('closed', () => {
        mainWindow = null;
        shutdownPython();
        // Since this is a harness app, we quit when the window is closed
        if (process.platform !== 'darwin') {
            electron_1.app.quit();
        }
        else {
            // Optional: for macOS, we can either stay in dock or quit. 
            // In our case, the engine MUST stop.
            electron_1.app.quit();
        }
    });
}
// ✨ Sidecar Engine: Spawning Python (Absolute Pathing)
function spawnPythonEngine(username = 'player1') {
    if (pythonProcess)
        return; // Already running
    const pythonBinary = 'python3';
    // Resolve absolute path to the Python main script
    const engineScript = path.resolve(electron_1.app.getAppPath(), '../src/main.py');
    const srcPath = path.resolve(electron_1.app.getAppPath(), '../src');
    process.stdout.write(`🔌 Attempting to spawn Python: ${pythonBinary} ${engineScript} user=${username}\n`);
    console.log(`🔌 Attempting to spawn Python: ${pythonBinary} ${engineScript}`);
    pythonProcess = (0, child_process_1.spawn)(pythonBinary, [engineScript, 'run', username], {
        env: { ...process.env, PYTHONPATH: srcPath },
        stdio: ['pipe', 'pipe', 'pipe']
    });
    let stdoutBuffer = '';
    pythonProcess.stdout?.on('data', (data) => {
        stdoutBuffer += data.toString();
        const lines = stdoutBuffer.split('\n');
        stdoutBuffer = lines.pop() || ''; // Buffer partial line
        for (const line of lines) {
            const trimmed = line.trim();
            if (!trimmed)
                continue;
            // 🧪 Telemetry Router (Must be strictly filtered)
            if (trimmed.includes('DATA:LANDMARKS:')) {
                const json = trimmed.split('DATA:LANDMARKS:')[1].trim();
                mainWindow?.webContents.send('landmarks-update', json);
            }
            else if (trimmed.includes('DATA:FRAME:')) {
                const base64 = trimmed.split('DATA:FRAME:')[1].trim();
                mainWindow?.webContents.send('frame-update', base64);
            }
            else if (trimmed.includes('DATA:INPUT_EVENT:')) {
                const key = trimmed.split('DATA:INPUT_EVENT:')[1].trim();
                mainWindow?.webContents.send('input-event', key);
            }
            else if (trimmed.includes('EVENT:GESTURE_SAVED:')) {
                const json = trimmed.split('EVENT:GESTURE_SAVED:')[1].trim();
                process.stdout.write(`✅ [Engine] Gesture Saved: ${json}\n`);
                mainWindow?.webContents.send('gesture-saved', json);
            }
            else if (trimmed.includes('DEBUG:') || trimmed.includes('ERROR:')) {
                process.stdout.write(`[Engine-Debug]: ${trimmed}\n`);
                mainWindow?.webContents.send('engine-log', trimmed);
            }
            else {
                // Heuristic filter: If it's a long string without spaces, it's leaked binary data
                if (trimmed.length < 300 && trimmed.includes(' ')) {
                    process.stdout.write(`[Python]: ${trimmed}\n`);
                    mainWindow?.webContents.send('engine-log', trimmed);
                }
            }
        }
    });
    pythonProcess.stderr?.on('data', (data) => {
        const raw = data.toString();
        console.error(`[Python-Error]: ${raw}`);
        mainWindow?.webContents.send('engine-log', `❌ Error: ${raw}`);
    });
    pythonProcess.on('exit', (code) => {
        console.log(`🛑 Python engine exited with code: ${code}`);
    });
    pythonProcess.on('error', (err) => {
        console.error(`❌ Failed to start Python process: ${err.message}`);
    });
}
// ✨ Universal Graceful Shutdown
function shutdownPython() {
    if (pythonProcess) {
        process.stdout.write("🛑 Initiating graceful Python shutdown...\n");
        pythonProcess.stdin?.write("QUIT\n");
        pythonProcess.kill('SIGTERM'); // Backup if stdin is blocked
        pythonProcess = null;
    }
}
// 🔌 UI -> Engine Control Logic
electron_1.ipcMain.on('capture-gesture', (_event, name, key) => {
    if (pythonProcess && pythonProcess.stdin) {
        const cmd = `CAPTURE:${name || 'NewGesture'}:${key || 'g'}\n`;
        process.stdout.write(`🔌 [Electron] Sending Capture Command: ${cmd}`);
        pythonProcess.stdin.write(cmd);
    }
});
electron_1.ipcMain.on('toggle-input', (_event, enabled) => {
    if (pythonProcess && pythonProcess.stdin) {
        const cmd = `TOGGLE_INPUT:${enabled ? 'ON' : 'OFF'}\n`;
        process.stdout.write(`🔌 [Electron] Sending Toggle Command: ${cmd}`);
        pythonProcess.stdin.write(cmd);
    }
});
electron_1.ipcMain.on('start-engine', (_event, username) => {
    spawnPythonEngine(username);
});
electron_1.ipcMain.on('stop-engine', () => {
    if (pythonProcess) {
        pythonProcess.stdin?.write("QUIT\n");
        const procToKill = pythonProcess;
        pythonProcess = null;
        setTimeout(() => procToKill.kill(), 500);
    }
});
electron_1.ipcMain.on('update-gesture', (_event, username, id, newKey, newName, sensitivity) => {
    const pythonBinary = 'python3';
    const engineScript = path.resolve(electron_1.app.getAppPath(), '../src/main.py');
    const srcPath = path.resolve(electron_1.app.getAppPath(), '../src');
    process.stdout.write(`🛠 [Electron] One-shot Update [${username}]: ${id} -> ${newKey || '-'} / ${newName || '-'} (S:${sensitivity})\n`);
    (0, child_process_1.spawn)(pythonBinary, [
        engineScript,
        'update',
        username,
        id.toString(),
        newKey || 'null',
        newName || 'null',
        sensitivity != null ? sensitivity.toString() : 'null'
    ], {
        env: { ...process.env, PYTHONPATH: srcPath }
    });
});
electron_1.ipcMain.on('delete-gesture', (_event, username, id) => {
    const pythonBinary = 'python3';
    const engineScript = path.resolve(electron_1.app.getAppPath(), '../src/main.py');
    const srcPath = path.resolve(electron_1.app.getAppPath(), '../src');
    process.stdout.write(`🗑 [Electron] One-shot Delete [${username}]: ${id}\n`);
    (0, child_process_1.spawn)(pythonBinary, [engineScript, 'delete', username, id.toString()], {
        env: { ...process.env, PYTHONPATH: srcPath }
    });
});
electron_1.ipcMain.handle('login', async (_event, user, pwd) => {
    return new Promise((resolve) => {
        const pythonBinary = 'python3';
        const engineScript = path.resolve(electron_1.app.getAppPath(), '../src/main.py');
        const srcPath = path.resolve(electron_1.app.getAppPath(), '../src');
        const child = (0, child_process_1.spawn)(pythonBinary, [engineScript, 'login', user, pwd], {
            env: { ...process.env, PYTHONPATH: srcPath }
        });
        let resolved = false;
        child.stdout.on('data', (d) => {
            const out = d.toString();
            process.stdout.write(`🐍 [Python Auth] ${out}`);
            if (out.includes('SUCCESS:AUTH:')) {
                resolved = true;
                resolve({ success: true, user: out.split('SUCCESS:AUTH:')[1].trim() });
            }
            if (out.includes('ERROR:AUTH:')) {
                resolved = true;
                resolve({ success: false, error: out.split('ERROR:AUTH:')[1].trim() });
            }
        });
        child.stderr.on('data', (d) => {
            const err = d.toString();
            process.stderr.write(`❌ [Python Error] ${err}`);
        });
        child.on('close', (code) => {
            if (!resolved) {
                resolve({ success: false, error: `Process exited with code ${code}` });
            }
        });
        setTimeout(() => {
            if (!resolved) {
                child.kill();
                resolve({ success: false, error: 'Authentication Timeout' });
            }
        }, 15000);
    });
});
electron_1.ipcMain.handle('register', async (_event, user, email, pwd) => {
    return new Promise((resolve) => {
        const pythonBinary = 'python3';
        const engineScript = path.resolve(electron_1.app.getAppPath(), '../src/main.py');
        const srcPath = path.resolve(electron_1.app.getAppPath(), '../src');
        const child = (0, child_process_1.spawn)(pythonBinary, [engineScript, 'register', user, email, pwd], {
            env: { ...process.env, PYTHONPATH: srcPath }
        });
        let resolved = false;
        child.stdout.on('data', (d) => {
            const out = d.toString();
            process.stdout.write(`🐍 [Python Auth] ${out}`);
            if (out.includes('SUCCESS:AUTH:')) {
                resolved = true;
                resolve({ success: true, user: out.split('SUCCESS:AUTH:')[1].trim() });
            }
            if (out.includes('ERROR:AUTH:')) {
                resolved = true;
                resolve({ success: false, error: out.split('ERROR:AUTH:')[1].trim() });
            }
        });
        child.stderr.on('data', (d) => {
            const err = d.toString();
            process.stderr.write(`❌ [Python Error] ${err}`);
        });
        child.on('close', (code) => {
            if (!resolved) {
                resolve({ success: false, error: `Process exited with code ${code}` });
            }
        });
        setTimeout(() => {
            if (!resolved) {
                child.kill();
                resolve({ success: false, error: 'Registration Timeout' });
            }
        }, 15000);
    });
});
electron_1.ipcMain.on('quit-app', () => {
    shutdownPython();
    setTimeout(() => {
        electron_1.app.quit();
    }, 300);
});
electron_1.app.on('ready', () => {
    createWindow();
});
electron_1.app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') {
        electron_1.app.quit();
    }
});
electron_1.app.on('will-quit', () => {
    shutdownPython();
});
electron_1.app.on('quit', () => {
    // Final cleanup
});
electron_1.app.on('activate', () => {
    if (mainWindow === null) {
        createWindow();
    }
});
