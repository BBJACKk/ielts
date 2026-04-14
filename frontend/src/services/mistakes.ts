import api from "./api";

export async function getMistakes(userId: number) {
  const res = await api.get(`/mistakes/${userId}`);
  return res.data;
}