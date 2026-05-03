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
  const [error, setError] = useState("");
  const [generatingPlan, setGeneratingPlan] = useState(false);

  async function loadData() {
    if (!userId || Number.isNaN(userId)) return;
    setError("");

    try {
      const userData = await getUser(userId);
      setUser(userData);
    } catch (e) {
      console.error(e);
      setError("Unable to load dashboard data. Please check that the backend API is running.");
      return;
    }

    const [diagnosisResult, historyResult, planResult] = await Promise.allSettled([
      getDiagnosis(userId),
      getHistory(userId),
      getLatestStudyPlan(userId),
    ]);

    setDiagnosis(diagnosisResult.status === "fulfilled" ? diagnosisResult.value : null);
    setHistory(
      historyResult.status === "fulfilled"
        ? historyResult.value
        : { user_id: userId, records: [] }
    );
    setPlan(planResult.status === "fulfilled" ? planResult.value : null);
  }

  async function handleGeneratePlan() {
    if (!user || !userId || Number.isNaN(userId)) return;

    setGeneratingPlan(true);
    setError("");

    try {
      const result = await generateStudyPlan({
        user_id: userId,
        duration_weeks: 4,
        target_band: user.target_band,
      });
      setPlan(result.plan);
    } catch (e) {
      console.error(e);
      setError("Unable to generate the study plan right now.");
    } finally {
      setGeneratingPlan(false);
    }
  }

  useEffect(() => {
    void loadData();
  }, [userId]);

  const chartData = useMemo(() => {
    const records = Array.isArray(history?.records) ? history.records : [];
    return records
      .slice(0, 8)
      .reverse()
      .map((item: any, index: number) => ({
        label: `${item.module_type}-${index + 1}`,
        value: Number(item.band_score || 0),
      }));
  }, [history]);

  const weaknesses = normalizeList(diagnosis?.key_weaknesses);
  const recommendedFocus = normalizeList(diagnosis?.recommended_focus);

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

      {error ? <div style={errorStyle}>{error}</div> : null}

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
          value={weaknesses.length}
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
              {weaknesses.map((item: string, idx: number) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
            <p><strong>Recommended Focus:</strong></p>
            <ul>
              {recommendedFocus.map((item: string, idx: number) => (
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
          <a href={`/listening?user_id=${userId}`}>
            <button style={btnStyle}>Listening Practice</button>
          </a>
          <a href={`/reading?user_id=${userId}`}>
            <button style={btnStyle}>Reading Practice</button>
          </a>
        </div>
      </SectionCard>

      <SectionCard title="Study Plan">
        <button onClick={handleGeneratePlan} style={btnStyle} disabled={generatingPlan}>
          {generatingPlan ? "Generating..." : "Generate / Refresh 4-Week Plan"}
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

const errorStyle: React.CSSProperties = {
  padding: 12,
  marginBottom: 20,
  borderRadius: 8,
  background: "#fee2e2",
  color: "#991b1b",
  border: "1px solid #fecaca",
};

function normalizeList(value: unknown): string[] {
  if (Array.isArray(value)) {
    return value.map((item) => String(item)).filter(Boolean);
  }

  if (typeof value === "string") {
    return value
      .split(/[,;\n]/)
      .map((item) => item.trim())
      .filter(Boolean);
  }

  return [];
}
