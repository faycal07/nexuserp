const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const TOKEN_KEY = "nexuserp_access_token";
const REFRESH_KEY = "nexuserp_refresh_token";
const COMPANY_KEY = "nexuserp_company_id";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function getStoredCompanyId(): number | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(COMPANY_KEY);
  return raw ? Number(raw) : null;
}

export function setSessionTokens(access: string, refresh: string, companyId?: number) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(TOKEN_KEY, access);
  window.localStorage.setItem(REFRESH_KEY, refresh);
  if (companyId !== undefined) {
    window.localStorage.setItem(COMPANY_KEY, String(companyId));
  }
}

export function setStoredCompanyId(companyId: number) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(COMPANY_KEY, String(companyId));
}

export function clearSessionTokens() {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(TOKEN_KEY);
  window.localStorage.removeItem(REFRESH_KEY);
  window.localStorage.removeItem(COMPANY_KEY);
}

async function tryRefresh(): Promise<string | null> {
  if (typeof window === "undefined") return null;
  const refresh = window.localStorage.getItem(REFRESH_KEY);
  if (!refresh) return null;
  try {
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refresh }),
    });
    if (!res.ok) return null;
    const data = await res.json();
    setSessionTokens(data.access_token, data.refresh_token, data.active_company_id);
    return data.access_token;
  } catch {
    return null;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  retry = true
): Promise<T> {
  const token = getStoredToken();
  const companyId = getStoredCompanyId();

  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (companyId) headers.set("X-Company-Id", String(companyId));

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    cache: "no-store",
  });

  if (res.status === 401 && retry && !path.startsWith("/auth/login")) {
    const newToken = await tryRefresh();
    if (newToken) {
      return apiFetch<T>(path, options, false);
    }
    clearSessionTokens();
  }

  if (res.status === 204) {
    return undefined as T;
  }

  let body: unknown = null;
  const text = await res.text();
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = text;
    }
  }

  if (!res.ok) {
    let msg =
      res.status === 429
        ? "Rate limit exceeded. Please wait a moment and try again."
        : `Request failed (${res.status})`;
    if (body && typeof body === "object" && "detail" in body) {
      msg = String((body as { detail: unknown }).detail);
    }
    throw new ApiError(msg, res.status);
  }

  return body as T;
}
