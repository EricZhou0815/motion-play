import { app, BrowserWindow, ipcMain } from 'electron';
import * as path from 'path';
import { spawn, ChildProcess } from 'child_process';

let mainWindow: BrowserWindow | null;
let pythonProcess: ChildProcess | null;

function createWindow() {
    mainWindow = new BrowserWindow({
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
    const isDev = !app.isPackaged;
    if (isDev) {
        mainWindow.loadURL('http://localhost:5173');
        mainWindow.webContents.openDevTools();
    } else {
        mainWindow.loadFile(path.join(__dirname, '../dist/index.html'));
    }

    mainWindow.on('closed', () => {
        mainWindow = null;
        shutdownPython();
        // Since this is a harness app, we quit when the window is closed
        if (process.platform !== 'darwin') {
            app.quit();
        } else {
            // Optional: for macOS, we can either stay in dock or quit. 
            // In our case, the engine MUST stop.
            app.quit(); 
        }
    });
}

// ✨ Sidecar Engine: Spawning Python (Absolute Pathing)
function spawnPythonEngine(username: string = 'player1') {
    if (pythonProcess) return; // Already running

    const pythonBinary = 'python3';
    // Resolve absolute path to the Python main script
    const engineScript = path.resolve(app.getAppPath(), '../src/main.py');
    const srcPath = path.resolve(app.getAppPath(), '../src');

    process.stdout.write(`🔌 Attempting to spawn Python: ${pythonBinary} ${engineScript} user=${username}\n`);
    console.log(`🔌 Attempting to spawn Python: ${pythonBinary} ${engineScript}`);

    pythonProcess = spawn(pythonBinary, [engineScript, 'run', username], {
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
            if (!trimmed) continue;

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
ipcMain.on('capture-gesture', (_event, name, key) => {
    if (pythonProcess && pythonProcess.stdin) {
        const cmd = `CAPTURE:${name || 'NewGesture'}:${key || 'g'}\n`;
        process.stdout.write(`🔌 [Electron] Sending Capture Command: ${cmd}`);
        pythonProcess.stdin.write(cmd);
    }
});

ipcMain.on('toggle-input', (_event, enabled: boolean) => {
    if (pythonProcess && pythonProcess.stdin) {
        const cmd = `TOGGLE_INPUT:${enabled ? 'ON' : 'OFF'}\n`;
        process.stdout.write(`🔌 [Electron] Sending Toggle Command: ${cmd}`);
        pythonProcess.stdin.write(cmd);
    }
});

ipcMain.on('start-engine', (_event, username: string) => {
    spawnPythonEngine(username);
});

ipcMain.on('stop-engine', () => {
    if (pythonProcess) {
        pythonProcess.stdin?.write("QUIT\n");
        const procToKill = pythonProcess;
        pythonProcess = null;
        setTimeout(() => procToKill.kill(), 500);
    }
});

ipcMain.on('update-gesture', (_event, username: string, id: number, newKey: string | null, newName: string | null, sensitivity: number | null) => {
    const pythonBinary = 'python3';
    const engineScript = path.resolve(app.getAppPath(), '../src/main.py');
    const srcPath = path.resolve(app.getAppPath(), '../src');

    process.stdout.write(`🛠 [Electron] One-shot Update [${username}]: ${id} -> ${newKey || '-'} / ${newName || '-'} (S:${sensitivity})\n`);
    spawn(pythonBinary, [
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

ipcMain.on('delete-gesture', (_event, username: string, id: number) => {
    const pythonBinary = 'python3';
    const engineScript = path.resolve(app.getAppPath(), '../src/main.py');
    const srcPath = path.resolve(app.getAppPath(), '../src');

    process.stdout.write(`🗑 [Electron] One-shot Delete [${username}]: ${id}\n`);
    spawn(pythonBinary, [engineScript, 'delete', username, id.toString()], {
        env: { ...process.env, PYTHONPATH: srcPath }
    });
});

ipcMain.handle('login', async (_event, user, pwd) => {
    return new Promise((resolve) => {
        const pythonBinary = 'python3';
        const engineScript = path.resolve(app.getAppPath(), '../src/main.py');
        const srcPath = path.resolve(app.getAppPath(), '../src');
        const child = spawn(pythonBinary, [engineScript, 'login', user, pwd], {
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

ipcMain.handle('register', async (_event, user, email, pwd) => {
    return new Promise((resolve) => {
        const pythonBinary = 'python3';
        const engineScript = path.resolve(app.getAppPath(), '../src/main.py');
        const srcPath = path.resolve(app.getAppPath(), '../src');
        const child = spawn(pythonBinary, [engineScript, 'register', user, email, pwd], {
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

ipcMain.on('quit-app', () => {
    shutdownPython();
    setTimeout(() => {
        app.quit();
    }, 300);
});

app.on('ready', () => {
    createWindow();
});

app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') {
        app.quit();
    }
});

app.on('will-quit', () => {
    shutdownPython();
});

app.on('quit', () => {
    // Final cleanup
});

app.on('activate', () => {
    if (mainWindow === null) {
        createWindow();
    }
});
