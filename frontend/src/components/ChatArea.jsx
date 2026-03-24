import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import './ChatArea.css';

function ChatArea({ messages, onSendMessage, activeThreadId, autoSendDelay, user }) {
    const [input, setInput] = useState("");
    const messagesEndRef = useRef(null);
    const [isSending, setIsSending] = useState(false);
    const [timer, setTimer] = useState(0);
    const [suggestions, setSuggestions] = useState([]);
    const [isListening, setIsListening] = useState(false);
    const [autoSendCountdown, setAutoSendCountdown] = useState(null);
    const [showSuggestions, setShowSuggestions] = useState(true);
    const countdownIntervalRef = useRef(null);
    const timerRef = useRef(null);
    const recognitionRef = useRef(null);
    const autoSendTimerRef = useRef(null);
    const inputRef = useRef(input);
    const isVoiceUpdateRef = useRef(false);
    const autoSendDelayRef = useRef(autoSendDelay);
    const onSendMessageRef = useRef(onSendMessage);
    const activeThreadIdRef = useRef(activeThreadId);

    const performAutoSendRef = useRef();

    const performAutoSend = (text) => {
        const tid = activeThreadIdRef.current;
        const msgText = text || inputRef.current;
        console.log(`[Voice] performAutoSend check - Text: "${msgText}", ThreadID: ${tid}`);

        if (!msgText.trim()) {
            console.warn("[Voice] performAutoSend: Empty text, skipping");
            clearAutoSend("empty text");
            return;
        }

        if (!tid) {
            console.warn("[Voice] performAutoSend: No active thread ID, skipping");
            clearAutoSend("no thread");
            return;
        }

        console.log("[Voice] performAutoSend: Sending message now...");
        // Flag this update as coming from voice to preserve state
        isVoiceUpdateRef.current = true;

        setIsSending(true);
        onSendMessageRef.current(msgText);
        setInput("");
        clearAutoSend("success");
    };

    // Keep refs in sync
    useEffect(() => {
        autoSendDelayRef.current = autoSendDelay;
    }, [autoSendDelay]);

    useEffect(() => {
        onSendMessageRef.current = onSendMessage;
    }, [onSendMessage]);

    useEffect(() => {
        activeThreadIdRef.current = activeThreadId;
    }, [activeThreadId]);

    // Sync the function ref on every render
    useEffect(() => {
        performAutoSendRef.current = performAutoSend;
    });

    // Keep inputRef in sync for the onresult callback
    useEffect(() => {
        inputRef.current = input;
    }, [input]);

    const clearAutoSend = (reason = "unknown") => {
        console.log(`[Voice] clearAutoSend called (Reason: ${reason})`);
        if (autoSendTimerRef.current) {
            clearTimeout(autoSendTimerRef.current);
            autoSendTimerRef.current = null;
        }
        if (countdownIntervalRef.current) {
            clearInterval(countdownIntervalRef.current);
            countdownIntervalRef.current = null;
        }
        setAutoSendCountdown(null);
    };

    const handleInputChange = (val) => {
        // If the user types manually during countdown, cancel auto-send
        if (autoSendTimerRef.current || autoSendCountdown !== null) {
            clearAutoSend("manual typing");
        }
        setInput(val);
    };

    // Initialise Speech Recognition
    useEffect(() => {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRecognition) {
            recognitionRef.current = new SpeechRecognition();
            recognitionRef.current.continuous = false;
            recognitionRef.current.interimResults = false;
            recognitionRef.current.lang = 'en-US';

            recognitionRef.current.onresult = (event) => {
                const transcript = event.results[0][0].transcript;
                // Use a local copy of input since the ref might update
                const currentInput = inputRef.current;
                const newText = currentInput + (currentInput ? " " : "") + transcript;

                console.log("[Voice] Transcript received:", transcript);

                // Flag this update as coming from voice
                isVoiceUpdateRef.current = true;
                setInput(newText);
                setIsListening(false);

                // Start auto-send flow
                const delay = autoSendDelayRef.current;
                if (delay > 0) {
                    clearAutoSend("new transcript");
                    console.log(`[Voice] Starting auto-send timer: ${delay}s`);

                    let remaining = delay;
                    setAutoSendCountdown(remaining);

                    countdownIntervalRef.current = setInterval(() => {
                        remaining -= 1;
                        if (remaining > 0) {
                            setAutoSendCountdown(remaining);
                        } else {
                            clearInterval(countdownIntervalRef.current);
                            countdownIntervalRef.current = null;
                        }
                    }, 1000);

                    autoSendTimerRef.current = setTimeout(() => {
                        console.log("[Voice] Auto-send timeout fired. Calling performAutoSendRef...");
                        if (performAutoSendRef.current) {
                            performAutoSendRef.current(newText);
                        } else {
                            console.error("[Voice] performAutoSendRef.current is missing!");
                        }
                    }, delay * 1000);
                }
            };

            recognitionRef.current.onstart = () => {
                console.log("[Voice] Recognition started");
                setIsListening(true);
            };

            recognitionRef.current.onerror = (event) => {
                console.error("[Voice] Speech recognition error:", event.error);
                setIsListening(false);
                clearAutoSend("mic error");
            };

            recognitionRef.current.onend = () => {
                console.log("[Voice] Recognition ended");
                setIsListening(false);
            };
        }
    }, []);

    const toggleListening = () => {
        clearAutoSend("toggled mic");
        if (!recognitionRef.current) {
            alert("Speech recognition is not supported in this browser.");
            return;
        }
        if (isListening) {
            recognitionRef.current.stop();
        } else {
            try {
                recognitionRef.current.start();
                setIsListening(true);
            } catch (err) {
                console.error("Failed to start speech recognition:", err);
            }
        }
    };

    // Fetch suggestions
    useEffect(() => {
        axios.get('/questions.json')
            .then(res => setSuggestions(res.data || []))
            .catch(err => console.error("Failed to load questions", err));
    }, []);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages, isSending, timer]); // Scroll when timer updates to keep it in view

    // Timer logic
    useEffect(() => {
        console.log("isSending:", isSending); // Debug log
        if (isSending) {
            setTimer(0);
            timerRef.current = setInterval(() => {
                setTimer(t => t + 0.1);
            }, 100);
        } else {
            clearInterval(timerRef.current);
        }
        return () => clearInterval(timerRef.current);
    }, [isSending]);

    // When messages update, check if we received AI response and stop sending state
    useEffect(() => {
        // Logic: if the last message is from AI or an error, we are done sending.
        if (messages.length > 0) {
            const lastMsg = messages[messages.length - 1];
            if (lastMsg.type === 'ai' || lastMsg.type === 'AIMessage' || lastMsg.type === 'error') {
                setIsSending(false);
            }
        }
    }, [messages]);


    const handleSend = () => {
        clearAutoSend("manual send");
        if (!input.trim() || !activeThreadId) return;

        setIsSending(true);
        onSendMessage(input);
        setInput("");
    };

    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    };

    const handleSuggestionClick = (question) => {
        if (!activeThreadId) return;
        setIsSending(true);
        onSendMessage(question);
    };

    if (!activeThreadId) {
        return (
            <div className="chat-area empty">
                <p>{user ? "Select a thread to start chatting" : "Select a user to start chatting"}</p>
            </div>
        );
    }

    return (
        <main className="chat-area">
            <div className="messages-container">
                {messages.map((msg, index) => {
                    const isUser = msg.type === 'human' || msg.type === 'HumanMessage';
                    const isError = msg.type === 'error';
                    return (
                        <div key={index} className={`message-row ${isUser ? 'user' : isError ? 'error' : 'bot'}`}>
                            <div className="message-content">
                                {!isUser && !isError && (
                                    <div className="speaker-label">
                                        <span className="magic-icon">✨</span> LIFEOS
                                    </div>
                                )}
                                {isError && (
                                    <div className="speaker-label error-label">
                                        <span className="error-icon">⚠️</span> ERROR
                                    </div>
                                )}
                                <div className={`message-bubble ${isError ? 'error-bubble' : ''}`}>
                                    {msg.content}
                                </div>
                            </div>
                        </div>
                    );
                })}
                {isSending && (
                    <div className="message-row bot sending-indicator">
                        <div className="message-content">
                            <div className="speaker-label">
                                <span className="magic-icon">✨</span> LIFEOS
                            </div>
                            <div className="timer-bubble">
                                thinking... {timer.toFixed(1)}s
                            </div>
                        </div>
                    </div>
                )}
                <div ref={messagesEndRef} />
            </div>

            {showSuggestions && suggestions.length > 0 && (
                <div className="suggestions-container">
                    <button
                        className="suggestions-minimize-btn"
                        onClick={() => setShowSuggestions(false)}
                        title="Hide suggestions"
                    >
                        ▼
                    </button>
                    {suggestions.map((q, i) => (
                        <button key={i} className="suggestion-pill" onClick={() => handleSuggestionClick(q)}>
                            {q}
                        </button>
                    ))}
                </div>
            )}

            {!showSuggestions && suggestions.length > 0 && (
                <button
                    className="suggestions-show-btn"
                    onClick={() => setShowSuggestions(true)}
                    title="Show suggestions"
                >
                    ✨ Show Suggestions
                </button>
            )}

            <div className="input-container">
                <input
                    type="text"
                    value={input}
                    onChange={(e) => handleInputChange(e.target.value)}
                    onKeyDown={handleKeyDown}
                    className={autoSendCountdown !== null ? 'auto-sending' : ''}
                    placeholder={autoSendCountdown !== null ? `Sending in ${autoSendCountdown}s...` : "Type a message..."}
                    disabled={isSending}
                />
                <button
                    className={`mic-btn ${isListening ? 'listening' : ''}`}
                    onClick={toggleListening}
                    disabled={isSending}
                    title="Voice input"
                >
                    {isListening ? (
                        <svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor">
                            <rect x="6" y="6" width="12" height="12" rx="2" />
                        </svg>
                    ) : (
                        <svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor">
                            <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z" />
                            <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z" />
                        </svg>
                    )}
                </button>
                <button onClick={handleSend} disabled={isSending || !input.trim()}>
                    ➤
                </button>
            </div>
            <div className="disclaimer">
                LifeOS Engine can make mistakes. Always verify important medical information with your doctor.
            </div>
        </main>
    );
}

export default ChatArea;
