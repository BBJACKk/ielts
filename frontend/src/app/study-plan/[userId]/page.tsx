"use client";

import { useEffect, useState } from "react";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import { getLatestStudyPlan } from "@/services/studyPlan";

export default function StudyPlanPage({
  params,
}: {
  params: { userId: string };
}) {
  const userId = Number(params.userId);
  const [plan, setPlan] = useState<any>(null);

  useEffect(() => {
    getLatestStudyPlan(userId).then(setPlan).catch(console.error);
  }, [userId]);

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