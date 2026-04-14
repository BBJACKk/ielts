import api from "./api";

export async function getHistory(userId: number) {
  const res = await api.get(`/history/${userId}`);
  return res.data;
}