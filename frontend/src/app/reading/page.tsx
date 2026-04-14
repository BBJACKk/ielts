"use client";

import { useState } from "react";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import { submitReading } from "@/services/reading";

export default function ReadingPage() {
  const [userId, setUserId] = useState(1);
  const [userAnswersText, setUserAnswersText] = useState("TRUE,FALSE,NOT GIVEN,A,B");
  const [answerKeyText, setAnswerKeyText] = useState("TRUE,FALSE,NOT GIVEN,C,B");
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  function parseAnswers(text: string) {
    return text
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);

    try {
      const data = await submitReading({
        user_id: userId,
        user_answers: parseAnswers(userAnswersText),
        answer_key: parseAnswers(answerKeyText),
      });
      setResult(data);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageTitle
        title="Reading Practice"
        subtitle="Submit reading answers and get automatic scoring."
      />

      <SectionCard title="Submit Reading Answers">
        <form onSubmit={handleSubmit} style={{ display: "grid", gap: 12 }}>
          <input
            type="number"
            value={userId}
            onChange={(e) => setUserId(Number(e.target.value))}
            placeholder="User ID"
            style={inputStyle}
          />

          <textarea
            value={userAnswersText}
            onChange={(e) => setUserAnswersText(e.target.value)}
            placeholder="User answers, e.g. TRUE,FALSE,NOT GIVEN,A,B"
            style={{ ...inputStyle, minHeight: 100 }}
          />

          <textarea
            value={answerKeyText}
            onChange={(e) => setAnswerKeyText(e.target.value)}
            placeholder="Answer key, e.g. TRUE,FALSE,NOT GIVEN,C,B"
            style={{ ...inputStyle, minHeight: 100 }}
          />

          <button type="submit" style={btnStyle} disabled={loading}>
            {loading ? "Submitting..." : "Submit Reading"}
          </button>
        </form>
      </SectionCard>

      {result ? (
        <SectionCard title="Reading Result">
          <div style={{ display: "grid", gap: 8 }}>
            <div><strong>Raw Score:</strong> {result.result?.raw_score ?? "-"}</div>
            <div><strong>Band Score:</strong> {result.result?.band_score ?? "-"}</div>
            <div><strong>Strengths:</strong> {(result.result?.strengths || []).join(" | ") || "-"}</div>
            <div><strong>Weaknesses:</strong> {(result.result?.weaknesses || []).join(" | ") || "-"}</div>
            <div><strong>Notes:</strong> {result.result?.notes || "-"}</div>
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