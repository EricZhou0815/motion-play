import React, { useState, useEffect } from 'react';
import { Camera, Settings, Activity, Trash2, Edit3, ChevronRight, Zap, Power, Layers, Eye } from 'lucide-react';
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
            startEngine: (username: string) => void;
            stopEngine: () => void;
            updateGesture: (username: string, id: number, key: string | null, name: string | null, sensitivity: number | null) => void;
            deleteGesture: (username: string, id: number) => void;
            login: (userOrEmail: string, pass: string) => Promise<{success: boolean, user?: string, error?: string}>;
            register: (user: string, email: string, pass: string) => Promise<{success: boolean, user?: string, error?: string}>;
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
    const [activeView, setActiveView] = useState<'immersive' | 'manager'>('manager');
    const [editingGesture, setEditingGesture] = useState<number | null>(null);
    const [editingName, setEditingName] = useState<number | null>(null);
    const [tempName, setTempName] = useState("");
    const [user, setUser] = useState<string | null>(null);
    const [authMode, setAuthMode] = useState<'login' | 'register'>('login');
    const [usernameInput, setUsernameInput] = useState("");
    const [emailInput, setEmailInput] = useState("");
    const [passwordInput, setPasswordInput] = useState("");
    const [confirmPasswordInput, setConfirmPasswordInput] = useState("");
    const [authError, setAuthError] = useState("");
    const [isAuthLoading, setIsAuthLoading] = useState(false);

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

    useEffect(() => {
        // 🔄 Engine Lifecycle Management
        if (window.electronAPI && user) {
            if (activeView === 'immersive') {
                window.electronAPI.startEngine(user);
            } else {
                window.electronAPI.stopEngine();
                setCurrentFrame(""); // Clear stalled frame
                setEditingGesture(null);
            }
        }
    }, [activeView, user]);

    useEffect(() => {
        // ⌨️ Global Key Listener for Editing Bindings
        if (editingGesture !== null) {
            const handleKeyDown = (e: KeyboardEvent) => {
                const newKey = e.key.toLowerCase();
                // Avoid modifier keys
                if (['control', 'shift', 'alt', 'meta', 'capslock'].includes(newKey)) return;
                
                handleUpdateGesture(editingGesture, newKey === ' ' ? 'space' : newKey, null);
            };
            window.addEventListener('keydown', handleKeyDown);
            return () => window.removeEventListener('keydown', handleKeyDown);
        }
    }, [editingGesture]);

    const handleUpdateGesture = (id: number, newKey: string | null, newName: string | null, sensitivity: number | null = null) => {
        if (window.electronAPI && user) {
            window.electronAPI.updateGesture(user, id, newKey, newName, sensitivity);
            setGestures(prev => prev.map(g => {
                if (g.gesture_id === id) {
                    return { 
                        ...g, 
                        keyboard_input: newKey ?? g.keyboard_input,
                        gesture_name: newName ?? g.gesture_name,
                        sensitivity: sensitivity ?? (g.sensitivity ?? 0.5)
                    };
                }
                return g;
            }));
            if (newKey) setEditingGesture(null);
            if (newName) setEditingName(null);
        }
    };

    const handleDeleteGesture = (id: number) => {
        if (window.electronAPI && user) {
            window.electronAPI.deleteGesture(user, id);
            setGestures(prev => prev.filter(g => g.gesture_id !== id));
        }
    };

    const handleAuth = async () => {
        if (authMode === 'login') {
            if (!usernameInput || !passwordInput) return setAuthError("Missing fields");
        } else {
            if (!emailInput || !passwordInput) return setAuthError("Missing fields");
            if (passwordInput !== confirmPasswordInput) return setAuthError("Passwords do not match");
            if (!emailInput.includes('@')) return setAuthError("Invalid email");
        }

        setIsAuthLoading(true);
        setAuthError("");
        try {
            if (authMode === 'login') {
                const res = await window.electronAPI.login(usernameInput, passwordInput);
                if (res.success && res.user) {
                    setUser(res.user);
                } else {
                    setAuthError(res.error || "Auth Failed");
                }
            } else {
                // AUTO-DERIVE Username from Email Prefix
                const derivedUser = emailInput.split('@')[0];
                const res = await window.electronAPI.register(derivedUser, emailInput, passwordInput);
                if (res.success && res.user) {
                    setUser(res.user);
                } else {
                    setAuthError(res.error || "Auth Failed");
                }
            }
        } catch (e) {
            setAuthError("Connection error");
        } finally {
            setIsAuthLoading(false);
        }
    };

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

    if (!user) {
        return (
            <div className="auth-container">
                <div className="auth-card">
                    <div className="auth-header">
                        <Activity className="auth-logo" size={32} />
                        <h1>Motion Play</h1>
                        <p>{authMode === 'login' ? 'Welcome back, pilot' : 'Create your gesture profile'}</p>
                    </div>
                    {authError && <div className="auth-error">{authError}</div>}
                    <div className="auth-form">
                        {authMode === 'login' ? (
                            <input 
                                type="text" 
                                placeholder="Username or Email" 
                                value={usernameInput}
                                onChange={(e) => setUsernameInput(e.target.value)}
                            />
                        ) : (
                            <input 
                                type="email" 
                                placeholder="Email Address" 
                                value={emailInput}
                                onChange={(e) => setEmailInput(e.target.value)}
                            />
                        )}
                        <input 
                            type="password" 
                            placeholder="Password" 
                            value={passwordInput}
                            onChange={(e) => setPasswordInput(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && authMode === 'login' && handleAuth()}
                        />
                        {authMode === 'register' && (
                            <input 
                                type="password" 
                                placeholder="Confirm Password" 
                                value={confirmPasswordInput}
                                onChange={(e) => setConfirmPasswordInput(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && handleAuth()}
                            />
                        )}
                        <button className="btn-primary auth-submit" onClick={handleAuth} disabled={isAuthLoading}>
                            {isAuthLoading ? 'Authenticating...' : authMode.toUpperCase()}
                        </button>
                    </div>
                    <div className="auth-footer">
                        {authMode === 'login' ? (
                            <span>New here? <button onClick={() => setAuthMode('register')}>Sign up</button></span>
                        ) : (
                            <span>Already registered? <button onClick={() => setAuthMode('login')}>Login</button></span>
                        )}
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="dashboard">
            {/* 🛸 NAVIGATION RAIL (LEFT) */}
            <nav className="nav-rail">
                <div 
                    className={`nav-item ${activeView === 'immersive' ? 'active' : ''}`}
                    onClick={() => setActiveView('immersive')}
                    title="Immersive View"
                >
                    <Eye size={20} />
                </div>
                <div 
                    className={`nav-item ${activeView === 'manager' ? 'active' : ''}`}
                    onClick={() => setActiveView('manager')}
                    title="Gesture Manager"
                >
                    <Layers size={20} />
                </div>
                <div className="user-rail-info">
                    <div className="user-avatar">{user.charAt(0).toUpperCase()}</div>
                    <button onClick={() => setUser(null)} className="btn-logout-circle" title="Logout">
                        <Power size={14} />
                    </button>
                </div>
                <div style={{ marginTop: 'auto' }} className="nav-item-bottom">
                    <button onClick={handleQuit} className="btn-quit-circle">
                        <Power size={18} />
                    </button>
                </div>
            </nav>

            {/* 🚀 MAIN CONTENT AREA */}
            <div className="content-container">
                {activeView === 'immersive' ? (
                    <main className="engine-viewport">
                        <div className="engine-logs">
                            <Activity size={12} style={{ marginRight: 8, color: '#00f2ff' }} />
                            {engineLog}
                        </div>

                        {/* 💎 FLOATING HUD (Status & Control) */}
                        <div className="viewport-hud">
                            <div className="hud-section">
                                <div className="hud-label">ENGINE</div>
                                <div className="hud-status">
                                    <div className="status-dot pulsing"></div>
                                    <span>LIVE POSE ACTIVE</span>
                                </div>
                            </div>
                            <div className="hud-divider"></div>
                            <div className="hud-section">
                                <div className="hud-label">INPUT MODE</div>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                                    <span style={{ fontSize: 11, fontWeight: 600, color: realInputEnabled ? '#00f2ff' : 'rgba(255,255,255,0.4)' }}>
                                        {realInputEnabled ? 'REAL KEYBOARD' : 'DISPLAY ONLY'}
                                    </span>
                                    <button 
                                        onClick={handleToggleInput}
                                        className={`toggle-switch mini ${realInputEnabled ? 'active' : ''}`}
                                    >
                                        <div className="toggle-knob"></div>
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* Dynamic Camera Feed */}
                        <div className="hud-overlay"></div>
                        {currentFrame ? (
                            <img
                                src={currentFrame}
                                className="camera-preview"
                                alt="Live Analysis Feed"
                            />
                        ) : (
                            <div className="preview-placeholder">
                                <div className="shimmer-box"></div>
                                <Activity className="animate-spin-slow" size={32} />
                                <span>INITIALIZING VISION ENGINE...</span>
                            </div>
                        )}

                        {/* 🎹 INPUT OVERLAY */}
                        {activeInput && (
                            <div className="input-feedback-overlay">
                                <div className="key-echo">{activeInput.key}</div>
                                {!realInputEnabled && <div className="display-only-tag">DISPLAY ONLY</div>}
                            </div>
                        )}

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
                ) : (
                    <main className="manager-view">
                        <header className="manager-header">
                            <h1>Gesture Registry</h1>
                            <p>Manage your custom bindings and skeletal mappings</p>
                        </header>
                        
                        <div className="gesture-grid">
                            {gestures.map((g) => (
                                <div key={g.gesture_id} className="gesture-card-large">
                                    <div className="gesture-card-viz">
                                        <div className="skeleton-preview-placeholder">
                                            <Activity size={24} opacity={0.2} />
                                            <span>Landmark Snap: {Object.keys(g.landmarks || {}).length} pts</span>
                                        </div>
                                    </div>
                                    <div className="gesture-card-content">
                                        <div className="gesture-card-main">
                                            {editingName === g.gesture_id ? (
                                                <input 
                                                    className="gesture-name-input"
                                                    autoFocus
                                                    value={tempName}
                                                    onChange={(e) => setTempName(e.target.value)}
                                                    onBlur={() => handleUpdateGesture(g.gesture_id, null, tempName)}
                                                    onKeyDown={(e) => {
                                                        if (e.key === 'Enter') handleUpdateGesture(g.gesture_id, null, tempName);
                                                        if (e.key === 'Escape') setEditingName(null);
                                                    }}
                                                />
                                            ) : (
                                                <h3 onDoubleClick={() => {
                                                    setEditingName(g.gesture_id);
                                                    setTempName(g.gesture_name);
                                                }} title="Double click to rename">{g.gesture_name}</h3>
                                            )}
                                            <div 
                                                className={`key-pill-large ${editingGesture === g.gesture_id ? 'editing pulsar' : ''}`}
                                                onClick={() => setEditingGesture(editingGesture === g.gesture_id ? null : g.gesture_id)}
                                            >
                                                {editingGesture === g.gesture_id ? 'PRESS ANY KEY' : g.keyboard_input}
                                            </div>
                                            
                                            {/* 🎚 Sensitivity Slider */}
                                            <div className="sensitivity-control">
                                                <div className="control-label">
                                                    <span>SENSITIVITY</span>
                                                    <span className="control-val">{(g.sensitivity ?? 0.5).toFixed(1)}</span>
                                                </div>
                                                <input 
                                                    type="range" 
                                                    min="0" 
                                                    max="1" 
                                                    step="0.05" 
                                                    value={g.sensitivity ?? 0.5} 
                                                    onChange={(e) => handleUpdateGesture(g.gesture_id, null, null, parseFloat(e.target.value))}
                                                    className="sensitivity-slider"
                                                />
                                            </div>
                                        </div>
                                        <div className="gesture-card-actions">
                                            <button 
                                                className={`icon-btn-ghost ${editingGesture === g.gesture_id ? 'active' : ''}`}
                                                onClick={() => setEditingGesture(editingGesture === g.gesture_id ? null : g.gesture_id)}
                                            >
                                                <Edit3 size={16} />
                                            </button>
                                            <button 
                                                className="icon-btn-ghost-danger"
                                                onClick={() => handleDeleteGesture(g.gesture_id)}
                                            >
                                                <Trash2 size={16} />
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            ))}
                            <div className="gesture-card-add" onClick={() => setActiveView('immersive')}>
                                <Camera size={32} />
                                <span>Record New Pose</span>
                                <p style={{ fontSize: 10, opacity: 0.5, marginTop: -10 }}>Requires Immersive Mode</p>
                            </div>
                        </div>
                    </main>
                )}
            </div>
        </div>
    );
};

export default App;
