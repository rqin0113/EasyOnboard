export const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

export type Tool = { id: string; name: string; category: string; description: string; prerequisites: string[]; support_route: string; access_document_id: string };
export type Item = { id: string; tool_id: string; title: string; description: string; document_id: string; completed: boolean };
export type Citation = { index: number; document_id: string; title: string; section: string; path: string; tool_id: string; excerpt: string };
export type Prerequisites = { tool_id: string; tool_name: string; items: string[]; support_route: string; document_id: string };
export type Health = { status: string; mode: "openai" | "extractive"; model: string | null; documents: number };
export type ChatResult = { answer: string; citations: Citation[]; abstained: boolean; uncertain: boolean; prerequisites: Prerequisites | null; mode: "openai" | "extractive"; model: string | null };
export type TroubleResult = { session_id: string; tool_id: string; tool_name: string; step: number; max_steps: number; status: "active" | "resolved" | "escalated"; message: string; citations: Citation[]; escalated: boolean };
export type Message = { role: "user" | "assistant"; text: string; result?: Partial<ChatResult> & { citations?: Citation[] } };

async function request<T>(path: string, init?: RequestInit & { json?: unknown }): Promise<T> {
  const { json, ...rest } = init ?? {};
  const response = await fetch(`${API}${path}`, {
    ...rest,
    headers: json !== undefined ? { "Content-Type": "application/json" } : undefined,
    body: json !== undefined ? JSON.stringify(json) : undefined,
  });
  if (!response.ok) throw new Error(`${response.status} ${path}`);
  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<Health>("/api/health"),
  tools: () => request<Tool[]>("/api/tools"),
  onboarding: () => request<{ items: Item[] }>("/api/onboarding"),
  setItem: (id: string, completed: boolean) => request(`/api/onboarding/${id}`, { method: "PATCH", json: { completed } }),
  chat: (question: string) => request<ChatResult>("/api/chat", { method: "POST", json: { question } }),
  troubleStart: (message: string) => request<TroubleResult>("/api/troubleshooting/start", { method: "POST", json: { message } }),
  troubleReply: (id: string, message: string) => request<TroubleResult>(`/api/troubleshooting/${id}/message`, { method: "POST", json: { message } }),
  draft: (body: { tool_id: string; environment: string; problem_summary: string; error_message: string; steps_attempted: string[]; requested_access: string }) =>
    request<{ draft: string; support_route: string }>("/api/access-requests/draft", { method: "POST", json: body }),
};
