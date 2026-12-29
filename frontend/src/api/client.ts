import type { User } from "./types";

const TOKEN_KEY = "littlesprout_token";
const USER_KEY = "littlesprout_user";

export class ApiError extends Error {
  status: number;
  code: string;
  details: unknown;
  requestId: string;

  constructor(
    status: number,
    code: string,
    message: string,
    details: unknown,
    requestId: string,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.requestId = requestId;
  }
}

export function getToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function getStoredUser(): User | null {
  try {
    const raw = window.localStorage.getItem(USER_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as User;
    if (!parsed || typeof parsed !== "object" || !parsed.role) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function setSession(token: string, user: User): void {
  try {
    window.localStorage.setItem(TOKEN_KEY, token);
    window.localStorage.setItem(USER_KEY, JSON.stringify(user));
  } catch {
    // Storage may be unavailable; the in-memory session will not persist.
  }
}

export function clearSession(): void {
  try {
    window.localStorage.removeItem(TOKEN_KEY);
    window.localStorage.removeItem(USER_KEY);
  } catch {
    // ignore
  }
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  auth?: boolean;
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (options.auth !== false) {
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  let response: Response;
  try {
    response = await fetch(path, {
      method: options.method ?? "GET",
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    });
  } catch {
    throw new ApiError(
      0,
      "NETWORK_ERROR",
      "无法连接服务器，请检查网络或后端服务。",
      {},
      "",
    );
  }

  let data: unknown = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const obj = data && typeof data === "object" ? (data as Record<string, unknown>) : null;
    const errorObj =
      obj && typeof obj.error === "object" && obj.error !== null
        ? (obj.error as Record<string, unknown>)
        : null;
    const code = typeof errorObj?.code === "string" ? errorObj.code : "UNKNOWN_ERROR";
    const message =
      typeof errorObj?.message === "string" ? errorObj.message : "请求失败，请稍后重试。";
    const details = errorObj?.details ?? {};
    const requestId =
      typeof obj?.request_id === "string"
        ? obj.request_id
        : response.headers.get("X-Request-Id") ?? "";
    const apiError = new ApiError(response.status, code, message, details, requestId);
    if (response.status === 401 && options.auth !== false) {
      clearSession();
      if (
        typeof window !== "undefined" &&
        !window.location.pathname.startsWith("/login") &&
        !window.location.pathname.startsWith("/p/")
      ) {
        window.location.assign("/login");
      }
    }
    throw apiError;
  }
  return data as T;
}

export function formatApiError(error: unknown): string {
  if (error instanceof ApiError) {
    let text = `${error.message}（${error.code}）`;
    const details = error.details as
      | {
          blocked_rules?: Array<{ rule_id?: string; message?: string }>;
          errors?: Array<{ field?: string; message?: string }>;
        }
      | undefined;
    if (details?.blocked_rules?.length) {
      text +=
        "：" +
        details.blocked_rules
          .map((rule) => `${rule.rule_id ?? ""} ${rule.message ?? ""}`.trim())
          .join("；");
    }
    if (details?.errors?.length) {
      text +=
        "：" +
        details.errors
          .map((item) => `${item.field ?? ""} ${item.message ?? ""}`.trim())
          .join("；");
    }
    if (error.requestId) {
      text += ` [request_id: ${error.requestId}]`;
    }
    return text;
  }
  if (error instanceof Error) return error.message;
  return "操作失败，请稍后重试。";
}
