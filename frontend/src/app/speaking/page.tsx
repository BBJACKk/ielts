"use client";

import { useState } from "react";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import { uploadSpeakingAudio } from "@/services/speaking";

export default function SpeakingPage() {
  const [userId, setUserId] = useState(1);
  const [prompt, setPrompt] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;

    setLoading(true);
    try {
      const data = await uploadSpeakingAudio(userId, prompt, file);
      setResult(data);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageTitle title="Speaking Practice" subtitle="Upload audio for transcription and evaluation." />

      <SectionCard title="Upload Speaking Audio">
        <form onSubmit={handleSubmit} style={{ display: "grid", gap: 12 }}>
          <input
            type="number"
            value={userId}
            onChange={(e) => setUserId(Number(e.target.value))}
            style={inputStyle}
            placeholder="User ID"
          />
          <textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            style={{ ...inputStyle, minHeight: 100 }}
            placeholder="Speaking prompt"
          />
          <input
            type="file"
            accept=".wav,.mp3,.m4a,.mp4"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
          <button type="submit" style={btnStyle} disabled={loading || !file}>
            {loading ? "Uploading..." : "Upload and Evaluate"}
          </button>
        </form>
      </SectionCard>

      {result ? (
        <SectionCard title="Speaking Result">
          <pre style={{ whiteSpace: "pre-wrap" }}>
            {JSON.stringify(result, null, 2)}
          </pre>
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