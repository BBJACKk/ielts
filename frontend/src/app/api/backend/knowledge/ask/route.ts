import { NextRequest, NextResponse } from "next/server";

const defaultBackendBaseUrl =
  process.env.NODE_ENV === "production"
    ? "https://ielts-110z.onrender.com"
    : "http://127.0.0.1:8000";
const configuredBackendBaseUrl =
  process.env.BACKEND_API_BASE_URL ||
  process.env.NEXT_PUBLIC_API_BASE_URL ||
  process.env.NEXT_PUBLIC_BACKEND_API_BASE_URL;
const shouldIgnoreLocalProxy =
  process.env.NODE_ENV === "production" && configuredBackendBaseUrl === "/api/backend";

const backendBaseUrl =
  (shouldIgnoreLocalProxy ? undefined : configuredBackendBaseUrl) ||
  defaultBackendBaseUrl;

export async function GET(request: NextRequest) {
  const upstreamUrl = new URL("/knowledge/ask", backendBaseUrl);
  request.nextUrl.searchParams.forEach((value, key) => {
    upstreamUrl.searchParams.set(key, value);
  });

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 240_000);

  try {
    const response = await fetch(upstreamUrl, {
      method: "GET",
      headers: { accept: "application/json" },
      signal: controller.signal,
      cache: "no-store",
    });

    const body = await response.text();
    return new NextResponse(body, {
      status: response.status,
      headers: {
        "content-type": response.headers.get("content-type") || "application/json",
      },
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown proxy error";
    return NextResponse.json(
      { detail: `Knowledge API proxy failed: ${message}` },
      { status: 502 },
    );
  } finally {
    clearTimeout(timeout);
  }
}
