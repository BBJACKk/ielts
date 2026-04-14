import api from "./api";

export async function generateDailyPlan(payload: {
  user_id: number;
  plan_date?: string;
}) {
  const res = await api.post("/daily-plan/generate", payload);
  return res.data;
}

export async function getLatestDailyPlan(userId: number) {
  const res = await api.get(`/daily-plan/${userId}`);
  return res.data;
}