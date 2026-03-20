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

    mainWindow.on('closed', () => (mainWindow = null));
}

// ✨ Sidecar Engine: Spawning Python (Absolute Pathing)
function spawnPythonEngine() {
    const pythonBinary = 'python3';
    // Resolve absolute path to the Python main script
    const engineScript = path.resolve(app.getAppPath(), '../src/main.py');
    const srcPath = path.resolve(app.getAppPath(), '../src');

    process.stdout.write(`🔌 Attempting to spawn Python: ${pythonBinary} ${engineScript}\n`);
    console.log(`🔌 Attempting to spawn Python: ${pythonBinary} ${engineScript}`);

    pythonProcess = spawn(pythonBinary, [engineScript], {
        env: { ...process.env, PYTHONPATH: srcPath },
        stdio: ['pipe', 'pipe', 'pipe']
    });

    pythonProcess.stdout?.on('data', (data) => {
        const raw = data.toString();

        // 🧪 Telemetry Router: Silence high-frequency data from the terminal
        if (raw.includes('DATA:LANDMARKS:')) {
            const parts = raw.split('DATA:LANDMARKS:');
            const json = parts[1].split('\n')[0].trim();
            mainWindow?.webContents.send('landmarks-update', json);
        }

        if (raw.includes('DATA:FRAME:')) {
            const parts = raw.split('DATA:FRAME:');
            const base64 = parts[1].split('\n')[0].trim();
            mainWindow?.webContents.send('frame-update', base64);
        }

        if (raw.includes('EVENT:GESTURE_SAVED:')) {
            const parts = raw.split('EVENT:GESTURE_SAVED:');
            const json = parts[1].split('\n')[0].trim();
            process.stdout.write(`✅ EVENT: Gesture Saved to SQLite: ${json}\n`);
            mainWindow?.webContents.send('gesture-saved', json);
        }

        // 📝 Standard Logs: Only print if it's NOT a data packet
        if (!raw.includes('DATA:FRAME:') && !raw.includes('DATA:LANDMARKS:')) {
            // Clean up any stray fragments for the terminal
            const cleanLog = raw.replace(/DATA:FRAME:.*?\n/g, '').replace(/DATA:LANDMARKS:.*?\n/g, '').trim();
            if (cleanLog) {
                process.stdout.write(`[Python]: ${cleanLog}\n`);
                mainWindow?.webContents.send('engine-log', cleanLog);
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

// 🔌 UI -> Engine Control Logic
ipcMain.on('capture-gesture', (_event, name, key) => {
    if (pythonProcess && pythonProcess.stdin) {
        const cmd = `CAPTURE:${name || 'NewGesture'}:${key || 'g'}\n`;
        process.stdout.write(`🔌 [Electron] Sending Capture Command: ${cmd}`);
        pythonProcess.stdin.write(cmd);
    }
});

app.on('ready', () => {
    createWindow();
    spawnPythonEngine();
});

app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') {
        app.quit();
    }
});

app.on('quit', () => {
    if (pythonProcess) {
        pythonProcess.kill();
    }
});

app.on('activate', () => {
    if (mainWindow === null) {
        createWindow();
    }
});
