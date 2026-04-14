import api from "./api";

export interface UserCreatePayload {
  name: string;
  email: string;
  target_band?: string;
  weekly_study_hours?: number;
}

export async function createUser(payload: UserCreatePayload) {
  const res = await api.post("/users/", payload);
  return res.data;
}

export async function getAllUsers() {
  const res = await api.get("/users/all");
  return res.data;
}

export async function getUser(userId: number) {
  const res = await api.get(`/users/${userId}`);
  return res.data;
}