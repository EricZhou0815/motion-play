import React, { useState, useEffect } from 'react';
import { Camera, Settings, Activity, Trash2, Edit3, ChevronRight, Zap, Power } from 'lucide-react';
import './styles/App.css';
import { GestureConfig } from './types/gestures';

declare global {
    interface Window {
        electronAPI: {
            onEngineLog: (callback: (data: string) => void) => void;
            onLandmarksUpdate: (callback: (data: string) => void) => void;
            onFrameUpdate: (callback: (base64: string) => void) => void;
            onGestureSaved: (callback: (data: string) => void) => void;
            onInputEvent: (callback: (key: string) => void) => void;
            sendCapture: (name?: string, key?: string) => void;
            sendToggleInput: (enabled: boolean) => void;
            quitApp: () => void;
        };
    }
}

// Standard skeleton simulation for UI mockup
const MockGestures: GestureConfig[] = [
    { gesture_id: 1, gesture_name: 'Jump Strike', keyboard_input: 'SPACE' },
    { gesture_id: 2, gesture_name: 'Shield Up', keyboard_input: 'Q' },
    { gesture_id: 3, gesture_name: 'Sword Swing', keyboard_input: '1' }
];

const App: React.FC = () => {
    const [gestures, setGestures] = useState<GestureConfig[]>(MockGestures);
    const [engineLog, setEngineLog] = useState<string>("Initializing Engine...");
    const [isCapturing, setIsCapturing] = useState(false);
    const [currentFrame, setCurrentFrame] = useState<string>("");
    const [realInputEnabled, setRealInputEnabled] = useState(true);
    const [activeInput, setActiveInput] = useState<{key: string, timestamp: number} | null>(null);

    useEffect(() => {
        // 🎧 Listen for real-time logs and telemetry from Python Sidecar
        if (window.electronAPI) {
            window.electronAPI.onEngineLog((data: string) => {
                setEngineLog(data.slice(-50));
            });

            window.electronAPI.onFrameUpdate((base64: string) => {
                // Low-latency base64 JPEG stream
                setCurrentFrame(`data:image/jpeg;base64,${base64}`);
            });

            window.electronAPI.onLandmarksUpdate((json: string) => {
                // High-frequency telemetry stream (Can be used for skeletal rendering)
                try {
                    const data = JSON.parse(json);
                    // Update state if needed for overlays
                } catch (e) { }
            });

            window.electronAPI.onGestureSaved((json: string) => {
                const newGesture = JSON.parse(json) as GestureConfig;
                setGestures(prev => [...prev.filter(g => g.gesture_id !== newGesture.gesture_id), newGesture]);
                setIsCapturing(false);
            });

            window.electronAPI.onInputEvent((key: string) => {
                setActiveInput({ key, timestamp: Date.now() });
                // Clear active input after 1s
                setTimeout(() => {
                    setActiveInput(prev => (prev && Date.now() - prev.timestamp >= 900) ? null : prev);
                }, 1000);
            });
        }
    }, [gestures.length]);

    const handleToggleInput = () => {
        const newState = !realInputEnabled;
        setRealInputEnabled(newState);
        if (window.electronAPI) {
            window.electronAPI.sendToggleInput(newState);
        }
    };

    const handleCapture = () => {
        setIsCapturing(true);
        // Trigger IPC to Python via Electron with unique metadata
        if (window.electronAPI) {
            const name = `G-${gestures.length + 1}`;
            window.electronAPI.sendCapture(name, 'g');
        }
    };

    const handleQuit = () => {
        if (window.electronAPI) {
            window.electronAPI.quitApp();
        }
    };

    return (
        <div className="dashboard">
            {/* 🚀 MAIN VIEWPORT (LEFT) */}
            <main className="engine-viewport">
                {/* Placeholder for Camera Stream (in reality, rendered via Electron or WebRTC) */}
                <div className="engine-logs">
                    <Activity size={12} style={{ marginRight: 8, color: '#00f2ff' }} />
                    {engineLog}
                </div>

                {/* Dynamic Camera Feed (Rendered from Python Engine via IPC) */}
                <div className="hud-overlay"></div>
                {currentFrame ? (
                    <img
                        src={currentFrame}
                        className="camera-preview"
                        alt="Live Analysis Feed"
                    />
                ) : (
                    <div className="preview-placeholder">
                        <Activity className="animate-pulse" />
                        WAITING FOR ENGINE...
                    </div>
                )}

                {/* 🎹 INPUT OVERLAY */}
                {activeInput && (
                    <div className="input-feedback-overlay">
                        <div className="key-echo">{activeInput.key}</div>
                        {!realInputEnabled && <div className="display-only-tag">DISPLAY ONLY</div>}
                    </div>
                )}

                {/* Visual Cue for Capture */}
                {isCapturing && <div className="capture-flash" style={{
                    position: 'absolute', top: 0, left: 0, width: '100%', height: '100%',
                    background: '#fff', opacity: 0.8, zIndex: 10
                }}></div>}

                <div className="capture-controls">
                    <button className="btn-primary" onClick={handleCapture}>
                        <Camera size={18} style={{ marginRight: 10 }} />
                        {isCapturing ? '3... 2... 1...' : 'CAPTURE GESTURE'}
                    </button>
                    <button className="btn-primary" style={{ background: 'rgba(255,255,255,0.1)', boxShadow: 'none' }}>
                        RE-CALIBRATE
                    </button>
                </div>
            </main>

            {/* 🔮 GESTURE REGISTRY (RIGHT) */}
            <aside className="sidebar">
                <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
                    <h2>G-Registry</h2>
                    <div style={{ display: 'flex', gap: 15, alignItems: 'center' }}>
                        <Settings size={20} color="rgba(255,255,255,0.4)" style={{ cursor: 'pointer' }} />
                        <button 
                            onClick={handleQuit}
                            className="btn-quit"
                            title="Quit Application"
                        >
                            <Power size={18} />
                        </button>
                    </div>
                </header>

                <div className="gesture-list">
                    {gestures.map((g) => (
                        <div key={g.gesture_id} className="gesture-card">
                            <div className="gesture-info">
                                <div className="gesture-name">{g.gesture_name}</div>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                    <Zap size={12} color="#00f2ff" />
                                    <span className="gesture-key-pill">{g.keyboard_input}</span>
                                </div>
                            </div>
                            <div style={{ display: 'flex', gap: 12, opacity: 0.4 }}>
                                <Edit3 size={16} cursor="pointer" />
                                <Trash2 size={16} cursor="pointer" />
                                <ChevronRight size={16} />
                            </div>
                        </div>
                    ))}
                </div>

                <div style={{ marginTop: 'auto', padding: '20px', display: 'flex', flexDirection: 'column', gap: 12 }}>
                    <div style={{ background: 'rgba(112, 0, 255, 0.1)', padding: 16, borderRadius: 12, border: '1px solid rgba(112, 0, 255, 0.2)' }}>
                        <div style={{ fontSize: 10, opacity: 0.6, marginBottom: 8, letterSpacing: '0.1em' }}>CONTROL MODE</div>
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                            <span style={{ fontSize: 13, fontWeight: 500 }}>Real Keyboard</span>
                            <button 
                                onClick={handleToggleInput}
                                className={`toggle-switch ${realInputEnabled ? 'active' : ''}`}
                            >
                                <div className="toggle-knob"></div>
                            </button>
                        </div>
                    </div>

                    <div style={{ padding: '0 4px', background: 'transparent' }}>
                        <div style={{ fontSize: 12, opacity: 0.6, marginBottom: 8 }}>ENGINE STATUS</div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 10, fontSize: 14, fontWeight: 600 }}>
                            <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#00f2ff' }}></div>
                            MEDIPIPE POSE_V2 ACTIVE
                        </div>
                    </div>
                </div>
            </aside>
        </div>
    );
};

export default App;
