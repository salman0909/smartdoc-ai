import React from "react";
import ReactMarkdown from "react-markdown";

export default function MessageBubble({ message }) {
  const isUser      = message.role === "user";
  const isStreaming = message.streaming;

  // Determine answer source label
  let sourceLabel = null;
  let sourceColor = null;
  if (!isUser && !isStreaming) {
    if (message.rag_used) {
      sourceLabel = "📄 Answered from your documents (RAG)";
      sourceColor = { bg: "#22543d", fg: "#68d391" };
    } else {
      sourceLabel = `🤖 Answered by Ollama (${message.provider === "ollama" ? "general knowledge" : message.provider || "AI"})`;
      sourceColor = { bg: "#2c3e50", fg: "#90cdf4" };
    }
  }

  return (
    <div style={{ display: "flex", justifyContent: isUser ? "flex-end" : "flex-start" }}>
      <div
        style={{
          maxWidth: "78%",
          background: isUser ? "#3182ce" : "#2d3748",
          borderRadius: isUser ? "18px 18px 4px 18px" : "18px 18px 18px 4px",
          padding: "14px 18px",
          color: "#e2e8f0",
        }}
      >
        <div style={{ fontSize: "11px", color: isUser ? "#bee3f8" : "#718096", marginBottom: "8px", display: "flex", alignItems: "center", gap: "8px" }}>
          <span>{isUser ? "You" : "SmartDoc AI"}</span>
          {sourceLabel && (
            <span style={{
              background: sourceColor.bg,
              color: sourceColor.fg,
              padding: "2px 8px",
              borderRadius: "10px",
              fontSize: "10px",
              fontWeight: "600",
            }}>
              {sourceLabel}
            </span>
          )}
        </div>

        <div className="md-content" style={{ fontSize: "14px", lineHeight: "1.7" }}>
          {isUser ? (
            <span>{message.content}</span>
          ) : (
            <ReactMarkdown
              components={{
                ul: ({node, ...props}) => <ul style={{margin: "8px 0", paddingLeft: "22px"}} {...props} />,
                ol: ({node, ...props}) => <ol style={{margin: "8px 0", paddingLeft: "22px"}} {...props} />,
                li: ({node, ...props}) => <li style={{marginBottom: "4px"}} {...props} />,
                p:  ({node, ...props}) => <p style={{margin: "6px 0"}} {...props} />,
                h1: ({node, ...props}) => <h1 style={{fontSize: "18px", margin: "10px 0 6px", color: "#90cdf4"}} {...props} />,
                h2: ({node, ...props}) => <h2 style={{fontSize: "16px", margin: "10px 0 6px", color: "#90cdf4"}} {...props} />,
                h3: ({node, ...props}) => <h3 style={{fontSize: "15px", margin: "8px 0 4px", color: "#90cdf4"}} {...props} />,
                strong: ({node, ...props}) => <strong style={{color: "#f6e05e", fontWeight: "600"}} {...props} />,
                code: ({node, inline, ...props}) =>
                  inline
                    ? <code style={{background: "#1a202c", padding: "2px 6px", borderRadius: "4px", fontSize: "13px", color: "#68d391"}} {...props} />
                    : <code style={{display: "block", background: "#1a202c", padding: "10px", borderRadius: "6px", fontSize: "13px", overflowX: "auto", margin: "8px 0"}} {...props} />,
                blockquote: ({node, ...props}) => <blockquote style={{borderLeft: "3px solid #4a5568", paddingLeft: "12px", margin: "8px 0", color: "#a0aec0"}} {...props} />,
                table: ({node, ...props}) => <table style={{borderCollapse: "collapse", margin: "8px 0", fontSize: "13px"}} {...props} />,
                th: ({node, ...props}) => <th style={{border: "1px solid #4a5568", padding: "6px 10px", background: "#1a202c", textAlign: "left"}} {...props} />,
                td: ({node, ...props}) => <td style={{border: "1px solid #4a5568", padding: "6px 10px"}} {...props} />,
              }}
            >
              {message.content}
            </ReactMarkdown>
          )}
          {isStreaming && <span style={{ animation: "blink 1s infinite" }}>▌</span>}
        </div>

        {!isUser && message.sources && message.sources.length > 0 && (
          <details style={{ marginTop: "10px" }}>
            <summary style={{ fontSize: "11px", color: "#68d391", cursor: "pointer" }}>
              📎 {message.sources.length} source(s) cited
            </summary>
            {message.sources.map((src, i) => (
              <div key={i} style={{
                marginTop: "6px",
                background: "#1a202c",
                borderRadius: "6px",
                padding: "8px",
                fontSize: "11px",
              }}>
                <div style={{ color: "#63b3ed", marginBottom: "4px" }}>
                  {src.document} (relevance: {(src.score * 100).toFixed(0)}%)
                </div>
                <div style={{ color: "#a0aec0" }}>{src.chunk}</div>
              </div>
            ))}
          </details>
        )}
      </div>
    </div>
  );
}
