const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");
let csrfToken: string | null = null;

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function getCsrfToken(force = false): Promise<string> {
  if (csrfToken && !force) return csrfToken;
  const response = await fetch(`${API_BASE}/api/v1/auth/csrf`, {
    method: "GET",
    credentials: "include",
    cache: "no-store",
  });
  if (!response.ok) throw new ApiError("Could not initialize a secure session. Check the API URL and CORS settings.", response.status);
  const data = (await response.json()) as { csrf_token: string };
  csrfToken = data.csrf_token;
  return csrfToken;
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const method = (init.method || "GET").toUpperCase();
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    headers.set("X-CSRF-Token", await getCsrfToken());
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      method,
      headers,
      credentials: "include",
      cache: "no-store",
    });
  } catch {
    throw new ApiError("The API could not be reached. Check that the FastAPI service is running.", 0);
  }

  const data = await response.json().catch(() => ({})) as Record<string, unknown>;
  if (typeof data.csrf_token === "string") csrfToken = data.csrf_token;
  if (!response.ok) {
    const detail = data.detail;
    const message = typeof detail === "string" ? detail : "The request could not be completed.";
    throw new ApiError(message, response.status);
  }
  return data as T;
}

export function resetCsrfToken() {
  csrfToken = null;
}
