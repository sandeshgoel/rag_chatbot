import { useState, useEffect } from 'react';
import axios from 'axios';
import './TopBar.css';

function TopBar({ user, setUser, openSettings, openDocuments, toggleSidebar }) {
    const [users, setUsers] = useState([]);

    const fetchUsers = async () => {
        try {
            const res = await axios.get('/users.json');
            setUsers(res.data || []);
        } catch (err) {
            console.error("Failed to load users", err);
            // Fallback
            setUsers(["default_user"]);
        }
    };

    useEffect(() => {
        fetchUsers();
    }, []);
    return (
        <div className="top-bar">
            <div className="logo">
                <button className="burger-menu" onClick={toggleSidebar} title="Toggle Sidebar">
                    ☰
                </button>
                <img src="/logo.png" alt="Logo" className="logo-img" />
                <h1>LifeOS Engine</h1>
            </div>

            <div className="controls">
                <select
                    value={user}
                    onChange={(e) => setUser(e.target.value)}
                    className="user-select"
                >
                    <option value="" disabled>Select User...</option>
                    {users.map(u => (
                        <option key={u} value={u}>{u}</option>
                    ))}
                </select>

                <button
                    className="documents-btn"
                    onClick={openDocuments}
                    title="View Documents"
                    disabled={!user}
                    style={{ opacity: !user ? 0.5 : 1, cursor: !user ? 'not-allowed' : 'pointer' }}
                >
                    📄
                </button>

                <button className="settings-btn" onClick={openSettings}>
                    ⚙️
                </button>
            </div>
        </div>
    );
}

export default TopBar;
