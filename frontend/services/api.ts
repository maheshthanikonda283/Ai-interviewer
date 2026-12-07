const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const WS_BASE = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("ig_access_token");
}

export function setTokens(access: string, refresh?: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem("ig_access_token", access);
  if (refresh) localStorage.setItem("ig_refresh_token", refresh);
}

export function clearTokens() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("ig_access_token");
  localStorage.removeItem("ig_refresh_token");
}

export function getWebSocketUrl(interviewId: number | string): string {
  const token = getToken() || "";
  return `${WS_BASE}/ws/interview/${interviewId}?token=${encodeURIComponent(token)}`;
}

export async function apiFetch<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };

  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let errDetail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      errDetail = body.detail || body.message || errDetail;
    } catch {
      // ignore
    }
    throw new Error(errDetail);
  }

  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/pdf") || contentType.includes("audio/")) {
    return (await res.blob()) as unknown as T;
  }
  return res.json();
}

export { API_BASE };
