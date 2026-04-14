"use client";

import { useEffect, useState } from "react";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import { generateDailyPlan, getLatestDailyPlan } from "@/services/dailyPlan";

export default function DailyPlanPage({
  params,
}: {
  params: { userId: string };
}) {
  const userId = Number(params.userId);
  const [plan, setPlan] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  async function loadPlan() {
    try {
      const data = await getLatestDailyPlan(userId);
      setPlan(data);
    } catch {
      setPlan(null);
    }
  }

  async function handleGenerate() {
    setLoading(true);
    try {
      const data = await generateDailyPlan({ user_id: userId });
      setPlan(data.plan);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadPlan();
  }, [userId]);

  return (
    <>
      <PageTitle
        title="Daily AI Plan"
        subtitle={`User ${userId} - Today’s personalized study tasks`}
      />

      <SectionCard title="Generate Today’s Plan">
        <button onClick={handleGenerate} style={btnStyle} disabled={loading}>
          {loading ? "Generating..." : "Generate / Refresh Daily Plan"}
        </button>
      </SectionCard>

      {plan ? (
        <SectionCard title="Today’s Plan">
          <p><strong>Date:</strong> {plan.plan_date}</p>
          <p><strong>Focus Module:</strong> {plan.focus_module}</p>
          <p><strong>Summary:</strong> {plan.summary}</p>

          <div style={{ whiteSpace: "pre-wrap", marginTop: 12 }}>
            <strong>Tasks:</strong>
            <p>{plan.tasks}</p>
          </div>

          <p><strong>Review Tip:</strong> {plan.review_tip}</p>
        </SectionCard>
      ) : (
        <SectionCard title="Today’s Plan">
          <p>No daily plan yet.</p>
        </SectionCard>
      )}
    </>
  );
}

const btnStyle: React.CSSProperties = {
  padding: "12px 16px",
  borderRadius: 12,
  border: "1px solid #d1d5db",
  background: "#111827",
  color: "#fff",
};