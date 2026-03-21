"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const electron_1 = require("electron");
// Expose secure IPC bridge to UI
electron_1.contextBridge.exposeInMainWorld('electronAPI', {
    // Listeners
    onEngineLog: (callback) => {
        electron_1.ipcRenderer.on('engine-log', (_event, value) => callback(value));
    },
    onLandmarksUpdate: (callback) => {
        electron_1.ipcRenderer.on('landmarks-update', (_event, value) => callback(value));
    },
    onFrameUpdate: (callback) => {
        electron_1.ipcRenderer.on('frame-update', (_event, value) => callback(value));
    },
    onGestureSaved: (callback) => {
        electron_1.ipcRenderer.on('gesture-saved', (_event, value) => callback(value));
    },
    onInputEvent: (callback) => {
        electron_1.ipcRenderer.on('input-event', (_event, value) => callback(value));
    },
    // Triggers
    sendCapture: (name, key) => {
        electron_1.ipcRenderer.send('capture-gesture', name, key);
    },
    sendToggleInput: (enabled) => {
        electron_1.ipcRenderer.send('toggle-input', enabled);
    },
    quitApp: () => {
        electron_1.ipcRenderer.send('quit-app');
    },
    startEngine: (username) => {
        electron_1.ipcRenderer.send('start-engine', username);
    },
    stopEngine: () => {
        electron_1.ipcRenderer.send('stop-engine');
    },
    updateGesture: (username, id, key, name, sensitivity) => {
        electron_1.ipcRenderer.send('update-gesture', username, id, key, name, sensitivity);
    },
    deleteGesture: (username, id) => {
        electron_1.ipcRenderer.send('delete-gesture', username, id);
    },
    login: (user, pass) => {
        return electron_1.ipcRenderer.invoke('login', user, pass);
    },
    register: (user, email, pass) => {
        return electron_1.ipcRenderer.invoke('register', user, email, pass);
    }
});
