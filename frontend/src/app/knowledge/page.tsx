"use client";

import { useState } from "react";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import { askKnowledge } from "@/services/knowledge";

export default function KnowledgePage() {
  const [query, setQuery] = useState("");
  const [userId, setUserId] = useState(1);
  const [module, setModule] = useState("general");
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleAsk(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const data = await askKnowledge(query, userId, module);
      console.log("Knowledge API result:", data);
      setResult(data);
    } catch (err: any) {
      console.error(err);
      setError(err?.message || "Request failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageTitle
        title="AI Knowledge Assistant"
        subtitle="Ask IELTS, grammar, strategy, and personalized study questions."
      />

      <SectionCard title="Ask a Question">
        <form onSubmit={handleAsk} style={{ display: "grid", gap: 12 }}>
          <input
            type="number"
            value={userId}
            onChange={(e) => setUserId(Number(e.target.value))}
            placeholder="User ID"
            style={inputStyle}
          />

          <select
            value={module}
            onChange={(e) => setModule(e.target.value)}
            style={inputStyle}
          >
            <option value="general">General</option>
            <option value="reading">Reading</option>
            <option value="listening">Listening</option>
            <option value="writing">Writing</option>
            <option value="speaking">Speaking</option>
          </select>

          <textarea
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask something..."
            style={{ ...inputStyle, minHeight: 120 }}
          />

          <button type="submit" style={btnStyle} disabled={loading}>
            {loading ? "Thinking..." : "Ask AI"}
          </button>
        </form>
      </SectionCard>

      {error ? (
        <SectionCard title="Error">
          <div style={{ color: "red" }}>{error}</div>
        </SectionCard>
      ) : null}

      {result ? (
        <SectionCard title="AI Answer">
          <div style={{ whiteSpace: "pre-wrap", lineHeight: 1.7 }}>
            {result.answer || "No answer returned."}
          </div>

          <div style={{ marginTop: 16 }}>
            <strong>Sources:</strong>{" "}
            {result.sources?.length ? result.sources.join(", ") : "None"}
          </div>

          <div style={{ marginTop: 8 }}>
            <strong>Mode:</strong> {result.mode}
          </div>
        </SectionCard>
      ) : null}
    </>
  );
}

const inputStyle: React.CSSProperties = {
  padding: 12,
  borderRadius: 12,
  border: "1px solid #d1d5db",
  background: "#fff",
};

const btnStyle: React.CSSProperties = {
  padding: "12px 16px",
  borderRadius: 12,
  border: "1px solid #d1d5db",
  background: "#111827",
  color: "#fff",
};