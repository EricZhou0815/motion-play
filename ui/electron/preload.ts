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
    onInputEvent: (callback: (key: string) => void) => {
        ipcRenderer.on('input-event', (_event, value) => callback(value));
    },

    // Triggers
    sendCapture: (name?: string, key?: string) => {
        ipcRenderer.send('capture-gesture', name, key);
    },
    sendToggleInput: (enabled: boolean) => {
        ipcRenderer.send('toggle-input', enabled);
    },
    quitApp: () => {
        ipcRenderer.send('quit-app');
    },
    startEngine: (username: string) => {
        ipcRenderer.send('start-engine', username);
    },
    stopEngine: () => {
        ipcRenderer.send('stop-engine');
    },
    updateGesture: (username: string, id: number, key: string | null, name: string | null, sensitivity: number | null) => {
        ipcRenderer.send('update-gesture', username, id, key, name, sensitivity);
    },
    deleteGesture: (username: string, id: number) => {
        ipcRenderer.send('delete-gesture', username, id);
    },
    login: (user: string, pass: string) => {
        return ipcRenderer.invoke('login', user, pass);
    },
    register: (user: string, email: string, pass: string) => {
        return ipcRenderer.invoke('register', user, email, pass);
    }
});
