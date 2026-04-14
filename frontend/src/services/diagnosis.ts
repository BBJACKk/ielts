import api from "./api";

export async function getDiagnosis(userId: number) {
  const res = await api.get(`/diagnosis/${userId}`);
  return res.data;
}