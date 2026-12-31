const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("cargomind_token");
}

export function setStoredToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem("cargomind_token", token);
  } else {
    window.localStorage.removeItem("cargomind_token");
  }
}

export function getStoredUser(): { username: string; role: string; email: string; user_id: string } | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem("cargomind_user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function setStoredSession(token: string | null, user: any | null, permissions: string[] = []) {
  if (typeof window === "undefined") return;
  if (token && user) {
    window.localStorage.setItem("cargomind_token", token);
    window.localStorage.setItem("cargomind_user", JSON.stringify(user));
    window.localStorage.setItem("cargomind_permissions", JSON.stringify(permissions));
  } else {
    window.localStorage.removeItem("cargomind_token");
    window.localStorage.removeItem("cargomind_user");
    window.localStorage.removeItem("cargomind_permissions");
  }
  window.dispatchEvent(new Event("cargomind-auth-changed"));
}

export function getStoredPermissions(): string[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(window.localStorage.getItem("cargomind_permissions") || "[]");
  } catch {
    return [];
  }
}

export async function apiFetch<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: { message: res.statusText } }));
    throw new Error(err?.error?.message || err?.detail || `API Error ${res.status}`);
  }
  return res.json();
}

export const CargoMindAPI = {
  health: () => apiFetch("/health"),
  login: (username: string, password: string) =>
    apiFetch("/auth/login", { method: "POST", body: JSON.stringify({ username, password }) }),
  me: () => apiFetch("/auth/me"),
  roles: () => apiFetch("/auth/roles"),
  listUsers: () => apiFetch("/auth/users"),
  createUser: (body: { username: string; email: string; password: string; role: string }) =>
    apiFetch("/auth/users", { method: "POST", body: JSON.stringify(body) }),
  updateUser: (id: string, body: { role?: string; is_active?: boolean }) =>
    apiFetch(`/auth/users/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  overview: () => apiFetch("/analytics/overview"),
  carriers: () => apiFetch("/analytics/carriers"),
  deliveryPerformance: () => apiFetch("/analytics/delivery-performance"),
  shipments: (params = "") => apiFetch(`/shipments${params}`),
  shipmentDetail: (id: string) => apiFetch(`/shipments/${id}`),
  shipmentEvents: (id: string) => apiFetch(`/shipments/${id}/events`),
  tasks: (params = "") => apiFetch(`/tasks${params}`),
  updateTask: (id: string, body: Record<string, unknown>) =>
    apiFetch(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  notifications: (params = "") => apiFetch(`/notifications${params}`),
  approveDraft: (id: string, comment = "") =>
    apiFetch(`/notifications/${id}/approve`, { method: "POST", body: JSON.stringify({ comment }) }),
  rejectDraft: (id: string, comment = "") =>
    apiFetch(`/notifications/${id}/reject`, { method: "POST", body: JSON.stringify({ comment }) }),
  chat: (message: string, conversation_id?: string) =>
    apiFetch("/assistant/chat", { method: "POST", body: JSON.stringify({ message, conversation_id }) }),
  conversations: () => apiFetch("/assistant/conversations"),
  conversationMessages: (id: string) => apiFetch(`/assistant/conversations/${id}`),
  deleteConversation: (id: string) =>
    apiFetch(`/assistant/conversations/${id}`, { method: "DELETE" }),
  knowledgeDocs: () => apiFetch("/knowledge/documents"),
  auditLogs: () => apiFetch("/evaluation/audit-logs"),
};
