import api from "./api";

export interface WritingSubmitPayload {
  user_id: number;
  task_type: string;
  prompt: string;
  essay_text: string;
}

export async function submitWriting(payload: WritingSubmitPayload) {
  const res = await api.post("/writing/submit", payload);
  return res.data;
}