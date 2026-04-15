"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import { getLatestStudyPlan } from "@/services/studyPlan";

export default function StudyPlanPage() {
  const params = useParams<{ userId: string }>();
  const userId = Number(params?.userId ?? "");
  const [plan, setPlan] = useState<any>(null);

  useEffect(() => {
    if (!userId || Number.isNaN(userId)) return;
    getLatestStudyPlan(userId).then(setPlan).catch(console.error);
  }, [userId]);

  if (!userId || Number.isNaN(userId)) {
    return (
      <SectionCard title="Study Plan">
        <p>Invalid user ID.</p>
      </SectionCard>
    );
  }

  return (
    <>
      <PageTitle title="Study Plan" subtitle={`User ${userId} latest plan`} />

      <SectionCard title="Latest Study Plan">
        {plan ? (
          <div style={{ whiteSpace: "pre-wrap" }}>
            <p><strong>{plan.summary}</strong></p>
            <p>{plan.weekly_plan}</p>
          </div>
        ) : (
          <p>No study plan found.</p>
        )}
      </SectionCard>
    </>
  );
}