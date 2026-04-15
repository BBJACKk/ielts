"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import { getHistory } from "@/services/history";

export default function HistoryPage() {
  const params = useParams<{ userId: string }>();
  const userId = Number(params?.userId ?? "");
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    if (!userId || Number.isNaN(userId)) return;
    getHistory(userId).then(setData).catch(console.error);
  }, [userId]);

  if (!userId || Number.isNaN(userId)) {
    return (
      <SectionCard title="History">
        <p>Invalid user ID.</p>
      </SectionCard>
    );
  }

  return (
    <>
      <PageTitle title="History" subtitle={`User ${userId} training records`} />

      <SectionCard title="All Records">
        {data?.records?.length ? (
          <div style={{ display: "grid", gap: 12 }}>
            {data.records.map((item: any) => (
              <div key={item.id} style={cardStyle}>
                <div><strong>{item.module_type}</strong></div>
                <div>Band: {item.band_score ?? "-"}</div>
                <div>Raw Score: {item.raw_score ?? "-"}</div>
                <div>Weaknesses: {item.weaknesses || "-"}</div>
                <div>Strengths: {item.strengths || "-"}</div>
              </div>
            ))}
          </div>
        ) : (
          <p>No history yet.</p>
        )}
      </SectionCard>
    </>
  );
}

const cardStyle: React.CSSProperties = {
  border: "1px solid #e5e7eb",
  borderRadius: 12,
  padding: 16,
  background: "#fff",
};