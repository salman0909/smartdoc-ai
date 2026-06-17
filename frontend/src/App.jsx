import React, { useState, useEffect } from "react";
import ChatWindow from "./components/ChatWindow";
import UploadPanel from "./components/UploadPanel";
import MessageBubble from "./components/MessageBubble";
import axios from "axios";

const API_BASE = import.meta.env.VITE_API_URL || "";

export default function App() {
  const [sessionId, setSessionId]     = useState(null);
  const [sessions, setSessions]       = useState([]);
  const [documents, setDocuments]     = useState([]);
  const [activeTab, setActiveTab]     = useState("chat");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  useEffect(() => {
    fetchSessions();
    fetchDocuments();
  }, []);

  const fetchSessions = async () => {
    try {
      const res = await axios.get(`${API_BASE}/api/v1/sessions`);
      setSessions(res.data);
    } catch (err) {
      console.error("Failed to fetch sessions:", err);
    }
  };

  const fetchDocuments = async () => {
    try {
      const res = await axios.get(`${API_BASE}/api/v1/documents`);
      setDocuments(res.data);
    } catch (err) {
      console.error("Failed to fetch documents:", err);
    }
  };

  const startNewSession = () => {
    setSessionId(null);
    fetchSessions();
  };

  const deleteSession = async (e, sid) => {
    e.stopPropagation(); // don't trigger session select
    if (!window.confirm("Delete this chat?")) return;
    try {
      await axios.delete(`${API_BASE}/api/v1/sessions/${sid}`);
      if (sessionId === sid) {
        setSessionId(null);
      }
      fetchSessions();
    } catch (err) {
      alert("Failed to delete session: " + (err.response?.data?.detail || err.message));
    }
  };

  return (
    <div style={styles.appContainer}>
      {sidebarOpen && (
        <aside style={styles.sidebar}>
          <div style={styles.sidebarHeader}>
            <h2 style={styles.logo}>🤖 SmartDoc AI</h2>
            <p style={styles.tagline}>Enterprise Knowledge Assistant</p>
          </div>

          <button style={styles.newChatBtn} onClick={startNewSession}>
            + New Chat
          </button>

          <div style={styles.tabRow}>
            <button
              style={activeTab === "chat" ? styles.tabActive : styles.tab}
              onClick={() => setActiveTab("chat")}
            >
              Sessions
            </button>
            <button
              style={activeTab === "docs" ? styles.tabActive : styles.tab}
              onClick={() => setActiveTab("docs")}
            >
              Documents
            </button>
          </div>

          {activeTab === "chat" && (
            <div style={styles.sessionList}>
              {sessions.length === 0 && (
                <p style={styles.emptyMsg}>No sessions yet. Start chatting!</p>
              )}
              {sessions.map((s) => (
                <div
                  key={s.id}
                  style={{
                    ...styles.sessionItem,
                    background: s.id === sessionId ? "#2d3748" : "transparent",
                  }}
                  onClick={() => setSessionId(s.id)}
                >
                  <div style={styles.sessionInfo}>
                    <span style={styles.sessionTitle}>
                      {s.title || "Chat Session"}
                    </span>
                    <span style={styles.sessionDate}>
                      {new Date(s.created_at).toLocaleDateString()}
                    </span>
                  </div>
                  <button
                    style={styles.deleteBtn}
                    onClick={(e) => deleteSession(e, s.id)}
                    title="Delete chat"
                  >
                    🗑
                  </button>
                </div>
              ))}
            </div>
          )}

          {activeTab === "docs" && (
            <UploadPanel
              apiBase={API_BASE}
              documents={documents}
              onUpload={fetchDocuments}
            />
          )}
        </aside>
      )}

      <main style={styles.main}>
        <div style={styles.topBar}>
          <button
            style={styles.toggleBtn}
            onClick={() => setSidebarOpen(!sidebarOpen)}
          >
            {sidebarOpen ? "◀" : "▶"}
          </button>
          <span style={styles.topBarTitle}>
            {sessionId ? `Session: ${sessionId.slice(0, 8)}...` : "New Chat"}
          </span>
          <span style={{
            ...styles.ragBadge,
            background: documents.length > 0 ? "#22543d" : "#4a3728",
            color: documents.length > 0 ? "#68d391" : "#fbb360",
          }}>
            {documents.length > 0 ? `📚 ${documents.length} doc(s) indexed` : "⚠️ No docs uploaded"}
          </span>
        </div>

        <ChatWindow
          apiBase={API_BASE}
          sessionId={sessionId}
          onSessionCreated={(id) => {
            setSessionId(id);
            fetchSessions();
          }}
          onMessageSent={fetchSessions}
        />
      </main>
    </div>
  );
}

