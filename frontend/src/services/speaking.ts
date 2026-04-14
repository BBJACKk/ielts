import api from "./api";

export async function uploadSpeakingAudio(
  userId: number,
  prompt: string,
  file: File
) {
  const formData = new FormData();
  formData.append("user_id", String(userId));
  formData.append("prompt", prompt);
  formData.append("file", file);

  const res = await api.post("/speaking/upload", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });

  return res.data;
}

export async function getSpeakingHistory(userId: number) {
  const res = await api.get(`/speaking/history/${userId}`);
  return res.data;
}