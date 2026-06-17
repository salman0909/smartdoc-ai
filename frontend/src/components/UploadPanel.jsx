import React, { useState } from "react";
import axios from "axios";

export default function UploadPanel({ apiBase, documents, onUpload }) {
  const [uploading, setUploading] = useState(false);
  const [message, setMessage]     = useState("");

  const handleFileChange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setUploading(true);
    setMessage("");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await axios.post(`${apiBase}/api/v1/documents/upload`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setMessage(`✅ Indexed ${res.data.chunk_count} chunks from ${res.data.filename}`);
      onUpload();
    } catch (err) {
      setMessage(`❌ Upload failed: ${err.response?.data?.detail || err.message}`);
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleDelete = async (docId, filename) => {
    if (!window.confirm(`Delete ${filename}?`)) return;
    try {
      await axios.delete(`${apiBase}/api/v1/documents/${docId}`);
      onUpload();
    } catch (err) {
      alert("Delete failed: " + (err.response?.data?.detail || err.message));
    }
  };

  return (
    <div style={{ padding: "12px", overflowY: "auto", flex: 1 }}>
      <div style={styles.uploadBox}>
        <label style={styles.uploadLabel}>
          {uploading ? "Uploading..." : "📁 Upload Document"}
          <input
            type="file"
            accept=".pdf,.txt,.md,.docx"
            onChange={handleFileChange}
            disabled={uploading}
            style={{ display: "none" }}
          />
        </label>
        <p style={styles.hint}>PDF, TXT, MD, DOCX · Max 10MB</p>
      </div>

      {message && <p style={styles.msg}>{message}</p>}

      <div style={{ marginTop: "12px" }}>
        {documents.length === 0 && (
          <p style={styles.empty}>No documents indexed. Upload a doc to enable RAG.</p>
        )}
        {documents.map((doc) => (
          <div key={doc.id} style={styles.docItem}>
            <div style={styles.docInfo}>
              <span style={styles.docName}>{doc.filename}</span>
              <span style={styles.docMeta}>
                {doc.chunk_count} chunks · {(doc.file_size / 1024).toFixed(1)}KB
              </span>
            </div>
            <button
              style={styles.delBtn}
              onClick={() => handleDelete(doc.id, doc.filename)}
            >
              🗑
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

const styles = {
  uploadBox: {
    border: "2px dashed #4a5568",
    borderRadius: "10px",
    padding: "16px",
    textAlign: "center",
  },
  uploadLabel: {
    cursor: "pointer",
    color: "#63b3ed",
    fontSize: "14px",
    fontWeight: "600",
  },
  hint: { color: "#718096", fontSize: "11px", margin: "6px 0 0" },
  msg: { fontSize: "12px", color: "#a0aec0", marginTop: "8px" },
  empty: { fontSize: "12px", color: "#718096", textAlign: "center", marginTop: "10px" },
  docItem: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    background: "#2d3748",
    borderRadius: "8px",
    padding: "8px 12px",
    marginBottom: "6px",
  },
  docInfo: { display: "flex", flexDirection: "column", gap: "2px" },
  docName: { fontSize: "12px", color: "#e2e8f0", fontWeight: "500" },
  docMeta: { fontSize: "10px", color: "#718096" },
  delBtn: {
    background: "transparent",
    border: "none",
    cursor: "pointer",
    fontSize: "14px",
    padding: "4px",
  },
};
