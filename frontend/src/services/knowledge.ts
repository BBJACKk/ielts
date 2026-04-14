import api from "./api";

export async function askKnowledge(query: string, userId?: number, module?: string) {
  const res = await api.get("/knowledge/ask", {
    params: {
      query,
      user_id: userId,
      module,
    },
  });
  return res.data;
}