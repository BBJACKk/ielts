"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import { getMistakes } from "@/services/mistakes";

export default function MistakesPage() {
  const params = useParams<{ userId: string }>();
  const userId = Number(params?.userId ?? "");
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    if (!userId || Number.isNaN(userId)) return;
    getMistakes(userId).then(setData).catch(console.error);
  }, [userId]);

  if (!userId || Number.isNaN(userId)) {
    return (
      <SectionCard title="Mistakes">
        <p>Invalid user ID.</p>
      </SectionCard>
    );
  }

  return (
    <>
      <PageTitle title="Mistakes" subtitle={`User ${userId} mistake notebook`} />

      <SectionCard title="Mistake List">
        {data?.mistakes?.length ? (
          <div style={{ display: "grid", gap: 12 }}>
            {data.mistakes.map((item: any) => (
              <div key={item.id} style={cardStyle}>
                <div><strong>{item.module_type}</strong> - {item.mistake_type}</div>
                <div>Content: {item.content || "-"}</div>
                <div>Correction: {item.correction || "-"}</div>
                <div>Suggestion: {item.suggestion || "-"}</div>
              </div>
            ))}
          </div>
        ) : (
          <p>No mistakes recorded yet.</p>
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