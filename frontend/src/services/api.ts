import axios from "axios";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "/api/backend";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 360000,
});

export default api;
