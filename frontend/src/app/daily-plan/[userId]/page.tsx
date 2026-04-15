"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import { generateDailyPlan, getLatestDailyPlan } from "@/services/dailyPlan";

type DailyPlan = {
  plan_date: string;
  focus_module: string;
  summary: string;
  tasks: string;
  review_tip: string;
};

export default function DailyPlanPage() {
  const params = useParams<{ userId: string }>();
  const userId = Number(params?.userId ?? "");

  const [plan, setPlan] = useState<DailyPlan | null>(null);
  const [loading, setLoading] = useState(false);

  async function loadPlan() {
    if (!userId || Number.isNaN(userId)) return;

    try {
      const data = await getLatestDailyPlan(userId);
      setPlan(data);
    } catch {
      setPlan(null);
    }
  }

  async function handleGenerate() {
    if (!userId || Number.isNaN(userId)) return;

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

  if (!userId || Number.isNaN(userId)) {
    return (
      <SectionCard title="Daily AI Plan">
        <p>Invalid user ID.</p>
      </SectionCard>
    );
  }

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