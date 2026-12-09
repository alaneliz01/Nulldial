export type Alias = {
  id: number;
  label: string;
  category: string;
  number: string;
  status: "active" | "burned";
  allow_calls: boolean;
  allow_sms: boolean;
  window_start: string | null;
  window_end: string | null;
  expires_at: string | null;
  created_at: string;
  burned_at: string | null;
};

export type Rule = {
  id: number;
  alias_id: number | null;
  number: string;
  action: "whitelist" | "blacklist";
  allow_calls: boolean;
  allow_sms: boolean;
  window_start: string | null;
  window_end: string | null;
  note: string;
  created_at: string;
};

export type Handshake = {
  id: number;
  alias_id: number;
  from_number: string;
  channel: "call" | "sms";
  body: string | null;
  code: string;
  status: string;
  created_at: string;
  resolved_at: string | null;
};

export type LogEntry = {
  id: number;
  alias_id: number | null;
  alias_number: string;
  from_number: string;
  channel: string;
  verdict: "allow" | "block" | "handshake";
  reason: string;
  created_at: string;
};

export type Stats = {
  total: number;
  by_verdict: Record<string, number>;
  top_blocked: { number: string; count: number }[];
  by_hour: number[];
};

export type PushConfig = {
  vapid_public_key: string | null;
  sms_alerts: boolean;
  control_number: string | null;
};

const TOKEN_KEY = "nulldial.token";

export function getToken(): string {
  try {
    return localStorage.getItem(TOKEN_KEY) ?? "";
  } catch {
    return "";
  }
}

export function setToken(token: string): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* almacenamiento bloqueado: el token vive solo en memoria */
  }
}

export class Unauthorized extends Error {}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${getToken()}`, ...init.headers },
  });
  if (res.status === 401) throw new Unauthorized();
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(typeof detail.detail === "string" ? detail.detail : `Error ${res.status}`);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

const post = <T,>(path: string, body?: unknown) =>
  request<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) });

export const api = {
  aliases: () => request<Alias[]>("/api/aliases"),
  createAlias: (data: Partial<Alias> & { expires_in_hours?: number | null }) => post<Alias>("/api/aliases", data),
  burnAlias: (id: number) => post<Alias>(`/api/aliases/${id}/burn`),

  rules: () => request<Rule[]>("/api/rules"),
  createRule: (data: Partial<Rule>) => post<Rule>("/api/rules", data),
  deleteRule: (id: number) => request<void>(`/api/rules/${id}`, { method: "DELETE" }),

  handshakes: () => request<Handshake[]>("/api/handshakes?status=pending"),
  resolve: (id: number, action: "allow_once" | "whitelist" | "block") =>
    post<Handshake>(`/api/handshakes/${id}/resolve`, { action }),

  logs: (verdict?: string) => request<LogEntry[]>(`/api/audit/logs${verdict ? `?verdict=${verdict}` : ""}`),
  stats: () => request<Stats>("/api/audit/stats"),

  pushConfig: () => request<PushConfig>("/api/push/config"),
  pushSubscribe: (sub: PushSubscriptionJSON) => post<{ id: number }>("/api/push/subscribe", sub),
  pushUnsubscribe: (endpoint: string) => post<void>("/api/push/unsubscribe", { endpoint }),
  pushTest: () => post<{ sent: number }>("/api/push/test"),
};

export function connectEvents(onStatus: (live: boolean) => void, onEvent: (event: string, data: unknown) => void): () => void {
  let ws: WebSocket | null = null;
  let closed = false;
  let retry: number | undefined;

  const open = () => {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    ws = new WebSocket(`${proto}://${location.host}/ws?token=${encodeURIComponent(getToken())}`);
    ws.onopen = () => onStatus(true);
    ws.onmessage = (m) => {
      const { event, data } = JSON.parse(m.data);
      onEvent(event, data);
    };
    ws.onclose = () => {
      onStatus(false);
      if (!closed) retry = window.setTimeout(open, 3000);
    };
  };
  open();

  return () => {
    closed = true;
    window.clearTimeout(retry);
    ws?.close();
  };
}
