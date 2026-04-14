import api from "./api";

export interface ListeningSubmitPayload {
  user_id: number;
  user_answers: string[];
  answer_key: string[];
}

export async function submitListening(payload: ListeningSubmitPayload) {
  const res = await api.post("/listening/submit", payload);
  return res.data;
}