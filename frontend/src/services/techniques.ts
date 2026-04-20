import api, { API_BASE_URL } from "./api";

export interface TechniqueSource {
  id: string;
  title: string;
  category: string;
  description: string;
  file_name: string;
  exists: boolean;
  size: number;
  page_count: number;
  view_url: string;
  page_url: string;
}

export function techniquePdfUrl(path: string) {
  if (API_BASE_URL.endsWith("/") && path.startsWith("/")) {
    return `${API_BASE_URL.slice(0, -1)}${path}`;
  }
  if (!API_BASE_URL.endsWith("/") && !path.startsWith("/")) {
    return `${API_BASE_URL}/${path}`;
  }
  return `${API_BASE_URL}${path}`;
}

export async function getTechniqueSources() {
  const res = await api.get<{ sources: TechniqueSource[] }>("/techniques/sources");
  return res.data.sources;
}
