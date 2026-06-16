import { apiFetch } from "./client";

export interface User {
  id: number;
  email: string;
  username: string;
  date_joined: string;
}

export interface TaskItem {
  id: number;
  source: "gmail" | "slack";
  title: string;
  body: string;
  sender_name: string;
  thread_url: string;
  received_at: string;
  rule_score: number;
  ai_score: number;
  final_score: number;
  ai_summary: string;
  ai_reason: string;
  is_actionable: boolean;
  matched_rules: Array<{ rule_type: string; match_value: string; boost: number }>;
  noise_category: string;
  status: string;
  snooze_until: string | null;
  is_in_inbox: boolean;
}

export interface PriorityRule {
  id: number;
  rule_type: string;
  match_value: string;
  priority_boost: number;
  is_active: boolean;
}

export interface UserSettings {
  reminder_interval_hours: number;
  daily_digest_hour: number;
  push_enabled: boolean;
  show_filtered: boolean;
}

export interface Integration {
  id: number;
  provider: "google" | "slack";
  email: string;
  team_name: string;
  slack_user_ready: boolean;
  metadata: Record<string, string>;
}

export const auth = {
  register: (email: string, password: string) =>
    apiFetch("/api/auth/register/", {
      method: "POST",
      body: JSON.stringify({ email, username: email.split("@")[0], password }),
    }),
  login: (email: string, password: string) =>
    apiFetch<{ access: string; refresh: string }>("/api/auth/login/", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: () => apiFetch<User>("/api/auth/me/"),
};

export const tasks = {
  list: (params?: Record<string, string>) => {
    const qs = params ? "?" + new URLSearchParams(params).toString() : "";
    return apiFetch<{ results: TaskItem[] } | TaskItem[]>(`/api/tasks/${qs}`).then(
      (data) => (Array.isArray(data) ? data : data.results || [])
    );
  },
  get: (id: number) => apiFetch<TaskItem>(`/api/tasks/${id}/`),
  update: (id: number, data: Partial<TaskItem>) =>
    apiFetch<TaskItem>(`/api/tasks/${id}/`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  syncGmail: () =>
    apiFetch("/api/tasks/sync/gmail/", { method: "POST" }),
  syncSlack: () =>
    apiFetch("/api/tasks/sync/slack/", { method: "POST" }),
};

export const rules = {
  list: () =>
    apiFetch<{ results: PriorityRule[] } | PriorityRule[]>("/api/rules/").then(
      (data) => (Array.isArray(data) ? data : data.results || [])
    ),
  create: (data: Partial<PriorityRule>) =>
    apiFetch<PriorityRule>("/api/rules/", { method: "POST", body: JSON.stringify(data) }),
  update: (id: number, data: Partial<PriorityRule>) =>
    apiFetch<PriorityRule>(`/api/rules/${id}/`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  delete: (id: number) =>
    apiFetch(`/api/rules/${id}/`, { method: "DELETE" }),
};

export const settings = {
  get: () => apiFetch<UserSettings>("/api/settings/"),
  update: (data: Partial<UserSettings>) =>
    apiFetch<UserSettings>("/api/settings/", {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
};

export const integrations = {
  list: () => apiFetch<Integration[]>("/api/integrations/"),
  connectGoogle: () =>
    apiFetch<{ url: string }>("/api/integrations/google/connect/"),
  connectSlack: () =>
    apiFetch<{ url: string }>("/api/integrations/slack/connect/"),
  disconnectGoogle: () =>
    apiFetch("/api/integrations/google/disconnect/", { method: "DELETE" }),
  disconnectSlack: () =>
    apiFetch("/api/integrations/slack/disconnect/", { method: "DELETE" }),
};

export const notifications = {
  getVapidKey: () =>
    apiFetch<{ public_key: string }>("/api/notifications/push/vapid-public-key/"),
  subscribe: (subscription: PushSubscription) =>
    apiFetch("/api/notifications/push/subscribe/", {
      method: "POST",
      body: JSON.stringify(subscription.toJSON()),
    }),
  unsubscribe: (endpoint: string) =>
    apiFetch("/api/notifications/push/unsubscribe/", {
      method: "DELETE",
      body: JSON.stringify({ endpoint }),
    }),
};
