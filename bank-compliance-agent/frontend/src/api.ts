declare global {
  interface Window {
    __BANK_COMPLIANCE_CONFIG__?: {
      apiBaseUrl?: string;
      apiTimeoutMs?: number;
    };
  }
}

const API_BASE_URL = window.__BANK_COMPLIANCE_CONFIG__?.apiBaseUrl ?? import.meta.env.VITE_API_BASE_URL ?? "";
const API_TIMEOUT_MS = Math.max(
  Number(window.__BANK_COMPLIANCE_CONFIG__?.apiTimeoutMs ?? import.meta.env.VITE_API_TIMEOUT_MS ?? 15000) || 15000,
  1000,
);

async function delay(ms: number): Promise<void> {
  await new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

type ApiRequestOptions = {
  timeoutMs?: number;
};

export class ApiRequestError extends Error {
  status: number;
  path: string;

  constructor(method: string, path: string, status: number) {
    super(`${method} ${path} failed with ${status}`);
    this.name = "ApiRequestError";
    this.status = status;
    this.path = path;
  }
}

export class ApiUnauthorizedError extends ApiRequestError {
  constructor(method: string, path: string) {
    super(method, path, 401);
    this.name = "ApiUnauthorizedError";
  }
}

export class ApiTimeoutError extends Error {
  path: string;
  timeoutMs: number;

  constructor(method: string, path: string, timeoutMs: number) {
    super(`${method} ${path} timed out after ${timeoutMs}ms`);
    this.name = "ApiTimeoutError";
    this.path = path;
    this.timeoutMs = timeoutMs;
  }
}

function notifyAuthRequired(path: string): void {
  if (path.startsWith("/api/auth/")) {
    return;
  }
  window.dispatchEvent(new Event("bc:auth-required"));
}

async function fetchWithTimeout(path: string, init?: RequestInit, options?: ApiRequestOptions): Promise<Response> {
  const controller = new AbortController();
  const timeoutMs = Math.max(options?.timeoutMs ?? API_TIMEOUT_MS, 1000);
  const timeoutId = window.setTimeout(() => {
    controller.abort(new ApiTimeoutError(init?.method ?? "GET", path, timeoutMs));
  }, timeoutMs);

  try {
    return await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      credentials: "include",
      signal: controller.signal,
    });
  } catch (error) {
    if (error instanceof ApiTimeoutError) {
      throw error;
    }
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiTimeoutError(init?.method ?? "GET", path, timeoutMs);
    }
    throw error;
  } finally {
    window.clearTimeout(timeoutId);
  }
}

export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetchWithTimeout(path, {
    headers: {},
  });
  if (response.status === 401) {
    notifyAuthRequired(path);
    throw new ApiUnauthorizedError("GET", path);
  }
  if (!response.ok) {
    throw new ApiRequestError("GET", path, response.status);
  }
  return response.json() as Promise<T>;
}

type ApiGetRetryOptions = {
  attempts?: number;
  delayMs?: number;
  shouldRetry?: (error: unknown) => boolean;
};

export async function apiGetWithRetry<T>(path: string, options?: ApiGetRetryOptions): Promise<T> {
  const attempts = Math.max(options?.attempts ?? 1, 1);
  const delayMs = Math.max(options?.delayMs ?? 0, 0);
  const shouldRetry = options?.shouldRetry ?? (() => false);

  let lastError: unknown;
  for (let attempt = 1; attempt <= attempts; attempt += 1) {
    try {
      return await apiGet<T>(path);
    } catch (error) {
      lastError = error;
      if (attempt >= attempts || !shouldRetry(error)) {
        throw error;
      }
      await delay(delayMs);
    }
  }

  throw lastError;
}

export async function apiPost<T>(path: string, body: unknown, options?: ApiRequestOptions): Promise<T> {
  const response = await fetchWithTimeout(path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  }, options);
  if (response.status === 401) {
    notifyAuthRequired(path);
    throw new ApiUnauthorizedError("POST", path);
  }
  if (!response.ok) {
    throw new ApiRequestError("POST", path, response.status);
  }
  return response.json() as Promise<T>;
}
