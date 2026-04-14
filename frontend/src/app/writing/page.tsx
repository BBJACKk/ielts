"use client";

import { useState } from "react";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import { submitWriting } from "@/services/writing";

export default function WritingPage() {
  const [form, setForm] = useState({
    user_id: 1,
    task_type: "task2",
    prompt: "",
    essay_text: "",
  });

  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const data = await submitWriting(form);
      setResult(data);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageTitle title="Writing Practice" subtitle="Submit an essay for scoring." />

      <SectionCard title="Submit Writing">
        <form onSubmit={handleSubmit} style={{ display: "grid", gap: 12 }}>
          <input
            type="number"
            value={form.user_id}
            onChange={(e) => setForm({ ...form, user_id: Number(e.target.value) })}
            style={inputStyle}
            placeholder="User ID"
          />
          <select
            value={form.task_type}
            onChange={(e) => setForm({ ...form, task_type: e.target.value })}
            style={inputStyle}
          >
            <option value="task1">Task 1</option>
            <option value="task2">Task 2</option>
          </select>
          <textarea
            placeholder="Essay Prompt"
            value={form.prompt}
            onChange={(e) => setForm({ ...form, prompt: e.target.value })}
            style={{ ...inputStyle, minHeight: 100 }}
          />
          <textarea
            placeholder="Essay Text"
            value={form.essay_text}
            onChange={(e) => setForm({ ...form, essay_text: e.target.value })}
            style={{ ...inputStyle, minHeight: 240 }}
          />
          <button type="submit" style={btnStyle} disabled={loading}>
            {loading ? "Submitting..." : "Submit Writing"}
          </button>
        </form>
      </SectionCard>

      {result ? (
        <SectionCard title="Writing Result">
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