import React, { useState, useRef, useEffect } from "react";
import MessageBubble from "./MessageBubble";

export default function ChatWindow({ apiBase, sessionId, onSessionCreated, onMessageSent }) {
  const [messages, setMessages]   = useState([]);
  const [input, setInput]         = useState("");
  const [streaming, setStreaming] = useState(false);
  const [useRag, setUseRag]       = useState(true);
  const bottomRef                 = useRef(null);
  const eventSourceRef            = useRef(null);

  useEffect(() => {
    if (sessionId) {
      loadSessionMessages(sessionId);
    } else {
      setMessages([]);
    }
  }, [sessionId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const loadSessionMessages = async (sid) => {
    try {
      const res = await fetch(`${apiBase}/api/v1/sessions/${sid}/messages`);
      const data = await res.json();
      setMessages(
        data.messages.map((m) => ({
          id: m.id,
          role: m.role,
          content: m.content,
          provider: m.provider,
          rag_used: m.rag_used,
          sources: m.sources,
          streaming: false,
        }))
      );
    } catch (err) {
      console.error("Failed to load session:", err);
    }
  };

  const sendMessage = async () => {
    if (!input.trim() || streaming) return;

    const userMsg = {
      id: Date.now().toString(),
      role: "user",
      content: input.trim(),
      streaming: false,
    };

    const isFirstMessage = messages.length === 0;

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setStreaming(true);

    const assistantMsgId = "streaming-" + Date.now();
    setMessages((prev) => [
      ...prev,
      { id: assistantMsgId, role: "assistant", content: "", streaming: true, sources: [], provider: null, rag_used: false },
    ]);

    const params = new URLSearchParams({
      message: userMsg.content,
      use_rag: useRag,
      ...(sessionId ? { session_id: sessionId } : {}),
    });
    const url = `${apiBase}/api/v1/chat/stream?${params}`;

    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    const es = new EventSource(url);
    eventSourceRef.current = es;

    es.onmessage = (event) => {
      if (event.data === "[DONE]") {
        es.close();
        setStreaming(false);
        return;
      }

      try {
        const data = JSON.parse(event.data);

        if (data.type === "session") {
          if (!sessionId) {
            onSessionCreated(data.session_id);
          }
        }

        if (data.type === "token") {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantMsgId
                ? { ...m, content: m.content + data.content }
                : m
            )
          );
        }

        if (data.type === "done") {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantMsgId
                ? {
                    ...m,
                    id: data.message_id,
                    streaming: false,
                    rag_used: data.rag_used,
                    sources: data.sources || [],
                    provider: data.provider || "ollama",
                  }
                : m
            )
          );
          setStreaming(false);

          // Refresh session list to pick up auto-generated title on first message
          if (isFirstMessage && onMessageSent) {
            onMessageSent();
          }
        }

        if (data.type === "error") {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantMsgId
                ? { ...m, content: `Error: ${data.message}`, streaming: false }
                : m
            )
          );
          setStreaming(false);
          es.close();
        }
      } catch (e) {
        console.error("SSE parse error:", e);
      }
    };

    es.onerror = () => {
      setStreaming(false);
      es.close();
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantMsgId
            ? { ...m, content: m.content || "Connection error. Please retry.", streaming: false }
            : m
        )
      );
    };
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div style={styles.container}>
      <div style={styles.messages}>
        {messages.length === 0 && (
          <div style={styles.welcome}>
            <h3 style={styles.welcomeTitle}>Welcome to SmartDoc AI</h3>
            <p style={styles.welcomeSub}>
              Ask anything about your uploaded documents, or any general question.
              The AI will answer from your docs first, then from general knowledge.
            </p>
            <div style={styles.exampleGrid}>
              {[
                "What is our leave policy?",
                "How do I request reimbursement?",
                "Explain Kubernetes pods",
                "What are REST API best practices?",
              ].map((ex) => (
                <div
                  key={ex}
                  style={styles.exampleChip}
                  onClick={() => { setInput(ex); }}
                >
                  {ex}
                </div>
              ))}
            </div>
          </div>
        )}
        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}
        <div ref={bottomRef} />
      </div>

      <div style={styles.inputArea}>
        <div style={styles.ragToggle}>
          <label style={styles.toggleLabel}>
            <input
              type="checkbox"
              checked={useRag}
              onChange={(e) => setUseRag(e.target.checked)}
              style={{ marginRight: "6px" }}
            />
            Use Document Knowledge (RAG)
          </label>
        </div>
        <div style={styles.inputRow}>
          <textarea
            style={styles.textarea}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask anything... (Enter to send, Shift+Enter for new line)"
            rows={2}
            disabled={streaming}
          />
          <button
            style={{
              ...styles.sendBtn,
              opacity: streaming || !input.trim() ? 0.5 : 1,
            }}
            onClick={sendMessage}
            disabled={streaming || !input.trim()}
          >
            {streaming ? "⏳" : "Send ➤"}
          </button>
        </div>
      </div>
    </div>
  );
}

const styles = {
  container: {
    display: "flex",
    flexDirection: "column",
    flex: 1,
    overflow: "hidden",
    background: "#1a202c",
  },
  messages: {
    flex: 1,
    overflowY: "auto",
    padding: "20px",
    display: "flex",
    flexDirection: "column",
    gap: "16px",
  },
  welcome: {
    margin: "40px auto",
    maxWidth: "600px",
    textAlign: "center",
  },
  welcomeTitle: { color: "#63b3ed", marginBottom: "8px" },
  welcomeSub: { color: "#a0aec0", fontSize: "14px", lineHeight: "1.6" },
  exampleGrid: {
    display: "grid",
    gridTemplateColumns: "1fr 1fr",
    gap: "10px",
    marginTop: "20px",
  },
  exampleChip: {
    background: "#2d3748",
    border: "1px solid #4a5568",
    borderRadius: "8px",
    padding: "10px 14px",
    cursor: "pointer",
    fontSize: "13px",
    color: "#e2e8f0",
    textAlign: "left",
    transition: "background 0.2s",
  },
  inputArea: {
    borderTop: "1px solid #2d3748",
    padding: "16px 20px",
    background: "#171923",
  },
  ragToggle: { marginBottom: "10px" },
  toggleLabel: { fontSize: "12px", color: "#a0aec0", cursor: "pointer" },
  inputRow: { display: "flex", gap: "12px", alignItems: "flex-end" },
  textarea: {
    flex: 1,
    background: "#2d3748",
    border: "1px solid #4a5568",
    borderRadius: "10px",
    color: "#e2e8f0",
    padding: "12px 16px",
    fontSize: "14px",
    resize: "none",
    outline: "none",
    fontFamily: "inherit",
    lineHeight: "1.5",
  },
  sendBtn: {
    background: "#3182ce",
    color: "white",
    border: "none",
    borderRadius: "10px",
    padding: "12px 20px",
    cursor: "pointer",
    fontSize: "14px",
    fontWeight: "600",
    whiteSpace: "nowrap",
  },
};
