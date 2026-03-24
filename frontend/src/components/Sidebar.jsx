import React from 'react';
import './Sidebar.css';

function Sidebar({ threads, activeThreadId, onSelectThread, onCreateThread, onDeleteThread, isOpen, close, user }) {
    return (
        <aside className={`sidebar ${isOpen ? 'open' : ''}`}>
            <div className="sidebar-header">
                <h2>Chats</h2>
                <div className="sidebar-header-btns">
                    <button
                        onClick={onCreateThread}
                        className="new-chat-btn"
                        title={user ? "New Chat" : "Please select a user first"}
                        disabled={!user}
                    >
                        + New
                    </button>
                    <button onClick={close} className="sidebar-close-btn" title="Close Sidebar">
                        ×
                    </button>
                </div>
            </div>

            <div className="thread-list">
                {threads.length === 0 && <p className="no-threads">No chats yet.</p>}
                {threads.map(thread => (
                    <div
                        key={thread.thread_id}
                        className={`thread-item ${thread.thread_id === activeThreadId ? 'active' : ''}`}
                        onClick={() => onSelectThread(thread.thread_id)}
                    >
                        <div className="thread-content">
                            <div className="thread-preview">
                                {thread.first_message || "New Conversation"}
                            </div>
                            <button
                                className="delete-thread-btn"
                                onClick={(e) => {
                                    e.stopPropagation();
                                    onDeleteThread(thread.thread_id);
                                }}
                                title="Delete Chat"
                            >
                                ×
                            </button>
                        </div>
                        <div className="thread-date">
                            {/* Could add date here if API supported it */}
                        </div>
                    </div>
                ))}
            </div>
        </aside>
    );
}

export default Sidebar;
