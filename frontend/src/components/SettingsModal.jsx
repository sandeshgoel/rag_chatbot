import React from 'react';
import './SettingsModal.css';

function SettingsModal({ close, timeout, setTimeoutVal, llm, setLlm, autoSendDelay, setAutoSendDelay }) {
    return (
        <div className="modal-overlay">
            <div className="modal-card">
                <div className="modal-header">
                    <h3>Settings</h3>
                    <button className="close-btn" onClick={close}>×</button>
                </div>

                <div className="modal-body">
                    <label className="setting-label">
                        Server Timeout (seconds):
                        <input
                            type="number"
                            value={timeout}
                            onChange={(e) => setTimeoutVal(Number(e.target.value))}
                            min="1"
                            max="300"
                        />
                    </label>

                    <label className="setting-label">
                        LLM Model:
                        <select value={llm} onChange={(e) => setLlm(e.target.value)}>
                            <option value="llama3.1">Llama 3.1 (Local)</option>
                            <option value="mistral">Mistral (Local)</option>
                            <option value="groq">Llama 3.1 70B (Groq)</option>
                        </select>
                    </label>
                </div>

                <div className="modal-footer">
                    <button className="save-btn" onClick={close}>Done</button>
                </div>
            </div>
        </div>
    );
}

export default SettingsModal;
