// Thin client for the FutureHire backend (FastAPI, /api/v1).
// Handles base URL, bearer-token auth, and the standard { success, data, error }
// response envelope. SSR-safe: all localStorage access is guarded.

export const API_URL =
  (import.meta as any).env?.VITE_API_URL ?? "http://localhost:8000/api/v1";

const ACCESS_KEY = "fh_access_token";
const REFRESH_KEY = "fh_refresh_token";

const isBrowser = typeof window !== "undefined";

export function getToken(): string | null {
  return isBrowser ? window.localStorage.getItem(ACCESS_KEY) : null;
}

export function setTokens(access: string, refresh?: string) {
  if (!isBrowser) return;
  window.localStorage.setItem(ACCESS_KEY, access);
  if (refresh) window.localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearTokens() {
  if (!isBrowser) return;
  window.localStorage.removeItem(ACCESS_KEY);
  window.localStorage.removeItem(REFRESH_KEY);
}

export function isAuthenticated(): boolean {
  return !!getToken();
}

export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

type ApiEnvelope<T> = {
  success: boolean;
  data: T | null;
  error: { code: string; message: string } | null;
};

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  let body: ApiEnvelope<T> | null = null;
  try {
    body = (await res.json()) as ApiEnvelope<T>;
  } catch {
    /* non-JSON response */
  }

  if (!res.ok || !body?.success) {
    const err = body?.error;
    throw new ApiError(
      err?.code ?? "http_error",
      err?.message ?? `Request failed (${res.status})`,
      res.status,
    );
  }
  return body.data as T;
}