const styles = {
  appContainer: {
    display: "flex",
    height: "100vh",
    background: "#1a202c",
    color: "#e2e8f0",
    fontFamily: "'Inter', -apple-system, sans-serif",
    overflow: "hidden",
  },
  sidebar: {
    width: "260px",
    background: "#171923",
    borderRight: "1px solid #2d3748",
    display: "flex",
    flexDirection: "column",
    padding: "0",
    overflow: "hidden",
  },
  sidebarHeader: {
    padding: "20px 16px 10px",
    borderBottom: "1px solid #2d3748",
  },
  logo: { margin: 0, fontSize: "18px", color: "#63b3ed" },
  tagline: { margin: "4px 0 0", fontSize: "11px", color: "#718096" },
  newChatBtn: {
    margin: "12px 16px",
    padding: "10px",
    background: "#3182ce",
    color: "white",
    border: "none",
    borderRadius: "8px",
    cursor: "pointer",
    fontSize: "14px",
    fontWeight: "600",
  },
  tabRow: { display: "flex", borderBottom: "1px solid #2d3748" },
  tab: {
    flex: 1,
    padding: "10px",
    background: "transparent",
    color: "#718096",
    border: "none",
    cursor: "pointer",
    fontSize: "13px",
  },
  tabActive: {
    flex: 1,
    padding: "10px",
    background: "transparent",
    color: "#63b3ed",
    border: "none",
    borderBottom: "2px solid #3182ce",
    cursor: "pointer",
    fontSize: "13px",
    fontWeight: "600",
  },
  sessionList: {
    flex: 1,
    overflowY: "auto",
    padding: "8px 0",
  },
  sessionItem: {
    padding: "10px 12px",
    cursor: "pointer",
    borderRadius: "6px",
    margin: "2px 8px",
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    gap: "8px",
  },
  sessionInfo: {
    display: "flex",
    flexDirection: "column",
    gap: "2px",
    overflow: "hidden",
    flex: 1,
  },
  sessionTitle: {
    fontSize: "13px",
    color: "#e2e8f0",
    fontWeight: "500",
    whiteSpace: "nowrap",
    overflow: "hidden",
    textOverflow: "ellipsis",
  },
  sessionDate: { fontSize: "11px", color: "#718096" },
  deleteBtn: {
    background: "transparent",
    border: "none",
    cursor: "pointer",
    fontSize: "13px",
    padding: "4px 6px",
    borderRadius: "4px",
    opacity: 0.6,
    flexShrink: 0,
  },
  emptyMsg: { fontSize: "12px", color: "#718096", padding: "16px", textAlign: "center" },
  main: { flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" },
  topBar: {
    padding: "12px 20px",
    borderBottom: "1px solid #2d3748",
    display: "flex",
    alignItems: "center",
    gap: "12px",
    background: "#171923",
  },
  toggleBtn: {
    background: "transparent",
    color: "#718096",
    border: "1px solid #2d3748",
    borderRadius: "6px",
    padding: "4px 10px",
    cursor: "pointer",
    fontSize: "14px",
  },
  topBarTitle: { flex: 1, fontSize: "14px", color: "#a0aec0" },
  ragBadge: {
    padding: "3px 10px",
    borderRadius: "12px",
    fontSize: "11px",
    fontWeight: "600",
  },
};
