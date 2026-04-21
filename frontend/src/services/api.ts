import axios from "axios";

const DEFAULT_RENDER_API_BASE_URL = "https://ielts-110z.onrender.com";
const DEFAULT_LOCAL_API_BASE_URL = "/api/backend";
const configuredApiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;
const shouldIgnoreLocalProxy =
  process.env.NODE_ENV === "production" && configuredApiBaseUrl === "/api/backend";

export const API_BASE_URL =
  (shouldIgnoreLocalProxy ? undefined : configuredApiBaseUrl) ||
  (process.env.NODE_ENV === "production"
    ? DEFAULT_RENDER_API_BASE_URL
    : DEFAULT_LOCAL_API_BASE_URL);

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 360000,
});

export default api;
