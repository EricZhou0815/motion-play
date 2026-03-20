import { contextBridge, ipcRenderer } from 'electron';

// Expose secure IPC bridge to UI
contextBridge.exposeInMainWorld('electronAPI', {
    // Listeners
    onEngineLog: (callback: (data: string) => void) => {
        ipcRenderer.on('engine-log', (_event, value) => callback(value));
    },
    onLandmarksUpdate: (callback: (data: string) => void) => {
        ipcRenderer.on('landmarks-update', (_event, value) => callback(value));
    },
    onFrameUpdate: (callback: (base64: string) => void) => {
        ipcRenderer.on('frame-update', (_event, value) => callback(value));
    },
    onGestureSaved: (callback: (data: string) => void) => {
        ipcRenderer.on('gesture-saved', (_event, value) => callback(value));
    },

    // Triggers
    sendCapture: (name?: string, key?: string) => {
        ipcRenderer.send('capture-gesture', name, key);
    }
});
