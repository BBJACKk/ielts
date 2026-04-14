import api from "./api";

export async function generateStudyPlan(payload: {
  user_id: number;
  duration_weeks: number;
  target_band?: string;
}) {
  const res = await api.post("/study-plan/generate", payload);
  return res.data;
}

export async function getLatestStudyPlan(userId: number) {
  const res = await api.get(`/study-plan/${userId}`);
  return res.data;
}