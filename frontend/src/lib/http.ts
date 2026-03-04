import { toast } from "sonner";

// Centralized HTTP helper
export const API_BASE_URL: string =
  (import.meta as any)?.env?.VITE_API_BASE_URL || "http://localhost:5007";

const TOKEN_KEY = "cretextract_token";
const USER_KEY = "cretextract_user";

export type HttpError = Error & { status?: number; details?: unknown };

// Get auth token from localStorage
function getAuthToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

/** Exported for authenticated resource loading (e.g. profile photo). */
export function getStoredAuthToken(): string | null {
  return getAuthToken();
}

function clearAuth(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  window.dispatchEvent(new CustomEvent("cretextract:unauthorized"));
}

export async function http<T>(path: string, init?: (RequestInit & { silent?: boolean })): Promise<T> {
  const url = `${API_BASE_URL}${path}`;
  try {
    // 1-hour timeout to respect long-running LLM jobs
    const timeoutMs = 60 * 60 * 1000;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort("Request timeout after 1 hour"), timeoutMs);
    
    // Build headers with auth token if available
    const token = getAuthToken();
    const headers: Record<string, string> = {
      ...(init?.headers as Record<string, string> || {}),
    };
    // Omit Content-Type for FormData so browser sets multipart boundary
    if (!(init?.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
    }
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    
    const res = await fetch(url, {
      headers,
      credentials: "include",
      signal: controller.signal,
      ...init,
    });
    clearTimeout(timer);

    if (res.status === 401) {
      clearAuth();
      if (!(init as any)?.silent) {
        toast.error("Session expired", { description: "Please sign in again." });
      }
      window.location.href = "/signin";
      throw new Error("Unauthorized") as HttpError;
    }

    if (!res.ok) {
      const text = await res.text().catch(() => "");
      const err: HttpError = new Error(text || `Request failed: ${res.status}`);
      err.status = res.status;
      try {
        err.details = text ? JSON.parse(text) : undefined;
      } catch (_) {
        err.details = text || undefined;
      }
      // Global error toast unless silenced
      if (!(init as any)?.silent) {
        const desc = (err.details as any)?.error ?? (err.details as any)?.message ?? (text || url);
        toast.error(`API error ${res.status}`, { description: desc });
      }
      throw err;
    }

    if (res.status === 204) return undefined as unknown as T;

    // Try JSON first, fallback to text
    const ct = res.headers.get("content-type") || "";
    if (ct.includes("application/json")) {
      return (await res.json()) as T;
    }
    return (await res.text()) as unknown as T;
    } catch (e: any) {
      const silent = (init as any)?.silent;
      if (e?.name === "AbortError" || e?.message?.includes("timeout")) {
        if (!silent) {
          toast.error("Request timed out", {
            description: "The request took too long. Try again or check your connection.",
          });
        }
        throw e;
      }
      if (!e?.status && !silent) {
        const msg = e?.message || "";
        const isNetworkError = /fetch|network|failed to fetch/i.test(msg) || e?.name === "TypeError";
        toast.error(
          "Network error",
          {
            description: isNetworkError
              ? `Cannot reach ${API_BASE_URL}. Start the backend from the minimal_modular folder: python server.py (port 5007).`
              : (msg || url),
          }
        );
      }
      throw e;
    }
}
