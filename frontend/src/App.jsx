import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import './App.css';

// Components
import Sidebar from './components/Sidebar';
import ChatArea from './components/ChatArea';
import TopBar from './components/TopBar';
import SettingsModal from './components/SettingsModal';
import DocumentsModal from './components/DocumentsModal';

// Add API Logging Interceptor
axios.interceptors.request.use(request => {
  console.log(`[API Request] ${request.method.toUpperCase()} ${request.url}`);
  return request;
}, error => {
  console.error('[API Request Error]', error);
  return Promise.reject(error);
});

axios.interceptors.response.use(response => {
  console.log(`[API Response] ${response.status} ${response.config.url}`);
  return response;
}, error => {
  console.error(`[API Response Error] ${error.response?.status || 'Network Error'} ${error.config?.url}`, error);
  return Promise.reject(error);
});

function App({ apiUrl }) {
  const [user, setUser] = useState("");
  const [threads, setThreads] = useState([]);
  const [activeThreadId, setActiveThreadId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [isDocsOpen, setIsDocsOpen] = useState(false);
  const [documents, setDocuments] = useState([]);
  const [timeout, setTimeoutVal] = useState(60); // seconds
  const [llm, setLlm] = useState("llama3.1");
  const [autoSendDelay, setAutoSendDelay] = useState(2); // seconds for voice auto-send
  const [isSidebarOpen, setIsSidebarOpen] = useState(window.innerWidth > 768);

  const toggleSidebar = () => setIsSidebarOpen(!isSidebarOpen);
  const closeSidebar = () => setIsSidebarOpen(false);

  // Helper to check if we are on mobile/narrow screen
  const isMobile = () => window.innerWidth <= 768;

  const fetchThreads = async () => {
    if (!user) return;
    try {
      const res = await axios.get(`${apiUrl}/threads`, {
        headers: { 'X-User-ID': user }
      });
      setThreads(res.data.threads || []);
    } catch (err) {
      console.error("Failed to fetch threads", err);
      alert(`Error fetching conversations for user: ${user}\n${err.message}`);
      setThreads([]);
    }
  };

  useEffect(() => {
    fetchThreads();
    setActiveThreadId(null);
    setMessages([]);
    setDocuments([]);
    if (user) setIsSidebarOpen(true);
  }, [user]);

  const openDocuments = async () => {
    if (!user || !apiUrl) return;
    setIsDocsOpen(true);
    try {
      const res = await axios.get(`${apiUrl}/documents`, {
        headers: { 'X-User-ID': user }
      });
      setDocuments(res.data.documents || []);
    } catch (err) {
      console.error("Failed to fetch documents", err);
      alert("Failed to load documents");
    }
  };

  const loadThread = async (threadId) => {
    setActiveThreadId(threadId);
    if (isMobile()) closeSidebar(); // Auto-close ONLY on mobile
    try {
      const res = await axios.get(`${apiUrl}/threads/${threadId}`, {
        headers: { 'X-User-ID': user }
      });
      setMessages(res.data.messages || []);
    } catch (err) {
      console.error("Failed to load thread", err);
    }
  };

  const createThread = async () => {
    try {
      const res = await axios.post(`${apiUrl}/threads`, {}, {
        headers: { 'X-User-ID': user }
      });
      const newThread = { thread_id: res.data.thread_id, first_message: "" };
      setThreads(prev => [newThread, ...prev]);
      loadThread(res.data.thread_id);
      if (isMobile()) closeSidebar(); // Auto-close ONLY on mobile
    } catch (err) {
      console.error("Failed to create thread", err);
    }
  };

  const deleteThread = async (threadId) => {
    if (!window.confirm("Are you sure you want to delete this chat?")) return;
    try {
      await axios.delete(`${apiUrl}/threads/${threadId}`, {
        headers: { 'X-User-ID': user }
      });
      if (activeThreadId === threadId) {
        setActiveThreadId(null);
        setMessages([]);
      }
      await fetchThreads();
    } catch (err) {
      console.error("Failed to delete thread", err);
    }
  };

  const sendMessage = async (text) => {
    if (!activeThreadId) return;

    const newMsg = { type: 'human', content: text };
    setMessages(prev => [...prev, newMsg]);

    // Update thread title in sidebar if it's the first message
    setThreads(prev => prev.map(t => {
      if (t.thread_id === activeThreadId && !t.first_message) {
        return { ...t, first_message: text };
      }
      return t;
    }));

    try {
      const res = await axios.post(`${apiUrl}/threads/${activeThreadId}/chat`, {
        message: text
      }, {
        headers: { 'X-User-ID': user },
        timeout: timeout * 1000
      });

      setMessages(prev => [...prev, { type: 'ai', content: res.data.response }]);
    } catch (err) {
      console.error("Failed to send message", err);
      // Extract error message from API response
      const errorMessage = err.response?.data?.detail || err.message || "Failed to get response from server";
      setMessages(prev => [...prev, { type: 'error', content: `Error: ${errorMessage}` }]);
    }
  };

  return (
    <div className="app-container">
      <TopBar
        user={user}
        setUser={setUser}
        openSettings={() => setIsSettingsOpen(true)}
        openDocuments={openDocuments}
        toggleSidebar={toggleSidebar}
      />

      <div className="main-content">
        {isSidebarOpen && isMobile() && <div className="sidebar-overlay" onClick={closeSidebar}></div>}
        <Sidebar
          threads={threads}
          activeThreadId={activeThreadId}
          onSelectThread={loadThread}
          onCreateThread={createThread}
          onDeleteThread={deleteThread}
          isOpen={isSidebarOpen}
          close={closeSidebar}
          user={user}
        />
        <ChatArea
          messages={messages}
          onSendMessage={sendMessage}
          activeThreadId={activeThreadId}
          autoSendDelay={autoSendDelay}
          user={user}
        />
      </div>

      {isSettingsOpen && (
        <SettingsModal
          close={() => setIsSettingsOpen(false)}
          timeout={timeout}
          setTimeoutVal={setTimeoutVal}
          llm={llm}
          setLlm={setLlm}
          autoSendDelay={autoSendDelay}
          setAutoSendDelay={setAutoSendDelay}
        />
      )}

      {isDocsOpen && (
        <DocumentsModal
          close={() => setIsDocsOpen(false)}
          documents={documents}
        />
      )}
    </div>
  );
}

export default App;
