import api from "./api";

export interface ReadingSubmitPayload {
  user_id: number;
  user_answers: string[];
  answer_key: string[];
}

export async function submitReading(payload: ReadingSubmitPayload) {
  const res = await api.post("/reading/submit", payload);
  return res.data;
}