"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import StatCard from "@/components/StatCard";
import ProgressChart from "@/components/ProgressChart";
import { getUser } from "@/services/users";
import { getDiagnosis } from "@/services/diagnosis";
import { getLatestStudyPlan, generateStudyPlan } from "@/services/studyPlan";
import { getHistory } from "@/services/history";

export default function DashboardPage() {
  const params = useParams<{ userId: string }>();
  const userId = Number(params?.userId ?? "");  
  const [user, setUser] = useState<any>(null);
  const [diagnosis, setDiagnosis] = useState<any>(null);
  const [plan, setPlan] = useState<any>(null);
  const [history, setHistory] = useState<any>(null);

  async function loadData() {
    if (!userId || Number.isNaN(userId)) return;

    try {
      const [userData, diagnosisData, historyData] = await Promise.all([
        getUser(userId),
        getDiagnosis(userId),
        getHistory(userId),
      ]);
      setUser(userData);
      setDiagnosis(diagnosisData);
      setHistory(historyData);
    } catch (e) {
      console.error(e);
    }

    try {
      const planData = await getLatestStudyPlan(userId);
      setPlan(planData);
    } catch {
      setPlan(null);
    }
  }

  async function handleGeneratePlan() {
    if (!user || !userId || Number.isNaN(userId)) return;

    const result = await generateStudyPlan({
      user_id: userId,
      duration_weeks: 4,
      target_band: user.target_band,
    });
    setPlan(result.plan);
  }

  useEffect(() => {
    loadData();
  }, [userId]);

  const chartData = useMemo(() => {
    const records = history?.records || [];
    return records
      .slice(0, 8)
      .reverse()
      .map((item: any, index: number) => ({
        label: `${item.module_type}-${index + 1}`,
        value: Number(item.band_score || 0),
      }));
  }, [history]);

  if (!userId || Number.isNaN(userId)) {
    return (
      <SectionCard title="Dashboard">
        <p>Invalid user ID.</p>
      </SectionCard>
    );
  }

  return (
    <>
      <PageTitle
        title={`Dashboard - User ${userId}`}
        subtitle="Diagnosis, study plan, and progress overview."
      />

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
          gap: 16,
          marginBottom: 24,
        }}
      >
        <StatCard label="Target Band" value={user?.target_band || "-"} />
        <StatCard label="Weekly Hours" value={user?.weekly_study_hours || "-"} />
        <StatCard
          label="Weakness Count"
          value={diagnosis?.key_weaknesses?.length || 0}
        />
      </div>

      {chartData.length ? (
        <div style={{ marginBottom: 24 }}>
          <ProgressChart title="Recent Band Trend" data={chartData} />
        </div>
      ) : null}

      <SectionCard title="Diagnosis">
        {diagnosis ? (
          <>
            <p><strong>Summary:</strong> {diagnosis.current_level_summary}</p>
            <p><strong>Weaknesses:</strong></p>
            <ul>
              {(diagnosis.key_weaknesses || []).map((item: string, idx: number) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
            <p><strong>Recommended Focus:</strong></p>
            <ul>
              {(diagnosis.recommended_focus || []).map((item: string, idx: number) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </>
        ) : (
          <p>No diagnosis data yet.</p>
        )}
      </SectionCard>

      <SectionCard title="Quick Navigation">
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
          <a href={`/history/${userId}`}>
            <button style={btnStyle}>View History</button>
          </a>
          <a href={`/mistakes/${userId}`}>
            <button style={btnStyle}>View Mistakes</button>
          </a>
          <a href={`/study-plan/${userId}`}>
            <button style={btnStyle}>Study Plan</button>
          </a>
          <a href={`/daily-plan/${userId}`}>
            <button style={btnStyle}>Daily Plan</button>
          </a>
        </div>
      </SectionCard>

      <SectionCard title="Study Plan">
        <button onClick={handleGeneratePlan} style={btnStyle}>
          Generate / Refresh 4-Week Plan
        </button>

        {plan ? (
          <div style={{ whiteSpace: "pre-wrap", marginTop: 16 }}>
            <p><strong>{plan.summary}</strong></p>
            <p>{plan.weekly_plan}</p>
          </div>
        ) : (
          <p style={{ marginTop: 16 }}>No study plan generated yet.</p>
        )}
      </SectionCard>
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
